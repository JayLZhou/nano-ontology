"""LadybugDB graph replica for nano-onto.

SQLite stays the system of record: every object, link, approval, audit row and
outbox entry lives in the portable-SQL store (``store.py``). This module mirrors
the *graph* half of that state -- objects as nodes, links as edges -- into a
native LadybugDB property graph, the way ``ladybug-memory-rs`` stages every
``remember`` first as a SQLite row and then replicates the distilled graph
into Ladybug (``crates/lb-memory/src/sqlite_sync.rs``: intake log ->
``node_*`` / ``rel_*`` staging -> ``replicate_to_store`` / ``CALL
sqlite_sync``).

Why a replica instead of a replacement:

* OLTP (actions, approvals, audit, outbox, counters) keeps the transactional
  semantics the engine depends on -- one serialized transaction per action --
  on SQLite, unchanged.
* Graph queries (one-hop link lookups, multi-hop traversals, shortest paths)
  are served from LadybugDB's native graph, where they belong.
* If the replica lags or is unavailable, every read falls back to SQLite, so a
  graph failure never fails an action.

Schema (generic: ontology types are dynamic, so one node table mirrors
``onto_objects`` and one relationship table mirrors ``onto_links``)::

    OntoObject(id STRING PRIMARY KEY, otype STRING, pk STRING, props STRING, updated_at STRING)
    OntoLink(FROM OntoObject TO OntoObject, link STRING)

``id`` is ``otype + SEP + pk`` (``SEP = "\\x1f"``); ``props`` is the same JSON
blob SQLite stores. Edges carry only the link name; endpoint identity comes
from the nodes, exactly like ``(link, from_pk, to_pk)`` rows.
"""

from __future__ import annotations

import json
import threading
from typing import Any

from .store import StoreError, _dump, _now

SEP = "\x1f"

_NODE_DDL = (
    "CREATE NODE TABLE IF NOT EXISTS OntoObject("
    "id STRING PRIMARY KEY, otype STRING, pk STRING, props STRING, updated_at STRING)"
)
_EDGE_DDL = "CREATE REL TABLE IF NOT EXISTS OntoLink(FROM OntoObject TO OntoObject, link STRING)"


def _node_id(otype: str, pk: str) -> str:
    return f"{otype}{SEP}{pk}"


def normalize_path(path: str) -> str:
    """``ladybug://...`` URLs, ``*.lbdb`` files and ``:memory:`` all become plain Ladybug paths."""
    text = str(path or ":memory:").strip() or ":memory:"
    for prefix in ("ladybug://", "ladybug:", "lbdb://"):
        if text.startswith(prefix):
            text = text.removeprefix(prefix) or ":memory:"
            break
    return text or ":memory:"


def is_ladybug_path(path: str) -> bool:
    text = str(path or "")
    return text.startswith(("ladybug://", "ladybug:", "lbdb://")) or text.endswith(".lbdb")


def sibling_sqlite_path(ladybug_path: str) -> str:
    """Where the OLTP database lives when ``--db shop.lbdb`` names the graph: ``shop.sqlite`` next to it."""
    from pathlib import Path

    text = normalize_path(ladybug_path)
    if text == ":memory:":
        return ":memory:"
    return str(Path(text).with_suffix(".sqlite"))


def sibling_ladybug_path(sqlite_path: str) -> str:
    """Where the graph replica lives when ``--graph-db auto`` is asked for: ``shop.lbdb`` next to ``shop.db``."""
    from pathlib import Path

    text = str(sqlite_path or "")
    if text in ("", ":memory:") or "://" in text:
        if "://" in text:
            raise StoreError(f"cannot derive a sibling .lbdb for {sqlite_path!r}; pass --graph-db explicitly")
        return ":memory:"
    return str(Path(text).with_suffix(".lbdb"))


_REGISTRY: dict[str, list] = {}  # path -> [db, refcount]; one Database per file per process
_REGISTRY_LOCK = threading.RLock()


class LadybugGraph:
    """The graph half of a nano-onto database, natively in LadybugDB."""

    def __init__(self, path: str = ":memory:"):
        try:
            import ladybug as lb
        except ImportError:
            raise RuntimeError(
                "Ladybug graph replicas need ladybug: pip install 'nano-onto[ladybug]'") from None
        self.path = normalize_path(path)
        self._lb = lb
        self._owned = True
        if self.path == ":memory:":  # never shared: every :memory: graph is its own database
            self.lock = threading.RLock()
            self._db = lb.Database(":memory:")
        else:
            from pathlib import Path

            parent = Path(self.path).parent
            if str(parent) and str(parent) != ".":
                parent.mkdir(parents=True, exist_ok=True)
            with _REGISTRY_LOCK:
                entry = _REGISTRY.get(self.path)
                if entry is None:
                    db = lb.Database(self.path)
                    entry = [db, 0, threading.RLock()]
                    _REGISTRY[self.path] = entry
                entry[1] += 1
                self._db, self.lock = entry[0], entry[2]
            self._owned = False
        try:
            self._exec(_NODE_DDL)
            self._exec(_EDGE_DDL)
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self.path == ":memory:" or self._owned:
            try:
                self._db.close()
            except Exception:
                pass
            return
        with _REGISTRY_LOCK:
            entry = _REGISTRY.get(self.path)
            if entry is None:
                return
            entry[1] -= 1
            if entry[1] <= 0:
                try:
                    entry[0].close()
                except Exception:
                    pass
                _REGISTRY.pop(self.path, None)

    # ------------------------------------------------------------------ internals
    def _exec(self, cypher: str, params: dict[str, Any] | None = None) -> list[list[Any]]:
        with self.lock:
            conn = self._lb.Connection(self._db)
            try:
                try:
                    result = conn.execute(cypher, params) if params else conn.execute(cypher)
                except Exception as exc:
                    raise StoreError(f"{type(exc).__name__}: {exc}".strip()) from None
                rows = []
                try:
                    while result.has_next():
                        rows.append(list(result.get_next()))
                finally:
                    try:
                        result.close()
                    except Exception:
                        pass
                return rows
            finally:
                try:
                    conn.close()
                except Exception:
                    pass

    # ------------------------------------------------------------------ writes
    def upsert_object(self, otype: str, pk: str, props: dict[str, Any]) -> None:
        self._exec(
            "MERGE (n:OntoObject {id: $id}) "
            "ON CREATE SET n.otype = $otype, n.pk = $pk, n.props = $props, n.updated_at = $now "
            "ON MATCH SET n.otype = $otype, n.pk = $pk, n.props = $props, n.updated_at = $now",
            {"id": _node_id(str(otype), str(pk)), "otype": str(otype), "pk": str(pk),
             "props": _dump(props), "now": _now()},
        )

    def delete_object(self, otype: str, pk: str) -> None:
        # DETACH: the graph cannot hold dangling edges, while SQLite keeps them
        # (they are invisible through Engine.get, which filters missing targets).
        self._exec("MATCH (n:OntoObject) WHERE n.id = $id DETACH DELETE n",
                   {"id": _node_id(str(otype), str(pk))})

    def _ids_for_pk(self, pk: str) -> list[str]:
        return [row[0] for row in self._exec(
            "MATCH (n:OntoObject) WHERE n.pk = $pk RETURN n.id", {"pk": str(pk)})]

    def types_for_pk(self, pk: str) -> list[str]:
        return [row[0] for row in self._exec(
            "MATCH (n:OntoObject) WHERE n.pk = $pk RETURN n.otype", {"pk": str(pk)})]

    def add_link(self, link: str, from_pk: str, to_pk: str,
                 from_types: list[str] | None = None, to_types: list[str] | None = None) -> None:
        """Idempotent edge (MERGE). Endpoint types resolve via the graph, or from the caller (SQLite)."""
        src_ids = [_node_id(t, str(from_pk)) for t in (from_types or [])] or self._ids_for_pk(str(from_pk))
        dst_ids = [_node_id(t, str(to_pk)) for t in (to_types or [])] or self._ids_for_pk(str(to_pk))
        for src in src_ids:
            for dst in dst_ids:
                self._exec(
                    "MATCH (a:OntoObject), (b:OntoObject) WHERE a.id = $src AND b.id = $dst "
                    "MERGE (a)-[r:OntoLink {link: $link}]->(b) RETURN r.link",
                    {"src": src, "dst": dst, "link": str(link)},
                )

    def remove_link(self, link: str, from_pk: str | None = None, to_pk: str | None = None) -> None:
        params: dict[str, Any] = {"link": str(link)}
        where = ["r.link = $link"]
        if from_pk is not None:
            where.append("a.pk = $from_pk")
            params["from_pk"] = str(from_pk)
        if to_pk is not None:
            where.append("b.pk = $to_pk")
            params["to_pk"] = str(to_pk)
        self._exec(
            "MATCH (a:OntoObject)-[r:OntoLink]->(b:OntoObject) WHERE " + " AND ".join(where) + " DELETE r",
            params,
        )

    def clear(self) -> None:
        self._exec("MATCH (n:OntoObject) DETACH DELETE n")

    def replace_all(self, objects: list[tuple[str, str, dict[str, Any]]],
                    links: list[tuple[str, str, str]]) -> None:
        """Full convergence from SQLite rows (the ``sync`` tick): clear, then nodes before edges."""
        self.clear()
        for otype, pk, props in objects:
            self.upsert_object(otype, pk, props)
        known: dict[str, list[str]] = {}
        for otype, pk, _ in objects:
            known.setdefault(str(pk), []).append(str(otype))
        for link, src, dst in links:
            self.add_link(link, src, dst, known.get(str(src)), known.get(str(dst)))

    # ------------------------------------------------------------------ reads
    def links_from(self, link: str, from_pk: str) -> list[str]:
        rows = self._exec(
            "MATCH (a:OntoObject)-[r:OntoLink]->(b:OntoObject) "
            "WHERE a.pk = $pk AND r.link = $link RETURN b.pk ORDER BY b.pk",
            {"pk": str(from_pk), "link": str(link)},
        )
        return [row[0] for row in rows]

    def links_to(self, link: str, to_pk: str) -> list[str]:
        rows = self._exec(
            "MATCH (a:OntoObject)-[r:OntoLink]->(b:OntoObject) "
            "WHERE b.pk = $pk AND r.link = $link RETURN a.pk ORDER BY a.pk",
            {"pk": str(to_pk), "link": str(link)},
        )
        return [row[0] for row in rows]

    def traverse(self, link: str, start_pk: str, depth: int = 3, direction: str = "out") -> dict[str, int]:
        """Breadth-first reachable set over one link type: ``{pk: distance}``, start excluded.

        Walks with one-hop Ladybug queries (variable-length Cypher cannot filter
        on ``$link`` parameters), so every hop is a native graph lookup.
        """
        if depth is not None and depth < 1:
            raise StoreError("traverse depth must be at least 1")
        seen: dict[str, int] = {}
        frontier = [str(start_pk)]
        for dist in range(1, (depth or 1) + 1):
            nxt = []
            for pk in frontier:
                neighbors = (self.links_to(link, pk) if direction == "in" else self.links_from(link, pk)
                             if direction == "out"
                             else sorted(set(self.links_from(link, pk)) | set(self.links_to(link, pk))))
                for other in neighbors:
                    if other != str(start_pk) and other not in seen:
                        seen[other] = dist
                        nxt.append(other)
            frontier = nxt
            if not frontier:
                break
        return seen

    def shortest_path(self, link: str, src_pk: str, dst_pk: str,
                      direction: str = "out", max_depth: int = 6) -> list[str] | None:
        """Fewest hops from ``src`` to ``dst`` over one link type, or ``None``."""
        src, dst = str(src_pk), str(dst_pk)
        if src == dst:
            return [src]
        prev: dict[str, str | None] = {src: None}
        frontier = [src]
        for _ in range(max(1, max_depth)):
            nxt = []
            for pk in frontier:
                neighbors = (self.links_to(link, pk) if direction == "in" else self.links_from(link, pk)
                             if direction == "out"
                             else sorted(set(self.links_from(link, pk)) | set(self.links_to(link, pk))))
                for other in neighbors:
                    if other not in prev:
                        prev[other] = pk
                        if other == dst:
                            path = [dst]
                            while prev[path[-1]] is not None:
                                path.append(prev[path[-1]])  # type: ignore[arg-type]
                            return path[::-1]
                        nxt.append(other)
            frontier = nxt
            if not frontier:
                return None
        return None

    def counts(self) -> dict[str, int]:
        nodes = self._exec("MATCH (n:OntoObject) RETURN count(*)")
        edges = self._exec("MATCH (a:OntoObject)-[r:OntoLink]->(b:OntoObject) RETURN count(*)")
        return {"objects": nodes[0][0] if nodes else 0, "links": edges[0][0] if edges else 0}

    def object_props(self, otype: str, pk: str) -> dict[str, Any] | None:
        rows = self._exec("MATCH (n:OntoObject) WHERE n.id = $id RETURN n.props",
                          {"id": _node_id(str(otype), str(pk))})
        return json.loads(rows[0][0]) if rows else None

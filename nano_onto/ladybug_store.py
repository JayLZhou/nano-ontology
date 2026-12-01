"""SQLite OLTP with a LadybugDB graph replica.

Every write commits first to SQLite -- the system of record, with the same
serialized transactions as :class:`~nano_onto.store.Store` -- and is then
replicated to the LadybugDB property graph, mirroring
``ladybug-memory-rs`` (`` IntakeDb`` rows first, ``replicate_to_store`` /
``CALL sqlite_sync`` second):

* ``put`` / ``update`` / ``delete`` upsert or drop an ``OntoObject`` node;
* ``add_link`` / ``remove_link`` merge or delete an ``OntoLink`` edge;
* direct SQL through :meth:`_run` (migrations renaming a link type) marks the
  replica dirty, and the next outer commit converges it with a full
  :meth:`sync` instead of replaying row by row.

Reads of objects, approvals, audit rows and the outbox always come from
SQLite. Link reads (``links_from`` / ``links_to``) and the new graph queries
(``traverse``, ``shortest_path``) come from LadybugDB when the replica is
converged, and fall back to SQLite inside a transaction, when the replica is
dirty, or when LadybugDB errors -- so a graph failure never fails an action.

Mapped ontologies (``source:`` read-through) keep working: mapped types and
links live in the caller's tables, so they bypass the replica and always read
from the underlying store.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Any, Iterator

from .ladybug_graph import LadybugGraph
from .store import Store, StoreError


class LadybugStore:
    """A :class:`Store`-compatible database with a LadybugDB graph replica.

    ``LadybugStore(sqlite_path, graph_path, onto)`` -- ``sqlite_path`` is any
    path :class:`Store` accepts (SQLite by default); ``graph_path`` is a
    ``*.lbdb`` file, a ``ladybug://`` URL or ``:memory:``.
    """

    dialect = "sqlite"  # the OLTP dialect; the graph is a replica, not a dialect

    def __init__(self, sqlite_path: str = ":memory:", graph_path: str = ":memory:", onto: Any = None):
        from .tables import MappedStore

        self.sqlite_path = str(sqlite_path)
        self.graph_path = str(graph_path)
        self.path = f"{self.sqlite_path}+ladybug://{self.graph_path}"
        if onto is not None and onto.mapped:
            self._store: Store = MappedStore(self.sqlite_path, onto)
            self.onto = self._store.onto  # type: ignore[attr-defined]
        else:
            self._store = Store(self.sqlite_path)
            if onto is not None:
                self.onto = onto
        self.lock = threading.RLock()
        self._pending: list[tuple] = []
        self._dirty = False
        self.graph = LadybugGraph(self.graph_path)
        self.dialect = self._store.dialect
        self.sync()

    # ------------------------------------------------------------ transactions
    @property
    def in_transaction(self) -> bool:
        return self._store.in_transaction

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """Buffer graph writes until the SQLite transaction commits, then replicate."""
        outer = not self._store.in_transaction
        try:
            with self._store.transaction():
                yield
        except BaseException:
            if outer:
                with self.lock:
                    self._pending.clear()
            raise
        else:
            if outer:
                self._flush()

    def _flush(self) -> None:
        with self.lock:
            pending, self._pending = self._pending, []
            dirty, self._dirty = self._dirty, False
        if not pending and not dirty:
            return
        try:
            if dirty:
                self.sync()
            else:
                for op in pending:
                    self._apply(op)
        except Exception:
            with self.lock:
                self._dirty = True  # converge on the next commit or an explicit sync()

    def _record(self, op: tuple) -> None:
        with self.lock:
            if self.in_transaction:
                self._pending.append(op)
                return
        try:
            self._apply(op)
        except Exception:
            with self.lock:
                self._dirty = True

    def _apply(self, op: tuple) -> None:
        kind = op[0]
        if kind == "upsert":
            _, otype, pk, props = op
            self.graph.upsert_object(otype, pk, props)
        elif kind == "delete":
            _, otype, pk = op
            self.graph.delete_object(otype, pk)
        elif kind == "add_link":
            _, link, src, dst = op
            self.graph.add_link(link, src, dst, self._types_for(src), self._types_for(dst))
        elif kind == "remove_link":
            _, link, src, dst = op
            self.graph.remove_link(link, src, dst)

    def _types_for(self, pk: str) -> list[str]:
        try:
            rows = self._store._rows("SELECT DISTINCT type AS t FROM onto_objects WHERE pk = ?", (str(pk),))
        except StoreError:
            return []
        return [r["t"] for r in rows]

    def _mapped_link(self, link: str) -> bool:
        return link in getattr(self._store, "_links", {})

    def close(self) -> None:
        try:
            self._store.close()
        finally:
            self.graph.close()

    # ------------------------------------------------------------ raw SQL passthrough
    def _run(self, sql: str, params: tuple | list = ()) -> Any:
        out = self._store._run(sql, params)
        text = sql.lower()
        if "onto_objects" in text or "onto_links" in text:
            with self.lock:
                self._dirty = True  # direct SQL bypasses the op buffer; converge on commit
        return out

    def _rows(self, sql: str, params: tuple | list = ()) -> list[dict[str, Any]]:
        return self._store._rows(sql, params)

    def _counter(self, name: str) -> int:
        return self._store._counter(name)

    def _set_counter(self, name: str, value: int) -> None:
        self._store._set_counter(name, value)

    def _bump(self, name: str) -> int:
        return self._store._bump(name)

    # ---------------------------------------------------------------- objects
    def get(self, type_name: str, pk: str) -> dict[str, Any] | None:
        return self._store.get(type_name, pk)

    def exists(self, type_name: str, pk: str) -> bool:
        return self._store.exists(type_name, pk)

    def put(self, type_name: str, pk: str, props: dict[str, Any]) -> None:
        self._store.put(type_name, pk, props)
        self._record(("upsert", type_name, str(pk), dict(props)))

    def update(self, type_name: str, pk: str, changes: dict[str, Any]) -> dict[str, Any]:
        out = self._store.update(type_name, pk, changes)
        self._record(("upsert", type_name, str(pk), dict(out)))
        return out

    def delete(self, type_name: str, pk: str) -> None:
        self._store.delete(type_name, pk)
        self._record(("delete", type_name, str(pk)))

    def query(self, type_name: str, where: dict[str, Any] | None = None, limit: int | None = 100,
              after: str | None = None) -> list[dict[str, Any]]:
        return self._store.query(type_name, where, limit, after)

    def count(self, type_name: str) -> int:
        return self._store.count(type_name)

    def next_id(self, type_name: str, prefix: str) -> str:
        return self._store.next_id(type_name, prefix)

    # ------------------------------------------------------------------ links
    def add_link(self, link: str, from_pk: str, to_pk: str) -> None:
        self._store.add_link(link, from_pk, to_pk)
        if not self._mapped_link(link):
            self._record(("add_link", link, str(from_pk), str(to_pk)))

    def remove_link(self, link: str, from_pk: str | None = None, to_pk: str | None = None) -> None:
        self._store.remove_link(link, from_pk, to_pk)
        if not self._mapped_link(link):
            if from_pk is None and to_pk is None:
                with self.lock:
                    self._dirty = True  # whole-type clear: converge on commit
            else:
                self._record(("remove_link", link,
                              str(from_pk) if from_pk is not None else None,
                              str(to_pk) if to_pk is not None else None))

    def links_from(self, link: str, from_pk: str) -> list[str]:
        if self.in_transaction or self._dirty or self._mapped_link(link):
            return self._store.links_from(link, from_pk)
        try:
            return self.graph.links_from(link, from_pk)
        except Exception:
            return self._store.links_from(link, from_pk)

    def links_to(self, link: str, to_pk: str) -> list[str]:
        if self.in_transaction or self._dirty or self._mapped_link(link):
            return self._store.links_to(link, to_pk)
        try:
            return self.graph.links_to(link, to_pk)
        except Exception:
            return self._store.links_to(link, to_pk)

    # ---------------------------------------------------------- graph queries
    def traverse(self, link: str, start_pk: str, depth: int = 3, direction: str = "out") -> dict[str, int]:
        """Reachable primary keys over one link type: ``{pk: distance}`` (the start excluded)."""
        if self.in_transaction or self._dirty or self._mapped_link(link):
            return _bfs(self._store, link, start_pk, depth, direction)
        try:
            return self.graph.traverse(link, start_pk, depth, direction)
        except Exception:
            return _bfs(self._store, link, start_pk, depth, direction)

    def shortest_path(self, link: str, src_pk: str, dst_pk: str,
                      direction: str = "out", max_depth: int = 6) -> list[str] | None:
        """Fewest hops from ``src`` to ``dst`` over one link type, or ``None``."""
        if self.in_transaction or self._dirty or self._mapped_link(link):
            return _shortest(self._store, link, src_pk, dst_pk, direction, max_depth)
        try:
            return self.graph.shortest_path(link, src_pk, dst_pk, direction, max_depth)
        except Exception:
            return _shortest(self._store, link, src_pk, dst_pk, direction, max_depth)

    def sync(self) -> dict[str, int]:
        """Converge the replica: rebuild every node and edge from SQLite. Raises on failure."""
        objects = [(r["type"], r["pk"], r["props"])
                   for r in self._store._rows("SELECT type, pk, props FROM onto_objects")]
        import json

        decoded = [(t, pk, json.loads(props)) for t, pk, props in objects]
        links = [(r["link"], r["from_pk"], r["to_pk"])
                 for r in self._store._rows("SELECT link, from_pk, to_pk FROM onto_links")]
        self.graph.replace_all(decoded, links)
        with self.lock:
            self._pending.clear()
            self._dirty = False
        return {"objects": len(decoded), "links": len(links)}

    def resync(self) -> dict[str, int]:
        """Alias for :meth:`sync` (explicit repair after a replica failure)."""
        return self.sync()

    def graph_status(self) -> dict[str, Any]:
        """Replica health: SQLite vs Ladybug counts and whether a :meth:`sync` is due."""
        try:
            graph_counts = self.graph.counts()
            graph_error = None
        except Exception as exc:
            graph_counts, graph_error = {}, str(exc)
        sqlite_counts = {
            "objects": self._store._rows("SELECT COUNT(*) AS n FROM onto_objects")[0]["n"],
            "links": self._store._rows("SELECT COUNT(*) AS n FROM onto_links")[0]["n"],
        }
        return {"sqlite": sqlite_counts, "ladybug": graph_counts,
                "dirty": self._dirty, "error": graph_error,
                "converged": not self._dirty and graph_error is None and graph_counts == sqlite_counts}

    # -------------------------------------------------------------- approvals
    def create_approval(self, action: str, params: dict[str, Any], actor: dict[str, str],
                        required_roles: list[str], reasons: list[str]) -> str:
        return self._store.create_approval(action, params, actor, required_roles, reasons)

    def get_approval(self, rid: str) -> dict[str, Any] | None:
        return self._store.get_approval(rid)

    def update_approval(self, rid: str, **fields: Any) -> None:
        return self._store.update_approval(rid, **fields)

    def list_approvals(self, status: str | None = "pending") -> list[dict[str, Any]]:
        return self._store.list_approvals(status)

    # ------------------------------------------------------------------ audit
    def log(self, actor: dict[str, str], event: str, action: str | None, outcome: str, detail: Any) -> None:
        return self._store.log(actor, event, action, outcome, detail)

    def verify_audit(self, expected_head: str | None = None) -> dict[str, Any]:
        return self._store.verify_audit(expected_head)

    def audit_rows(self, after_seq: int = 0) -> list[dict[str, Any]]:
        return self._store.audit_rows(after_seq)

    def audit_log(self, limit: int = 50) -> list[dict[str, Any]]:
        return self._store.audit_log(limit)

    # ------------------------------------------------------------------- meta
    def get_meta(self, key: str) -> Any:
        return self._store.get_meta(key)

    def set_meta(self, key: str, value: Any) -> None:
        return self._store.set_meta(key, value)

    def add_history(self, entry: dict[str, Any]) -> None:
        return self._store.add_history(entry)

    def history(self) -> list[dict[str, Any]]:
        return self._store.history()

    # ----------------------------------------------------------------- outbox
    def enqueue(self, webhook: str, body: dict[str, Any]) -> str:
        return self._store.enqueue(webhook, body)

    def outbox(self, status: str | None = None, due_before: str | None = None,
               limit: int = 50) -> list[dict[str, Any]]:
        return self._store.outbox(status, due_before, limit)

    def update_outbox(self, oid: str, status: str, attempts: int,
                      next_attempt_at: str, last_error: str | None) -> None:
        return self._store.update_outbox(oid, status, attempts, next_attempt_at, last_error)


def _neighbors(store: Store, link: str, pk: str, direction: str) -> list[str]:
    if direction == "in":
        return store.links_to(link, pk)
    if direction == "out":
        return store.links_from(link, pk)
    return sorted(set(store.links_from(link, pk)) | set(store.links_to(link, pk)))


def _bfs(store: Store, link: str, start_pk: str, depth: int, direction: str) -> dict[str, int]:
    seen: dict[str, int] = {}
    frontier = [str(start_pk)]
    for dist in range(1, (depth or 1) + 1):
        nxt = []
        for pk in frontier:
            for other in _neighbors(store, link, pk, direction):
                if other != str(start_pk) and other not in seen:
                    seen[other] = dist
                    nxt.append(other)
        frontier = nxt
        if not frontier:
            break
    return seen


def _shortest(store: Store, link: str, src_pk: str, dst_pk: str,
              direction: str, max_depth: int) -> list[str] | None:
    src, dst = str(src_pk), str(dst_pk)
    if src == dst:
        return [src]
    prev: dict[str, str | None] = {src: None}
    frontier = [src]
    for _ in range(max(1, max_depth)):
        nxt = []
        for pk in frontier:
            for other in _neighbors(store, link, pk, direction):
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

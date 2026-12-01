"""The causal layer: mechanisms, consequences, history and plans.

An action is an intervention on the data; the audit log is the record of every intervention.
On top of that this module provides:

* **mechanisms** -- derived values declared under ``causal:`` (sums, counts, expressions over
  the object graph), computed on read so they are never stale (:func:`derive`);
* **consequences** -- an action is simulated in a *shadow world* before it runs, so rules can
  test ``after.*`` and dry runs report the *impact* on derived values (:func:`simulate`);
* **why** -- every value traces back to the audit entries that set it (:func:`why`);
* **counterfactual replay** -- history re-run under another ontology, or without some events
  (:func:`replay`);
* **plans** -- the shortest sequence of permitted actions that lets a blocked action through
  (:func:`plan`);
* **the causal graph** -- interventions, values, mechanisms and rules as one graph, checked
  against what the audit log shows actually happened (:func:`graph`).

A shadow world (:class:`ShadowStore`) is a copy-on-write layer over a real store: reads fall
through, writes stay in memory. The engine runs unchanged on top of it, so a simulation obeys
exactly the same rules as reality, and nothing is ever written to the database.
"""

from __future__ import annotations

import copy
import os
import re
import threading
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any, Iterator

from . import expr
from .schema import DerivedSpec, Ontology, coerce

if TYPE_CHECKING:  # pragma: no cover
    from .engine import Actor, Engine, ObjectView


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- shadow worlds
class ShadowStore:
    """A copy-on-write world over ``base`` (a :class:`~nano_onto.store.Store` or another shadow).

    Supports everything the engine needs -- objects, links, ids, approvals, audit, outbox,
    nested transactions with rollback -- without writing a single row to the database.
    """

    dialect = "shadow"

    def __init__(self, base: Any, onto: Ontology):
        self.base, self.onto = base, onto
        self.lock = threading.RLock()
        self._depth = 0
        self._objects: dict[tuple[str, str], dict[str, Any] | None] = {}
        self._added: set[tuple[str, str, str]] = set()
        self._removed: set[tuple[str, str, str]] = set()
        self._approvals: dict[str, dict[str, Any]] = {}
        self._meta: dict[str, Any] = {}
        self._counters: dict[str, int] = {}
        self._log: list[dict[str, Any]] = []
        self._history: list[dict[str, Any]] = []
        self._outbox: list[dict[str, Any]] = []

    # -- keys ----------------------------------------------------------------
    def _key(self, type_name: str, pk: Any) -> str:
        ot = self.onto.object_types.get(type_name)
        if ot is not None:
            try:
                return str(coerce(ot.properties[ot.primary_key].type, pk))
            except (TypeError, ValueError):
                pass
        return str(pk)

    def _end(self, link: str, side: str, pk: Any) -> str:
        lt = self.onto.link_types.get(link)
        return self._key((lt.from_type if side == "from" else lt.to_type) if lt else "", pk)

    # -- transactions ------------------------------------------------------------
    _STATE = ("_objects", "_added", "_removed", "_approvals", "_meta", "_counters", "_log", "_history", "_outbox")

    @contextmanager
    def transaction(self) -> Iterator[None]:
        with self.lock:
            saved = copy.deepcopy({k: getattr(self, k) for k in self._STATE}) if self._depth == 0 else None
            self._depth += 1
            try:
                yield
            except BaseException:
                if saved is not None:
                    for key, value in saved.items():
                        setattr(self, key, value)
                raise
            finally:
                self._depth -= 1

    @property
    def in_transaction(self) -> bool:
        return self._depth > 0

    def close(self) -> None:
        pass

    # -- objects -----------------------------------------------------------------
    def get(self, type_name: str, pk: Any) -> dict[str, Any] | None:
        key = (type_name, self._key(type_name, pk))
        if key in self._objects:
            row = self._objects[key]
            return dict(row) if row is not None else None
        return self.base.get(type_name, pk)

    def exists(self, type_name: str, pk: Any) -> bool:
        return self.get(type_name, pk) is not None

    def put(self, type_name: str, pk: Any, props: dict[str, Any]) -> None:
        self._objects[(type_name, self._key(type_name, pk))] = dict(props)

    def update(self, type_name: str, pk: Any, changes: dict[str, Any]) -> dict[str, Any]:
        current = self.get(type_name, pk)
        if current is None:
            raise KeyError(f"{type_name} {pk!r} not found")
        current.update(changes)
        self.put(type_name, pk, current)
        return dict(current)

    def delete(self, type_name: str, pk: Any) -> None:
        self._objects[(type_name, self._key(type_name, pk))] = None

    def query(self, type_name: str, where: dict[str, Any] | None = None, limit: int | None = 100,
              after: Any = None) -> list[dict[str, Any]]:
        ot = self.onto.object_types[type_name]
        rows = {self._key(type_name, r[ot.primary_key]): r for r in self.base.query(type_name, None, None)}
        for (t, key), row in self._objects.items():
            if t == type_name:
                if row is None:
                    rows.pop(key, None)
                else:
                    rows[key] = row
        numeric = ot.properties[ot.primary_key].type in ("integer", "number")

        def order(key: str) -> Any:
            return (0, float(key), "") if numeric else (0, 0.0, key)

        out = []
        for key in sorted(rows, key=order):
            if after is not None and order(key) <= order(self._key(type_name, after)):
                continue
            row = rows[key]
            if where and any(row.get(k) != v for k, v in where.items()):
                continue
            out.append(dict(row))
            if limit is not None and len(out) >= limit:
                break
        return out

    def count(self, type_name: str) -> int:
        return len(self.query(type_name, None, None))

    def _counter(self, name: str) -> int:
        return self._counters[name] if name in self._counters else self.base._counter(name)

    def next_id(self, type_name: str, prefix: str) -> str:
        value = self._counter(type_name) + 1
        while True:
            key = f"{prefix}{value:04d}" if prefix else str(value)
            if not self.exists(type_name, key):
                break
            value += 1
        self._counters[type_name] = value
        return key

    # -- links -------------------------------------------------------------------
    def links_from(self, link: str, from_pk: Any) -> list[str]:
        src = self._end(link, "from", from_pk)
        found = set(self.base.links_from(link, src))
        found -= {t for (name, f, t) in self._removed if name == link and f == src}
        found |= {t for (name, f, t) in self._added if name == link and f == src}
        return sorted(found)

    def links_to(self, link: str, to_pk: Any) -> list[str]:
        dst = self._end(link, "to", to_pk)
        found = set(self.base.links_to(link, dst))
        found -= {f for (name, f, t) in self._removed if name == link and t == dst}
        found |= {f for (name, f, t) in self._added if name == link and t == dst}
        return sorted(found)

    def add_link(self, link: str, from_pk: Any, to_pk: Any) -> None:
        edge = (link, self._end(link, "from", from_pk), self._end(link, "to", to_pk))
        self._removed.discard(edge)
        if edge[2] not in self.links_from(link, edge[1]):
            self._added.add(edge)

    def remove_link(self, link: str, from_pk: Any = None, to_pk: Any = None) -> None:
        if from_pk is not None:
            src = self._end(link, "from", from_pk)
            edges = [(link, src, t) for t in self.links_from(link, src)]
        elif to_pk is not None:
            dst = self._end(link, "to", to_pk)
            edges = [(link, f, dst) for f in self.links_to(link, dst)]
        else:
            raise NotImplementedError("a shadow world removes links of one object at a time")
        if to_pk is not None:
            dst = self._end(link, "to", to_pk)
            edges = [e for e in edges if e[2] == dst]
        for edge in edges:
            if edge in self._added:
                self._added.discard(edge)
            else:
                self._removed.add(edge)

    # -- approvals ----------------------------------------------------------------
    def create_approval(self, action: str, params: dict[str, Any], actor: dict[str, str],
                        required_roles: list[str], reasons: list[str]) -> str:
        rid = "REQ-" + uuid.uuid4().hex[:8].upper()
        now = _now()
        self._approvals[rid] = {"id": rid, "action": action, "params": copy.deepcopy(params), "actor": dict(actor),
                                "required_roles": list(required_roles), "approved_by": {}, "reasons": list(reasons),
                                "status": "pending", "created_at": now, "updated_at": now}
        return rid

    def get_approval(self, rid: str) -> dict[str, Any] | None:
        if rid in self._approvals:
            return copy.deepcopy(self._approvals[rid])
        return self.base.get_approval(rid)

    def update_approval(self, rid: str, **fields: Any) -> None:
        req = self.get_approval(rid)
        if req is not None:
            req.update(copy.deepcopy(fields))
            req["updated_at"] = _now()
            self._approvals[rid] = req

    def list_approvals(self, status: str | None = "pending") -> list[dict[str, Any]]:
        merged = {r["id"]: r for r in self.base.list_approvals(None)}
        merged.update(copy.deepcopy(self._approvals))
        rows = [r for r in merged.values() if status is None or r["status"] == status]
        return sorted(rows, key=lambda r: (r["created_at"], r["id"]))

    # -- audit, meta, outbox ----------------------------------------------------------
    def log(self, actor: dict[str, str], event: str, action: str | None, outcome: str, detail: Any) -> None:
        self._log.append({"seq": None, "ts": _now(), "actor": actor.get("id", "?"), "role": actor.get("role", "?"),
                          "event": event, "action": action, "outcome": outcome, "detail": copy.deepcopy(detail)})

    def audit_log(self, limit: int = 50) -> list[dict[str, Any]]:
        return (self.base.audit_log(limit) + copy.deepcopy(self._log))[-limit:]

    def audit_rows(self, after_seq: int = 0) -> list[dict[str, Any]]:
        return self.base.audit_rows(after_seq) + copy.deepcopy(self._log)

    def get_meta(self, key: str) -> Any:
        return copy.deepcopy(self._meta[key]) if key in self._meta else self.base.get_meta(key)

    def set_meta(self, key: str, value: Any) -> None:
        self._meta[key] = copy.deepcopy(value)

    def add_history(self, entry: dict[str, Any]) -> None:
        self._history.append({"seq": None, "ts": _now(), **entry})

    def history(self) -> list[dict[str, Any]]:
        return self.base.history() + copy.deepcopy(self._history)

    def enqueue(self, webhook: str, body: dict[str, Any]) -> str:
        oid = "SIM-" + uuid.uuid4().hex[:12].upper()  # a simulated delivery is never sent
        self._outbox.append({"id": oid, "webhook": webhook, "body": {**body, "id": oid}, "status": "simulated"})
        return oid

    def outbox(self, status: str | None = None, due_before: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        return self.base.outbox(status, due_before, limit)


# --------------------------------------------------------------------- mechanisms
def related(engine: "Engine", view: "ObjectView", spec: DerivedSpec) -> list["ObjectView"]:
    """The objects an aggregate summarises for ``view``, after its ``where`` filter."""
    pks = engine.store.links_to(spec.over, view.pk) if spec.direction == "in" \
        else engine.store.links_from(spec.over, view.pk)
    views = [v for v in (engine.view(spec.related, pk) for pk in pks) if v is not None]
    if spec.where:
        views = [v for v in views if expr.truthy(spec.where, {"obj": v})]
    return views


def derive(engine: "Engine", view: "ObjectView", spec: DerivedSpec) -> Any:
    """The current value of a mechanism for one object. Computed on read, so never stale."""
    if spec.kind == "expr":
        return expr.evaluate(spec.expr, {"obj": view})
    views = related(engine, view, spec)
    if spec.kind == "count":
        return len(views)
    values = [v.onto_get(spec.of) for v in views]
    values = [x for x in values if x is not None]
    if spec.kind == "sum":
        total = sum(values)
        return int(total) if isinstance(total, float) and total.is_integer() else total
    if not values:
        return None
    if spec.kind == "avg":
        return sum(values) / len(values)
    return min(values) if spec.kind == "min" else max(values)


# ------------------------------------------------------------------ consequences
@dataclass
class Simulation:
    env: dict[str, Any] = field(default_factory=dict)  # what consequence rules evaluate against
    impact: list[dict[str, Any]] = field(default_factory=list)
    changes: list[dict[str, Any]] = field(default_factory=list)
    error: Exception | None = None


def simulate(engine: "Engine", action: Any, resolved: dict[str, Any], actor: "Actor") -> Simulation:
    """Apply ``action``'s effects in a shadow world and describe the world afterwards."""
    from .engine import _ROLLED_BACK, ActionResult, ObjectView

    world = engine.fork()
    rebound = {k: world.view(v.type_name, v.pk) if isinstance(v, ObjectView) else v for k, v in resolved.items()}
    scratch = ActionResult(status="executed", action=action.name)
    try:
        with world.store.transaction():
            env = world._apply(action, rebound, actor, scratch)
    except _ROLLED_BACK as exc:
        return Simulation(error=exc)
    after_params = {k: world.view(v.type_name, v.pk) if isinstance(v, ObjectView) else v for k, v in resolved.items()}
    aliases = {k: world.view(v.type_name, v.pk) for k, v in env.items()
               if k not in ("params", "actor") and isinstance(v, ObjectView)}
    changes = getattr(scratch, "_changes", [])
    return Simulation(
        env={"params": resolved, "actor": actor.as_env(), "after": {"params": after_params, **aliases}},
        impact=impact(engine, world, resolved, changes),
        changes=changes,
    )


def impact(engine: "Engine", world: "Engine", resolved: dict[str, Any], changes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Derived values that differ between ``engine``'s world and ``world``.

    Looks at the objects the action's parameters refer to, the objects it touches, and the
    objects whose mechanisms summarise any of those.
    """
    from .engine import ObjectView

    onto = engine.onto
    if not onto.derived:
        return []
    touched: set[tuple[str, str]] = {(v.type_name, v.pk) for v in resolved.values() if isinstance(v, ObjectView)}
    for change in changes:
        if change["op"] in ("create", "update"):
            touched.add((change["type"], str(change["pk"])))
        else:
            lt = onto.link_types[change["link"]]
            touched |= {(lt.from_type, change["from"]), (lt.to_type, change["to"])}
    owners: set[tuple[str, str]] = set()
    for type_name, pk in touched:
        if onto.object_types[type_name].derived:
            owners.add((type_name, pk))
        for spec in onto.derived:
            if spec.kind == "expr" or spec.related != type_name:
                continue
            for store in (engine.store, world.store):  # linked before or after
                linked = store.links_from(spec.over, pk) if spec.direction == "in" else store.links_to(spec.over, pk)
                owners |= {(spec.owner, o) for o in linked}
    out = []
    for type_name, pk in sorted(owners):
        before_view, after_view = engine.view(type_name, pk), world.view(type_name, pk)
        for name in onto.object_types[type_name].derived:
            before = before_view.onto_get(name) if before_view else None
            after = after_view.onto_get(name) if after_view else None
            if before != after:
                out.append({"object": f"{type_name}:{pk}", "value": name, "before": before, "after": after})
    return out


def temporarily_today(ts: str | None):
    """Context manager: ``today()`` returns the date of ``ts`` (for replaying the past)."""

    @contextmanager
    def scope():
        previous = os.environ.get("NANO_ONTO_TODAY")
        if ts:
            os.environ["NANO_ONTO_TODAY"] = ts[:10]
        try:
            yield
        finally:
            if previous is None:
                os.environ.pop("NANO_ONTO_TODAY", None)
            else:
                os.environ["NANO_ONTO_TODAY"] = previous

    return scope()


def interventions(row: dict[str, Any]) -> list[dict[str, Any]]:
    """The changes an audit row records. Only executed actions change data; other rows' ``changes``
    (a migration's schema diff, for one) are not interventions."""
    if row.get("event") not in ("execute", "approve") or row.get("outcome") != "executed":
        return []
    return [c for c in row.get("detail", {}).get("changes", []) if isinstance(c, dict)]


# ---------------------------------------------------------------------------- why
def _touches(onto: Ontology, change: dict[str, Any], type_name: str, pk: str, member: str | None) -> bool:
    if change["op"] in ("create", "update"):
        return change["type"] == type_name and str(change["pk"]) == pk and (member is None or member in change["set"])
    lt = onto.link_types[change["link"]]
    ends = (lt.from_type == type_name and change["from"] == pk) or (lt.to_type == type_name and change["to"] == pk)
    return ends and (member is None or member == change["link"])


def why(engine: "Engine", type_name: str, pk: str, member: str | None = None, actor: "Actor | None" = None) -> dict[str, Any]:
    """How an object -- or one of its properties, links or derived values -- came to be what it is.

    Every change recorded in the audit log that touched it, oldest first, with who made it, through
    which action, which rules fired, and who approved it. A derived value also lists the objects
    its mechanism summarises right now.
    """
    from .engine import MASK, ActionError

    obj = engine.get(type_name, pk, actor)
    if obj is None:
        raise ActionError(f"{type_name} {pk!r} not found")
    ot, pk = engine.onto.object_types[type_name], obj["id"]
    links = engine.onto.links_from(type_name)
    if member is not None and member not in ot.properties and member not in ot.derived and member not in links:
        raise ActionError(f"{type_name} has no property, link or derived value {member!r}")
    hidden = {p for p, spec in ot.properties.items() if not engine._readable(spec, actor)}
    if member in hidden or (member in ot.derived and not engine._may_read(ot.derived[member], actor)):
        raise ActionError(f"role {actor.role!r} may not read {type_name}.{member}")  # type: ignore[union-attr]

    def masked(values: dict[str, Any]) -> dict[str, Any]:
        return {k: (MASK if k in hidden else v) for k, v in values.items()}

    history = []
    if member is None or member not in ot.derived:
        for row in engine.store.audit_rows():
            for change in interventions(row):
                if not _touches(engine.onto, change, type_name, pk, member):
                    continue
                entry = {"seq": row["seq"], "ts": row["ts"], "actor": row["actor"], "role": row["role"],
                         "event": row["event"], "action": row["action"], "rules": row["detail"].get("rules", [])}
                if change["op"] == "create":
                    entry["change"] = {"created": masked(change["set"])}
                elif change["op"] == "update":
                    entry["change"] = {"set": masked(change["set"]), "was": masked(change["before"])}
                else:
                    entry["change"] = {change["op"]: f"{change['link']}: {change['from']} -> {change['to']}"}
                request = row["detail"].get("request_id")
                if request and row["event"] == "approve":
                    req = engine.store.get_approval(request) or {}
                    entry["requested_by"], entry["approved_by"] = req.get("actor"), req.get("approved_by")
                history.append(entry)
    out: dict[str, Any] = {"object": f"{type_name}:{pk}", "member": member, "history": history}
    if member in ot.properties:
        out["value"] = obj["properties"].get(member)
    elif member in links:
        out["value"] = obj["links"].get(member)
    elif member in ot.derived:
        spec = ot.derived[member]
        out["value"] = obj["derived"][member]
        out["mechanism"] = {"equation": spec.equation, "label": spec.label}
        if spec.kind != "expr":
            view = engine.view(type_name, pk)
            inputs = related(engine, view, spec)
            target = engine.onto.object_types[spec.related]
            seen = [v for v in inputs if engine._can_see(target, v.pk, actor)]
            out["mechanism"]["inputs"] = [{"object": f"{spec.related}:{v.pk}",
                                           **({spec.of: v.onto_get(spec.of)} if spec.of else {})} for v in seen]
            if len(seen) < len(inputs):
                out["mechanism"]["hidden_inputs"] = len(inputs) - len(seen)
    return out


# ---------------------------------------------------------------------- replay
def _undo(store: Any, change: dict[str, Any]) -> None:
    if change["op"] == "create":
        store.delete(change["type"], change["pk"])
    elif change["op"] == "update":
        store.update(change["type"], change["pk"], change["before"])
    elif change["op"] == "link":
        store.remove_link(change["link"], change["from"], change["to"])
        for src, dst in change.get("replaced", []):
            store.add_link(change["link"], src, dst)
    elif change["op"] == "unlink":
        store.add_link(change["link"], change["from"], change["to"])


def _creates(changes: list[dict[str, Any]]) -> list[tuple[str, str]]:
    return [(c["type"], str(c["pk"])) for c in changes if c["op"] == "create"]


def replay(engine: "Engine", ontology: Ontology | None = None, without: set[int] | None = None,
           since: int | None = None) -> dict[str, Any]:
    """Re-run recorded history in a counterfactual world, and compare it with what happened.

    The world is rewound to the start of the window (by undoing the recorded changes in a shadow
    world), then every recorded execute / approve / reject is attempted again by the same person
    on the same day -- under ``ontology`` (default: the current one), and without the events whose
    audit sequence numbers are in ``without``. Objects created in one world but not the other are
    followed through: a later action that refers to an object that was never created fails there.

    The window starts after the last migration or at ``since``. The database keeps the stamps of
    earlier ontologies, not their content, so a window that crosses a migration replays the events
    before it under ``ontology`` too; the report lists such migrations under ``crosses``, because
    differences there may come from the schema change rather than from the intervention.
    """
    from .engine import ActionError, Actor, Engine

    alt = ontology or engine.onto
    without = set(without or ())
    rows = engine.store.audit_rows()
    start = since if since is not None else max((r["seq"] for r in rows if r["event"] == "migrate"), default=0)
    window = [r for r in rows if r["seq"] > start]
    unrecorded = [r["seq"] for r in window if r["event"] in ("execute", "approve") and r["outcome"] == "executed"
                  and "changes" not in r["detail"]]
    if unrecorded:
        raise ActionError(f"audit rows {unrecorded[:5]} were written before changes were recorded; "
                          f"replay a later window with since={max(unrecorded)}")
    seeds = [h for h in engine.store.history() if h.get("event") == "seed" and h.get("after_seq", 0) > start
             and h.get("after_seq", 0) < (window[-1]["seq"] if window else 0)]
    if seeds:
        raise ActionError(f"seed data was loaded inside the window (after row {seeds[-1]['after_seq']}); "
                          f"replay with since={seeds[-1]['after_seq']}")

    # 1. rewind a shadow of today's world to the start of the window
    past = ShadowStore(engine.store, engine.onto)
    for row in reversed(window):
        if row["outcome"] == "executed" and row["event"] in ("execute", "approve"):
            for change in reversed(row["detail"]["changes"]):
                _undo(past, change)
    for row in window:  # ...and the id counters, so the counterfactual numbers new objects as reality did
        for change in interventions(row):
            number = re.search(r"(\d+)$", str(change.get("pk", ""))) if change["op"] == "create" else None
            if number:
                past._counters[change["type"]] = min(past._counter(change["type"]), int(number.group(1)) - 1)
    created_here = {r["detail"].get("request_id") for r in window
                    if r["event"] == "execute" and r["outcome"] == "pending_approval"}
    for row in window:  # requests opened before the window: put them back as they were
        rid = row["detail"].get("request_id")
        if row["event"] in ("approve", "reject") and rid and rid not in created_here and past.get_approval(rid):
            req = past.get_approval(rid)
            given = {k: v for k, v in req["approved_by"].items()
                     if not (k == row["role"] and v == row["actor"] and row["outcome"] == "recorded")}
            past.update_approval(rid, status="pending", approved_by=given)

    # 2. run history again in a counterfactual world built on the rewound one
    world = Engine.over(alt, ShadowStore(past, alt))
    ids: dict[tuple[str, str], str | None] = {}
    requests: dict[str, str | None] = {}

    def translate(action_name: str, params: dict[str, Any]) -> dict[str, Any]:
        spec = alt.action_types.get(action_name)
        out = dict(params)
        for name, value in params.items():
            p = spec.parameters.get(name) if spec else None
            if p is not None and p.type == "object_ref" and value is not None:
                key = (p.object_type, str(value))
                if key in ids:
                    out[name] = ids[key] if ids[key] is not None else f"{value} (never created)"
        return out

    def follow(factual: list[dict[str, Any]], counterfactual: list[dict[str, Any]]) -> None:
        mine = _creates(counterfactual)
        for type_name, pk in _creates(factual):
            match = next((m for m in mine if m[0] == type_name), None)
            if match:
                mine.remove(match)
            ids[(type_name, pk)] = match[1] if match else None

    def decision(i: int) -> dict[str, Any] | None:
        """The row that records what an approval led to: written right after it, by the same person."""
        row, later = window[i], window[i + 1] if i + 1 < len(window) else None
        if later and later["event"] == "approve" and later["actor"] == row["actor"] and later["outcome"] not in \
                ("recorded", "refused") and later["detail"].get("request_id") == row["detail"].get("request_id"):
            return later
        return None

    events = []
    for i, row in enumerate(window):
        detail, act = row["detail"], row["action"]
        who = Actor(row["actor"], row["role"])
        if row["event"] == "execute":
            entry = {"seq": row["seq"], "ts": row["ts"], "actor": row["actor"], "role": row["role"],
                     "event": "execute", "action": act, "happened": row["outcome"]}
            if row["seq"] in without:
                follow(interventions(row), [])
                if detail.get("request_id"):
                    requests[detail["request_id"]] = None
                entry["would_happen"] = "removed"
            else:
                with temporarily_today(row["ts"]):
                    res = world.execute(act, translate(act, detail.get("params", {})), who)
                follow(interventions(row), getattr(res, "_changes", [])
                       if res.status == "executed" else [])
                if detail.get("request_id"):
                    requests[detail["request_id"]] = res.request_id
                entry["would_happen"] = res.status
                entry["messages"] = res.messages
            events.append(entry)
        elif row["event"] in ("approve", "reject") and row["outcome"] in ("recorded", "refused", "rejected"):
            rid = detail.get("request_id")
            final = decision(i) if row["event"] == "approve" else None
            happened = final["outcome"] if final else row["outcome"]
            entry = {"seq": row["seq"], "ts": row["ts"], "actor": row["actor"], "role": row["role"],
                     "event": row["event"], "action": act, "request": rid, "happened": happened}
            mapped = requests.get(rid, rid) if rid else None
            if row["seq"] in without:
                entry["would_happen"] = "removed"
                if final:
                    follow(interventions(final), [])
            elif mapped is None or world.store.get_approval(mapped) is None:
                entry["would_happen"] = "no such request"
                if final:
                    follow(interventions(final), [])
            else:
                try:
                    with temporarily_today(row["ts"]):
                        res = (world.approve(mapped, who, detail.get("note")) if row["event"] == "approve"
                               else world.reject(mapped, who, detail.get("reason", "")))
                    entry["would_happen"] = "recorded" if res.status == "pending_approval" and happened == "recorded" \
                        else res.status
                    follow(interventions(final) if final else [],
                           getattr(res, "_changes", []) if res.status == "executed" else [])
                except ActionError as exc:
                    entry["would_happen"], entry["messages"] = "refused", [str(exc)]
                    if final:
                        follow(interventions(final), [])
            events.append(entry)
    for entry in events:
        entry["differs"] = entry["happened"] != entry["would_happen"]

    # 3. compare the two worlds where either of them changed something
    touched = {(c["type"], str(c["pk"])) for r in window for c in interventions(r) if c["op"] != "link"
               and c["op"] != "unlink"}
    state = []
    for type_name, pk in sorted(touched):
        mapped = ids.get((type_name, pk), pk)
        real = engine.store.get(type_name, pk)
        other = world.store.get(type_name, mapped) if mapped is not None else None
        if real is not None and other is not None and mapped != pk:  # the same object under another generated id
            key = engine.onto.object_types[type_name].primary_key
            real, other = {k: v for k, v in real.items() if k != key}, {k: v for k, v in other.items() if k != key}
        if real == other:
            continue
        if other is None:
            state.append({"object": f"{type_name}:{pk}", "difference": "exists only in what happened"})
        elif real is None:
            state.append({"object": f"{type_name}:{mapped}", "difference": "exists only in the counterfactual"})
        else:
            state.append({"object": f"{type_name}:{pk}", "difference": "values differ",
                          "values": {k: [real.get(k), other.get(k)] for k in sorted(set(real) | set(other))
                                     if real.get(k) != other.get(k)}})
    for type_name, pk in _creates([c for r in world.store._log for c in interventions(r)]):
        if pk not in {v for (t, _), v in ids.items() if t == type_name and v}:
            state.append({"object": f"{type_name}:{pk}", "difference": "exists only in the counterfactual"})
    return {
        "ontology": {"happened": engine.onto.stamp, "counterfactual": alt.stamp},
        "window": {"after_seq": start, "rows": len(window)},
        "crosses": [r["seq"] for r in window if r["event"] == "migrate"],
        "without": sorted(without),
        "events": events,
        "differences": sum(e["differs"] for e in events),
        "state": state,
    }


# ------------------------------------------------------------------------ plans
_OK = ("executed", "pending_approval")


def _variables(world: "Engine", rule: Any, resolved: dict[str, Any]) -> list[tuple]:
    """What a fired rule reads, as concrete variables: ("value", type, pk, member), ("param", name), ("actor",)."""
    from .engine import ObjectView

    out: list[tuple] = []
    for path in sorted(expr.references(rule.when)):
        if path[0] == "after":
            path = path[1:]
        if not path:
            continue
        if path[0] == "actor":
            out.append(("actor",))
        elif path[0] == "params" and len(path) > 1:
            current = resolved.get(path[1])
            if not isinstance(current, ObjectView):
                out.append(("param", path[1]))
                continue
            for member in path[2:]:
                link = world.onto.links_from(current.type_name).get(member)
                if link is not None and link.single:
                    nxt = current.onto_get(member)
                    if nxt is None:
                        break
                    current = nxt
                    continue
                out.append(("value", current.type_name, current.pk, member))
                break
    return list(dict.fromkeys(out))


def _writers(world: "Engine", variable: tuple, depth: int = 0) -> list[tuple[Any, dict[str, Any], str]]:
    """Actions that can change a variable: ``(action, bound parameters, what it changes)``."""
    if variable[0] != "value" or depth > 2:
        return []
    _, type_name, pk, member = variable
    onto, ot = world.onto, world.onto.object_types[type_name]
    found = []
    if member in ot.properties:
        for action in onto.action_types.values():
            for effect in action.effects:
                if effect.kind != "update" or member not in effect.values:
                    continue
                path = effect.target.split(".")
                if len(path) == 2 and path[0] == "params" and onto._expr_type(effect.target, action, {}) == type_name:
                    found.append((action, {path[1]: pk}, f"{type_name}.{member}"))
    elif member in ot.derived:
        spec = ot.derived[member]
        view = world.view(type_name, pk)
        if spec.kind == "expr":
            for inner_type, inner in onto.mechanism_inputs(spec):
                if inner_type == type_name:
                    found += _writers(world, ("value", type_name, pk, inner), depth + 1)
        elif view is not None:
            pks = world.store.links_to(spec.over, pk) if spec.direction == "in" else world.store.links_from(spec.over, pk)
            inputs = [m for t, m in onto.mechanism_inputs(spec) if t == spec.related]
            for other in pks[:10]:
                for inner in inputs:
                    found += _writers(world, ("value", spec.related, other, inner), depth + 1)
    return found


def _fill(action: Any, bound: dict[str, Any], goal_params: dict[str, Any], goal_action: Any) -> list[dict[str, Any]]:
    """Complete a candidate's parameters; returns [] when a value would have to be invented."""
    options: list[dict[str, Any]] = [dict(bound)]
    for name, spec in action.parameters.items():
        if name in bound or spec.default is not None or not spec.required:
            continue
        if spec.enum:
            choices = list(spec.enum)
        elif spec.type == "boolean":
            choices = [True, False]
        elif spec.type == "object_ref":
            same = [goal_params[n] for n, p in goal_action.parameters.items()
                    if p.type == "object_ref" and p.object_type == spec.object_type and n in goal_params]
            if not same:
                return []
            choices = same[:1]
        else:
            return []  # a free value (an amount, a title): not ours to make up
        options = [{**o, name: c} for o in options for c in choices]
    return options[:6]


def _someone(role: str, actor: "Actor") -> "Actor":
    from .engine import Actor

    return actor if role == actor.role else Actor(f"someone with role {role}", role)


def _perform(world: "Engine", action: Any, params: dict[str, Any], who: "Actor") -> list[str] | None:
    """Run a step in ``world``, collecting the approvals it needs. Returns the approving roles, or None."""
    res = world.execute(action.name, params, who)
    approvals: list[str] = []
    while res.status == "pending_approval":
        role = res.required_approvals[0]
        res = world.approve(res.request_id, _someone(role, who) if role != who.role else
                            _someone(role, type(who)("another approver", role)))
        approvals.append(role)
    return approvals if res.status == "executed" else None


def plan(engine: "Engine", action_name: str, params: dict[str, Any], actor: "Actor", depth: int = 3,
         budget: int = 200) -> dict[str, Any]:
    """How ``actor`` can get ``action_name`` through: the shortest sequence of permitted actions.

    Searches breadth first, in shadow worlds, over actions that change what the blocking rules
    read (the causal graph, read backwards). Every step obeys the ontology: it runs as a role that
    may run it, and its approvals are listed. Values the request does not determine (an amount, a
    free-text field) are never invented.
    """
    from collections import deque

    from .engine import ActionError

    action = engine.onto.action_types.get(action_name)
    if action is None:
        raise ActionError(f"unknown action {action_name!r}")
    root = engine.fork()
    first = root.execute(action_name, params, actor, dry_run=True)
    out: dict[str, Any] = {"goal": {"action": action_name, "params": params, "actor": actor.as_env(),
                                    "now": first.status, "messages": first.messages}}
    if first.status in _OK:
        return {**out, "status": "possible", "steps": [],
                "finally": {"approvals": first.required_approvals}}
    if first.status == "invalid":
        return {**out, "status": "invalid", "steps": [], "note": "the request itself is invalid; fix its parameters"}

    roles = list(engine.onto.roles) or [actor.role]
    alternatives = []
    for role in action.allowed_roles or roles:
        if role != actor.role:
            res = root.execute(action_name, params, _someone(role, actor), dry_run=True)
            if res.status in _OK:
                alternatives.append({"role": role, "outcome": res.status, "approvals": res.required_approvals})
    out["others_could"] = alternatives

    resolved, _ = root._resolve_params(action, params)
    blocking = [r for r in action.rules if any(t["rule"] == r.id and t["outcome"] == "deny" for t in first.trace)]
    variables = [v for r in blocking for v in _variables(root, r, resolved)]
    queue = deque([(root, [], first)])
    tried: set[tuple] = set()
    while queue and len(tried) < budget:
        world, steps, last = queue.popleft()
        here, _ = world._resolve_params(action, params)
        rules = [r for r in action.rules if any(t["rule"] == r.id and t["outcome"] == "deny" for t in last.trace)]
        for rule in rules:
            for variable in _variables(world, rule, here):
                for candidate, bound, changes in _writers(world, variable):
                    if candidate.name == action_name:
                        continue
                    for filled in _fill(candidate, bound, params, action):
                        for role in sorted(candidate.allowed_roles or roles, key=lambda r: r != actor.role):
                            key = (*[(s["action"], tuple(sorted(s["params"].items())), s["role"]) for s in steps],
                                   (candidate.name, tuple(sorted(filled.items())), role))
                            if key in tried or len(tried) >= budget:
                                continue
                            tried.add(key)
                            nxt = world.fork()
                            approvals = _perform(nxt, candidate, filled, _someone(role, actor))
                            if approvals is None:
                                continue
                            step = {"action": candidate.name, "params": filled, "role": role,
                                    "by": "you" if role == actor.role else f"someone with role {role}",
                                    "approvals": approvals,
                                    "because": f"it changes {changes}, which rule {rule.id} reads"}
                            result = nxt.execute(action_name, params, actor, dry_run=True)
                            if result.status in _OK:
                                return {**out, "status": "possible", "steps": steps + [step],
                                        "finally": {"approvals": result.required_approvals}}
                            if len(steps) + 1 < depth:
                                queue.append((nxt, steps + [step], result))
    blockers = []
    if not blocking:  # nothing fired: the role itself may not run the action
        blockers.append({"variable": "who is asking", "changeable_by": [a["role"] for a in alternatives]})
    for variable in dict.fromkeys(variables):
        if variable[0] == "param":
            blockers.append({"variable": f"parameter {variable[1]}", "changeable_by": "the request itself"})
        elif variable[0] == "actor":
            blockers.append({"variable": "who is asking", "changeable_by": [a["role"] for a in alternatives]})
        else:
            writers = sorted({w[0].name for w in _writers(root, variable)} - {action_name})
            blockers.append({"variable": f"{variable[1]}:{variable[2]}.{variable[3]}",
                             "changeable_by": writers or "no other action changes it"})
    return {**out, "status": "blocked", "steps": [], "searched": len(tried), "blockers": blockers}


# -------------------------------------------------------------------- the graph
def _member_of(onto: Ontology, path: tuple[str, ...], action: Any, created: dict[str, str]) -> tuple[str, str] | None:
    """The ``(type, member)`` a rule path ends on, e.g. params.po.supplier.rating -> (Supplier, rating)."""
    if path and path[0] == "after":
        path = path[1:]
        if path and path[0] in created:
            current, rest = created[path[0]], path[1:]
            path = ()
    if path and path[0] == "params" and len(path) > 2:
        param = action.parameters.get(path[1])
        if param is None or param.type != "object_ref":
            return None
        current, rest = param.object_type, path[2:]
    elif not path:
        pass
    else:
        return None
    for i, member in enumerate(rest):
        link = onto.links_from(current).get(member)
        if link is not None and i < len(rest) - 1:
            current = link.to_type
            continue
        return (current, member)
    return None


def graph(engine: "Engine") -> dict[str, Any]:
    """The causal graph of the ontology, annotated with what the audit log shows really happened.

    Nodes are actions, values (properties and links), mechanisms and rules. Edges say: an action
    *sets* a value; a value *feeds* a mechanism; a value or mechanism is *read by* a rule (as it is,
    or after the action -- a consequence); a rule *gates* its action. Each ``sets`` edge carries
    how many times the audit log saw it happen; ``drift`` lists values that differ from the last
    value nano-onto wrote, i.e. something outside nano-onto changed them.
    """
    onto = engine.onto
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    def node(nid: str, kind: str, label: str | None = None) -> str:
        nodes.setdefault(nid, {"id": nid, "kind": kind, "label": label or nid})
        return nid

    def value(type_name: str, member: str) -> str:
        ot = onto.object_types.get(type_name)
        if ot is not None and member in ot.derived:
            return node(f"{type_name}.{member}", "mechanism", ot.derived[member].label)
        if member in onto.links_from(type_name):
            return node(f"link:{member}", "link", member)
        return node(f"{type_name}.{member}", "value")

    for spec in onto.derived:
        target = node(f"{spec.owner}.{spec.name}", "mechanism", spec.label)
        for type_name, member in onto.mechanism_inputs(spec):
            source = node(f"link:{member}", "link", member) if type_name == "link" else value(type_name, member)
            edges.append({"from": source, "to": target, "kind": "feeds"})
    for action in onto.action_types.values():
        anode = node(f"action:{action.name}", "action", action.label or action.name)
        aliases: dict[str, str] = {}
        for effect in action.effects:
            if effect.kind == "create":
                aliases[effect.alias or ""] = effect.target
                for key in effect.values:
                    edges.append({"from": anode, "to": value(effect.target, key), "kind": "sets"})
            elif effect.kind == "update":
                type_name = onto._expr_type(effect.target, action, aliases)
                for key in effect.values:
                    if type_name:
                        edges.append({"from": anode, "to": value(type_name, key), "kind": "sets"})
            elif effect.kind in ("link", "unlink"):
                edges.append({"from": anode, "to": node(f"link:{effect.target}", "link", effect.target),
                              "kind": "sets"})
        created = {e.alias: e.target for e in action.effects if e.kind == "create" and e.alias}
        for rule in action.rules:
            rnode = node(f"rule:{action.name}.{rule.id}", "rule", rule.id)
            gate = "deny" if rule.outcome == "deny" else "warn" if rule.outcome == "warn" else f"approval:{rule.role}"
            edges.append({"from": rnode, "to": anode, "kind": "gates", "outcome": gate})
            for path in sorted(expr.references(rule.when)):
                if path[0] == "actor":
                    edges.append({"from": node("actor", "actor", "who is asking"), "to": rnode, "kind": "read by"})
                    continue
                if path[0] == "params" and len(path) == 2:
                    edges.append({"from": node(f"param:{action.name}.{path[1]}", "parameter",
                                               f"{action.name}({path[1]})"),
                                  "to": rnode, "kind": "read by"})
                    continue
                target = _member_of(onto, path, action, created)
                if target:
                    edges.append({"from": value(*target), "to": rnode, "kind": "read by",
                                  **({"consequence": True} if path[0] == "after" else {})})

    # what the audit log says actually happened
    seen: dict[tuple[str, str], int] = {}
    last: dict[tuple[str, str, str], Any] = {}
    for row in engine.store.audit_rows():
        for change in interventions(row):
            if change["op"] in ("create", "update"):
                for key, val in change["set"].items():
                    target = f"link:{key}" if key in onto.links_from(change["type"]) else f"{change['type']}.{key}"
                    seen[(f"action:{row['action']}", target)] = seen.get((f"action:{row['action']}", target), 0) + 1
                    last[(change["type"], str(change["pk"]), key)] = val
            else:
                k = (f"action:{row['action']}", f"link:{change['link']}")
                seen[k] = seen.get(k, 0) + 1
    unique = []
    for edge in edges:
        if edge not in unique:
            unique.append(edge)
    for edge in unique:
        if edge["kind"] == "sets":
            edge["observed"] = seen.get((edge["from"], edge["to"]), 0)
    drift = []
    for (type_name, pk, key), val in last.items():
        row = engine.store.get(type_name, pk)
        if row is not None and key in row and row[key] != val:
            drift.append({"object": f"{type_name}:{pk}", "value": key, "last_written": val, "now": row[key]})
    never = sorted(n["id"].split(":", 1)[1] for n in nodes.values() if n["kind"] == "action"
                   and not any(e["from"] == n["id"] and e.get("observed") for e in unique))
    return {"nodes": list(nodes.values()), "edges": unique, "never_executed": never, "drift": drift[:50]}


def mermaid(g: dict[str, Any]) -> str:
    """The graph as a Mermaid flowchart (renders on GitHub, in the docs and in the console)."""
    shape = {"action": ('["', '"]'), "value": ('("', '")'), "mechanism": ('{{"', '"}}'), "rule": ('>"', '"]'),
             "link": ('(["', '"])'), "parameter": ('["', '"]'), "actor": ('(("', '"))')}
    ids = {n["id"]: f"n{i}" for i, n in enumerate(g["nodes"])}
    lines = ["flowchart LR"]
    for n in g["nodes"]:
        left, right = shape[n["kind"]]
        lines.append(f"  {ids[n['id']]}{left}{n['label'] if n['kind'] != 'value' else n['id']}{right}")
    arrows = {"sets": "-->", "feeds": "-.->", "read by": "-->", "gates": "==>"}
    for e in g["edges"]:
        label = e.get("outcome") or ("after" if e.get("consequence") else "")
        if e["kind"] == "sets" and "observed" in e:
            label = f"{e['observed']}x" if e["observed"] else "never"
        arrow = arrows[e["kind"]]
        lines.append(f"  {ids[e['from']]} {arrow}{'|' + label + '|' if label else ''} {ids[e['to']]}")
    for kind, style in (("action", "fill:#e8f0fb,stroke:#2a6fcc"), ("mechanism", "fill:#fcf1d2,stroke:#8f6200"),
                        ("rule", "fill:#fbe8e8,stroke:#bf2c2c")):
        members = [ids[n["id"]] for n in g["nodes"] if n["kind"] == kind]
        if members:
            lines.append(f"  classDef {kind} {style}")
            lines.append(f"  class {','.join(members)} {kind}")
    return "\n".join(lines)


def dot(g: dict[str, Any]) -> str:
    """The graph in Graphviz DOT."""
    shape = {"action": "box", "value": "ellipse", "mechanism": "hexagon", "rule": "cds", "link": "oval",
             "parameter": "note", "actor": "circle"}
    lines = ["digraph causal {", "  rankdir=LR;"]
    for n in g["nodes"]:
        lines.append(f'  "{n["id"]}" [label="{n["label"] if n["kind"] != "value" else n["id"]}", shape={shape[n["kind"]]}];')
    for e in g["edges"]:
        label = e.get("outcome") or ("after" if e.get("consequence") else "")
        if e["kind"] == "sets" and "observed" in e:
            label = f"{e['observed']}x"
        style = "dashed" if e["kind"] == "feeds" else "bold" if e["kind"] == "gates" else "solid"
        lines.append(f'  "{e["from"]}" -> "{e["to"]}" [label="{label}", style={style}];')
    return "\n".join(lines + ["}"])

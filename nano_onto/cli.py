"""``nano-onto`` command line.

Schema and database default to ``$NANO_ONTO_SCHEMA`` / ``$NANO_ONTO_DB``, then to
``ontology.yaml`` / ``nano_onto.db`` in the current directory. ``--db`` also takes
``postgresql://...`` and ``duckdb://file`` URLs, and ``*.lbdb`` / ``ladybug://`` paths
(SQLite stays the system of record; the object/link graph is replicated to LadybugDB).
``--graph-db`` (or ``$NANO_ONTO_GRAPH``) attaches a LadybugDB graph replica to any ``--db``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from typing import Any

import yaml

from .compile import render_skill
from .engine import ActionError, ActionResult, Actor, Engine
from .mcp_server import MCPServer, describe
from .schema import Ontology, SchemaError
from .store import StoreError, open_store

_STATUS_ICON = {
    "executed": "OK",
    "pending_approval": "WAIT",
    "denied": "DENIED",
    "invalid": "INVALID",
    "rejected": "REJECTED",
}


def _add_common(p: argparse.ArgumentParser, db: bool = True, actor: str | None = None) -> None:
    """``actor`` is ``"required"`` (the command acts as someone) or ``"optional"`` (it only reads)."""
    p.add_argument("--schema", default=os.environ.get("NANO_ONTO_SCHEMA", "ontology.yaml"))
    if db:
        p.add_argument("--db", default=os.environ.get("NANO_ONTO_DB", "nano_onto.db"))
        p.add_argument("--graph-db", default=os.environ.get("NANO_ONTO_GRAPH"),
                       help="LadybugDB graph replica (*.lbdb, ladybug:// URL or :memory:); "
                       "SQLite stays the system of record and graph queries are served from LadybugDB")
    if actor:
        for flag, env in (("--actor", "NANO_ONTO_ACTOR"), ("--role", "NANO_ONTO_ROLE")):
            p.add_argument(flag, default=os.environ.get(env), required=actor == "required" and env not in os.environ)
    p.add_argument("--json", action="store_true", help="machine-readable output")


def _json_object(raw_json: str | None, flag: str) -> dict[str, Any]:
    try:
        value = json.loads(raw_json) if raw_json else {}
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{flag} is not valid JSON: {exc}") from None
    if not isinstance(value, dict):
        raise SystemExit(f"{flag} must be a JSON object")
    return value


def _parse_params(pairs: list[str] | None, raw_json: str | None) -> dict[str, Any]:
    return {**_json_object(raw_json, "--params-json"), **_pairs(pairs, "--param")}


def _pairs(pairs: list[str] | None, flag: str) -> dict[str, str]:
    out = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise SystemExit(f"{flag} expects key=value, got {pair!r}")
        key, value = pair.split("=", 1)
        out[key.strip()] = value
    return out


def _ontology(args) -> Ontology:
    try:
        return Ontology.load(args.schema)
    except FileNotFoundError:
        raise SystemExit(f"ontology not found: {args.schema} (use --schema or $NANO_ONTO_SCHEMA)") from None
    except SchemaError as exc:
        raise SystemExit(str(exc)) from None


def _reader(args) -> Actor | None:
    """Who a read-only command acts as; ``None`` means the operator (sees everything)."""
    if bool(args.actor) != bool(args.role):
        raise SystemExit("pass both --actor and --role, or neither")
    return Actor(args.actor, args.role) if args.actor else None


def _print_result(res: ActionResult, as_json: bool, deliveries: list[dict[str, Any]] | None = None) -> None:
    if as_json:
        print(json.dumps({**res.to_dict(), "deliveries": deliveries or []}, ensure_ascii=False, indent=2))
        return
    tag = _STATUS_ICON.get(res.status, res.status.upper())
    print(f"[{tag}] {res.action}: {res.status}" + (" (dry run)" if res.dry_run else ""))
    for msg in res.messages:
        print(f"  - {msg}")
    if res.request_id and res.status == "pending_approval":
        print(f"  request: {res.request_id}  waiting for: {', '.join(res.required_approvals)}")
    for alias, pk in res.created.items():
        print(f"  created {alias}: {pk}")
    for item in res.updated:
        print(f"  updated {item}")
    for item in res.impact:
        print(f"  impact: {item['object']}.{item['value']} {item['before']!r} -> {item['after']!r}")
    for item in deliveries or []:
        print(f"  webhook {item['webhook']} ({item['id']}): {item['status']}"
              + (f" -- {item['error']}; will retry with `nano-onto deliver`" if item["error"] else ""))


def _print_plan(result: dict[str, Any]) -> None:
    goal = result["goal"]
    print(f"goal: {goal['action']} as {goal['actor']['id']} ({goal['actor']['role']}) -- now {goal['now']}")
    if result["status"] == "possible":
        if not result["steps"]:
            print("it can go through as it is" + (f"; approvals: {', '.join(result['finally']['approvals'])}"
                                                   if result["finally"]["approvals"] else ""))
        for i, step in enumerate(result["steps"], 1):
            params = " ".join(f"{k}={v}" for k, v in step["params"].items())
            approvals = f" (approved by {', '.join(step['approvals'])})" if step["approvals"] else ""
            print(f"  {i}. {step['by']}: {step['action']} {params}{approvals}")
            print(f"     because {step['because']}")
        if result["steps"]:
            approvals = result["finally"]["approvals"]
            print(f"  {len(result['steps']) + 1}. you: {goal['action']}"
                  + (f" (then approved by {', '.join(approvals)})" if approvals else ""))
    else:
        print(f"no plan ({result['status']}): " + (result.get("note") or f"searched {result.get('searched', 0)} option(s)"))
        for blocker in result.get("blockers", []):
            by = blocker["changeable_by"]
            print(f"  - {blocker['variable']}: " + (", ".join(by) if isinstance(by, list) and by else
                                                    "nobody" if isinstance(by, list) else by))
    for other in result.get("others_could") or []:
        print(f"  someone with role {other['role']} could do it ({other['outcome']})")


def _print_replay(report: dict[str, Any], everything: bool) -> None:
    print(f"replayed {report['window']['rows']} audit row(s) after #{report['window']['after_seq']} under "
          f"{report['ontology']['counterfactual']}" + (f", without {report['without']}" if report["without"] else ""))
    if report.get("crosses"):
        print(f"note: the window crosses the migration at #{report['crosses'][-1]}; events before it ran under an "
              f"earlier ontology and are replayed under {report['ontology']['counterfactual']} as well")
    shown = [e for e in report["events"] if everything or e["differs"]]
    for e in shown:
        mark = "*" if e["differs"] else " "
        print(f" {mark}{e['seq']:>4} {e['actor']:<10} {e['event']:<8} {e['action'] or '-':<24} "
              f"{e['happened']:<17} -> {e['would_happen']}")
        for message in e.get("messages", [])[:2] if e["differs"] else []:
            print(f"        {message}")
    print(f"{report['differences']} of {len(report['events'])} event(s) would have gone differently")
    for item in report["state"]:
        extra = "".join(f"  {k}: {v[0]!r} -> {v[1]!r}" for k, v in item.get("values", {}).items())
        print(f"  {item['object']}: {item['difference']}{extra}")


def _print_graph(g: dict[str, Any]) -> None:
    labels = {n["id"]: (n["id"] if n["kind"] in ("value", "link") else n["label"]) for n in g["nodes"]}
    for kind, title in (("sets", "interventions (action -> value)"), ("feeds", "mechanisms (value -> derived value)"),
                        ("read by", "rules read (value -> rule)"), ("gates", "rules gate (rule -> action)")):
        edges = [e for e in g["edges"] if e["kind"] == kind]
        if edges:
            print(f"{title}:")
        for e in edges:
            note = e.get("outcome") or ("after the action" if e.get("consequence") else "")
            if "observed" in e:
                note = f"seen {e['observed']}x"
            print(f"  {labels[e['from']]} -> {labels[e['to']]}" + (f"   [{note}]" if note else ""))
    if g["never_executed"]:
        print("never executed: " + ", ".join(g["never_executed"]))
    for d in g["drift"]:
        print(f"changed outside nano-onto: {d['object']}.{d['value']} was written as {d['last_written']!r}, is {d['now']!r}")


def _dump(data: Any, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
    else:
        print(yaml.safe_dump(data, allow_unicode=True, sort_keys=False).rstrip())


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nano-onto", description="Executable ontology for AI agents")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("validate", help="check an ontology file")
    _add_common(p, db=False)

    p = sub.add_parser("init", help="create the database and load seed data")
    _add_common(p)
    p.add_argument("--seed", help="seed JSON: {objects: {Type: [...]}, links: [...]}")

    p = sub.add_parser("describe", help="show types, links, roles and actions")
    _add_common(p, actor="optional")

    p = sub.add_parser("query", help="list one page of objects (as --actor/--role sees them, if given)")
    _add_common(p, actor="optional")
    p.add_argument("type")
    p.add_argument("--where", action="append", help="key=value (exact match; overrides --where-json)")
    p.add_argument("--where-json", help="filters as a JSON object, including comparison/in operators")
    p.add_argument("--limit", type=int, default=50)
    p.add_argument("--after", help="primary key returned as next on the previous page")

    p = sub.add_parser("get", help="show one object and its links")
    _add_common(p, actor="optional")
    p.add_argument("type")
    p.add_argument("id")

    for name, helptext in (("run", "execute an action"), ("explain", "dry-run an action")):
        p = sub.add_parser(name, help=helptext)
        _add_common(p, actor="required")
        p.add_argument("action")
        p.add_argument("--param", "-p", action="append", help="key=value")
        p.add_argument("--params-json", help="parameters as a JSON object")

    p = sub.add_parser("plan", help="how could this action go through? the shortest permitted sequence of actions")
    _add_common(p, actor="required")
    p.add_argument("action")
    p.add_argument("--param", "-p", action="append", help="key=value")
    p.add_argument("--params-json", help="parameters as a JSON object")
    p.add_argument("--depth", type=int, default=3, help="longest plan to look for (default 3 steps)")

    p = sub.add_parser("why", help="how an object, or one of its values, came to be what it is")
    _add_common(p, actor="optional")
    p.add_argument("type")
    p.add_argument("id")
    p.add_argument("member", nargs="?", help="a property, link or derived value")

    p = sub.add_parser("replay", help="re-run history under another ontology, or without some events")
    _add_common(p)
    p.add_argument("--with", dest="other", metavar="FILE", help="ontology to replay under (default: the current one)")
    p.add_argument("--without", action="append", default=[], metavar="SEQ",
                   help="audit sequence number(s) of events to leave out (repeat, or comma-separate)")
    p.add_argument("--since", type=int, metavar="SEQ", help="start after this audit row (default: after the last migration)")
    p.add_argument("--all", action="store_true", help="list every event, not only the ones that differ")

    p = sub.add_parser("causal", help="the causal graph: what sets what, what feeds what, what gates what")
    _add_common(p)
    p.add_argument("--format", choices=["text", "mermaid", "dot", "json"], default="text")

    p = sub.add_parser("pending", help="list pending approval requests")
    _add_common(p)
    p.add_argument("--role", help="only requests waiting for this role")

    p = sub.add_parser("request", help="show one approval request and its status")
    _add_common(p)
    p.add_argument("request_id")

    for name in ("approve", "reject"):
        p = sub.add_parser(name, help=f"{name} a pending request")
        _add_common(p, actor="required")
        p.add_argument("request_id")
        p.add_argument("--note", default="")

    p = sub.add_parser("audit", help="show the audit log (one line per attempt)")
    _add_common(p)
    p.add_argument("--limit", type=int, default=30)
    p.add_argument("--verbose", "-v", action="store_true", help="include parameters, messages and details")
    p.add_argument("--verify", action="store_true", help="check the hash chain instead of listing rows")
    p.add_argument("--expect-head", metavar="HASH", help="with --verify: a head hash recorded earlier must still be in the chain")

    p = sub.add_parser("migrate", help="review and apply a changed ontology to the database")
    _add_common(p)
    p.add_argument("--dry-run", action="store_true", help="show the plan, change nothing")
    p.add_argument("--drop-removed", action="store_true", help="delete data of removed types and links")
    p.add_argument("--by", default=os.environ.get("NANO_ONTO_ACTOR", "admin"), help="who applies it (for the audit log)")

    p = sub.add_parser("history", help="ontology versions this database has followed")
    _add_common(p)

    p = sub.add_parser("deliver", help="send queued webhooks that are due")
    _add_common(p)
    p.add_argument("--watch", type=float, metavar="SECONDS", help="keep running, checking every SECONDS")

    p = sub.add_parser("outbox", help="list webhook deliveries")
    _add_common(p)
    p.add_argument("--status", choices=["pending", "delivered", "dead"])
    p.add_argument("--retry", metavar="ID", help="put a dead delivery back in the queue")

    p = sub.add_parser("serve-mcp", help="serve actions as MCP tools over stdio, as one fixed actor")
    _add_common(p, actor="required")

    p = sub.add_parser("serve-http", help="serve MCP over HTTP; each bearer token is one actor")
    _add_common(p)
    p.add_argument("--tokens", required=True, help="tokens file written by `nano-onto token`")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--allow-origin", action="append", default=[], help="extra browser origin to accept")

    p = sub.add_parser("console", help="web console for people: ontology, data, actions, approvals, audit log")
    _add_common(p)
    p.add_argument("--tokens", help="tokens file written by `nano-onto token`; each token is one user")
    p.add_argument("--demo", action="append", default=[], metavar="USER:ROLE",
                   help="demo user to switch to in the page, no sign-in (localhost only; repeatable)")
    p.add_argument("--auditor", action="append", default=[], metavar="ROLE", help="role that may read the whole audit log")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8787)

    p = sub.add_parser("token", help="issue (or revoke) a bearer token for serve-http and console")
    p.add_argument("--tokens", required=True, help="tokens file (stores only hashes)")
    p.add_argument("--actor", required=True)
    p.add_argument("--role", help="role the token acts with")
    p.add_argument("--revoke", action="store_true", help="remove every token of --actor")

    p = sub.add_parser("export-skill", help="write a SKILL.md for Claude Skills / nanobot")
    _add_common(p)
    p.add_argument("--out", default="skill", help="output directory")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        return _main(args)
    except (ActionError, StoreError, RuntimeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


def _main(args) -> int:
    if args.cmd == "token":
        from .http_server import issue_token, revoke_tokens

        if args.revoke:
            print(f"revoked {revoke_tokens(args.tokens, args.actor)} token(s) of {args.actor}")
        elif not args.role:
            raise SystemExit("--role is required to issue a token")
        else:
            token = issue_token(args.tokens, args.actor, args.role)
            print(f"token for {args.actor} ({args.role}) -- shown once, only its hash is stored:\n{token}")
        return 0

    onto = _ontology(args)
    if args.cmd == "validate":
        if args.json:
            _dump({"valid": True, "name": onto.name, "version": onto.version,
                   "object_types": len(onto.object_types), "link_types": len(onto.link_types),
                   "actions": len(onto.action_types), "rules": sum(len(a.rules) for a in onto.action_types.values())}, True)
            return 0
        print(
            f"ok: {onto.name} v{onto.version} -- {len(onto.object_types)} object types, "
            f"{len(onto.link_types)} link types, {len(onto.action_types)} actions, "
            f"{sum(len(a.rules) for a in onto.action_types.values())} rules"
        )
        return 0

    if args.cmd == "export-skill":
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "SKILL.md").write_text(render_skill(onto, args.schema, args.db), encoding="utf-8")
        if args.json:
            _dump({"path": str(out / "SKILL.md")}, True)
        else:
            print(f"wrote {out / 'SKILL.md'}")
        return 0

    store = open_store(args.db, onto, graph=getattr(args, "graph_db", None))
    if args.cmd == "migrate":
        from .migrate import migrate

        plan = migrate(store, onto, actor=args.by, dry_run=args.dry_run, drop_removed=args.drop_removed)
        if args.json:
            _dump(plan.to_dict(), True)
        else:
            print(f"{plan.old or '(new database)'} -> {plan.new}")
            for title, lines in (("schema changes", plan.changes), ("data", plan.steps), ("PROBLEMS", plan.problems)):
                if lines:
                    print(f"{title}:")
                    print("\n".join(f"  {line}" for line in lines))
            if plan.problems:
                print("nothing was applied.")
            elif not plan.changes and plan.old:
                print("up to date.")
            else:
                print("applied." if plan.applied else "dry run: nothing was applied.")
        return 1 if plan.problems else 0

    engine = Engine(onto, store)

    if args.cmd == "init":
        counts = {}
        if args.seed:
            with open(args.seed, encoding="utf-8") as fh:
                counts = engine.load_seed(json.load(fh))
        if args.json:
            _dump({"database": args.db, "counts": counts}, True)
        else:
            print(f"initialised {args.db}: " + (", ".join(f"{k}={v}" for k, v in counts.items()) or "empty"))
    elif args.cmd == "describe":
        _dump(describe(engine, _reader(args)), args.json)
    elif args.cmd == "query":
        where = {**_json_object(args.where_json, "--where-json"), **_pairs(args.where, "--where")}
        _dump(engine.query(args.type, where or None, args.limit, _reader(args), after=args.after).to_dict(), args.json)
    elif args.cmd == "get":
        obj = engine.get(args.type, args.id, _reader(args))
        if obj is None:
            print(f"{args.type} {args.id!r} not found", file=sys.stderr)
            return 1
        _dump(obj, args.json)
    elif args.cmd in ("run", "explain", "approve", "reject"):
        actor = Actor(args.actor, args.role)
        if args.cmd == "approve":
            res = engine.approve(args.request_id, actor, args.note)
        elif args.cmd == "reject":
            res = engine.reject(args.request_id, actor, args.note)
        else:
            params = _parse_params(args.param, args.params_json)
            res = engine.execute(args.action, params, actor, dry_run=args.cmd == "explain")
        deliveries = []
        if res.webhooks:
            from .webhooks import deliver

            deliveries = [d for d in deliver(engine) if d["id"] in res.webhooks]
        _print_result(res, args.json, deliveries)
        if args.cmd == "explain" and not args.json:
            for t in res.trace:
                mark = "x" if t["fired"] else " "
                print(f"  [{mark}] {t['rule']}: {t['when']}" + (f" -> {t['outcome']}" if t["outcome"] else ""))
        return 0 if res.status in ("executed", "pending_approval", "rejected") else 2
    elif args.cmd == "plan":
        from .causal import plan

        result = plan(engine, args.action, _parse_params(args.param, args.params_json), Actor(args.actor, args.role),
                      depth=args.depth)
        if args.json:
            _dump(result, True)
        else:
            _print_plan(result)
        return 0 if result["status"] == "possible" else 2
    elif args.cmd == "why":
        from .causal import why

        _dump(why(engine, args.type, args.id, args.member, _reader(args)), args.json)
    elif args.cmd == "replay":
        from .causal import replay

        other = Ontology.load(args.other) if args.other else None
        without = {int(x) for item in args.without for x in str(item).split(",") if x.strip()}
        report = replay(engine, other, without, args.since)
        if args.json:
            _dump(report, True)
        else:
            _print_replay(report, args.all)
    elif args.cmd == "causal":
        from .causal import dot, graph, mermaid

        g = graph(engine)
        if args.format == "json":
            _dump(g, True)
        elif args.format == "mermaid":
            print(mermaid(g))
        elif args.format == "dot":
            print(dot(g))
        else:
            _print_graph(g)
    elif args.cmd == "pending":
        _dump(engine.pending(args.role), args.json)
    elif args.cmd == "request":
        req = engine.request(args.request_id)
        if req is None:
            print(f"no approval request {args.request_id!r}", file=sys.stderr)
            return 1
        _dump(req, args.json)
    elif args.cmd == "audit" and args.verify:
        report = engine.store.verify_audit(args.expect_head)
        if args.json:
            _dump(report, True)
        else:
            head = report["head"]
            print(("ok" if report["ok"] else "TAMPERED") + f": {report['rows']} row(s)"
                  + (f", {report['unchained']} from before the hash chain" if report["unchained"] else ""))
            for problem in report["problems"]:
                print(f"  - {problem}")
            if head:
                print(f"head: seq {head['seq']}  {head['hash']}")
                print("record this head somewhere else; `--verify --expect-head <hash>` later proves the log was not rebuilt")
        return 0 if report["ok"] else 1
    elif args.cmd == "audit":
        rows = engine.store.audit_log(args.limit)
        if args.json or args.verbose:
            _dump(rows, args.json)
        else:  # one line per attempt; --verbose / --json show parameters, messages and rule outcomes
            for row in rows:
                who = f"{row['actor']} ({row['role']})"
                ref = row["detail"].get("request_id") or row["detail"].get("delivery") or ""
                print(f"{row['seq']:>4}  {row['ts'][:19]}  {who:<22} {row['event']:<8} "
                      f"{row['action'] or '-':<26} {row['outcome']:<17}{ref}".rstrip())
    elif args.cmd == "history":
        _dump(engine.store.history(), args.json)
    elif args.cmd == "deliver":
        from .webhooks import deliver

        while True:
            report = deliver(engine)
            if report or not args.watch:
                _dump(report, args.json)
            if not args.watch:
                return 0 if all(r["status"] == "delivered" for r in report) else 2
            time.sleep(args.watch)
    elif args.cmd == "outbox":
        if args.retry:
            from .webhooks import retry

            queued = retry(engine, args.retry)
            if args.json:
                _dump({"id": args.retry, "queued": queued}, True)
            else:
                print("queued again" if queued else f"no dead delivery {args.retry!r}")
        else:
            _dump(engine.store.outbox(args.status), args.json)
    elif args.cmd in ("serve-mcp", "serve-http", "console"):
        with ExitStack() as cleanup:
            wake = None
            if onto.webhooks:
                from .webhooks import Worker

                worker = Worker(engine)
                cleanup.callback(worker.close)
                wake = worker.wake
            if args.cmd == "serve-mcp":
                actor = Actor(args.actor, args.role)
                engine._check_role(actor)
                MCPServer(engine, actor, wake).serve()
            else:
                if args.cmd == "console":
                    from .console import make_console

                    users = []
                    for pair in args.demo:
                        if ":" not in pair:
                            raise SystemExit(f"--demo expects USER:ROLE, got {pair!r}")
                        users.append(Actor(*pair.split(":", 1)))
                    server = make_console(engine, args.tokens, users, args.host, args.port, tuple(args.auditor), wake)
                    what = "console" + (" (DEMO: no sign-in)" if users else "")
                    url = f"http://{args.host}:{server.server_address[1]}/"
                else:
                    from .http_server import make_server

                    server = make_server(engine, args.tokens, args.host, args.port, tuple(args.allow_origin), wake)
                    what, url = "MCP", f"http://{args.host}:{server.server_address[1]}/mcp"
                cleanup.callback(server.server_close)
                print(f"nano-onto {what} ({onto.stamp}) on {url}", file=sys.stderr)
                try:
                    server.serve_forever()
                except KeyboardInterrupt:
                    pass
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

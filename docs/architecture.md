**English** | [简体中文](./architecture_cn.md)

# Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/architecture-dark.svg">
    <img src="../images/architecture-light.svg" alt="nano-onto architecture" width="900">
  </picture>
</p>

nano-onto is one engine behind several thin surfaces. An ontology file says what exists and what may happen; the engine enforces it; a SQL store holds the data, the approval requests and the audit log.

## What one action does

`Engine.execute(action, params, actor)` runs these steps inside **one serialized transaction**:

1. **Version check.** The database must follow the ontology this process holds, or the call fails with `VersionError`.
2. **Role gate.** The actor's role must be declared, and be in the action's `allowed_roles` if it has any. Otherwise → `denied`.
3. **Parameters.** Unknown parameters are refused, values are coerced to their types, and object references are resolved -- only to objects the actor may read. Otherwise → `invalid`.
4. **Rules.** Every rule is evaluated over `params` and `actor`. Any `deny` → `denied`. Otherwise any `require_approval` for a role the actor does not hold → `pending_approval`: an approval request is stored and nothing else changes. If the action has [consequence rules](./causal.md#consequence-rules-after) (`after.*`), its effects are first simulated in a shadow world and those rules are evaluated against the result; the simulation also yields the action's *impact* on derived values.
5. **Effects.** With no deny and no pending approval, the effects run in order. Any failure -- a missing object, a value that does not fit, a database constraint -- rolls everything back → `invalid`.
6. **Audit.** One row: who, which action, the outcome, the parameters and messages, and the ontology version. It commits with the effects, so an executed action always has its audit row; a rolled-back action gets its row written right after.

`explain` is the same path with `dry_run=True`: no effects, no approval request, but still an audit row. When the ontology declares mechanisms, a dry run always simulates the effects so it can report their impact.

**Approval.** `approve(request, approver)` checks that the request is pending, that the approver's role is one it still waits for, and that the approver is not the requester. It records the approval; if roles remain, that is all. On the last one it runs steps 2-6 again *as the original requester*, against current data, with the given approvals counted. The request then becomes `executed`, `denied`, stays pending for a newly required role, or -- if the action can no longer run at all -- `failed`. A transient database error changes nothing and can be retried.

**Reads.** `query` and `get` apply `readable_by` and `visible_when` for the given actor; `actor=None` is the trusted view used by the engine itself and by operators.

## What is guaranteed

- A rule is checked by code on every path to a change. There is no tool, command or API that applies an action's effects without evaluating its rules.
- The state the rules saw is the state the effects change: writers are serialized (`BEGIN IMMEDIATE` on SQLite, an advisory lock on PostgreSQL).
- An action either fully happens or does not happen at all, and either way it is in the audit log.
- A requester can never approve their own request; an approval by a role the request does not wait for is refused; both refusals are audited.
- A webhook delivery exists exactly when its action committed.
- A changed ontology is not enforced until it has been migrated, and an old one is not enforced after.
- Simulations (dry runs, consequence rules, `plan`, `replay`, `Engine.fork()`) change nothing in the database (a dry run adds only its own audit row): they run the same engine over a copy-on-write shadow world that is thrown away.

## What is not

- **Identity is given, not verified.** nano-onto trusts whoever starts the stdio server, the holder of an HTTP token, or the CLI caller to say who the actor is. Authenticate users in front of it.
- **Rule outcomes are visible to the actor.** A rule over a masked property reveals one fact per attempt (the attempt is audited). Do not put a secret behind a comparison the user can drive.
- **The audit log is tamper-evident, not tamper-proof.** Each row is hash-chained to the previous one, so `nano-onto audit --verify` detects an edited, reordered or deleted row. Someone with write access to the database can still rebuild the whole chain consistently; to catch that, record the head hash `--verify` prints somewhere they cannot reach (another system, a ticket, a nightly webhook) and later run `--verify --expect-head <hash>`.
- **Policy gaps are yours.** nano-onto enforces the rules you wrote. If nothing forbids splitting one large order into ten small ones, it is allowed.

## Modules

| Module | Lines | Role |
|---|---:|---|
| `schema.py` | ~910 | YAML → dataclasses, strict load-time validation, type coercion |
| `expr.py` | ~260 | The expression language: `ast` parse, whitelist, interpreter |
| `engine.py` | ~670 | Actions, approvals, read permissions, version check |
| `store.py` | ~420 | Portable SQL store: objects, links, approvals, hash-chained audit, outbox, stamp |
| `mcp_server.py` | ~280 | MCP tools and the stdio transport |
| `compile.py` | ~150 | Tool descriptions, JSON Schemas, `SKILL.md` |
| `cli.py` | ~470 | The `nano-onto` command |
| `causal.py` *(optional)* | ~880 | Mechanisms, shadow worlds, impact, plans, why, replay, the causal graph |
| `tables.py` *(optional)* | ~190 | Read-through to existing tables |
| `migrate.py` *(optional)* | ~230 | Schema diff and data migration |
| `webhooks.py` *(optional)* | ~165 | Outbox delivery, retries, signing |
| `http_server.py` *(optional)* | ~150 | MCP over HTTP with bearer tokens |
| `console.py` + `console.html` *(optional)* | ~190 + one page | The web console: a small JSON API and a single static page |

`bash core_lines.sh` prints the exact counts. Optional modules are imported only when used.

## Storage

All of nano-onto's tables are prefixed `onto_`, so they can share a database with yours:

| Table | Holds |
|---|---|
| `onto_objects` | Objects of unmapped types, as JSON properties keyed by `(type, pk)` |
| `onto_links` | Links of unmapped link types, `(link, from_pk, to_pk)` |
| `onto_approvals` | Approval requests: action, parameters, requester, required and given approvals, status |
| `onto_audit` | The audit log, each row hash-chained to the previous one |
| `onto_outbox` | Webhook deliveries and their retry state |
| `onto_meta`, `onto_history` | The ontology stamp and every version the database has followed |
| `onto_counters` | Id and sequence counters |

The same code runs on SQLite, PostgreSQL and DuckDB because it only uses portable SQL; the test suite runs every scenario on all three.

With `--graph-db shop.lbdb` (or a `*.lbdb` / `ladybug://` path as `--db`, whose SQLite sibling holds the OLTP data), SQLite stays the system of record while the object/link graph is replicated into LadybugDB -- the same split as `ladybug-memory-rs`, where every `remember` is first a SQLite row and the graph is a converged replica: commits replicate nodes before edges and converge fully on `sync()`; link reads and the new `traverse` / `shortest_path` queries are served from LadybugDB, falling back to SQLite inside a transaction, when the replica is dirty, or when LadybugDB errors.

## Limits worth knowing

- **Write concurrency.** One action at a time per database on PostgreSQL (advisory lock), one writer at a time on SQLite, a single process on DuckDB. Right for agent workloads, wrong for a high-throughput OLTP path.
- **Row filters run in Python.** `visible_when` is evaluated after fetching a type's rows, not pushed down to SQL. Exact-match filters on mapped tables *are* pushed down.
- **Read-through** needs single-column primary keys; table and column names must be identifiers (SQL keywords such as `order` are fine, they are quoted).
- **HTTP transport** has static bearer tokens and no event stream: no OAuth, no server-initiated messages.
- **Queries are filters, one page at a time.** `where` takes exact values and operator maps (`eq`, `ne`, `gt`, `gte`, `lt`, `lte`, `in`), combined with AND; there is no join, grouping or aggregation language, so use your database for analytics. Exact filters run in SQL; operator filters and row filters run in Python. A page that hits `limit` has `truncated: true` and `next` set to the last primary key returned; pass that key as `after` for the following page. Rows the actor may not see, or that fail a filter, are left out before the limit is applied.

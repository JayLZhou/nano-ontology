**English** | [简体中文](./cli-reference_cn.md)

# CLI reference

```
nano-onto <command> [--schema FILE] [--db DATABASE] [--json] ...
```

`--schema` defaults to `$NANO_ONTO_SCHEMA`, then `ontology.yaml`. `--db` defaults to `$NANO_ONTO_DB`, then `nano_onto.db`; it takes a SQLite file, `postgresql://user:pass@host/db`, `duckdb://file.duckdb`, or a `*.lbdb` / `ladybug://` LadybugDB graph path (SQLite sibling holds the OLTP data). `--graph-db` (default `$NANO_ONTO_GRAPH`) attaches a LadybugDB graph replica to any `--db`: SQLite stays the system of record while link reads and graph queries are served from LadybugDB. `--actor` and `--role` default to `$NANO_ONTO_ACTOR` and `$NANO_ONTO_ROLE`. `--json` prints machine-readable output.

## Commands

| Command | What it does |
|---|---|
| `validate` | Check an ontology file. Needs no database. |
| `init [--seed FILE]` | Create the database, stamp it with the ontology, optionally load seed data (`{"objects": {Type: [...]}, "links": [{type, from, to}]}`). |
| `describe [--actor A --role R]` | Types, properties, links, roles and actions. |
| `query TYPE [--where k=v ...] [--where-json JSON] [--limit N] [--after PK] [--actor A --role R]` | One page of objects, ordered by primary key, with exact (`--where`) or operator (`--where-json '{"amount": {"gt": 50000}}'`) filters. The output is `{objects, truncated, next}`; pass `next` as `--after` for the following page. |
| `get TYPE ID [--actor A --role R]` | One object, its links and its derived values. |
| `explain ACTION -p k=v ... --actor A --role R` | Dry-run an action and print the rule trace and its impact on derived values. |
| `run ACTION -p k=v ... --actor A --role R` | Execute an action. `--params-json '{...}'` is an alternative to `-p`. |
| `plan ACTION -p k=v ... --actor A --role R [--depth N]` | If the action would be refused, the shortest sequence of permitted actions (by you or by other roles) after which it would go through. Simulated; changes nothing. See [The causal layer](./causal.md#plans). |
| `why TYPE ID [MEMBER] [--actor A --role R]` | Every recorded change to an object, or to one property, link or derived value: who, through which action, which rules fired, who approved, and the value before. For a derived value, its equation and inputs. |
| `replay [--with FILE] [--without SEQ ...] [--since SEQ] [--all]` | Re-run recorded history under another ontology, or without some audit rows, and list what would have gone differently. The window starts after the last migration unless `--since` says otherwise. |
| `causal [--format text\|mermaid\|dot\|json]` | The causal graph: what each action sets, what feeds each derived value, what each rule reads and gates, how often each was exercised, and values that changed outside nano-onto. |
| `pending [--role R]` | Approval requests still waiting (for a role). |
| `request ID` | One approval request and its status. |
| `approve ID --actor A --role R [--note TEXT]` | Record an approval; executes the action when it is the last one. |
| `reject ID --actor A --role R [--note TEXT]` | Close a request as rejected. |
| `audit [--limit N] [--verbose]` | The audit log, one line per attempt; `--verbose` / `--json` add parameters and messages. |
| `audit --verify [--expect-head HASH]` | Check the audit log's hash chain and print its head. Exit code 1 if a row was edited, reordered or deleted, or if `HASH` (a head recorded earlier) is no longer in the chain. |
| `migrate [--dry-run] [--drop-removed] [--by NAME]` | Review and apply a changed ontology. |
| `history` | Every ontology version this database has followed. |
| `deliver [--watch SECONDS]` | Send queued webhooks that are due. |
| `outbox [--status pending\|delivered\|dead] [--retry ID]` | List webhook deliveries; re-queue a dead one. |
| `serve-mcp --actor A --role R` | MCP server on stdin/stdout, as one fixed actor. |
| `serve-http --tokens FILE [--host H] [--port P] [--allow-origin O]` | MCP server over HTTP; each bearer token is one actor. |
| `console (--tokens FILE \| --demo USER:ROLE ...) [--auditor ROLE] [--host H] [--port P]` | Web console for people. With `--tokens` each bearer token is one user; `--demo` users need no sign-in and only work on localhost. `--auditor` roles may read the whole audit log. |
| `token --tokens FILE --actor A [--role R] [--revoke]` | Issue a token (printed once) or revoke an actor's tokens. Used by `serve-http` and `console`. |
| `export-skill [--out DIR]` | Write a `SKILL.md` for Skills-capable agents. |

## Reading as someone

`describe`, `query` and `get` show everything when run without `--actor/--role`: that is the operator's view. With both flags they show what that actor may see -- hidden rows are left out and hidden properties print as `***`.

## Query filters

Exact values keep the existing syntax, such as `--where status=approved`.
Use `--where-json` for comparison or membership conditions.

```bash
nano-onto query PurchaseOrder --where-json '{"amount":{"gte":10000,"lt":50000},"status":{"in":["approved","paid"]}}'
```

The operator names are `eq`, `ne`, `gt`, `gte`, `lt`, `lte` and `in`.
Conditions on one property, and conditions across properties, are combined with AND.
Operands are coerced to the property's declared type, just like exact values.
An `in` operand must be a list. An empty list matches no rows.
Ordering is available for number, integer, string and date properties.
A null stored value fails ordering conditions; use `eq: null`, `ne: null`
or an `in` list containing null for explicit null matching.
Ordering against a null operand and ordering booleans are refused.

`--where` takes precedence for a property also supplied by `--where-json`.
Hidden properties cannot be used by any operator, and hidden rows are omitted.
The limit is applied after conditions and row visibility are checked. Comparison
and membership conditions currently run in the engine after exact SQL filtering.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | The command worked. For `run` / `approve`: the action was `executed` or is `pending_approval`; for `reject`: rejected. |
| 1 | Not found (`get`, `request`), an invalid ontology, a migration with problems, or an audit log that fails `--verify`. |
| 2 | The action was `denied` or `invalid`, an approval was refused, the database follows a different ontology, or a database error occurred. |

## Environment

| Variable | Used for |
|---|---|
| `NANO_ONTO_SCHEMA`, `NANO_ONTO_DB` | Defaults for `--schema` and `--db` |
| `NANO_ONTO_GRAPH` | Default for `--graph-db` (LadybugDB graph replica) |
| `NANO_ONTO_ACTOR`, `NANO_ONTO_ROLE` | Defaults for `--actor` and `--role` |
| `NANO_ONTO_TODAY` | Overrides `today()` in expressions (tests, replays) |
| `${ANY_NAME}` in a webhook `url`, `headers` or `secret_env` | Resolved when the webhook is delivered |

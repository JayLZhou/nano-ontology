# Changelog

## Unreleased

Thanks to José (#4) and Rudy Celekli (#5–#24) for the first community contributions.

Causal layer ([docs](./docs/causal.md)):

- **Mechanisms.** A top-level `causal:` block declares values computed from other values: `count`, `sum`,
  `min`, `max` or `avg` over a link (with an optional `where`), or an `expr`. They are computed on read,
  never stored, appear under `derived` in `get` / `onto_get`, can be read by rules, and work on existing
  tables. Load-time checks reject cycles, unknown inputs and name clashes, and require `readable_by` on a
  mechanism that summarises data some role may not read.
- **Consequence rules.** A rule that reads `after.params.*` or `after.<alias>` is evaluated against the
  world after the action's effects, simulated in a copy-on-write shadow world. Effects that would fail
  make the request `invalid` up front instead of holding it for approval.
- **Impact.** Dry runs (and runs with consequence rules) report how the action moves each mechanism,
  masked for whoever receives the result; the impact, the rules that fired and the exact changes
  (with the values they replaced) are stored in the audit row.
- **`nano-onto plan` / `onto_plan` / "Find a way".** The shortest sequence of permitted actions, by the
  caller or by other roles, after which a refused action would go through; never invents values.
- **`nano-onto why` / `onto_why` / object history.** Every recorded change to an object or one of its
  values, with who, which action, which rules, who requested and who approved; a mechanism's equation and
  inputs.
- **`nano-onto replay`.** Re-run recorded history under another ontology (`--with`) or without some
  events (`--without`), following created objects and approval requests through, and compare. A window
  that crosses a migration is flagged.
- **`nano-onto causal` / the console's Causal graph page.** What each action sets, what feeds each
  mechanism, what each rule reads and gates, checked against the audit log (how often each edge was
  exercised, actions never run, and drift: values changed outside nano-onto). Text, Mermaid, DOT or JSON.
- `Engine.fork()` runs the whole engine over a shadow world; nothing it does reaches the database.
- The procurement example gains `Supplier.open_exposure`, a `supplier_exposure` consequence rule and a
  `reinstate_supplier` action; the walkthrough gains steps 15–19.

Audit:

- The audit log is a hash chain: every row stores `sha256(previous hash + its content)`. `nano-onto audit
  --verify` reports edited, reordered, deleted or truncated rows and prints the head hash; `--expect-head`
  proves a head recorded elsewhere is still in the chain, which also catches a consistent rewrite by
  someone with database access. Existing databases are upgraded on open; their older rows are reported
  as written before the chain started. (closes #3)

Queries:

- A query that hits its limit reports `truncated` and `next`. `onto_query`, `nano-onto query --after`,
  and `GET /api/objects` continue from that primary key. Rows the actor may not see are left out
  before the limit is applied, so a hidden row is not a further page. (#4, closes #1)
- Operator filters: `where` accepts `{"amount": {"gt": 50000}}` and `eq`, `ne`, `gte`, `lt`, `lte`, `in`,
  in `onto_query`, `nano-onto query --where-json` and the Python API. Properties hidden from the reader
  cannot be filtered on, so a masked value cannot be found by bisection. (#24, closes #2)
- **Changed:** `onto_query` and `nano-onto query --json` return `{objects, truncated, next}` instead of a
  bare list. `Engine.query` still returns a list (with `.truncated` and `.next`).

Fixes:

- Schema: bracket notation in effect targets (#5); `required` must be a boolean (#6); function
  argument counts checked at load time (#7); webhook limits must be finite (#9).
- Values: fractional strings no longer round into integer parameters (#8).
- Engine: an explicit `0` primary key is kept and uniqueness is checked after key coercion (#15);
  seeding and webhook delivery refuse a stale ontology (#16); later effects see earlier updates made
  through another reference to the same object (#17).
- Stores: numeric ids skip existing rows (#12); connections are closed when start-up fails (#13);
  mapped table and column names are quoted, so names such as `order` or `group` work (#11).
- Migrations: conflicting property renames are refused (#10); stored links are checked when a link
  type's endpoints change (#14).
- MCP: JSON-RPC envelopes are validated (#19); the stdio server recovers from JSON parser limits (#20).
- CLI and Skills: services stop their webhook worker on exit (#18); Skill paths are shell-quoted (#21);
  `export-skill` no longer opens the database (#22); `--json` is honoured by `validate`, `init`,
  `export-skill` and `outbox --retry` (#23).

## 0.2.0

Roadmap features:

- **Read permissions** -- `readable_by` on object types and properties, `visible_when` row filters;
  applied by `Engine.query` / `Engine.get`, every MCP read tool and the CLI (`--actor/--role`).
- **Stores** -- the same store code runs on SQLite, PostgreSQL (`postgresql://`) and DuckDB (`duckdb://`).
  **Read-through**: `source:` maps object types and links onto existing tables (`open_store(path, onto)`).
- **Webhooks** -- `webhook` effects go through a transactional outbox with retries (`nano-onto deliver`, `outbox`).
- **Versioning and migrations** -- databases are stamped with their ontology; `nano-onto migrate` / `history`.
- **HTTP MCP transport** with per-user bearer tokens (`nano-onto serve-http`, `nano-onto token`).
- **Benchmark harness** in `benchmark/`.

- **Web console** for people (`nano-onto console`): the ontology drawn out, data as your role may see it,
  action forms with dry runs, an approvals inbox and the audit log. One static page and a small JSON API
  on the same engine; token sign-in, or `--demo` users on localhost.

Documentation and tooling:

- Project website (`website/` + `scripts/build_site.py`): a landing page and documentation pages generated
  from the repository's Markdown, published to GitHub Pages by `.github/workflows/pages.yml`.

- The procurement example, its seed data and the benchmark tasks are now in English. The published
  benchmark numbers were measured on the earlier Chinese wording (kept as `*.zh.json`).

- README rewritten around a showcase of real output; new `docs/` (walkthrough in English and Chinese,
  ontology reference, agent setup, CLI reference, architecture) and `examples/walkthrough.sh`, which runs
  the complete flow end to end and is part of CI.
- `images/` is generated from real sessions and recorded benchmark episodes by `scripts/readme_assets.py`.
- `nano-onto audit` prints one line per attempt (`--verbose` / `--json` for details).
- Both MCP transports are tested against the official MCP Python SDK client.

Fixes found while auditing 0.1.0:

- `amount=nan` (or `inf`) passed every comparison and so every rule; non-finite numbers are now rejected.
- A misspelt key (`allowed_role:`) was silently ignored, leaving the action open to every role; unknown
  keys are now load errors, as are non-mapping specs, effects that omit required properties, updates of a
  primary key, reserved aliases, duplicate rule ids, and enum/default values of the wrong type.
- A broken ontology could crash the loader with `KeyError` instead of reporting the problem.
- A fully approved request whose effects failed stayed `pending` forever with nobody able to decide it;
  it is now closed as `failed`.
- Refused approval attempts (self-approval, wrong role) were not audited.
- Rule evaluation and effects were not one transaction; an action is now a single serialized transaction
  that includes its audit entry, so concurrent processes cannot act on stale rule checks.
- `link` effects could point at objects that do not exist; `one_to_one` / `one_to_many` were not enforced
  on the target side.
- Actors with a role the ontology does not define could run actions that had no `allowed_roles`.
- `--where blacklisted=true` compared the string `"true"` with a boolean and matched nothing.
- Expression arithmetic allowed `'x' * 10**9`.

Fixes from an independent review of the 0.2.0 code before release:

- An explicit `null` or `""` for a parameter with a default resolved to `None`, so threshold rules using it
  did not fire; it now takes the default, exactly like an omitted parameter.
- Integers were parsed through `float`: ids above 2**53 addressed the neighbouring row, and spellings such as
  `"01"` / `"1.0"` made the same row look like two objects to rules and links. Integers are parsed exactly
  and every object has one canonical key.
- Actions could reference objects their actor may not read, so `explain` distinguished hidden from missing
  objects and exposed rule outcomes over them. Hidden objects now answer "not found"; dry runs are audited.
- A database error at the start of `approve` (e.g. a lock timeout) let any caller close the request and wipe
  its approvals; a transient error now changes nothing.
- A failed `COMMIT` left the transaction and its write lock open.
- `allowed_roles` was not re-checked when a pending request was finally approved; `migrate` now closes
  requests whose requester may no longer run the action or that wait for a role that no longer exists.
- A running engine kept enforcing its old ontology after another process migrated the database; the stamp
  is now checked on every action and read.
- Revoked HTTP tokens kept working until restart; the tokens file is now re-read when it changes.
- Webhooks followed redirects (re-sending credentials to the new host and reporting success), stored
  secrets from error messages in the outbox and audit log, and two concurrent sweeps could send one event
  twice. Redirects are failures, secrets are scrubbed, deliveries are claimed before sending.
- `x-` keys were stripped from webhook headers and payloads (`x-api-key` was never sent).
- `migrate` reported "up to date" for a reorder-only change while the engine still refused the database;
  `renamed_from` naming a type that still exists silently moved its data.
- `export-skill` wrote a database URL with its password into SKILL.md.
- Smaller: overflow in rule arithmetic produced NaN; requests' existence leaked to uninvolved actors through
  approve/reject errors; generated ids did not fit integer keys; malformed `Origin` headers or deeply nested
  JSON killed an HTTP handler thread; dates accepted trailing garbage; engine calls inside a caller's
  transaction could not be rolled back and are now refused.

Changed:

- nano-onto's tables are now prefixed `onto_` (they can live next to existing tables). A database created
  by 0.1.0 is not picked up; re-run `nano-onto init`.
- Reads go through `Engine.query` / `Engine.get`; `mcp_server.object_with_links` is gone.
- `allowed_roles: []` now means "nobody" rather than "everybody".
- Dry runs (`explain`) are written to the audit log with the event `explain`.
- An action whose object parameter is hidden from the actor is `invalid` ("not found"), not `denied`.

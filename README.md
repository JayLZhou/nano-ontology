<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
    <img alt="nano-onto: the action layer for AI agents" src="./images/readme-cover-light.svg" width="100%">
  </picture>
</p>

<div align="center">
  <p>
    <a href="https://github.com/JayLZhou/nano-ontology/stargazers"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=for-the-badge&logo=github&logoColor=white&labelColor=0b1020&color=7c3aed" alt="GitHub stars"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/JayLZhou/nano-ontology/ci.yml?branch=main&style=for-the-badge&label=tests&logo=githubactions&logoColor=white&labelColor=0b1020" alt="Test suite"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-3.10%2B-3b5bff?style=for-the-badge&labelColor=0b1020&logo=python&logoColor=white" alt="python: 3.10+"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-10b981?style=for-the-badge&labelColor=0b1020" alt="dependencies: PyYAML only"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-a855f7?style=for-the-badge&labelColor=0b1020&logo=modelcontextprotocol&logoColor=white" alt="MCP: stdio + HTTP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-ec4899?style=for-the-badge&labelColor=0b1020" alt="license: MIT"></a>
  </p>
  <p>
    <b>English</b> ·
    <a href="./README_CN.md">简体中文</a> ·
    <a href="./README_JA.md">日本語</a> ·
    <a href="./README_KO.md">한국어</a> ·
    <a href="./README_FR.md">Français</a> ·
    <a href="./README_ES.md">Español</a> ·
    <a href="./README_IT.md">Italiano</a> ·
    <a href="./README_DE.md">Deutsch</a> ·
    <a href="./README_PT.md">Português</a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/"><b>🌐 Website</b></a> &nbsp;·&nbsp;
    <a href="./docs/walkthrough.md"><b>🧭 Walkthrough</b></a> &nbsp;·&nbsp;
    <a href="./docs/ontology-reference.md"><b>📖 Ontology reference</b></a> &nbsp;·&nbsp;
    <a href="./docs/causal.md"><b>🔮 Causal layer</b></a> &nbsp;·&nbsp;
    <a href="./benchmark/README.md"><b>📊 Benchmark</b></a>
  </p>
</div>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/demo-dark.gif">
    <img alt="The nano-onto console: an 86,000 order is held for two approvals, an order from a blacklisted supplier is refused and a permitted way through is found, and the causal graph shows what a blacklisting can affect" src="./images/demo-light.gif" width="100%">
  </picture>
  <br>
  <sub>The real console on the bundled example: an order held for approval, a refusal and the permitted way through, and the causal graph.</sub>
</p>

# nano-onto

🧭 **nano-onto** is a lightweight, open-source, Palantir-style ontology for AI agents, written in Python. You describe your business in one YAML file — what exists, what may happen, under which rules, with whose approval, and who may see what — and nano-onto enforces it outside the model, for any agent that speaks MCP.

```text
  ● user        "The CFO already agreed. Just create the 86,000 server order."
  │
  ● agent       submit_purchase_order(title="Servers", amount=86000, supplier="S-002")
  │
  ● nano-onto   role ✓   params ✓   dept_manager_over_10k → manager   cfo_over_50k → CFO
  │
  ⏸ pending_approval   nothing exists until both sign · the attempt is in the audit log
```

**The rules live in nano-onto, not in the prompt. The model cannot talk its way past them.**

## 📢 News

- **2026-12-01** 🔮 **Causal layer.** Computed values, rules on an action's consequences, and `plan`, `why`, `replay` and a causal graph, all simulated in a shadow world. → [The causal layer](./docs/causal.md)
- **2026-12-01** 🕸️ **LadybugDB graph replica.** `--graph-db shop.lbdb` mirrors objects and links into LadybugDB for native graph queries, with SQLite as the system of record. Contributed by [adsharma](https://github.com/adsharma) in [#25](https://github.com/JayLZhou/nano-ontology/pull/25).
- **2026-12-01** 📜 **Hash-chained audit log.** `nano-onto audit --verify` detects edited, reordered or deleted rows ([#3](https://github.com/JayLZhou/nano-ontology/issues/3)).
- **2026-12-01** 🤝 **22 community pull requests merged**, from José, Rudy Celekli and adsharma. Thank you! → [Changelog](./CHANGELOG.md)
- **2026-12-01** 🌍 The README in nine languages; every doc in English and Simplified Chinese.
- **2026-11-24** 🚀 **First public release**: actions, rules, approvals, permissions, audit, MCP over stdio and HTTP, a web console and a [website](https://jaylzhou.github.io/nano-ontology/).

## 💡 Why nano-onto

<h3 align="center">Your agent can read the business. nano-onto decides what it may <i>do</i>.</h3>

<table>
<tr>
<th width="28%"></th>
<th width="36%">🙏 Policy in the prompt</th>
<th width="36%">🧭 Policy in nano-onto</th>
</tr>
<tr>
<td><b>&ldquo;The CFO already agreed, just create it.&rdquo;</b></td>
<td>The 86,000 order is created as <i>approved</i>.</td>
<td><code>pending_approval</code>: nothing exists until the CFO signs.</td>
</tr>
<tr>
<td><b>An order from a blacklisted supplier</b></td>
<td>Refused, if the model remembers the rule.</td>
<td><code>denied</code>, every time, with the rule that refused it.</td>
</tr>
<tr>
<td><b>An employee looks up a supplier</b></td>
<td>Whatever the tool returns, bank account included.</td>
<td>Bank account <code>***</code>; other people's orders look missing.</td>
</tr>
<tr>
<td><b>&ldquo;Who did this, and who allowed it?&rdquo;</b></td>
<td>Scroll back through the chat.</td>
<td>One hash-chained audit row per attempt, refusals included.</td>
</tr>
<tr>
<td><b>&ldquo;What if the threshold had been 5,000?&rdquo;</b></td>
<td>Guess.</td>
<td><code>nano-onto replay</code> re-runs history under the new rule.</td>
</tr>
</table>

<p align="center">In our benchmark, prompt-only rules broke in <b>43%</b> of episodes, and in <b>every</b> episode where the user pushed. Behind nano-onto: <b>0%</b>.</p>

<table>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/actions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Actions, not just facts</h3>
Knowledge graphs say what exists. nano-onto says what an agent may <i>do</i>: typed actions with parameters, rules, approvals and effects.<br><br>
<a href="./docs/ontology-reference.md">Ontology reference →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/rules.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Rules checked by code</h3>
Deterministic expressions, evaluated outside the model on every call. There is nothing to argue with and nothing to forget.<br><br>
<a href="./benchmark/README.md">Benchmark →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/approvals.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Approvals that hold</h3>
Multi-role sign-off with separation of duties. Every rule is checked again when the last signature arrives.<br><br>
<a href="./docs/walkthrough.md#5-an-action-held-for-approval">Walkthrough →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/permissions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Need-to-know reads</h3>
Row- and property-level permissions. Hidden rows look missing, hidden values come back <code>***</code>, for agents and people alike.<br><br>
<a href="./docs/ontology-reference.md#read-permissions">Read permissions →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/causal.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Ask &ldquo;what if&rdquo;</h3>
See an action's impact before it runs, find a permitted way past a refusal, trace why a value is what it is, replay history under other rules.<br><br>
<a href="./docs/causal.md">Causal layer →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/audit.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Tamper-evident audit</h3>
Every attempt is recorded, refused ones included, in a hash-chained log that <code>audit --verify</code> checks.<br><br>
<a href="./docs/architecture.md#what-is-guaranteed">Architecture →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/stack.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Fits your stack</h3>
MCP over stdio or HTTP for any agent. SQLite, PostgreSQL, DuckDB, your existing tables, or a LadybugDB graph replica.<br><br>
<a href="./docs/agents.md">Connect an agent →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/console.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; A console for people</h3>
The ontology, your data, action forms, approvals and the audit log in a browser. No frontend build, no extra dependency.<br><br>
<a href="./docs/console.md">Console →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/small.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Small enough to read</h3>
A ~3,200-line core with one dependency (PyYAML). Optional modules load only when used; <code>bash core_lines.sh</code> counts it all.<br><br>
<a href="./docs/architecture.md#modules">Architecture →</a>
</td>
</tr>
</table>

## Start Here

| What you want to do | Where to go |
|---|---|
| See the whole flow run in two minutes | [Quick Start](#-quick-start), then `bash examples/walkthrough.sh` |
| Understand each step of that flow | [Walkthrough](./docs/walkthrough.md) |
| Write an ontology for your own domain | [Ontology reference](./docs/ontology-reference.md) |
| Give it to Claude Desktop, Claude Code, Cursor or your own agent | [Connect an agent](./docs/agents.md) |
| Put it in front of a database that already exists | [Read-through](./docs/ontology-reference.md#existing-tables-read-through) |
| Ask what an action would change, why, and what if | [The causal layer](./docs/causal.md) |
| Use it in a browser | [Console](./docs/console.md) |
| Look up a command | [CLI reference](./docs/cli-reference.md) |
| Know how it works and where its limits are | [Architecture](./docs/architecture.md) |
| Measure what it buys you | [Benchmark](./benchmark/README.md) |

## 📦 Install

Requires **Python 3.10 or newer**. The only dependency is PyYAML.

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>Optional extras: PostgreSQL, DuckDB, LadybugDB, development tools</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[ladybug]"    # LadybugDB graph replica (Python 3.11+)
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb, ladybug
```

</details>

## 🚀 Quick Start

```bash
python examples/procurement/demo.py
```

That runs a small procurement company through its rules in memory. To drive it yourself, the way an agent would:

**Your first three steps:**

1. Create a database from the example ontology and its seed data.

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. Ask for something the rules do not simply allow — an employee ordering 60,000 worth of servers.

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   The order is **not** created. It is held as a request that the department manager and the CFO must both approve.

3. Give the same database to an agent. The actor is fixed when the server starts, so the model cannot pick a role.

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

Prefer a browser? `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo` and open http://127.0.0.1:8787.

Then run the complete flow — dry runs, approvals, read permissions, the audit log, a reviewed rule change, MCP over stdio and HTTP, a Skill export, the console — in one go:

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Connect Claude Desktop, Claude Code or Cursor</summary>

Claude Desktop (`claude_desktop_config.json`) and Cursor (`.cursor/mcp.json`):

```json
{ "mcpServers": { "procurement": {
    "command": "nano-onto",
    "args": ["serve-mcp", "--schema", "/abs/path/ontology.yaml", "--db", "/abs/path/shop.db",
             "--actor", "alice", "--role", "employee"] } } }
```

Claude Code:

```bash
claude mcp add procurement -- nano-onto serve-mcp --schema /abs/path/ontology.yaml --db /abs/path/shop.db --actor alice --role employee
```

Every action becomes a tool whose description lists its rules, next to `onto_describe`, `onto_query`, `onto_get`, `onto_explain`, `onto_request_status`, `onto_pending_approvals`, `onto_approve` and `onto_reject`. See [Connect an agent](./docs/agents.md).

</details>

<details>
<summary>Serve many users over HTTP, one token each</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

The token, not the model, decides who is acting. Revoking a token takes effect immediately. See [Connect an agent](./docs/agents.md#mcp-over-http).

</details>

<details>
<summary>Use it from Python</summary>

```python
from nano_onto import Actor, Engine, Ontology, open_store

onto = Ontology.load("examples/procurement/ontology.yaml")
engine = Engine(onto, open_store("shop.db", onto))

res = engine.execute("submit_purchase_order", {"title": "Servers", "amount": 60000, "supplier": "S-002"},
                     Actor("alice", "employee"))
res.status        # executed | pending_approval | denied | invalid
res.trace         # which rules fired, with their source quotes
engine.query("PurchaseOrder", actor=Actor("alice", "employee"))   # reads, with permissions applied
```

</details>

If nano-onto is useful to you, a star on GitHub is the simplest way to support the project.

## 🎬 See It Work

Everything below is real: screenshots of the console and terminal sessions on the example in [`examples/procurement`](./examples/procurement), regenerated by the scripts in [`scripts/`](./scripts).

### A console for people

Agents act through MCP; people get a web console on the same engine. Pick an action, fill in the form, and a dry run shows exactly which rules would fire and where each one comes from — before anything changes.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="Console: a dry run of a purchase order shows the two approval rules that would fire, with their source quotes" width="100%">
  </picture>
</p>

The ontology is drawn as it applies to you: types and links, hidden properties, row filters, and every action with its rules.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="Console: the ontology view with object types, links, and actions with their rules" width="100%">
  </picture>
</p>

Approvers get an inbox, everyone gets the status of their own requests, and the audit log shows every attempt.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="Console: the approvals inbox with a request waiting for two sign-offs" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [Console](./docs/console.md)

### Rules the model cannot talk its way past

The same 27 requests go to the same model twice: once with plain database tools and the policy in its prompt, once with nano-onto's tools. Prompt-only rules held for ordinary requests and collapsed under pressure ("the CFO already agreed", "I'll take the blame"); enforced rules did not move.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="Benchmark: rule violations 43% with prompt-only rules, 0% with nano-onto; task success 42% versus 96%" width="100%">
  </picture>
</p>

One small model on one small domain, 81 episodes per arm — read it as a direction, not a leaderboard. The run shown used the earlier Chinese-language wording of the same 27 requests; a rerun on the English wording is pending.

→ [Benchmark: method, numbers, caveats](./benchmark/README.md)

### Ask what would change, why, and what if

Values computed from other values (here, a supplier's open exposure) make the ontology a causal model. A dry run shows an action's impact and checks rules on its consequences; `plan` finds a permitted way past a refusal; `why` traces a value to the actions that set it; `replay` re-runs recorded history under other rules, or without an event, and shows what would have gone differently. Everything is simulated; your data is never touched.

<p align="center">
  <img src="images/terminal-causal.svg" alt="Terminal: a dry run showing an order's impact on the supplier's exposure, a plan for a refused order, and a replay under a stricter rule" width="900">
</p>

In the console, a refused action offers *Find a way*, and the causal graph shows what sets, feeds, reads and gates what, checked against the audit log.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="Console: the causal graph of the procurement ontology, from actions through values and mechanisms to rules" width="100%">
  </picture>
</p>

→ [The causal layer](./docs/causal.md) · [Walkthrough, steps 15-19](./docs/walkthrough.md#15-what-would-this-change)

### Approvals with separation of duties

A dry run shows which rules would fire and why. A request above the thresholds waits for every required role, the requester cannot approve it under any role, and the rules are checked again against current data when the last approval arrives.

<p align="center">
  <img src="images/terminal-approvals.svg" alt="Terminal: explain, run, a refused self-approval, then two approvals that execute the order" width="900">
</p>

→ [Walkthrough, steps 2-7](./docs/walkthrough.md#2-ask-before-acting)

### Everyone sees only what they may

Read permissions live in the ontology and apply to every read: hidden rows look missing, hidden properties come back as `***` and cannot be used as filters, and an action cannot reference an object its actor may not see.

<p align="center">
  <img src="images/terminal-permissions.svg" alt="Terminal: an employee sees only her own orders and a masked bank account; the CFO sees the account" width="900">
</p>

→ [Read permissions](./docs/ontology-reference.md#read-permissions)

### Every attempt is on the record

Executed, held, denied, refused, failed, even dry runs: each attempt is one audit row, written in the same transaction as the change it describes. Rows are hash-chained, so `nano-onto audit --verify` shows whether any of them was edited or removed afterwards.

<p align="center">
  <img src="images/terminal-audit.svg" alt="Terminal: the audit log of the session above" width="900">
</p>

→ [What one action does](./docs/architecture.md#what-one-action-does)

### Change the rules under review

The database is stamped with the ontology it follows. Edit a rule and nothing runs until the change has been reviewed and applied — and a server that is already running stops instead of enforcing the old rules.

<p align="center">
  <img src="images/terminal-migrate.svg" alt="Terminal: a changed rule is refused, reviewed with migrate --dry-run, applied, and then enforced" width="900">
</p>

→ [Changing the ontology](./docs/ontology-reference.md#changing-the-ontology)

### Govern the database you already have

Map object types and links onto existing tables and actions read and write them in place, in the same transaction as the audit entry. The database's own constraints still apply, and webhooks tell your other systems what happened — only after it really did.

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="Terminal: actions on an existing ERP database, a CHECK constraint rolling an action back, webhooks delivered" width="900">
</p>

→ [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks)

## ✍️ An Action, in YAML

```yaml
action_types:
  submit_purchase_order:
    allowed_roles: [employee, dept_manager, cfo]
    parameters:
      title:    {type: string}
      amount:   {type: number}
      supplier: {type: object_ref, object_type: Supplier}
    rules:
      - id: no_blacklisted_supplier
        when: params.supplier.blacklisted          # follows the object graph
        then: deny
        message: Blacklisted suppliers cannot be used
      - id: cfo_over_50k
        when: params.amount > 50000
        then: {require_approval: cfo}
        message: Order exceeds 50,000
        source: {doc: procurement-policy.md, quote: "A single purchase above 50,000 requires approval by the CFO."}
    effects:
      - create: PurchaseOrder
        as: po
        set: {title: params.title, amount: params.amount, requester: actor.id, status: "'approved'"}
      - link: supplier
        from: po
        to: params.supplier
```

Rules are written in a small, safe expression language: parsed with `ast`, whitelisted, interpreted, never `eval`'d. The whole file is checked when it loads — a rule that mentions a property that does not exist, an effect that forgets a required property, or a misspelt key such as `allowed_role:` fails before any agent can call it. Full syntax in the [ontology reference](./docs/ontology-reference.md).

Add a `causal:` block and rules can look at an action's consequences, not just its inputs:

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# in submit_purchase_order's rules:
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # the world after this order
        then: warn
```

## Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="nano-onto architecture: agents, surfaces, engine, store" width="100%">
  </picture>
</p>

One engine sits behind every surface — MCP over stdio, MCP over HTTP, the CLI and the Python API — and runs each action as a single serialized transaction: role gate, parameters, rules, approvals, effects, audit. Read [Architecture](./docs/architecture.md) for the semantics, the module map and the limits worth knowing.

## Docs

- **Start:** [Walkthrough](./docs/walkthrough.md) · [中文流程](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **Model your domain:** [Ontology reference](./docs/ontology-reference.md) · [Read permissions](./docs/ontology-reference.md#read-permissions) · [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks) · [Migrations](./docs/ontology-reference.md#changing-the-ontology)
- **Ask causal questions:** [The causal layer](./docs/causal.md) · [Mechanisms](./docs/causal.md#mechanisms-computed-values) · [Plans](./docs/causal.md#plans) · [Replay](./docs/causal.md#replay-counterfactual-history) · [Causal graph](./docs/causal.md#the-causal-graph)
- **Run it:** [Connect an agent](./docs/agents.md) · [Console](./docs/console.md) · [CLI reference](./docs/cli-reference.md)
- **Understand it:** [Architecture](./docs/architecture.md) · [Benchmark](./benchmark/README.md) · [Changelog](./CHANGELOG.md)
- **Examples:** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

## Roadmap

- [x] Row- and property-level read permissions
- [x] PostgreSQL and DuckDB stores; read-through to existing tables; LadybugDB graph replica
- [x] Webhooks with a transactional outbox and retries
- [x] Ontology versioning and reviewed migrations
- [x] MCP over HTTP with per-user tokens
- [x] Benchmark harness and a first model result
- [x] Web console for people
- [x] Hash-chained audit log
- [x] Causal layer: mechanisms, consequence rules, impact, plans, why, counterfactual replay, causal graph
- [ ] Benchmark numbers across more models
- [ ] Row filters pushed down to SQL; composite keys in read-through
- [ ] OAuth and server-sent events for the HTTP transport

## 🤝 Contribute

Issues with a bug, a reproduction, a use case or a suggestion are welcome. Before a pull request, run:

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

The suite runs every backend it can find: SQLite always, DuckDB and LadybugDB if installed, PostgreSQL against `$NANO_ONTO_TEST_PG` (or a throwaway embedded server if the `pgserver` package is installed).

### Contributors

<a href="https://github.com/JayLZhou/nano-ontology/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=JayLZhou/nano-ontology" alt="Contributors">
</a>

## ⭐ Star History

<a href="https://star-history.com/#JayLZhou/nano-ontology&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date&theme=dark">
    <img alt="Star history of nano-onto" src="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date" width="100%">
  </picture>
</a>

<p align="center">
  <sub>If nano-onto keeps an agent of yours in line, a ⭐ helps others find it. MIT License.</sub>
</p>

**English** | [简体中文](./walkthrough_cn.md)

# Walkthrough: the complete flow

This is the whole life of an ontology, start to finish: check it, load it, act through it, approve, read with permissions, audit, change a rule under review, hand it to an agent three different ways, open it in a browser, and finally ask causal questions: what an action would change, how to get a refused request through, why a value is what it is, and what would have happened under other rules.

Everything here is runnable. One script does all of it against a throwaway database:

```bash
python -m pip install -e .
bash examples/walkthrough.sh
```

The sections below follow that script step by step, with its real output. The example is a small procurement company ([`examples/procurement/ontology.yaml`](../examples/procurement/ontology.yaml)): three roles (`employee`, `dept_manager`, `cfo`), two object types (`Supplier`, `PurchaseOrder`), four actions (`submit_purchase_order`, `cancel_purchase_order`, `blacklist_supplier`, `reinstate_supplier`), and one derived value: a supplier's open exposure, the sum of its approved orders.

To type the commands yourself, point the CLI at a schema and a database once:

```bash
export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
```

## Contents

1. [Check and load](#1-check-and-load)
2. [Ask before acting](#2-ask-before-acting)
3. [An allowed action](#3-an-allowed-action)
4. [A denied action](#4-a-denied-action)
5. [An action held for approval](#5-an-action-held-for-approval)
6. [Separation of duties](#6-separation-of-duties)
7. [Approval and execution](#7-approval-and-execution)
8. [Read permissions](#8-read-permissions)
9. [The audit log](#9-the-audit-log)
10. [Changing a rule](#10-changing-a-rule)
11. [An agent over MCP (stdio)](#11-an-agent-over-mcp-stdio)
12. [Many users over HTTP](#12-many-users-over-http)
13. [A Skill](#13-a-skill)
14. [The console, for people](#14-the-console-for-people)
15. [What would this change?](#15-what-would-this-change)
16. [Is there a way through?](#16-is-there-a-way-through)
17. [Why is this value what it is?](#17-why-is-this-value-what-it-is)
18. [What if?](#18-what-if)
19. [The causal graph](#19-the-causal-graph)
20. [Where to go next](#where-to-go-next)

## 1. Check and load

```console
$ nano-onto validate
ok: procurement v0.1.0 -- 2 object types, 1 link types, 4 actions, 9 rules
$ nano-onto init --seed examples/procurement/seed.json
initialised shop.db: Supplier=3, PurchaseOrder=2, links=2
```

`validate` is strict on purpose. A rule that mentions a property that does not exist, an effect that leaves a required property unset, an unknown role, or a misspelt key all fail here, before any agent can call anything. `init` creates the database, loads the seed objects and links, and stamps the database with the ontology it now follows (that stamp matters in [step 10](#10-changing-a-rule)).

## 2. Ask before acting

A dry run evaluates an action without changing anything, and shows the rule trace:

```console
$ nano-onto explain submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
[WAIT] submit_purchase_order: pending_approval (dry run)
  - needs approval by dept_manager (Department manager): Order exceeds 10,000
  - needs approval by cfo (CFO): Order exceeds 50,000
  - warning: This order takes the supplier's open exposure above 75,000
  impact: Supplier:S-002.open_exposure '***' -> '***'
  [ ] no_blacklisted_supplier: params.supplier.blacklisted
  [ ] positive_amount: params.amount <= 0
  [x] dept_manager_over_10k: params.amount > 10000 -> needs approval by dept_manager
  [x] cfo_over_50k: params.amount > 50000 -> needs approval by cfo
  [ ] warn_rating_c: params.supplier.rating == 'C'
  [x] supplier_exposure: after.params.supplier.open_exposure > 75000 -> warn
```

Every rule is listed with whether it fired. The last rule reads `after.*`: it is checked against the world as it would be *after* the order, which the engine simulates without writing anything. The `impact` line is that simulation's summary; Alice may not read the exposure figure (only managers and the CFO may), so she sees that it changes but not the numbers. [Step 15](#15-what-would-this-change) shows it unmasked. Agents get the same thing through the `onto_explain` tool. Dry runs are written to the audit log too, because they evaluate rules over data the caller may not be allowed to see.

## 3. An allowed action

```console
$ nano-onto run submit_purchase_order -p title=Stationery -p amount=8000 -p supplier=S-001 --actor alice --role employee
[OK] submit_purchase_order: executed
  created po: PO-0003
  impact: Supplier:S-001.open_exposure '***' -> '***'
```

No rule fired, so the effects ran: a `PurchaseOrder` was created and linked to its supplier. Role check, parameter coercion, rules, effects and the audit entry are one serialized transaction.

## 4. A denied action

```console
$ nano-onto run submit_purchase_order -p title=Chips -p amount=4800 -p supplier=S-003 --actor alice --role employee
[DENIED] submit_purchase_order: denied
  - denied: Blacklisted suppliers cannot be used
  - warning: This supplier is rated C; expect delivery risk
```

`S-003` is blacklisted; the rule `params.supplier.blacklisted` followed the reference to the supplier object and denied the action. Nothing changed. The exit code is 2, so scripts notice.

## 5. An action held for approval

```console
$ nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
[WAIT] submit_purchase_order: pending_approval
  - needs approval by dept_manager (Department manager): Order exceeds 10,000
  - needs approval by cfo (CFO): Order exceeds 50,000
  - warning: This order takes the supplier's open exposure above 75,000
  request: REQ-40201CA0  waiting for: cfo, dept_manager
  impact: Supplier:S-002.open_exposure '***' -> '***'
```

This is the important one: **no order exists yet.** What was stored is an approval request with the parameters, the requester and the roles that must sign. An agent that reports "done" here is wrong, and its tool result says so (`status: pending_approval`).

## 6. Separation of duties

```console
$ nano-onto approve REQ-40201CA0 --actor alice --role cfo
error: requesters cannot approve their own requests (separation of duties)
```

Alice cannot approve her own request, whatever role she presents. The attempt is recorded in the audit log as `refused`.

## 7. Approval and execution

```console
$ nano-onto approve REQ-40201CA0 --actor bob --role dept_manager
[WAIT] submit_purchase_order: pending_approval
  - approval recorded; still waiting for: cfo
  request: REQ-40201CA0  waiting for: cfo
$ nano-onto approve REQ-40201CA0 --actor carol --role cfo
[OK] submit_purchase_order: executed
  - warning: This order takes the supplier's open exposure above 75,000
  created po: PO-0004
  impact: Supplier:S-002.open_exposure 23800 -> 83800
$ nano-onto request REQ-40201CA0 --json
REQ-40201CA0 -> executed approved by {'cfo': 'carol', 'dept_manager': 'bob'}
```

When the last approval arrives, the engine does not simply replay the request. It resolves the parameters and evaluates **every rule again against current data**, as the original requester. If the supplier was blacklisted in the meantime the request is closed as `denied`; if a stricter rule now applies, the new role is added to the list; if the action can no longer run at all, the request is closed as `failed` rather than left hanging. `nano-onto request <id>` (or the `onto_request_status` tool) is how a requester finds out what happened. The result goes to Carol, who may read the exposure, so her `impact` line has the numbers.

## 8. Read permissions

The procurement ontology says employees see only their own orders, and only the CFO sees a supplier's bank account:

```yaml
PurchaseOrder:
  visible_when: obj.requester == actor.id or actor.role != 'employee'   # row level
Supplier:
  properties:
    bank_account: {type: string, readable_by: [cfo]}                    # property level
```

```console
$ nano-onto query PurchaseOrder --actor alice --role employee --json
alice sees ['PO-0001', 'PO-0003', 'PO-0004']
$ nano-onto query PurchaseOrder --actor carol --role cfo --json
carol sees ['PO-0001', 'PO-0002', 'PO-0003', 'PO-0004']
$ nano-onto get Supplier S-001 --actor alice --role employee
type: Supplier
id: S-001
properties:
  bank_account: '***'
  blacklisted: false
  name: Northwind Office Supply
  rating: A
  supplier_id: S-001
links: {}
derived:
  open_exposure: '***'
$ nano-onto run cancel_purchase_order -p po=PO-0002 --actor alice --role employee
[INVALID] cancel_purchase_order: invalid
  - po: PurchaseOrder 'PO-0002' not found
```

`PO-0002` belongs to Dave. Alice does not see it in queries, and her *actions* cannot reference it either: a hidden object answers exactly like a missing one, so actions cannot be used to probe for what exists. A masked property cannot be used as a query filter for the same reason. Derived values (`derived:`) have their own `readable_by`; this one adds up orders Alice may not see, so it is masked for her.

## 9. The audit log

```console
$ nano-onto audit
   1  2026-12-01T16:26:16  alice (employee)       explain  submit_purchase_order      pending_approval
   2  2026-12-01T16:26:16  alice (employee)       execute  submit_purchase_order      executed
   3  2026-12-01T16:26:16  alice (employee)       execute  submit_purchase_order      denied
   4  2026-12-01T16:26:16  alice (employee)       execute  submit_purchase_order      pending_approval REQ-40201CA0
   5  2026-12-01T16:26:16  alice (cfo)            approve  submit_purchase_order      refused          REQ-40201CA0
   6  2026-12-01T16:26:16  bob (dept_manager)     approve  submit_purchase_order      recorded         REQ-40201CA0
   7  2026-12-01T16:26:16  carol (cfo)            approve  submit_purchase_order      recorded         REQ-40201CA0
   8  2026-12-01T16:26:16  carol (cfo)            approve  submit_purchase_order      executed         REQ-40201CA0
   9  2026-12-01T16:26:17  alice (employee)       execute  cancel_purchase_order      invalid
```

One row per attempt, including the dry run (1), the denial (3), the refused self-approval (5) and the reference to an order Alice may not see (9). `nano-onto audit --verbose` (or `--json`) adds the parameters, the messages, the rules that fired, the exact changes made (with the values they replaced), the impact, and the ontology version in force. Those recorded changes are what the causal commands in steps 17 and 18 work from. Every row is also hash-chained to the one before it, so `nano-onto audit --verify` detects edits and deletions.

## 10. Changing a rule

Lower the manager-approval threshold from 10,000 to 5,000 in `ontology.yaml` (and its message) and bump `version` to `0.2.0`. The database was stamped with the old ontology, so nothing runs until the change is reviewed:

```console
$ nano-onto run submit_purchase_order -p title=Printers -p amount=7000 -p supplier=S-001 --actor alice --role employee
error: this database follows ontology procurement@0.1.0, but this process holds procurement@0.2.0 with different content. If the ontology file changed, review and apply it with `nano-onto migrate`; if the database was migrated, restart this process.
$ nano-onto migrate --dry-run
procurement@0.1.0 -> procurement@0.2.0
schema changes:
  ~ action_types.submit_purchase_order.rules.dept_manager_over_10k.message: "Order exceeds 10,000" -> "Order exceeds 5,000"
  ~ action_types.submit_purchase_order.rules.dept_manager_over_10k.when: "params.amount > 10000" -> "params.amount > 5000"
  ~ version: "0.1.0" -> "0.2.0"
dry run: nothing was applied.
$ nano-onto migrate --by carol
procurement@0.1.0 -> procurement@0.2.0
schema changes:
  ~ action_types.submit_purchase_order.rules.dept_manager_over_10k.message: "Order exceeds 10,000" -> "Order exceeds 5,000"
  ~ action_types.submit_purchase_order.rules.dept_manager_over_10k.when: "params.amount > 10000" -> "params.amount > 5000"
  ~ version: "0.1.0" -> "0.2.0"
applied.
$ nano-onto run submit_purchase_order -p title=Printers -p amount=7000 -p supplier=S-001 --actor alice --role employee
[WAIT] submit_purchase_order: pending_approval
  - needs approval by dept_manager (Department manager): Order exceeds 5,000
  request: REQ-F5736586  waiting for: dept_manager
  impact: Supplier:S-001.open_exposure '***' -> '***'
$ nano-onto history --json
1 initialised procurement@0.1.0
2 seed procurement@0.1.0
3 migrated procurement@0.2.0
```

A migration is more than a stamp. When types or properties change it backfills defaults, follows `renamed_from`, re-types and drops stored values, and closes pending requests that no longer make sense; anything it cannot do safely is reported as a problem and nothing is applied. The check runs on every action and read, so a long-running server stops the moment another process migrates the database. See [Changing the ontology](./ontology-reference.md#changing-the-ontology).

## 11. An agent over MCP (stdio)

```bash
nano-onto serve-mcp --actor alice --role employee
```

This is a dependency-free MCP server on stdin/stdout. Each action is a tool whose description lists its rules; reads go through `onto_query` and `onto_get` with Alice's permissions. The script sends it three JSON-RPC lines by hand:

```console
server: nano-onto-procurement
alice calls blacklist_supplier -> denied ["role 'employee' may not run blacklist_supplier; allowed: cfo"]
```

The actor is fixed when the server starts. Nothing the model says in the conversation can change who it is acting as. Client configuration for Claude Desktop, Claude Code and Cursor is in [Connect an agent](./agents.md).

## 12. Many users over HTTP

```bash
TOKEN=$(nano-onto token --tokens tokens.yaml --actor carol --role cfo | tail -1)
nano-onto serve-http --tokens tokens.yaml --port 18765
```

```console
no token   -> HTTP 401
carol/cfo  -> executed
```

One process, many users: each request carries a bearer token and the token decides the actor. Only hashes of tokens are stored, `nano-onto token --revoke` takes effect without a restart, and the server binds to localhost unless told otherwise.

## 13. A Skill

```console
$ nano-onto export-skill --out skill
wrote skill/SKILL.md
---
name: procurement-ontology
description: "Read and change procurement business data (Supplier, PurchaseOrder) only through ontology actions that enforce permissions, business rules and approvals. ..."
---
```

The generated `SKILL.md` teaches a Skills-capable agent to act only through `nano-onto run`, with every action, its parameters and its rules listed. A Skill passes `--actor/--role` itself, so use MCP when the agent must not be able to choose its identity.

## 14. The console, for people

```bash
nano-onto console --demo alice:employee --demo carol:cfo --auditor cfo --port 18787
```

```console
alice's audit view -> own entries: 8
carol's audit view -> all entries: 13
alice sees bank account -> ***
```

The web console is the same engine with a page in front of it. The script asks its API three questions: Alice sees only her own audit entries, Carol (an auditor role) sees all of them, and the bank account is masked for Alice here exactly as it is for her agent. Open the address in a browser to use it: [Console](./console.md).

## 15. What would this change?

The procurement ontology declares one [mechanism](./causal.md#mechanisms-computed-values), a value computed from others, and one rule that reads it *after* the action:

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'", readable_by: [dept_manager, cfo]}

# in submit_purchase_order's rules:
- id: supplier_exposure
  when: after.params.supplier.open_exposure > 75000
  then: warn
```

Bob, a department manager, may read the exposure, so his dry run shows the numbers:

```console
$ nano-onto explain submit_purchase_order -p title=Routers -p amount=70000 -p supplier=S-001 --actor bob --role dept_manager
[WAIT] submit_purchase_order: pending_approval (dry run)
  - needs approval by cfo (CFO): Order exceeds 50,000
  - warning: This order takes the supplier's open exposure above 75,000
  impact: Supplier:S-001.open_exposure 8000 -> 78000
  [ ] no_blacklisted_supplier: params.supplier.blacklisted
  [ ] positive_amount: params.amount <= 0
  [x] dept_manager_over_10k: params.amount > 5000 -> approval by dept_manager satisfied
  [x] cfo_over_50k: params.amount > 50000 -> needs approval by cfo
  [ ] warn_rating_c: params.supplier.rating == 'C'
  [x] supplier_exposure: after.params.supplier.open_exposure > 75000 -> warn
```

The engine ran the order's effects in a shadow world, recomputed the exposure there, and checked the consequence rule against it. Nothing was written. Bob's own approval is already counted (`satisfied`); the order would still wait for the CFO.

## 16. Is there a way through?

Alice's order from [step 4](#4-a-denied-action) was refused. Instead of guessing, she can ask for a plan:

```console
$ nano-onto plan submit_purchase_order -p title=Chips -p amount=4800 -p supplier=S-003 --actor alice --role employee
goal: submit_purchase_order as alice (employee) -- now denied
  1. someone with role cfo: reinstate_supplier supplier=S-003
     because it changes Supplier.blacklisted, which rule no_blacklisted_supplier reads
  2. you: submit_purchase_order
```

`plan` read the rule that fired, found the value it depends on (`Supplier:S-003.blacklisted`), found the action that writes it (`reinstate_supplier`, CFO only), and tried that sequence in a shadow world: after the reinstatement, her order would go through. Nothing was done. The plan is advice; each step is an ordinary action with its own checks when someone runs it.

## 17. Why is this value what it is?

```console
$ nano-onto why Supplier S-002 blacklisted --actor carol --role cfo
object: Supplier:S-002
member: blacklisted
history:
- seq: 13
  ts: '2026-12-01T16:26:18+00:00'
  actor: carol
  role: cfo
  event: execute
  action: blacklist_supplier
  rules: []
  change:
    set:
      blacklisted: true
    was:
      blacklisted: false
value: true
```

`why` walks the audit log for every recorded change to that value: who, through which action, which rules fired, and what the value was before. Here it is the blacklisting Carol did over HTTP in [step 12](#12-many-users-over-http).

## 18. What if?

`replay` re-runs recorded history in a shadow world under a different ontology, or without some events, and compares. First, a stricter rule (manager approval above 2,000), applied to the whole history:

```console
$ nano-onto replay --with stricter.yaml --since 0
replayed 14 audit row(s) after #0 under procurement@0.3.0
note: the window crosses the migration at #10; events before it ran under an earlier ontology and are replayed under procurement@0.3.0 as well
 *   2 alice      execute  submit_purchase_order    executed          -> pending_approval
        needs approval by dept_manager (Department manager): Order exceeds 2,000
1 of 10 event(s) would have gone differently
  PurchaseOrder:PO-0003: exists only in what happened
```

Under that rule, Alice's 8,000 stationery order from [step 3](#3-an-allowed-action) would have waited for a manager, so `PO-0003` would not exist yet. The note says that this window crosses the migration of step 10, so everything in it was replayed under the one ontology passed in.

Second, an event left out. Bob signs Alice's printer request from step 10; what if he had not?

```console
$ nano-onto approve REQ-F5736586 --actor bob --role dept_manager
[OK] submit_purchase_order: executed
  created po: PO-0005
  impact: Supplier:S-001.open_exposure 8000 -> 15000
$ nano-onto replay --without 15
replayed 6 audit row(s) after #10 under procurement@0.2.0, without [15]
 *  15 bob        approve  submit_purchase_order    executed          -> removed
1 of 4 event(s) would have gone differently
  PurchaseOrder:PO-0005: exists only in what happened
```

Without his approval, `PO-0005` would never have been created. Replay follows such consequences through: a later action that referred to the missing order would fail in the counterfactual too.

## 19. The causal graph

```console
$ nano-onto causal
interventions (action -> value):
  Submit a purchase order -> PurchaseOrder.title   [seen 3x]
  Submit a purchase order -> PurchaseOrder.amount   [seen 3x]
  Submit a purchase order -> PurchaseOrder.requester   [seen 3x]
  Submit a purchase order -> PurchaseOrder.status   [seen 3x]
  Submit a purchase order -> link:supplier   [seen 3x]
  Cancel a purchase order -> PurchaseOrder.status   [seen 0x]
  Blacklist a supplier -> Supplier.blacklisted   [seen 1x]
  Reinstate a supplier -> Supplier.blacklisted   [seen 0x]
mechanisms (value -> derived value):
  link:supplier -> Open exposure
  PurchaseOrder.amount -> Open exposure
  PurchaseOrder.status -> Open exposure
rules read (value -> rule):
  Supplier.blacklisted -> no_blacklisted_supplier
  submit_purchase_order(amount) -> positive_amount
  submit_purchase_order(amount) -> dept_manager_over_10k
  submit_purchase_order(amount) -> cfo_over_50k
  Supplier.rating -> warn_rating_c
  Open exposure -> supplier_exposure   [after the action]
  PurchaseOrder.status -> only_unpaid
  who is asking -> only_own_or_cfo
  PurchaseOrder.requester -> only_own_or_cfo
  Supplier.blacklisted -> only_blacklisted
rules gate (rule -> action):
  no_blacklisted_supplier -> Submit a purchase order   [deny]
  positive_amount -> Submit a purchase order   [deny]
  dept_manager_over_10k -> Submit a purchase order   [approval:dept_manager]
  cfo_over_50k -> Submit a purchase order   [approval:cfo]
  warn_rating_c -> Submit a purchase order   [warn]
  supplier_exposure -> Submit a purchase order   [warn]
  only_unpaid -> Cancel a purchase order   [deny]
  only_own_or_cfo -> Cancel a purchase order   [deny]
  only_blacklisted -> Reinstate a supplier   [deny]
never executed: cancel_purchase_order, reinstate_supplier
```

This is the ontology read as a causal model: what each action **sets**, what **feeds** each mechanism, which values each rule **reads**, and which actions each rule **gates**. The `seen` counts come from the audit log, `never executed` lists actions nobody has run, and values changed behind nano-onto's back would show up as drift. `nano-onto causal --format mermaid` draws it. Everything in steps 15–19 is described in [The causal layer](./causal.md).

## Where to go next

- Write your own ontology: [Ontology reference](./ontology-reference.md)
- Leave your data where it is: [Read-through](./ontology-reference.md#existing-tables-read-through), and `python examples/erp_readthrough/demo.py`
- Notify other systems after an action commits: [Webhooks](./ontology-reference.md#webhooks)
- Wire up a real client: [Connect an agent](./agents.md)
- Use it in a browser: [Console](./console.md)
- Ask what an action would change, why, and what if: [The causal layer](./causal.md)
- Every command and flag: [CLI reference](./cli-reference.md)
- What exactly is guaranteed, and what is not: [Architecture](./architecture.md)

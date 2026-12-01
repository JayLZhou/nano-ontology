**English** | [简体中文](./causal_cn.md)

# The causal layer

An ontology already says a lot about cause and effect. An action **sets** values. A rule **reads** values and **gates** an action. Add one more ingredient, values that are **computed** from other values, and the ontology is a causal model of the business: you know what each action can change, what each change can affect downstream, and which rules will notice.

The causal layer uses that model to answer five questions, all without writing anything to your database:

| Question | Command | MCP tool | Console |
|---|---|---|---|
| What would this action change? | `nano-onto explain` | `onto_explain` | the result card's *impact* |
| This was refused. Is there a permitted way through? | `nano-onto plan` | `onto_plan` | *Find a way* on a refused result |
| Why is this value what it is? | `nano-onto why` | `onto_why` | *History* on an object page |
| What would have happened under other rules, or without that event? | `nano-onto replay` | — | — |
| What affects what? | `nano-onto causal` | — | the *Causal graph* page |

Everything below runs on the procurement example; steps 15–19 of the [walkthrough](./walkthrough.md#15-what-would-this-change) run the same commands.

## Contents

1. [Mechanisms: computed values](#mechanisms-computed-values)
2. [Consequence rules: `after.*`](#consequence-rules-after)
3. [Impact](#impact)
4. [Plans](#plans)
5. [Why](#why)
6. [Replay: counterfactual history](#replay-counterfactual-history)
7. [The causal graph](#the-causal-graph)
8. [How it works: shadow worlds](#how-it-works-shadow-worlds)
9. [From Python](#from-python)
10. [What it is not](#what-it-is-not)

## Mechanisms: computed values

A mechanism is a value computed from other values. It is declared under a top-level `causal:` key, by object type:

```yaml
causal:
  Supplier:
    open_exposure:
      sum: amount                      # add up PurchaseOrder.amount ...
      over: supplier                   # ... over the orders linked to this supplier ...
      where: "obj.status == 'approved'"  # ... that are still open
      label: Open exposure
      readable_by: [dept_manager, cfo] # it adds up orders that employees may not see
```

A mechanism is one of:

| Kind | Form | Value |
|---|---|---|
| aggregate | `count: true`, or `sum`, `min`, `max`, `avg: <property>`, with `over: <link>` | over the objects at the other end of the link; `where` (an expression on `obj`, the related object) filters them; `direction: in \| out` is needed only when a link joins a type to itself |
| expression | `expr: <expression>` | an expression on `obj`, the object itself; it may use its properties, links and other mechanisms |

Mechanisms can build on each other:

```yaml
causal:
  Department:
    committed: {sum: amount, over: department, where: "obj.status == 'open'"}
    remaining: {expr: "obj.budget - obj.committed", label: Remaining budget}
```

Mechanisms are **computed on read, never stored**, so they cannot go stale and nothing can set them directly; to change one you change its inputs through an action. They appear under `derived:` in `get` and `onto_get`, rules can read them like properties (`params.supplier.open_exposure`), and they work on [existing tables](./ontology-reference.md#existing-tables-read-through) too.

Load-time checks: the inputs must exist; `sum` and `avg` need a number; the name must not collide with a property or link; mechanisms must not form a cycle; and a mechanism that summarises anything some role may not read (hidden rows, masked properties, another restricted mechanism) must declare `readable_by`. Without that last check, a count could reveal how many orders you are not allowed to see.

## Consequence rules: `after.*`

An ordinary rule reads the world as it is now. A rule that starts with `after.` reads the world as it would be **after the action's effects**:

```yaml
- id: supplier_exposure
  when: after.params.supplier.open_exposure > 75000
  then: warn
  message: This order takes the supplier's open exposure above 75,000
```

`after.params.*` follows the action's parameters into the simulated world; `after.<alias>` reads an object the action creates (`create: PurchaseOrder, as: po` makes `after.po` available). A consequence rule can `deny`, `warn` or `require_approval`, like any rule, and it is evaluated again, against current data, when the last approval arrives.

This is the rule you could not write before: *the action is fine, but its result is not.* "No order may take the department over budget" is `after.params.department.remaining < 0 → deny`, and it counts every order, including ones created a second ago.

If the simulated effects themselves fail (say, an effect would link to an object that does not exist), the request is refused as `invalid` up front instead of being held for approval it can never pass.

## Impact

Whenever an action is simulated (every dry run, and every real run with consequence rules), the result lists how its effects move the mechanisms:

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

Impact follows `readable_by`: an employee running the same command sees `open_exposure '***' -> '***'`. The person who receives the result decides the mask, so when Bob signs Alice's request, Bob's result shows the figures. The impact is stored in the audit row.

## Plans

When an action is refused, `plan` searches for the shortest sequence of permitted actions after which it would go through:

```console
$ nano-onto plan submit_purchase_order -p title=Chips -p amount=4800 -p supplier=S-003 --actor alice --role employee
goal: submit_purchase_order as alice (employee) -- now denied
  1. someone with role cfo: reinstate_supplier supplier=S-003
     because it changes Supplier.blacklisted, which rule no_blacklisted_supplier reads
  2. you: submit_purchase_order
```

How it searches: it takes the rules that fired, finds the concrete values they read (here `Supplier:S-003.blacklisted`), finds the actions whose effects write those values, and tries them in a shadow world, by the asking user if their role may, otherwise by a role that may. Each step's own rules apply, including approvals, which the plan lists. It never invents values: a step is proposed only when every parameter it needs is already known from the goal or from the object being changed. If no sequence of up to `--depth` steps (default 3) works, it says which rule blocks the goal and why no action can change what that rule reads. If the asking user's role may not run the action at all, the plan says which roles could.

A plan is advice. Nothing in it has been done; each step is a normal action that goes through every check when someone runs it.

## Why

`why` traces an object, or one of its properties, links or mechanisms, to the recorded actions that made it what it is:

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

Each entry is an audit row: who, when, through which action, which rules fired, who approved it (for approved requests) and the exact change with the values it replaced. For a mechanism, `why` also shows its equation and the inputs it is computed from right now:

```console
$ nano-onto why Supplier S-001 open_exposure --actor carol --role cfo
object: Supplier:S-001
member: open_exposure
history: []
value: 2000
mechanism:
  equation: sum(amount) over PurchaseOrder --supplier--> Supplier where obj.status == 'approved'
  label: Open exposure
  inputs:
  - object: PurchaseOrder:PO-0003
    amount: 2000
```

A mechanism has no history of its own (nothing sets it), so its `history` is empty; follow its inputs instead. Read permissions apply: hidden objects are not found, asking about a value you may not read is refused, masked values in a change stay masked, and inputs of a mechanism you may not see are counted (`hidden_inputs`) but not listed. Changes made before a database recorded changes in its audit log (older versions of nano-onto), or made outside nano-onto, have no history entry.

## Replay: counterfactual history

`replay` re-runs recorded history in a counterfactual world and compares it with what happened. Two kinds of intervention:

- **`--with FILE`**: a different ontology. *What if the manager's threshold had been 2,000 all along?*
- **`--without SEQ`**: leave events out. *What if Bob had not signed that request?*

```console
$ nano-onto replay --with stricter.yaml --since 0
replayed 14 audit row(s) after #0 under procurement@0.3.0
note: the window crosses the migration at #10; events before it ran under an earlier ontology and are replayed under procurement@0.3.0 as well
 *   2 alice      execute  submit_purchase_order    executed          -> pending_approval
        needs approval by dept_manager (Department manager): Order exceeds 2,000
1 of 10 event(s) would have gone differently
  PurchaseOrder:PO-0003: exists only in what happened
$ nano-onto replay --without 15
replayed 6 audit row(s) after #10 under procurement@0.2.0, without [15]
 *  15 bob        approve  submit_purchase_order    executed          -> removed
1 of 4 event(s) would have gone differently
  PurchaseOrder:PO-0005: exists only in what happened
```

How it works:

1. **Rewind.** A shadow copy of today's world is taken back to the start of the window by undoing each recorded change, newest first, and approval requests opened before the window are put back as they were.
2. **Re-run.** Every recorded `execute`, `approve` and `reject` is attempted again, in order, by the same person, with the same parameters, on the same date (so `today()` in a rule means what it meant then). Dry runs are not re-run; they changed nothing.
3. **Follow.** Objects are matched across the two worlds: if an order was never created in the counterfactual, a later action that refers to it fails there, and if it got a different id, later references are translated.
4. **Compare.** Every event whose outcome differs is marked `*`, and every object that ends up different is listed.

The window starts after the last migration by default; `--since SEQ` starts after any audit row. The database keeps the stamp of each earlier ontology but not its content, so a window that crosses a migration replays everything in it under one ontology (the one you pass, or the current one), and `replay` prints a note when that happens: differences before the migration may come from the schema change rather than from your intervention. Replay refuses windows it cannot reconstruct: seed data loaded inside the window, or executed rows written before changes were recorded. `--all` lists every event, `--json` the full report.

## The causal graph

`nano-onto causal` prints the whole model as a graph:

| Edge | From → to | Meaning |
|---|---|---|
| sets | action → value | an effect writes this property or link |
| feeds | value → mechanism | the mechanism is computed from it |
| read by | value → rule | the rule's condition reads it (`after the action` for consequence rules) |
| gates | rule → action | the rule can deny, warn or require approval for the action |

Values include parameters (`submit_purchase_order(amount)`) and the caller (`who is asking`). The graph is built from the ontology and checked against the audit log: `sets` edges carry how often each one was actually exercised, `never executed` lists actions nobody has run, and **drift** lists values that changed without any recorded action, which means something wrote to the database behind nano-onto's back. Drift is shown only to auditor roles in the console.

```console
$ nano-onto causal
interventions (action -> value):
  Submit a purchase order -> PurchaseOrder.title   [seen 3x]
  ...
  Blacklist a supplier -> Supplier.blacklisted   [seen 1x]
  Reinstate a supplier -> Supplier.blacklisted   [seen 0x]
mechanisms (value -> derived value):
  link:supplier -> Open exposure
  PurchaseOrder.amount -> Open exposure
  PurchaseOrder.status -> Open exposure
rules read (value -> rule):
  Supplier.blacklisted -> no_blacklisted_supplier
  ...
  Open exposure -> supplier_exposure   [after the action]
rules gate (rule -> action):
  no_blacklisted_supplier -> Submit a purchase order   [deny]
  ...
never executed: cancel_purchase_order, reinstate_supplier
```

`--format mermaid` and `--format dot` draw it (GitHub renders Mermaid in Markdown), `--format json` returns nodes and edges. This is the procurement example's model, as `nano-onto causal --format mermaid` prints it:

```mermaid
flowchart LR
  n0{{"Open exposure"}}
  n1(["supplier"])
  n2("PurchaseOrder.amount")
  n3("PurchaseOrder.status")
  n4["Submit a purchase order"]
  n5("PurchaseOrder.title")
  n6("PurchaseOrder.requester")
  n7>"no_blacklisted_supplier"]
  n8("Supplier.blacklisted")
  n9>"positive_amount"]
  n10["submit_purchase_order(amount)"]
  n11>"dept_manager_over_10k"]
  n12>"cfo_over_50k"]
  n13>"warn_rating_c"]
  n14("Supplier.rating")
  n15>"supplier_exposure"]
  n16["Cancel a purchase order"]
  n17>"only_unpaid"]
  n18>"only_own_or_cfo"]
  n19(("who is asking"))
  n20["Blacklist a supplier"]
  n21["Reinstate a supplier"]
  n22>"only_blacklisted"]
  n1 -.-> n0
  n2 -.-> n0
  n3 -.-> n0
  n4 -->|1x| n5
  n4 -->|1x| n2
  n4 -->|1x| n6
  n4 -->|1x| n3
  n4 -->|1x| n1
  n7 ==>|deny| n4
  n8 --> n7
  n9 ==>|deny| n4
  n10 --> n9
  n11 ==>|approval:dept_manager| n4
  n10 --> n11
  n12 ==>|approval:cfo| n4
  n10 --> n12
  n13 ==>|warn| n4
  n14 --> n13
  n15 ==>|warn| n4
  n0 -->|after| n15
  n16 -->|never| n3
  n17 ==>|deny| n16
  n3 --> n17
  n18 ==>|deny| n16
  n19 --> n18
  n6 --> n18
  n20 -->|never| n8
  n21 -->|never| n8
  n22 ==>|deny| n21
  n8 --> n22
  classDef action fill:#e8f0fb,stroke:#2a6fcc
  class n4,n16,n20,n21 action
  classDef mechanism fill:#fcf1d2,stroke:#8f6200
  class n0 mechanism
  classDef rule fill:#fbe8e8,stroke:#bf2c2c
  class n7,n9,n11,n12,n13,n15,n17,n18,n22 rule
```

Reading a path from left to right answers *what could this affect?*: blacklisting a supplier writes `Supplier.blacklisted`, which `no_blacklisted_supplier` reads, which can deny `submit_purchase_order`. Reading it from right to left is what `plan` does.

## How it works: shadow worlds

Every question above is answered by running the real engine on a **shadow world**: a copy-on-write layer over the database. Reads fall through to the database; writes, links, approval requests, audit rows and counters stay in the layer and are discarded with it. Shadows nest (a plan step runs in a shadow of a shadow), support transactions with rollback, and work over SQLite, PostgreSQL, DuckDB and existing tables alike.

Because the engine itself runs, a simulation enforces exactly what a real action enforces (roles, parameter types, rules, approvals, effects, constraints), and a rule added tomorrow is simulated tomorrow without any change to the causal layer.

## From Python

```python
from nano_onto import Actor, Engine, Ontology, Store
from nano_onto.causal import graph, mermaid, plan, replay, why

engine = Engine(Ontology.load("examples/procurement/ontology.yaml"), Store("shop.db"))
alice = Actor("alice", "employee")

engine.explain("submit_purchase_order", {"title": "Routers", "amount": 70000, "supplier": "S-001"}, alice).impact
plan(engine, "submit_purchase_order", {"title": "Chips", "amount": 4800, "supplier": "S-003"}, alice)
why(engine, "Supplier", "S-002", "blacklisted", actor=Actor("carol", "cfo"))
replay(engine, Ontology.load("stricter.yaml"), since=0)       # or replay(engine, without={15})
print(mermaid(graph(engine)))

sandbox = engine.fork()      # the whole engine over a shadow world: try anything, nothing is written
sandbox.execute("blacklist_supplier", {"supplier": "S-001"}, Actor("carol", "cfo"))
```

## What it is not

- **It is not causal discovery.** The graph is the one your ontology declares, checked against what was recorded. It does not infer causes from data, and it knows nothing about effects outside the ontology (a blacklisted supplier raising its prices).
- **Replay reruns decisions, not people.** Every recorded attempt is repeated as it was made. In reality, someone refused today might have tried again tomorrow with a smaller amount; replay cannot know that.
- **Plans are bounded.** The search is breadth-first, at most `--depth` steps and 200 simulated worlds, and only proposes steps whose parameters are already known.
- **Mechanisms cost reads.** They are computed on every read that needs them, in Python. That is fine at the scale nano-onto is built for (see [Architecture](./architecture.md#limits-worth-knowing)) and is the price of never being stale.

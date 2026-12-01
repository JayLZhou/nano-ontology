[English](./causal.md) | **简体中文**

# 因果层

本体本身就讲了很多因果关系。动作**设置**值；规则**读取**值，并**把关**动作。再补上一样东西——由其他值**计算**出来的值——本体就成了业务的因果模型：每个动作能改什么、每处改动会向下游影响什么、哪些规则会察觉，都一目了然。

因果层用这个模型回答五个问题，全程不往你的数据库写任何东西：

| 问题 | 命令 | MCP tool | 控制台 |
|---|---|---|---|
| 这个动作会改变什么？ | `nano-onto explain` | `onto_explain` | 结果卡片上的 *impact* |
| 被拒了。有没有合规的办法走通？ | `nano-onto plan` | `onto_plan` | 被拒结果上的 *Find a way* |
| 这个值为什么是现在这样？ | `nano-onto why` | `onto_why` | 对象页上的 *History* |
| 换一套规则，或者没有那件事，会发生什么？ | `nano-onto replay` | — | — |
| 什么影响什么？ | `nano-onto causal` | — | *Causal graph* 页面 |

下面的内容都在采购示例上运行；[完整流程](./walkthrough_cn.md#15-这会改变什么)的第 15–19 步跑的就是同样的命令。

## 目录

1. [机制：计算出来的值](#机制计算出来的值)
2. [后果规则：`after.*`](#后果规则after)
3. [影响（impact）](#影响impact)
4. [计划（plan）](#计划plan)
5. [溯因（why）](#溯因why)
6. [重放：反事实历史](#重放反事实历史)
7. [因果图](#因果图)
8. [原理：影子世界](#原理影子世界)
9. [在 Python 里使用](#在-python-里使用)
10. [它不是什么](#它不是什么)

## 机制：计算出来的值

机制是由其他值计算出来的值，在顶层的 `causal:` 键下按对象类型声明：

```yaml
causal:
  Supplier:
    open_exposure:
      sum: amount                      # 把 PurchaseOrder.amount 加起来……
      over: supplier                   # ……范围是通过 supplier 关系连到这个供应商的订单……
      where: "obj.status == 'approved'"  # ……且仍未结清
      label: Open exposure
      readable_by: [dept_manager, cfo] # 它汇总了普通员工看不到的订单
```

机制有两种：

| 种类 | 写法 | 值 |
|---|---|---|
| 聚合 | `count: true`，或 `sum`、`min`、`max`、`avg: <属性>`，配合 `over: <关系>` | 对关系另一端的对象做聚合；`where`（关于 `obj`，即那一端对象的表达式）用来筛选；只有当一个关系连接同一类型自身时才需要 `direction: in \| out` |
| 表达式 | `expr: <表达式>` | 关于 `obj`（对象自身）的表达式，可以用它的属性、关系和其他机制 |

机制可以层层组合：

```yaml
causal:
  Department:
    committed: {sum: amount, over: department, where: "obj.status == 'open'"}
    remaining: {expr: "obj.budget - obj.committed", label: Remaining budget}
```

机制**在读取时计算，从不存储**，所以不会过期，也没有任何途径直接设置它；想改变它，只能通过动作改变它的输入。它们出现在 `get` 和 `onto_get` 结果的 `derived:` 下，规则可以像读属性一样读它们（`params.supplier.open_exposure`），在[已有表](./ontology-reference_cn.md#直读已有表read-through)上同样可用。

加载时会检查：输入必须存在；`sum` 和 `avg` 需要数值；名字不能和属性或关系重名；机制之间不能成环；如果一个机制汇总了某些角色无权读取的东西（隐藏的行、脱敏属性、另一个受限的机制），就必须声明 `readable_by`。没有最后这条检查，一个计数就可能泄露"有多少订单你看不到"。

## 后果规则：`after.*`

普通规则读的是当下的世界。以 `after.` 开头的规则读的是**动作的效果执行之后**的世界：

```yaml
- id: supplier_exposure
  when: after.params.supplier.open_exposure > 75000
  then: warn
  message: This order takes the supplier's open exposure above 75,000
```

`after.params.*` 沿着动作参数进入模拟出来的世界；`after.<别名>` 读取动作创建的对象（`create: PurchaseOrder, as: po` 之后就能用 `after.po`）。后果规则和其他规则一样可以 `deny`、`warn` 或 `require_approval`，并且在最后一个审批到达时，会基于当时的数据再判定一次。

这是以前写不出来的规则：*动作本身没问题，但它的结果有问题。* "任何订单都不能让部门超预算" 就是 `after.params.department.remaining < 0 → deny`，它会把所有订单都算进去，包括一秒钟之前刚建的。

如果模拟的效果本身就会失败（比如某个效果要连到一个不存在的对象），请求会直接以 `invalid` 被拒，而不是挂起去等一个永远通不过的审批。

## 影响（impact）

只要动作被模拟（每次 dry run，以及带后果规则的每次真实执行），结果里就会列出它的效果如何改变各个机制：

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

impact 遵守 `readable_by`：普通员工运行同一条命令看到的是 `open_exposure '***' -> '***'`。打不打码由收到结果的人决定，所以当 Bob 批准 Alice 的请求时，Bob 收到的结果里有具体数字。impact 也会存进审计记录。

## 计划（plan）

动作被拒时，`plan` 会寻找最短的一串合规动作，执行完之后它就能通过：

```console
$ nano-onto plan submit_purchase_order -p title=Chips -p amount=4800 -p supplier=S-003 --actor alice --role employee
goal: submit_purchase_order as alice (employee) -- now denied
  1. someone with role cfo: reinstate_supplier supplier=S-003
     because it changes Supplier.blacklisted, which rule no_blacklisted_supplier reads
  2. you: submit_purchase_order
```

搜索方式：取出触发的规则，找到它们读取的具体值（这里是 `Supplier:S-003.blacklisted`），再找出效果会写这些值的动作，在影子世界里试执行——提问的用户有权限就由他来，否则由有权限的角色来。每一步自己的规则照样生效，包括审批，计划会把它们列出来。它从不编造取值：只有当一步所需的每个参数都已经能从目标或被修改的对象得知时，才会提出这一步。如果在 `--depth` 步（默认 3）之内找不到可行的序列，它会说明是哪条规则挡住了目标、为什么没有动作能改变这条规则读取的值。如果提问用户的角色根本无权执行该动作，计划会说明哪些角色可以。

计划只是建议，里面的任何一步都还没有发生；有人去执行时，每一步都是一个普通动作，照样经过全部检查。

## 溯因（why）

`why` 把一个对象，或者它的某个属性、关系、机制，追溯到使它成为现在这样的那些已记录的动作：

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

每一条都是一行审计记录：谁、什么时候、通过哪个动作、触发了哪些规则、（对审批通过的请求）谁批准的，以及确切的改动和被替换掉的旧值。对机制，`why` 还会给出它的公式，以及它此刻由哪些输入计算而来：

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

机制自己没有历史（没有东西会设置它），所以它的 `history` 为空，要顺着它的输入往下追。读权限照常生效：隐藏的对象查不到；问一个你无权读取的值会被拒绝；改动里的脱敏值保持脱敏；机制的输入里你看不到的那些只计数（`hidden_inputs`），不列出。在数据库开始把改动记入审计日志之前（旧版本的 nano-onto）做的改动，以及绕过 nano-onto 做的改动，都没有历史条目。

## 重放：反事实历史

`replay` 在一个反事实世界里重新运行已记录的历史，再和实际发生的情况比较。有两种干预：

- **`--with FILE`**：换一个本体。*如果经理审批的门槛一直都是 2,000 呢？*
- **`--without SEQ`**：去掉某些事件。*如果 Bob 没有签那个请求呢？*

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

工作方式：

1. **倒带。** 取今天世界的一个影子副本，从最新的改动开始逐条撤销记录下来的改动，退回到窗口起点；在窗口之前创建的审批请求也恢复成当时的状态。
2. **重跑。** 每一条记录下来的 `execute`、`approve` 和 `reject` 都按顺序重新尝试一遍：同一个人、同样的参数、同一天（所以规则里的 `today()` 和当时含义相同）。dry run 不重跑，它们本来就没改任何东西。
3. **跟踪。** 两个世界里的对象互相对应：如果某张订单在反事实里根本没被创建，之后引用它的动作在那里会失败；如果它得到了不同的 id，之后的引用会被换算过去。
4. **比较。** 结果不同的事件标上 `*`，最终状态不同的对象逐一列出。

默认窗口从最后一次迁移之后开始；`--since SEQ` 可以从任意一行审计记录之后开始。数据库保存了之前每个本体的版本戳，但没有保存其内容，所以跨过迁移的窗口会把其中所有事件都放在同一个本体下重放（你传入的那个，或者当前的），这时 `replay` 会打印一条提示：迁移之前的差异可能来自那次 schema 变更，而不是你的干预。对于无法还原的窗口，replay 会拒绝执行：窗口内加载过种子数据，或者有已执行的记录写于开始记录改动之前。`--all` 列出全部事件，`--json` 输出完整报告。

## 因果图

`nano-onto causal` 把整个模型打印成一张图：

| 边 | 从 → 到 | 含义 |
|---|---|---|
| sets | 动作 → 值 | 某个效果会写这个属性或关系 |
| feeds | 值 → 机制 | 机制由它计算而来 |
| read by | 值 → 规则 | 规则的条件读取它（后果规则标为 `after the action`） |
| gates | 规则 → 动作 | 规则可以拒绝、警告或要求审批该动作 |

值包括参数（`submit_purchase_order(amount)`）和调用者（`who is asking`）。这张图由本体构建，并用审计日志核对：`sets` 边带着它实际被执行过的次数，`never executed` 列出从来没人运行过的动作，**drift** 列出没有任何已记录动作却发生了变化的值——说明有东西绕过 nano-onto 直接写了数据库。控制台里只有审计角色能看到 drift。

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

`--format mermaid` 和 `--format dot` 用来画图（GitHub 会直接渲染 Markdown 里的 Mermaid），`--format json` 返回节点和边。下面就是采购示例的模型，即 `nano-onto causal --format mermaid` 的输出：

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

从左往右读一条路径，回答的是*这会影响到什么*：拉黑供应商会写 `Supplier.blacklisted`，`no_blacklisted_supplier` 读取它，它又可以拒绝 `submit_purchase_order`。从右往左读，就是 `plan` 在做的事。

## 原理：影子世界

上面每个问题，都是让真正的引擎在一个**影子世界**上运行来回答的。影子世界是数据库之上的一层写时复制：读操作落到数据库，写入、关系、审批请求、审计记录和计数器都留在这一层，用完连同这一层一起丢掉。影子可以嵌套（计划的每一步都在影子的影子里运行），支持带回滚的事务，在 SQLite、PostgreSQL、DuckDB 和已有表上都能用。

因为运行的就是引擎本身，模拟所强制执行的和真实动作完全一样（角色、参数类型、规则、审批、效果、约束）；明天新加一条规则，明天的模拟就会把它算进去，因果层一行代码都不用改。

## 在 Python 里使用

```python
from nano_onto import Actor, Engine, Ontology, Store
from nano_onto.causal import graph, mermaid, plan, replay, why

engine = Engine(Ontology.load("examples/procurement/ontology.yaml"), Store("shop.db"))
alice = Actor("alice", "employee")

engine.explain("submit_purchase_order", {"title": "Routers", "amount": 70000, "supplier": "S-001"}, alice).impact
plan(engine, "submit_purchase_order", {"title": "Chips", "amount": 4800, "supplier": "S-003"}, alice)
why(engine, "Supplier", "S-002", "blacklisted", actor=Actor("carol", "cfo"))
replay(engine, Ontology.load("stricter.yaml"), since=0)       # 或 replay(engine, without={15})
print(mermaid(graph(engine)))

sandbox = engine.fork()      # 整个引擎跑在影子世界上：随便试，什么都不会写入
sandbox.execute("blacklist_supplier", {"supplier": "S-001"}, Actor("carol", "cfo"))
```

## 它不是什么

- **它不是因果发现。** 这张图是你的本体声明的那张，并用记录下来的事实核对过。它不从数据里推断原因，对本体之外的影响（比如被拉黑的供应商涨价）一无所知。
- **重放重跑的是决定，不是人。** 每一次记录下来的尝试都按原样重复。现实中，今天被拒的人明天可能会换个小一点的金额再试；replay 无从得知。
- **计划有边界。** 搜索是广度优先的，最多 `--depth` 步、200 个模拟世界，而且只提出参数已知的步骤。
- **机制要花读取的代价。** 每次读取需要它们时，都在 Python 里现算一遍。在 nano-onto 面向的规模上这没问题（见[架构](./architecture_cn.md#需要知道的限制)），这也是"永不过期"的代价。

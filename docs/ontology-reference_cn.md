[English](./ontology-reference.md) | **简体中文**

# 本体参考

一个本体就是一个 YAML 文件。本页列出其中可以写的所有内容。两个完整示例是 [`examples/procurement/ontology.yaml`](../examples/procurement/ontology.yaml)（角色、审批、读权限）和 [`examples/erp_readthrough/ontology.yaml`](../examples/erp_readthrough/ontology.yaml)（已有表、Webhook）。

文件在加载时会被严格检查（`nano-onto validate`）：未知的键、未知的角色、引用不存在的属性或关系、效果漏填必填属性、值的类型不对，都会报错。唯一被忽略的是以 `x-` 开头的键，你可以在任何地方用它们写自己的注解。

- [顶层结构](#顶层结构)
- [角色](#角色)
- [对象类型](#对象类型)
- [关系类型](#关系类型)
- [动作类型](#动作类型)：[参数](#参数) · [规则](#规则) · [效果](#效果)
- [因果机制](#因果机制)
- [表达式](#表达式)
- [读权限](#读权限)
- [直读已有表（read-through）](#直读已有表read-through)
- [Webhook](#webhook)
- [修改本体](#修改本体)

## 顶层结构

```yaml
name: procurement        # used in the MCP server name, the audit log and the version stamp
version: 0.1.0           # bump it when you change the file
description: ...         # optional
roles: {...}
object_types: {...}
link_types: {...}
action_types: {...}
causal: {...}            # optional: computed values, see Causal mechanisms
webhooks: {...}          # optional
```

## 角色

```yaml
roles:
  employee:     {label: Employee}
  dept_manager: {label: Department manager, description: ...}
  cfo:          {label: CFO}
```

如果声明了角色，那么角色不在列表里的操作人在任何地方都会被拒绝。角色是扁平的：没有继承关系，所以要把每个可以执行某个动作的角色都列出来。

## 对象类型

```yaml
object_types:
  PurchaseOrder:
    label: Purchase order
    description: ...
    primary_key: po_id          # defaults to the first property
    id_prefix: PO-              # generated ids look like PO-0001; integer keys get the next free number
    properties:
      po_id:     {type: string, required: true}
      title:     {type: string, required: true, label: Title}
      amount:    {type: number, required: true}
      status:    {type: string, enum: [approved, paid, cancelled], default: approved}
      requester: string         # shorthand for {type: string}
```

| 属性的键 | 含义 |
|---|---|
| `type` | `string`、`number`、`integer`、`boolean` 或 `date`（ISO `YYYY-MM-DD`）。默认为 `string`。 |
| `required` | 创建对象时必须有值；之后也不能被设为 null。 |
| `enum` | 允许的取值。 |
| `default` | 创建对象时没有给值，就用它。 |
| `label`、`description` | 在 `onto_describe` 和导出的 Skill 里展示给 agent。 |
| `readable_by` | 可以读取这个属性的角色；见[读权限](#读权限)。 |
| `renamed_from` | 这个属性之前的名字；见[修改本体](#修改本体)。 |

除了上面示例里的键，对象类型还可以有：`readable_by` 和 `visible_when`（见[读权限](#读权限)）、`source`（见[直读已有表](#直读已有表read-through)），以及 `renamed_from`。

值在写入时会做类型转换：`"8000"` 变成 `8000`，`"true"` / `"yes"` 变成 `True`。数值必须是有限值；整数按精确值解析。

## 关系类型

```yaml
link_types:
  supplier:
    from: PurchaseOrder
    to: Supplier
    cardinality: many_to_one     # default; also one_to_one, one_to_many, many_to_many
    label: Supplier
```

在表达式里，从 `from` 一侧用关系名沿关系读取：`params.po.supplier.rating`。写入关系时会强制检查基数：新建一条 `many_to_one` 关系会替换同一个对象原有的那条；`one_to_one` / `one_to_many` 还会解除目标对象原有的关联。关系不能与它的 `from` 类型中的某个属性同名。

## 动作类型

```yaml
action_types:
  submit_purchase_order:
    label: Submit a purchase order
    description: Create a purchase order. Larger amounts are held for approval first.
    allowed_roles: [employee, dept_manager, cfo]     # omit to allow every role; [] allows nobody
    parameters: {...}
    rules: [...]
    effects: [...]
```

动作名会成为 MCP tool 的名字，所以必须匹配 `[A-Za-z_][A-Za-z0-9_-]*`，并且不能以 `onto_` 开头。

### 参数

```yaml
parameters:
  title:    {type: string, description: What is being bought}
  amount:   {type: number}
  supplier: {type: object_ref, object_type: Supplier}
  note:     {type: string, required: false}
  quantity: {type: integer, default: 1}
  po:       PurchaseOrder            # shorthand for an object_ref
```

参数默认都是必填的，除非它有 `default` 或写明了 `required: false`。显式传入 `null` 或空字符串表示"没有提供"，会取默认值。未知参数会被拒绝。

`object_ref` 以对象的 id 传入，在表达式里拿到的是对象本身。这个对象必须存在，**而且对操作人可见**；否则动作结果为 `invalid`，提示 "not found"。

### 规则

```yaml
rules:
  - id: no_blacklisted_supplier
    when: params.supplier.blacklisted
    then: deny
    message: Blacklisted suppliers cannot be used
  - id: cfo_over_50k
    when: params.amount > 50000
    then: {require_approval: cfo}
    message: Order exceeds 50,000
    source: {doc: procurement-policy.md, quote: "A single purchase above 50,000 requires approval by the CFO."}
  - id: warn_rating_c
    when: params.supplier.rating == 'C'
    then: warn
    message: This supplier is rated C; expect delivery risk
```

每条规则都会被判定；`when` 是一个基于 `params` 和 `actor` 的[表达式](#表达式)。

`when` 里读取 `after.` 的规则是**后果规则**：它针对效果执行之后的世界来判定，这个世界由引擎模拟出来，不写入任何东西。`after.params.<name>` 沿着参数进入那个世界，`after.<别名>` 读取动作创建的对象：

```yaml
  - id: supplier_exposure
    when: after.params.supplier.open_exposure > 75000   # a causal mechanism, after this order
    then: warn
    message: This order takes the supplier's open exposure above 75,000
```

后果规则和其他规则一样可以拒绝、警告或要求审批，并会在最后一个审批到达时重新判定。如果模拟的效果本身会失败，动作会直接是 `invalid`。详见[因果层](./causal_cn.md#后果规则after)。

| `then` | 规则触发时会怎样 |
|---|---|
| `deny` | 动作被**拒绝**。 |
| `{require_approval: <role>}` | 动作被挂起，直到有该角色的人批准；如果操作人本身就有这个角色，则不需要审批。 |
| `warn` | 返回提示信息，动作照常执行。 |

`message` 是 agent 和用户看到的内容。`source` 是格式自由的出处信息（通常是一份文档加一段原文引用），会随规则判定记录（trace）一起返回，这样拒绝时可以注明依据。

动作的结果：只要有 `deny` 触发 → `denied`；否则只要有未满足的 `require_approval` → `pending_approval`；否则执行效果 → `executed`。参数有误、效果执行失败、规则判定出错 → `invalid`，所有改动都会回滚。

### 效果

效果按顺序在同一个事务里执行。字符串值是表达式，其他值都是字面量（所以字符串字面量要在里面再加一层引号：`status: "'approved'"`）。

```yaml
effects:
  - create: PurchaseOrder        # the id is generated unless `set` provides the primary key
    as: po                       # name the new object for later effects
    set: {title: params.title, amount: params.amount, requester: actor.id, status: "'approved'"}
  - link: supplier               # both ends must exist
    from: po
    to: params.supplier
  - update: params.po            # an expression that resolves to an object
    set: {status: "'cancelled'"}
  - unlink: supplier
    from: params.po
    to: params.po.supplier
  - webhook: erp                 # see Webhooks
    event: purchase_order.created
    payload: {po_id: po.po_id, amount: params.amount}
```

`create` 必须给每个没有默认值的必填属性赋值；`update` 不能修改主键。这两点都在加载时检查。

## 因果机制

机制是由其他值计算出来的值：从不存储，不能直接设置，永远是最新的。在 `causal:` 下按对象类型声明：

```yaml
causal:
  Supplier:
    open_exposure:
      sum: amount                         # count: true | sum | min | max | avg: <property>
      over: supplier                      # the link to the objects it summarises
      where: "obj.status == 'approved'"   # optional filter; obj is the related object
      label: Open exposure
      readable_by: [dept_manager, cfo]
  Department:
    remaining: {expr: "obj.budget - obj.committed"}   # an expression over obj, the object itself
```

| 键 | 含义 |
|---|---|
| `count`、`sum`、`min`、`max`、`avg` | 对 `over` 另一端的对象做聚合。`count: true` 计数；其他几个写要聚合的属性（或机制）；`sum` 和 `avg` 需要数值。 |
| `expr` | 关于 `obj` 的[表达式](#表达式)，可以读属性、关系和其他机制。 |
| `over` | 要沿着走的关系类型（仅聚合）。 |
| `direction` | `in` 或 `out`；只有当 `over` 连接同一类型自身时才需要。 |
| `where` | 关于 `obj`（关系那一端的对象）的过滤条件（仅聚合）。 |
| `label`、`description` | 显示在 `onto_describe`、控制台和因果图里。 |
| `readable_by` | 可以读取这个值的角色。当机制汇总了某些角色无权读取的东西（被 `visible_when` 隐藏的行、脱敏属性、受限的类型或机制）时**必须**声明，这样一个计数就不会泄露被隐藏的内容。 |

机制像属性一样读取（`params.supplier.open_exposure`、`after.params.department.remaining`），出现在 `get` 和 `onto_get` 结果的 `derived` 下，在已有表上同样可用。加载时会检查：输入必须存在，不能和属性或关系重名，不能成环。它们有什么用、基于它们的命令有哪些：[因果层](./causal_cn.md)。

## 表达式

规则、`visible_when` 过滤条件和效果里的值，都用一种长得像 Python 的小表达式语言来写。它用 `ast` 解析、按白名单检查，然后解释执行；从不交给 `eval`，属性访问也只能触及本体里的数据。

| | |
|---|---|
| 名称 | `params.<name>`、`actor.id`、`actor.role`、效果别名（`po`）、[后果规则](#规则)里的 `after.*`，以及 `visible_when` 和机制里的 `obj` |
| 成员 | 属性、机制和指向单个对象的关系：`params.po.supplier.rating`；`.id` 是主键 |
| 运算符 | `and or not`、`== != < <= > >=`、`in`、`not in`、`+ - * / // %`、`x if cond else y` |
| 字面量 | 数字、字符串、`True False None`、列表 |
| 函数 | `today()`（ISO 日期；可用 `$NANO_ONTO_TODAY` 覆盖）、`len abs min max lower upper` |

值得注意的几点：

- **缺失的值是 `None`。** 与 `None` 做算术得到 `None`，与 `None` 做大小比较结果为假，所以没有供应商时 `params.po.supplier.rating > 3` 不会触发。如果缺失值应当触发规则，就要明确写出来：`params.po.supplier == None or params.po.supplier.rating > 3`。
- 日期是 ISO 字符串，所以直接比较就是正确的：`today() >= '2026-01-01'`。
- 指向同一个对象的两个引用相等：`params.keep == params.drop`。
- 指向多个对象的关系得到的是一个列表：用 `len(params.order.items)` 或 `x in ...`。
- 每个名称和成员都会在本体加载时检查，包括 `x['member']` 这种写法。

## 读权限

```yaml
object_types:
  Salary:
    readable_by: [cfo]                                                   # type level
  PurchaseOrder:
    visible_when: obj.requester == actor.id or actor.role != 'employee'  # row level
  Supplier:
    properties:
      bank_account: {type: string, readable_by: [cfo]}                   # property level
```

读权限作用于 agent 的每一次读取（`onto_query`、`onto_get`、`onto_describe`，以及给了 `--actor/--role` 的 CLI 命令）：

- 角色无权读取的类型不能被查询，也不会出现在 `onto_describe` 里。
- 被 `visible_when` 隐藏的行表现为不存在。`visible_when` 是一个基于 `obj` 和 `actor` 的[表达式](#表达式)；如果判定出错，这一行会被隐藏。
- 被隐藏的属性返回 `***`，并且不能用作过滤条件（等值过滤会泄露它的值）。
- 指向操作人看不到的对象的关系会被略去。
- **动作的参数遵循同样的规则：** 指向隐藏对象的 `object_ref` 返回 "not found"，和对象不存在时完全一样。

规则本身能读取所有属性：判定规则的是引擎，而不是读取者。操作人能看到自己的请求触发了哪些规则，所以一条基于脱敏属性的规则，每尝试一次就会泄露这一条事实。正因为如此，试运行也会记入审计日志。

在 Python 里，`engine.query(..., actor=None)` 和 `engine.get(..., actor=None)` 是受信任的、不受限制的视图。

## 直读已有表（read-through）

默认情况下，对象存放在 nano-onto 自己的表里。加上 `source` 后，对象类型就落在你已有的一张表上，关系则对应一个外键列或一张关联表。数据不会被复制：动作直接读写这些表，并且和审计记录在同一个事务里。

```yaml
object_types:
  Supplier:
    primary_key: supplier_id
    source:
      table: suppliers
      columns: {supplier_id: id, name: supplier_name}    # property -> column; same name if omitted
    properties:
      supplier_id:  {type: integer, required: true}
      name:         {type: string, required: true}
      credit_limit: {type: number}
      active:       {type: boolean, default: true}

link_types:
  supplier:
    from: PurchaseOrder
    to: Supplier
    source: {column: supplier_id}                         # foreign-key column on PurchaseOrder's table
  tags:
    from: PurchaseOrder
    to: Tag
    cardinality: many_to_many
    source: {table: po_tags, from_column: po_no, to_column: tag}    # join table
```

打开存储时要传入本体，这样它才知道映射关系——CLI 会替你做这一步：

```python
from nano_onto import Engine, Ontology, open_store
onto = Ontology.load("ontology.yaml")
engine = Engine(onto, open_store("postgresql://user:pass@host/erp", onto))
```

- `--db` / `open_store` 接受 SQLite 文件、`postgresql://...`（`pip install 'nano-onto[postgres]'`）或 `duckdb://file.duckdb`（`pip install 'nano-onto[duckdb]'`）。
- 只读取映射了的列；更新时只写发生了变化的列；未映射的列永远不会被动到。
- 列值会被转换为声明的属性类型（`1` → `True`，`DATE` → `"2026-03-01"`，`NUMERIC` → 数值）。无法转换的值会报一个明确指出列名的错误。
- 数据库自身的约束照常生效。`CHECK`、`NOT NULL` 或外键约束失败，会让整个动作回滚，并以 `invalid` 记入审计日志。
- 表或列缺失会在打开存储时就报错，而不是在动作执行到一半时。
- 映射到已有表的类型和未映射的类型可以随意混用。nano-onto 自己的簿记表（`onto_objects`、`onto_links`、`onto_approvals`、`onto_audit`、`onto_outbox` 等）建在同一个数据库里，都以 `onto_` 为前缀。

限制：只支持单列主键；表名和列名必须是普通标识符（不能是保留字）；`NOT NULL` 的外键列不能靠 `create` 之后单独的 `link` 效果来填充。

运行 `python examples/erp_readthrough/demo.py`，可以看到它在一个已有数据库上的运行效果。

## Webhook

```yaml
webhooks:
  erp:
    url: ${ERP_HOOK_URL}                      # or a literal https://... URL
    headers: {Authorization: "Bearer ${ERP_TOKEN}"}
    secret_env: ERP_HOOK_SECRET               # optional: HMAC-SHA256 signature of the body
    max_attempts: 6                           # default 6
    timeout: 10                               # seconds, default 10

action_types:
  submit_purchase_order:
    effects:
      # ... create / link ...
      - webhook: erp
        event: purchase_order.created
        payload: {po_id: po.po_id, amount: params.amount}
```

`${VAR}` 在投递时才从环境变量中替换，这样地址和密钥都不必写进 YAML。

投递记录**在动作的事务里**写入一张 outbox 表：当且仅当动作提交时它才存在，被拒绝、待审批或已回滚的动作都不会产生投递。之后按如下格式发送：

```
POST <url>
Content-Type: application/json
X-Nano-Onto-Event: purchase_order.created
X-Nano-Onto-Delivery: EVT-3AB5EA5DACA9                 # de-duplicate on this
X-Nano-Onto-Signature: sha256=<hmac of the body>      # if secret_env is set

{"id": "EVT-...", "event": "...", "action": "submit_purchase_order",
 "actor": {"id": "alice", "role": "employee"}, "ontology": "procurement@0.1.0",
 "payload": {"po_id": "PO-0003", "amount": 8000}}
```

收到非 2xx 响应（包括重定向：重定向不会被跟随）或遇到网络错误时，会按指数退避重试——30 秒、1 分钟、2 分钟……间隔最长 1 小时——尝试 `max_attempts` 次后标记为 `dead`。MCP server 在后台投递；`nano-onto run` 只尝试一次；`nano-onto deliver [--watch 30]` 把队列清空；`nano-onto outbox [--status dead] [--retry ID]` 用来查看队列。投递保证至少一次（at-least-once）。每次尝试都记在审计日志里，错误信息中的密钥会被抹掉。

## 修改本体

数据库上盖着它所遵循的本体的戳（名称、版本、内容指纹和一份完整副本）。本体文件一旦改变，除 `validate` 和 `migrate` 之外的所有命令都会拒绝执行；已经在运行的 server 也一样，在另一个进程迁移数据库的那一刻就会停下来。

```bash
nano-onto migrate --dry-run     # the schema diff, and what will happen to stored data
nano-onto migrate --by carol    # apply it in one transaction; recorded in history and the audit log
nano-onto history               # every ontology this database has followed
```

迁移会对已存数据做什么：

| 改动 | 结果 |
|---|---|
| 规则、提示信息、标签或角色的改动 | 记录下来；数据不变。待审批的请求会保留，因为审批时会重新判定规则。 |
| 新增属性 | 用它的 `default` 回填。必填但没有默认值 → **问题**。 |
| 删除属性 | 从已存对象中删掉。 |
| 属性的类型或 enum 改变 | 每个已存的值都重新转换；无法转换的值 → **问题**。 |
| 属性、类型或关系改名 | 在新名字上声明 `renamed_from: <old name>`，数据会跟过去。 |
| 删除类型或关系 | 如果已有数据则为**问题**，除非用 `--drop-removed` 把这些数据删掉。 |
| 基数收紧 | 如果现有关系违反新的基数则为**问题**。 |
| 待审批的请求 | 如果对应的动作已被删除、参数已不再符合、申请人的角色已不能执行这个动作，或者它等待的角色已不存在，就会被关闭为 `stale`。 |

只要有任何问题，就**什么都不**应用。映射到已有表的类型永远不会被重写——那些数据不归 nano-onto 迁移。`x-` 注解不算改动。

[English](./cli-reference.md) | **简体中文**

# CLI 参考

```
nano-onto <command> [--schema FILE] [--db DATABASE] [--json] ...
```

`--schema` 默认取 `$NANO_ONTO_SCHEMA`，没有则用 `ontology.yaml`。`--db` 默认取 `$NANO_ONTO_DB`，没有则用 `nano_onto.db`；它可以是 SQLite 文件、`postgresql://user:pass@host/db` 或 `duckdb://file.duckdb`。`--actor` 和 `--role` 默认取 `$NANO_ONTO_ACTOR` 和 `$NANO_ONTO_ROLE`。`--json` 输出机器可读的结果。

## 命令

| 命令 | 作用 |
|---|---|
| `validate` | 检查本体文件，不需要数据库。 |
| `init [--seed FILE]` | 建库，给数据库盖上本体的版本戳，可选导入种子数据（`{"objects": {Type: [...]}, "links": [{type, from, to}]}`）。 |
| `describe [--actor A --role R]` | 列出类型、属性、关系、角色和动作。 |
| `query TYPE [--where k=v ...] [--where-json JSON] [--limit N] [--after PK] [--actor A --role R]` | 返回一页对象，按主键排序；可以用等值过滤（`--where`）或运算符过滤（`--where-json '{"amount": {"gt": 50000}}'`）。输出是 `{objects, truncated, next}`；把 `next` 作为 `--after` 传入即可取下一页。 |
| `get TYPE ID [--actor A --role R]` | 一个对象及其关系和派生值。 |
| `explain ACTION -p k=v ... --actor A --role R` | 试运行一个动作，打印规则追踪及其对派生值的影响。 |
| `run ACTION -p k=v ... --actor A --role R` | 执行一个动作。也可以用 `--params-json '{...}'` 代替 `-p`。 |
| `plan ACTION -p k=v ... --actor A --role R [--depth N]` | 如果动作会被拒，找出最短的一串合规动作（由你或其他角色执行），执行完之后它就能通过。只做模拟，不改任何东西。见[因果层](./causal_cn.md#计划plan)。 |
| `why TYPE ID [MEMBER] [--actor A --role R]` | 一个对象，或它的某个属性、关系、派生值的每一次已记录改动：谁、通过哪个动作、触发了哪些规则、谁批准的、之前的值。对派生值还给出公式和输入。 |
| `replay [--with FILE] [--without SEQ ...] [--since SEQ] [--all]` | 换一个本体，或去掉某些审计记录，重跑已记录的历史，列出哪些事情的结果会不同。除非用 `--since` 指定，窗口从最后一次迁移之后开始。 |
| `causal [--format text\|mermaid\|dot\|json]` | 因果图：每个动作设置什么、什么输入每个派生值、每条规则读取和把关什么、各自实际被执行过多少次，以及绕过 nano-onto 发生变化的值。 |
| `pending [--role R]` | 仍在等待的审批请求（可按角色筛选）。 |
| `request ID` | 一条审批请求及其状态。 |
| `approve ID --actor A --role R [--note TEXT]` | 记录一次批准；如果是最后一个需要的批准，就执行这个动作。 |
| `reject ID --actor A --role R [--note TEXT]` | 把请求关闭为已驳回。 |
| `audit [--limit N] [--verbose]` | 审计日志，每次尝试一行；`--verbose` / `--json` 会附上参数和提示信息。 |
| `audit --verify [--expect-head HASH]` | 校验审计日志的哈希链并打印链头。如果有记录被改动、调换顺序或删除，或者 `HASH`（之前记下的链头）已不在链中，退出码为 1。 |
| `migrate [--dry-run] [--drop-removed] [--by NAME]` | 审阅并应用改动后的本体。 |
| `history` | 这个数据库遵循过的每一个本体版本。 |
| `deliver [--watch SECONDS]` | 发送已到期的 Webhook。 |
| `outbox [--status pending\|delivered\|dead] [--retry ID]` | 列出 Webhook 投递记录；把一条 dead 的投递重新排队。 |
| `serve-mcp --actor A --role R` | 通过标准输入输出提供 MCP server，操作人固定。 |
| `serve-http --tokens FILE [--host H] [--port P] [--allow-origin O]` | 通过 HTTP 提供 MCP server；每个 bearer token 对应一个操作人。 |
| `console (--tokens FILE \| --demo USER:ROLE ...) [--auditor ROLE] [--host H] [--port P]` | 给人用的 Web 控制台。用 `--tokens` 时每个 bearer token 对应一个用户；`--demo` 用户免登录，只能在本机使用。`--auditor` 指定的角色可以查看完整审计日志。 |
| `token --tokens FILE --actor A [--role R] [--revoke]` | 签发 token（只显示一次），或撤销某个操作人的全部 token。`serve-http` 和 `console` 都用它。 |
| `export-skill [--out DIR]` | 为支持 Skills 的 agent 生成 `SKILL.md`。 |

## 以某人的身份读取

`describe`、`query` 和 `get` 不带 `--actor/--role` 时显示全部内容，这是运维人员的视角。带上这两个参数时，只显示该操作人能看到的内容——看不到的行不出现，看不到的属性显示为 `***`。

## 查询过滤

等值过滤沿用原来的写法，例如 `--where status=approved`。
比较和集合条件用 `--where-json`。

```bash
nano-onto query PurchaseOrder --where-json '{"amount":{"gte":10000,"lt":50000},"status":{"in":["approved","paid"]}}'
```

运算符有 `eq`、`ne`、`gt`、`gte`、`lt`、`lte` 和 `in`。
同一属性上的多个条件、不同属性之间的条件，都按 AND 组合。
操作数会像等值过滤一样，转换成属性声明的类型。
`in` 的操作数必须是列表；空列表不匹配任何行。
number、integer、string 和 date 属性可以做大小比较。
存储值为 null 时，大小比较一律不成立；要显式匹配 null，用 `eq: null`、`ne: null`，
或在 `in` 列表里放入 null。
不允许和 null 操作数做大小比较，也不允许对 boolean 做大小比较。

同一个属性如果同时出现在 `--where` 和 `--where-json` 里，以 `--where` 为准。
看不到的属性不能用于任何运算符，看不到的行会被略去。
limit 在检查完条件和行可见性之后才生效。目前比较和集合条件是在精确的 SQL 过滤之后，
由引擎执行的。

## 退出码

| 退出码 | 含义 |
|---|---|
| 0 | 命令成功。对 `run` / `approve` 来说：动作已 `executed` 或处于 `pending_approval`；对 `reject` 来说：已驳回。 |
| 1 | 未找到（`get`、`request`）、本体无效、迁移有问题，或审计日志没通过 `--verify`。 |
| 2 | 动作被 `denied` 或 `invalid`、审批被拒绝、数据库遵循的是另一个本体，或数据库出错。 |

## 环境变量

| 变量 | 用途 |
|---|---|
| `NANO_ONTO_SCHEMA`、`NANO_ONTO_DB` | `--schema` 和 `--db` 的默认值 |
| `NANO_ONTO_ACTOR`、`NANO_ONTO_ROLE` | `--actor` 和 `--role` 的默认值 |
| `NANO_ONTO_TODAY` | 覆盖表达式里的 `today()`（用于测试、重放） |
| Webhook 的 `url`、`headers` 或 `secret_env` 里的 `${ANY_NAME}` | 在投递 Webhook 时解析 |

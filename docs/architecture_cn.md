[English](./architecture.md) | **简体中文**

# 架构

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/architecture-dark.svg">
    <img src="../images/architecture-light.svg" alt="nano-onto 架构" width="900">
  </picture>
</p>

nano-onto 是一个引擎，前面挂着几种很薄的接入方式。本体文件描述有什么、能做什么；引擎负责强制执行；一个 SQL 存储保存数据、审批请求和审计日志。

## 一个动作到底做了什么

`Engine.execute(action, params, actor)` 在**一个串行事务**里依次执行：

1. **版本检查。** 数据库遵循的本体必须和这个进程持有的本体一致，否则抛出 `VersionError`。
2. **角色检查。** 操作人的角色必须已声明；如果动作设了 `allowed_roles`，角色还必须在其中。否则 → `denied`。
3. **参数。** 拒绝未知参数，把值转换成声明的类型，并解析对象引用——只能解析到操作人看得到的对象。否则 → `invalid`。
4. **规则。** 基于 `params` 和 `actor` 判定每条规则。有任何 `deny` → `denied`。否则只要有操作人不具备的 `require_approval` 角色 → `pending_approval`：存下一条审批请求，其他什么都不改。如果动作带有[后果规则](./causal_cn.md#后果规则after)（`after.*`），会先在影子世界里模拟它的效果，再基于模拟结果判定这些规则；这次模拟也会得出动作对派生值的 *impact*。
5. **效果。** 既没有 deny 也没有待审批时，按顺序执行效果。任何失败——对象不存在、值不合类型、数据库约束——都会整体回滚 → `invalid`。
6. **审计。** 写一条记录：谁、哪个动作、结果、参数和提示信息，以及当时的本体版本。它和效果一起提交，所以执行了的动作一定有审计记录；回滚的动作会在回滚之后立即写入它的记录。

`explain` 走的是同一条路径，只是 `dry_run=True`：不执行效果，不生成审批请求，但仍然写一条审计记录。如果本体声明了机制，试运行总会模拟效果，以便报告它们的 impact。

**审批。** `approve(request, approver)` 会检查：请求仍处于待审批状态，审批人的角色是它还在等待的角色之一，审批人不是申请人本人。然后记录这次批准；如果还有角色没签，就到此为止。最后一个批准到达时，它*以原申请人的身份*、按当前数据重新执行第 2–6 步，并把已有的批准计算在内。之后请求会变成 `executed`、`denied`，或者因为新出现了需要的角色而继续等待；如果动作已经根本无法执行，则变成 `failed`。临时性的数据库错误不会改变任何东西，可以重试。

**读取。** `query` 和 `get` 会按给定的操作人应用 `readable_by` 和 `visible_when`；`actor=None` 是引擎自身和运维人员使用的受信任视角。

## 保证什么

- 任何改数据的路径上，规则都由代码检查。不存在不判定规则就执行动作效果的 tool、命令或 API。
- 规则看到的状态就是效果修改的状态：写操作是串行的（SQLite 上用 `BEGIN IMMEDIATE`，PostgreSQL 上用 advisory lock）。
- 一个动作要么完整发生，要么完全不发生，两种情况都会进审计日志。
- 申请人永远不能批准自己的请求；请求没在等待的角色来批准，会被拒绝；这两种被拒的尝试都会记入审计。
- 一条 Webhook 投递当且仅当它的动作已提交时才存在。
- 改动后的本体在迁移之前不会生效，迁移之后旧本体也不会再生效。
- 模拟（试运行、后果规则、`plan`、`replay`、`Engine.fork()`）不会改动数据库里的任何东西（试运行只会加一行它自己的审计记录）：它们在一个用完即弃的写时复制影子世界上运行同一个引擎。

## 不保证什么

- **身份由外部给定，不做验证。** nano-onto 相信启动 stdio server 的人、HTTP token 的持有者或 CLI 的调用者所声明的操作人身份。请在它前面完成用户认证。
- **操作人能看到规则的判定结果。** 一条针对脱敏属性的规则，每次尝试会透露一个事实（这次尝试会被审计）。不要把秘密放在用户能反复试探的比较条件后面。
- **审计日志能发现篡改，但防不住篡改。** 每条记录都和前一条用哈希串成链，所以 `nano-onto audit --verify` 能发现被改动、调换顺序或删除的记录。但有数据库写权限的人仍然可以把整条链一致地重建一遍；要发现这种情况，请把 `--verify` 打印的链头哈希记到对方够不着的地方（另一个系统、一张工单、每晚的 Webhook），之后再运行 `--verify --expect-head <hash>`。
- **制度上的漏洞要你自己补。** nano-onto 执行的是你写下的规则。如果没有规则禁止把一笔大采购拆成十笔小的，那就是允许的。

## 模块

| 模块 | 行数 | 职责 |
|---|---:|---|
| `schema.py` | ~910 | YAML → dataclass，严格的加载期校验，类型转换 |
| `expr.py` | ~260 | 表达式语言：`ast` 解析、白名单、解释器 |
| `engine.py` | ~670 | 动作、审批、读权限、版本检查 |
| `store.py` | ~420 | 可移植的 SQL 存储：对象、关系、审批、哈希链审计、outbox、版本戳 |
| `mcp_server.py` | ~280 | MCP tool 与 stdio 传输 |
| `compile.py` | ~150 | tool 描述、JSON Schema、`SKILL.md` |
| `cli.py` | ~470 | `nano-onto` 命令 |
| `causal.py` *（可选）* | ~880 | 机制、影子世界、impact、计划、溯因、重放、因果图 |
| `tables.py` *（可选）* | ~190 | 直读已有表 |
| `migrate.py` *（可选）* | ~230 | 本体差异比较与数据迁移 |
| `webhooks.py` *（可选）* | ~165 | outbox 投递、重试、签名 |
| `http_server.py` *（可选）* | ~150 | 带 bearer token 的 HTTP MCP |
| `console.py` + `console.html` *（可选）* | ~190 + 一个页面 | Web 控制台：一组小的 JSON API 加一个静态页面 |

`bash core_lines.sh` 会打印准确的行数。可选模块只在用到时才导入。

## 存储

nano-onto 自己的表都以 `onto_` 为前缀，所以可以和你的表放在同一个数据库里：

| 表 | 保存的内容 |
|---|---|
| `onto_objects` | 未映射类型的对象，以 `(type, pk)` 为键、属性存为 JSON |
| `onto_links` | 未映射关系类型的关系，`(link, from_pk, to_pk)` |
| `onto_approvals` | 审批请求：动作、参数、申请人、需要的和已有的批准、状态 |
| `onto_audit` | 审计日志，每条记录都和前一条用哈希串成链 |
| `onto_outbox` | Webhook 投递及其重试状态 |
| `onto_meta`、`onto_history` | 本体版本戳，以及数据库遵循过的每一个版本 |
| `onto_counters` | id 和序号计数器 |

同一套代码能跑在 SQLite、PostgreSQL 和 DuckDB 上，因为它只用可移植的 SQL；测试会在三种数据库上把每个场景都跑一遍。

## 需要知道的限制

- **写并发。** PostgreSQL 上每个数据库同一时刻只执行一个动作（advisory lock），SQLite 同一时刻一个写入者，DuckDB 只允许单进程。适合 agent 的负载，不适合高吞吐的 OLTP 场景。
- **行级过滤在 Python 里执行。** `visible_when` 是在取出某类型的行之后判定的，没有下推到 SQL。映射到已有表的等值过滤*会*下推。
- **直读已有表**要求单列主键；表名和列名必须是标识符（`order` 这样的 SQL 关键字也可以，会被加上引号）。
- **HTTP 传输**使用静态 bearer token，没有事件流：不支持 OAuth，也没有服务端主动消息。
- **查询就是过滤，一次一页。** `where` 接受等值和运算符映射（`eq`、`ne`、`gt`、`gte`、`lt`、`lte`、`in`），之间按 AND 组合；没有连接、分组或聚合语言，做分析请直接用你的数据库。等值过滤在 SQL 里执行；运算符过滤和行级过滤在 Python 里执行。触到 `limit` 的那一页会返回 `truncated: true`，`next` 是本页最后一个主键；把它作为 `after` 传入即可取下一页。操作人看不到的行、没通过过滤的行，都在应用 limit 之前就被略去。

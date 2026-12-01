[English](./agents.md) | **简体中文**

# 接入 agent

nano-onto 有四种方式接入 agent。它们共用同一个引擎，所以规则、审批、读权限和审计日志完全一样；区别在于**由谁决定操作人**。

| 接入方式 | 由谁决定操作人 | 适用场景 |
|---|---|---|
| [通过 stdio 使用 MCP](#通过-stdio-使用-mcp) | 启动 server 的人 | 单个用户，本地客户端（Claude Desktop、Claude Code、Cursor、nanobot） |
| [通过 HTTP 使用 MCP](#通过-http-使用-mcp) | 每个请求携带的 bearer token | 多个用户，共用一个 server |
| [Skill](#skill) | agent 自己，通过传入 `--actor/--role` | 在没有 MCP 的环境里使用可信的 agent |
| [Python](#python) | 你的代码 | 你在自己写 agent |

前两种方式下，模型无法选择自己的身份——这正是关键：能自己挑角色的 agent，就能挑 `cfo`。

人通过 [Web 控制台](./console_cn.md) 使用同一个引擎：审批人在那里处理审批请求，任何人都能看到 agent 以自己的名义做了什么。

## agent 看到的 tool

本体里的每个动作是一个 tool。它的描述列出这个动作允许的角色，以及每条规则和对应的提示信息；它的输入 schema 由参数生成。除此之外还有：

| Tool | 作用 |
|---|---|
| `onto_describe` | 对象类型、属性、关系、角色和动作，按当前操作人能看到的样子返回 |
| `onto_query` | 一页对象，支持精确值或运算符过滤（`eq`、`ne`、`gt`、`gte`、`lt`、`lte`、`in`），并应用读权限。结果是 `{objects, truncated, next}`；如果 `truncated` 为 true，把 `after` 设为 `next` 再调用一次 |
| `onto_get` | 一个对象及其出向关系和派生值 |
| `onto_explain` | 试运行一个动作：返回结果、规则判定轨迹及其对派生值的影响，不改任何数据 |
| `onto_plan` | 针对被拒的动作：找出最短的一串合规动作（由当前操作人或其他角色执行），执行完之后它就能通过。只做模拟，不改任何数据 |
| `onto_why` | 一个对象，或它的某个属性、关系、派生值是怎么变成现在这样的：每一次已记录的改动、谁做的、通过哪个动作、触发了哪些规则、谁批准的 |
| `onto_request_status` | 被挂起的动作执行了没有？（`pending` / `executed` / `denied` / `rejected` / `failed` / `stale`） |
| `onto_pending_approvals` | 等待当前操作人所属角色处理的审批请求 |
| `onto_approve`、`onto_reject` | 批准或驳回一条审批请求（永远不能是自己提的） |

每个动作的结果都带一个 `status`：`executed`、`pending_approval`、`denied` 或 `invalid`。tool 描述会要求模型如实报告它；尤其是 `pending_approval`，它意味着变更**还没有**发生。动作被 `denied` 时，`onto_plan` 会给模型一条合规的路，而不是让它换着花样重试；计划会标出哪些步骤需要别人来做，这样模型就能告诉用户该去找谁。见[因果层](./causal_cn.md)。

## 通过 stdio 使用 MCP

```bash
nano-onto serve-mcp --schema /abs/path/ontology.yaml --db /abs/path/shop.db --actor alice --role employee
```

这是一个零依赖的 MCP server（基于 stdin/stdout 的 JSON-RPC 2.0，支持的协议版本从 2024-11-05 到 2025-11-25），并用官方 MCP Python SDK 的客户端做过测试。

**Claude Desktop**——写在 `claude_desktop_config.json` 里：

```json
{
  "mcpServers": {
    "procurement": {
      "command": "nano-onto",
      "args": ["serve-mcp", "--schema", "/abs/path/ontology.yaml", "--db", "/abs/path/shop.db",
               "--actor", "alice", "--role", "employee"]
    }
  }
}
```

**Cursor**——把同样的对象写进 `.cursor/mcp.json`。

**Claude Code**：

```bash
claude mcp add procurement -- nano-onto serve-mcp --schema /abs/path/ontology.yaml --db /abs/path/shop.db --actor alice --role employee
```

**nanobot 和其他 MCP 客户端**——在客户端登记 MCP server 的地方，填入同样的命令和参数。

请使用绝对路径：客户端会在它自己的工作目录下启动 server。如果 `nano-onto` 装在虚拟环境里，`command` 要写它可执行文件的完整路径。

## 通过 HTTP 使用 MCP

一个进程服务多个用户；每个请求携带一个 bearer token，由 token 决定谁在操作。

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once
nano-onto token --tokens tokens.yaml --actor carol --role cfo
nano-onto serve-http --schema ontology.yaml --db shop.db --tokens tokens.yaml --port 8765
```

```bash
curl -s http://127.0.0.1:8765/mcp \
  -H "Authorization: Bearer nonto_..." -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"onto_query","arguments":{"type":"PurchaseOrder"}}}'
```

**Claude Code**：

```bash
claude mcp add --transport http procurement http://127.0.0.1:8765/mcp --header "Authorization: Bearer nonto_..."
```

使用 MCP Python SDK：

```python
from mcp import ClientSession
from mcp.client.streamable_http import create_mcp_http_client, streamable_http_client

async with create_mcp_http_client(headers={"Authorization": f"Bearer {token}"}) as http:
    async with streamable_http_client("http://127.0.0.1:8765/mcp", http_client=http) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool("submit_purchase_order", {"title": "servers", "amount": 60000, "supplier": "S-002"})
```

需要知道的几点：

- 这里实现的是 MCP Streamable HTTP 传输中请求/响应的那一半：每个 `POST /mcp` 携带一条 JSON-RPC 消息，得到一条 JSON 回复（通知返回 `202`）。没有 server-sent events 流；`GET /mcp` 返回 405，这是规范允许的。
- `tokens.yaml` 只存 SHA-256 哈希。`nano-onto token --tokens tokens.yaml --actor alice --revoke` 会删除某个用户的 token，正在运行的 server 不用重启就能感知到。
- server 只绑定 `127.0.0.1`，并拒绝来自其他源（origin）的浏览器请求（用 `--allow-origin` 添加一个允许的源）。对外暴露之前，请在它前面加上 TLS 和你自己的网络访问控制。
- `GET /healthz` 报告 server 当前加载的本体。
- 如果本体配置了 Webhook，两种 server 都会在每次提交之后在后台投递。

## Skill

```bash
nano-onto export-skill --schema ontology.yaml --db shop.db --out skills/procurement
```

这条命令会写出 `skills/procurement/SKILL.md`：里面有对象类型、每个动作及其参数和规则，以及几条指令——只通过 `nano-onto run` 修改数据，把 `pending_approval` 报告为尚未完成，绝不为了绕过规则而挑选角色。

Skill 只是一份说明，并不强制身份：agent 自己传入 `--actor` 和 `--role`（或者由你在它的环境里设置 `NANO_ONTO_ACTOR` / `NANO_ONTO_ROLE`）。规则仍然由 CLI 强制执行；Skill 防不住的，是 agent 声称自己是另一个角色。如果这一点重要，请用 MCP。包含凭据的数据库 URL 永远不会写进 Skill，Skill 里引用的是 `$NANO_ONTO_DB`。

## Python

```python
from nano_onto import Actor, Engine, Ontology, open_store
from nano_onto.mcp_server import MCPServer

onto = Ontology.load("ontology.yaml")
engine = Engine(onto, open_store("shop.db", onto))
alice = Actor("alice", "employee")

# call the engine directly ...
result = engine.execute("submit_purchase_order", {"title": "servers", "amount": 60000, "supplier": "S-002"}, alice)
rows = engine.query("PurchaseOrder", actor=alice)
large = engine.query("PurchaseOrder", {"amount": {"gt": 50000}}, actor=alice)

# ... or hand your own agent loop the same tools an MCP client would get
server = MCPServer(engine, alice)
tools = server.list_tools()                       # name, description, inputSchema for each tool
payload, is_error = server.call_tool("onto_explain", {"action": "submit_purchase_order",
                                                      "params": {"title": "servers", "amount": 60000, "supplier": "S-002"}})
```

`benchmark/bench.py` 是第二种用法的完整示例：一个 agent 循环，可以对接任何兼容 OpenAI 的 chat 接口，用的就是 `MCPServer.list_tools()` 和 `call_tool()`。

把引擎嵌入自己的程序时要遵守一条规则：每个动作自成一个事务，所以不要在你自己的 `store.transaction()` 块里调用引擎。

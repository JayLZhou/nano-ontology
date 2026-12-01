[English](./console.md) | **简体中文**

# 控制台

agent 通过 MCP 接入 nano-onto；人则有一个 Web 控制台，背后是同一个引擎：画出来的本体、按其角色可以看到的数据、每个动作的表单、审批收件箱和审计日志。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-action-dark.png">
    <img src="../images/console-action-light.png" alt="控制台：试运行一张采购单" width="100%">
  </picture>
</p>

它只是一个静态 HTML 页面加一个小型 JSON API，由 Python 标准库提供服务：不需要前端构建，没有额外依赖，也不加载任何外部资源。

## 启动

本地试用，用用户切换器代替登录：

```bash
export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
nano-onto init --seed examples/procurement/seed.json
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo
# open http://127.0.0.1:8787
```

正式使用时，给每个人一个 token；token 决定他们以谁的身份操作：

```bash
nano-onto token --tokens tokens.yaml --actor carol --role cfo      # prints the token once
nano-onto console --tokens tokens.yaml --auditor cfo
```

| 参数 | 含义 |
|---|---|
| `--tokens FILE` | 由 `nano-onto token` 写出的 token 文件（与 `serve-http` 共用）。撤销 token 不用重启即生效。 |
| `--demo USER:ROLE` | 一个演示用户（可重复指定）。页面上会显示用户切换器，谁都不用登录。只允许在绑定 localhost 时使用。 |
| `--auditor ROLE` | 可以读取完整审计日志的角色（可重复指定）。其他人只能看到自己的记录。 |
| `--host`、`--port` | 监听地址。默认 `127.0.0.1:8787`。 |

## 里面有什么

**本体。** 对象类型及其关系，标出对你的角色隐藏的属性，并写明行级过滤条件。下面是每个动作：谁可以运行它，每条规则的条件、提示信息和所引用的原文出处，以及它产生的效果。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-ontology-dark.png">
    <img src="../images/console-ontology-light.png" alt="控制台：本体视图" width="100%">
  </picture>
</p>

**因果图。** 把本体当作因果模型来看，分四列：动作、它们设置的值、这些值输入的机制，以及读取这些值并把关动作的规则。鼠标悬停在某个方框上可以追踪它的边。审计日志里从未出现过的边显示为淡色，从没人运行过的动作列在下方。审计角色还能看到 *drift*：没有任何已记录动作却发生了变化的值。见[因果层](./causal_cn.md#因果图)。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-graph-dark.png">
    <img src="../images/console-graph-light.png" alt="控制台：因果图" width="100%">
  </picture>
</p>

**数据。** 你的角色可以读取的对象，以表格列出。看不到的行直接不出现，看不到的值会被脱敏；选中一行可以沿着它的关系继续查看，看到它的派生值（标有 ƒ），并查看它的*历史*：每一次已记录的改动，谁通过哪个动作做的，以及由谁申请、谁批准。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-data-dark.png">
    <img src="../images/console-data-light.png" alt="控制台：数据视图，收款账号已脱敏" width="100%">
  </picture>
</p>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-history-dark.png">
    <img src="../images/console-history-light.png" alt="控制台：一个对象的历史" width="100%">
  </picture>
</p>

**动作。** 根据每个动作的参数生成的表单；对象引用是一个选择器，只列出你能看到的对象。*试运行*（Dry run）会判定规则并显示判定轨迹，不改任何数据；*运行*（Run）则真正执行。结果会明确告诉你：变更已经发生、被挂起等待审批，还是被拒绝了，并列出它对派生值的 *impact*（如果你的角色无权读取则脱敏）。动作被拒时，*Find a way* 会请求一个[计划](./causal_cn.md#计划plan)：由你或其他角色执行的最短合规动作序列，执行完之后它就能通过。这只是模拟，什么都不会改。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-plan-dark.png">
    <img src="../images/console-plan-light.png" alt="控制台：一张被拒的订单，以及让它通过的计划" width="100%">
  </picture>
</p>

**审批。** 等待你的角色处理的审批请求，附带参数、让它被挂起的规则，以及到目前为止的签字；你可以批准或驳回，并附上理由。你自己提的审批请求会连同状态一起列出，但永远不会出现在你自己的收件箱里。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-approvals-dark.png">
    <img src="../images/console-approvals-light.png" alt="控制台：审批收件箱" width="100%">
  </picture>
</p>

**审计日志。** 每一次尝试，最新的排在最前；点击一行查看它的参数和提示信息。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../images/console-audit-dark.png">
    <img src="../images/console-audit-light.png" alt="控制台：审计日志" width="100%">
  </picture>
</p>

## 能做什么，不能做什么

控制台自己没有任何额外的权力。每个请求都以已登录用户的身份经过引擎，因此：

- 它只显示 `onto_query` 和 `onto_get` 会向该用户显示的内容；
- 一个动作被拒绝、挂起还是执行，和同一身份的 agent 调用时完全一样；
- 在这里同样没有人能批准自己的审批请求；
- 在控制台里做的一切都会记入审计日志，包括试运行；
- 对象的历史会显示是谁改了它（只包括你能看到的对象上已执行的改动，隐藏的值保持脱敏），即使对无权读取完整审计日志的用户也是如此。

对外暴露之前需要知道的几点：

- **`--demo` 不是身份认证。** 用户是谁由浏览器自己说了算。它只用于试用和截图，这也是它只绑定 localhost 的原因。
- **token 是 bearer token。** 它们保存在浏览器的 session storage 里，随每个请求发送。如果控制台要在你本机以外访问，请通过 TLS 提供服务（在前面加一个反向代理）。
- 请求必须是 JSON，并且来自同源；页面不从其他网站加载任何内容。
- 本体里没有给审计日志定义角色，所以谁能读取全部审计日志是部署时的选择（`--auditor`）。

## API

页面使用下面这些接口，你也可以带上同样的 `Authorization: Bearer <token>` 请求头自己调用：

| 接口 | 返回内容 |
|---|---|
| `GET /api/session` | 本体名称和版本，以及控制台处于 token 模式还是演示模式 |
| `GET /api/me` | 已登录的用户、角色，以及该用户是否为审计角色 |
| `GET /api/ontology` | 按该用户能看到的样子返回类型、关系、角色和动作（含规则） |
| `GET /api/objects?type=T[&limit=N][&after=PK]` · `GET /api/object?type=T&id=ID` | 前者返回一页的 `{objects, truncated, next}`，后者返回单个对象。均应用读权限 |
| `POST /api/explain` · `POST /api/run` `{action, params}` | 试运行 / 执行；返回的结果对象与 MCP tool 返回的相同 |
| `GET /api/approvals` | `inbox`（等待你的角色处理的）、`mine`（你自己提的审批请求） |
| `POST /api/approve` `{request_id, note}` · `POST /api/reject` `{request_id, reason}` | 这次批准或驳回的结果 |
| `GET /api/audit` | `scope`（`all` 或 `own`）和记录行 |
| `GET /api/why?type=T&id=ID[&member=M]` | 一个对象或它的某个值是怎么变成现在这样的（同 `nano-onto why`） |
| `GET /api/graph` | 因果图：节点、边、从未执行过的动作，以及 drift（仅审计角色） |
| `POST /api/plan` `{action, params}` | 为被拒的动作给出计划（同 `nano-onto plan`） |

用 `python scripts/console_screenshots.py` 重新生成本页的截图（需要 Playwright 和一个 Chromium）。

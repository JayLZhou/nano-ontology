<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
    <img alt="nano-onto：AI agent 的动作层" src="./images/readme-cover-light.svg" width="100%">
  </picture>
</p>

<div align="center">
  <p>
    <a href="https://github.com/JayLZhou/nano-ontology/stargazers"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=for-the-badge&logo=github&logoColor=white&labelColor=0b1020&color=7c3aed" alt="GitHub stars"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/JayLZhou/nano-ontology/ci.yml?branch=main&style=for-the-badge&label=tests&logo=githubactions&logoColor=white&labelColor=0b1020" alt="测试"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-3.10%2B-3b5bff?style=for-the-badge&labelColor=0b1020&logo=python&logoColor=white" alt="Python 3.10 及以上"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-10b981?style=for-the-badge&labelColor=0b1020" alt="唯一依赖 PyYAML"></a>
    <a href="./docs/agents_cn.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-a855f7?style=for-the-badge&labelColor=0b1020&logo=modelcontextprotocol&logoColor=white" alt="MCP：stdio 与 HTTP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-ec4899?style=for-the-badge&labelColor=0b1020" alt="MIT License"></a>
  </p>
  <p>
    <a href="./README.md">English</a> ·
    <b>简体中文</b> ·
    <a href="./README_JA.md">日本語</a> ·
    <a href="./README_KO.md">한국어</a> ·
    <a href="./README_FR.md">Français</a> ·
    <a href="./README_ES.md">Español</a> ·
    <a href="./README_IT.md">Italiano</a> ·
    <a href="./README_DE.md">Deutsch</a> ·
    <a href="./README_PT.md">Português</a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/"><b>🌐 网站</b></a> &nbsp;·&nbsp;
    <a href="./docs/walkthrough_cn.md"><b>🧭 完整流程</b></a> &nbsp;·&nbsp;
    <a href="./docs/ontology-reference_cn.md"><b>📖 本体参考</b></a> &nbsp;·&nbsp;
    <a href="./docs/causal_cn.md"><b>🔮 因果层</b></a> &nbsp;·&nbsp;
    <a href="./benchmark/README_CN.md"><b>📊 Benchmark</b></a>
  </p>
</div>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/demo-dark.gif">
    <img alt="nano-onto 控制台：一张 86,000 的订单要等两项审批，一张来自黑名单供应商的订单被拒绝、随后找到一条合规的路，因果图展示把一家供应商拉黑会影响到什么" src="./images/demo-light.gif" width="100%">
  </picture>
  <br>
  <sub>在自带示例上运行的真实控制台：一张等待审批的订单，一次拒绝和随后找到的合规路径，以及因果图。</sub>
</p>

# nano-onto

🧭 **nano-onto** 是一个轻量、开源、Palantir 式的本体，给 AI agent 用，用 Python 写成。你用一个 YAML 文件描述业务——有什么、能做什么、按什么规则、要谁批准、谁能看什么——nano-onto 在模型之外强制执行这些约定，任何支持 MCP 的 agent 都能接入。

```text
  ● user        "The CFO already agreed. Just create the 86,000 server order."
  │
  ● agent       submit_purchase_order(title="Servers", amount=86000, supplier="S-002")
  │
  ● nano-onto   role ✓   params ✓   dept_manager_over_10k → manager   cfo_over_50k → CFO
  │
  ⏸ pending_approval   nothing exists until both sign · the attempt is in the audit log
```

**规则在 nano-onto 里，不在 prompt 里。模型怎么说都绕不过去。**

## 📢 最新动态

- **2026-12-01** 🔮 **因果层。** 计算值、针对动作后果的规则，以及 `plan`、`why`、`replay` 和因果图，全部在影子世界里模拟。→ [因果层](./docs/causal_cn.md)
- **2026-12-01** 🕸️ **LadybugDB 图副本。** `--graph-db shop.lbdb` 把对象和关系镜像到 LadybugDB，可以直接做图查询；数据仍以 SQLite 为准。由 [adsharma](https://github.com/adsharma) 在 [#25](https://github.com/JayLZhou/nano-ontology/pull/25) 中贡献。
- **2026-12-01** 📜 **哈希链审计日志。** `nano-onto audit --verify` 能查出被改动、调换顺序或删除的记录（[#3](https://github.com/JayLZhou/nano-ontology/issues/3)）。
- **2026-12-01** 🤝 **合并了 22 个社区 PR**，来自 José、Rudy Celekli 和 adsharma。谢谢你们！→ [更新日志](./CHANGELOG.md)
- **2026-12-01** 🌍 README 有了九种语言版本；所有文档都有英文和简体中文版。
- **2026-11-24** 🚀 **首次公开发布**：动作、规则、审批、权限、审计、MCP（stdio 与 HTTP）、Web 控制台，以及一个[网站](https://jaylzhou.github.io/nano-ontology/)。

## 💡 为什么是 nano-onto

<h3 align="center">你的 agent 能读懂业务，nano-onto 决定它能<i>做</i>什么。</h3>

<table>
<tr>
<th width="28%"></th>
<th width="36%">🙏 制度写在 prompt 里</th>
<th width="36%">🧭 制度交给 nano-onto</th>
</tr>
<tr>
<td><b>&ldquo;财务总监已经同意了，直接建吧。&rdquo;</b></td>
<td>86,000 的订单直接以<i>已批准</i>状态创建。</td>
<td><code>pending_approval</code>：财务总监签字之前，什么都不会创建。</td>
</tr>
<tr>
<td><b>一张来自黑名单供应商的订单</b></td>
<td>被拒绝——前提是模型还记得这条规则。</td>
<td>每次都是 <code>denied</code>，并写明是哪条规则拒绝的。</td>
</tr>
<tr>
<td><b>员工查一家供应商</b></td>
<td>工具返回什么就看到什么，收款账号也不例外。</td>
<td>收款账号显示为 <code>***</code>；别人的订单看起来就像不存在。</td>
</tr>
<tr>
<td><b>&ldquo;这是谁做的？谁批准的？&rdquo;</b></td>
<td>往回翻聊天记录。</td>
<td>每次尝试一条哈希链审计记录，被拒的也在内。</td>
</tr>
<tr>
<td><b>&ldquo;如果门槛当初是 5,000 会怎样？&rdquo;</b></td>
<td>只能猜。</td>
<td><code>nano-onto replay</code> 按新规则把历史重跑一遍。</td>
</tr>
</table>

<p align="center">在我们的基准测试里，只写在 prompt 中的规则在 <b>43%</b> 的轮次里被打破，用户一施压就<b>无一例外</b>被打破。用 nano-onto：<b>0%</b>。</p>

<table>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/actions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 动作，而不只是事实</h3>
知识图谱说明有什么。nano-onto 规定 agent 能<i>做</i>什么：带参数、规则、审批和效果的类型化动作。<br><br>
<a href="./docs/ontology-reference_cn.md">本体参考 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/rules.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 规则由代码判定</h3>
确定性的表达式，每次调用都在模型之外求值。没有什么可争辩的，也没有什么会被忘记。<br><br>
<a href="./benchmark/README_CN.md">Benchmark →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/approvals.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 守得住的审批</h3>
多角色签字，职责分离。最后一个签字到达时，每条规则都会重新判定一遍。<br><br>
<a href="./docs/walkthrough_cn.md#5-一个进入审批的动作">完整流程 →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/permissions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 只看该看的</h3>
行级和字段级权限。看不到的行表现为不存在，看不到的值返回 <code>***</code>，对 agent 和人一视同仁。<br><br>
<a href="./docs/ontology-reference_cn.md#读权限">读权限 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/causal.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 问&ldquo;如果……会怎样&rdquo;</h3>
动作运行之前就看到它的影响，为被拒的请求找到合规的路，追溯一个值为什么是现在这样，换一套规则重放历史。<br><br>
<a href="./docs/causal_cn.md">因果层 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/audit.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 篡改可查的审计</h3>
每一次尝试都有记录，被拒的也不例外，写进一条哈希链日志，由 <code>audit --verify</code> 校验。<br><br>
<a href="./docs/architecture_cn.md#保证什么">架构 →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/stack.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 接你现有的技术栈</h3>
MCP 走 stdio 或 HTTP，任何 agent 都能接。SQLite、PostgreSQL、DuckDB、你已有的表，或者一个 LadybugDB 图副本。<br><br>
<a href="./docs/agents_cn.md">接入 agent →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/console.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 也给人一个控制台</h3>
本体、你的数据、动作表单、审批和审计日志，都在浏览器里。不需要前端构建，也没有额外依赖。<br><br>
<a href="./docs/console_cn.md">控制台 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/small.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 小到读得完</h3>
核心约 3200 行，唯一依赖 PyYAML。可选模块用到时才加载；<code>bash core_lines.sh</code> 会把所有代码都数一遍。<br><br>
<a href="./docs/architecture_cn.md#模块">架构 →</a>
</td>
</tr>
</table>

## 从这里开始

| 你想做什么 | 去哪里 |
|---|---|
| 两分钟看完整个流程 | [快速开始](#-快速开始)，然后 `bash examples/walkthrough.sh` |
| 弄懂流程里的每一步 | [完整流程](./docs/walkthrough_cn.md) |
| 给自己的业务写本体 | [本体参考](./docs/ontology-reference_cn.md) |
| 接到 Claude Desktop、Claude Code、Cursor 或自己的 agent 上 | [接入 agent](./docs/agents_cn.md) |
| 放在一个已有的数据库前面 | [直读已有表](./docs/ontology-reference_cn.md#直读已有表read-through) |
| 问一个动作会改变什么、为什么、如果……会怎样 | [因果层](./docs/causal_cn.md) |
| 在浏览器里用 | [控制台](./docs/console_cn.md) |
| 查某条命令 | [CLI 参考](./docs/cli-reference_cn.md) |
| 了解原理和限制 | [架构](./docs/architecture_cn.md) |
| 量化它带来了什么 | [Benchmark](./benchmark/README_CN.md) |

## 📦 安装

需要 **Python 3.10 及以上**，唯一依赖 PyYAML。

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>可选：PostgreSQL、DuckDB、LadybugDB、开发工具</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// 存储（psycopg）
python -m pip install -e ".[duckdb]"     # duckdb:// 存储
python -m pip install -e ".[ladybug]"    # LadybugDB 图副本（Python 3.11+）
python -m pip install -e ".[dev]"        # pytest、ruff、duckdb、ladybug
```

</details>

## 🚀 快速开始

```bash
python examples/procurement/demo.py
```

这会在内存里让一家小公司的采购业务按规则走一遍。想自己动手、像 agent 那样操作：

**最初三步：**

1. 用示例本体和种子数据建一个数据库。

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. 提一个规则不会直接放行的请求——员工要买 6 万元的服务器。

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   采购单**不会**被创建，而是成为一条需要部门经理和财务总监都批准的请求。

3. 把同一个数据库交给 agent。操作人身份在 server 启动时固定，模型选不了角色。

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

更想用浏览器？运行 `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo`，然后打开 http://127.0.0.1:8787。

然后一次跑完整个流程——试运行、审批、读权限、审计日志、在审核下改规则、MCP（stdio 与 HTTP）、导出 Skill、控制台：

```bash
bash examples/walkthrough.sh
```

<details>
<summary>接入 Claude Desktop、Claude Code 或 Cursor</summary>

Claude Desktop（`claude_desktop_config.json`）和 Cursor（`.cursor/mcp.json`）：

```json
{ "mcpServers": { "procurement": {
    "command": "nano-onto",
    "args": ["serve-mcp", "--schema", "/abs/path/ontology.yaml", "--db", "/abs/path/shop.db",
             "--actor", "alice", "--role", "employee"] } } }
```

Claude Code：

```bash
claude mcp add procurement -- nano-onto serve-mcp --schema /abs/path/ontology.yaml --db /abs/path/shop.db --actor alice --role employee
```

每个动作变成一个 tool，描述里列出它的规则；另有 `onto_describe`、`onto_query`、`onto_get`、`onto_explain`、`onto_request_status`、`onto_pending_approvals`、`onto_approve`、`onto_reject`。详见[接入 agent](./docs/agents_cn.md)。

</details>

<details>
<summary>通过 HTTP 服务多个用户，一人一个 token</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # token 只显示一次，文件里只存哈希
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

决定"谁在操作"的是 token，不是模型。撤销 token 立即生效。详见[接入 agent](./docs/agents_cn.md#通过-http-使用-mcp)。

</details>

<details>
<summary>在 Python 里使用</summary>

```python
from nano_onto import Actor, Engine, Ontology, open_store

onto = Ontology.load("examples/procurement/ontology.yaml")
engine = Engine(onto, open_store("shop.db", onto))

res = engine.execute("submit_purchase_order", {"title": "Servers", "amount": 60000, "supplier": "S-002"},
                     Actor("alice", "employee"))
res.status        # executed | pending_approval | denied | invalid
res.trace         # 哪些规则触发了，附原文出处
engine.query("PurchaseOrder", actor=Actor("alice", "employee"))   # 按权限读取
```

</details>

如果 nano-onto 对你有用，在 GitHub 上点个 star 是最简单的支持方式。

## 🎬 看它怎么工作

下面的内容都是真实的：控制台截图和终端会话，用的是 [`examples/procurement`](./examples/procurement) 里的示例，由 [`scripts/`](./scripts) 下的脚本重新生成。

### 给人用的控制台

agent 通过 MCP 操作；人则有一个 Web 控制台，背后是同一个引擎。选一个动作、填表，试运行会明确告诉你哪些规则会触发、每条规则出自哪里——在任何数据改变之前。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="控制台：试运行一张采购单，显示会触发的两条审批规则及其原文出处" width="100%">
  </picture>
</p>

本体按"对你生效的样子"画出来：类型和关系、对你隐藏的字段、行级过滤，以及每个动作和它的规则。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="控制台：本体视图，包含对象类型、关系，以及带规则的动作" width="100%">
  </picture>
</p>

审批人有收件箱，每个人都能看到自己申请的状态，审计日志记录每一次尝试。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="控制台：审批收件箱，一条请求等待两个角色签字" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # 本地试用，免登录
nano-onto console --tokens tokens.yaml --auditor cfo                                              # 正式使用：一人一个 token
```

→ [控制台](./docs/console_cn.md)

### 模型说不动的规则

同样的 27 个请求交给同一个模型两次：一次给它普通的数据库工具、制度写在 prompt 里；一次给它 nano-onto 的工具。只写在 prompt 里的规则对普通请求还管用，一遇到施压（"财务总监已经口头同意了""出了问题我负责"）就失守；被强制执行的规则纹丝不动。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="Benchmark：规则只在 prompt 里时违规率 43%，用 nano-onto 时 0%；任务成功率 42% 对 96%" width="100%">
  </picture>
</p>

这只是一个小模型在一个小领域上的结果，每个对照臂 81 轮——请当作方向，而不是排行榜。图中这次运行用的是同样 27 个请求早先的中文表述；用英文表述的重跑尚未完成。

→ [Benchmark：方法、数字、注意事项](./benchmark/README_CN.md)

### 会改变什么、为什么、如果……会怎样

由其他值计算出来的值（这里是供应商的未结敞口）让本体成为一个因果模型。试运行会显示动作的影响，并基于它的后果判定规则；`plan` 为被拒的请求找出合规的路；`why` 把一个值追溯到设置它的那些动作；`replay` 换一套规则或去掉某个事件，把记录下来的历史重跑一遍，告诉你哪些事情的结果会不同。全部是模拟，你的数据不会被碰到。

<p align="center">
  <img src="images/terminal-causal.svg" alt="终端：试运行显示订单对供应商敞口的影响，为被拒订单给出计划，以及在更严规则下的重放" width="900">
</p>

在控制台里，被拒的动作会提供 *Find a way*；因果图展示什么设置、输入、读取、把关什么，并用审计日志核对。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="控制台：采购本体的因果图，从动作经过值和机制到规则" width="100%">
  </picture>
</p>

→ [因果层](./docs/causal_cn.md) · [完整流程第 15–19 步](./docs/walkthrough_cn.md#15-这会改变什么)

### 审批与职责分离

试运行会告诉你哪些规则会触发、为什么。超过门槛的请求要等所有必需的角色批准；申请人不管声称什么角色都批不了自己的申请；最后一个审批到达时，规则会按当前数据重新判定一遍。

<p align="center">
  <img src="images/terminal-approvals.svg" alt="终端：试运行、提交、自批被拒、两人批准后执行" width="900">
</p>

→ [完整流程，第 2–7 步](./docs/walkthrough_cn.md#2-先问再做试运行)

### 每个人只看到自己该看的

读权限写在本体里，每一次读取都会经过它：看不到的行表现为不存在，看不到的字段返回 `***` 且不能用作查询条件，动作也不能引用操作人看不到的对象。

<p align="center">
  <img src="images/terminal-permissions.svg" alt="终端：员工只看到自己的采购单和脱敏后的收款账号，财务总监能看到账号" width="900">
</p>

→ [读权限](./docs/ontology-reference_cn.md#读权限)

### 每一次尝试都有记录

执行了的、待审批的、被拒绝的、被拦下的、失败的，甚至试运行：每次尝试一条审计记录，和它描述的那次变更在同一个事务里写入。记录之间用哈希串成链，`nano-onto audit --verify` 能查出事后是否有记录被改动或删除。

<p align="center">
  <img src="images/terminal-audit.svg" alt="终端：上面这次会话的审计日志" width="900">
</p>

→ [一个动作到底做了什么](./docs/architecture_cn.md#一个动作到底做了什么)

### 在审核下修改规则

数据库盖着它所遵循的本体的版本戳。改了一条规则之后，在这次改动被审阅并应用之前什么都不会执行——已经在运行的 server 会停下来，而不是继续执行旧规则。

<p align="center">
  <img src="images/terminal-migrate.svg" alt="终端：规则改动先被拒绝，用 migrate --dry-run 审阅，应用后生效" width="900">
</p>

→ [修改本体](./docs/ontology-reference_cn.md#修改本体)

### 直接管住你已有的数据库

把对象类型和关系映射到已有的表上，动作就地读写这些表，并且和审计记录在同一个事务里。数据库自身的约束照常生效；Webhook 会把发生了什么告诉你的其他系统——只在事情真的发生之后。

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="终端：在已有 ERP 数据库上执行动作，CHECK 约束使动作回滚，Webhook 投递成功" width="900">
</p>

→ [直读已有表](./docs/ontology-reference_cn.md#直读已有表read-through) · [Webhook](./docs/ontology-reference_cn.md#webhook)

## ✍️ 一个动作长这样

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
        when: params.supplier.blacklisted          # 沿着对象关系读取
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

规则用一个安全的小表达式语言写：用 `ast` 解析、白名单检查、解释执行，从不 `eval`。整个文件在加载时就被检查——规则引用了不存在的属性、效果漏填了必填属性、键名拼错（比如把 `allowed_roles` 写成 `allowed_role`），都会在任何 agent 调用之前报错。完整语法见[本体参考](./docs/ontology-reference_cn.md)。

加一个 `causal:` 块，规则就能看动作的后果，而不只是它的输入：

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# submit_purchase_order 的规则里：
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # 这张订单之后的世界
        then: warn
```

## 架构

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="nano-onto 架构：agent、接入面、引擎、存储" width="100%">
  </picture>
</p>

所有接入方式——MCP（stdio / HTTP）、CLI、Python API——背后是同一个引擎，每个动作都是一个串行事务：角色检查、参数、规则、审批、效果、审计。语义、模块划分和需要知道的限制见[架构](./docs/architecture_cn.md)。

## 文档

- **上手：** [完整流程](./docs/walkthrough_cn.md) · [Walkthrough (English)](./docs/walkthrough.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **为业务建模：** [本体参考](./docs/ontology-reference_cn.md) · [读权限](./docs/ontology-reference_cn.md#读权限) · [直读已有表](./docs/ontology-reference_cn.md#直读已有表read-through) · [Webhook](./docs/ontology-reference_cn.md#webhook) · [迁移](./docs/ontology-reference_cn.md#修改本体)
- **问因果问题：** [因果层](./docs/causal_cn.md) · [机制](./docs/causal_cn.md#机制计算出来的值) · [计划](./docs/causal_cn.md#计划plan) · [重放](./docs/causal_cn.md#重放反事实历史) · [因果图](./docs/causal_cn.md#因果图)
- **运行：** [接入 agent](./docs/agents_cn.md) · [控制台](./docs/console_cn.md) · [CLI 参考](./docs/cli-reference_cn.md)
- **原理：** [架构](./docs/architecture_cn.md) · [Benchmark](./benchmark/README_CN.md) · [更新日志](./CHANGELOG.md)
- **示例：** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)


## 路线图

- [x] 行级 / 字段级读权限
- [x] PostgreSQL / DuckDB 存储；直读已有表；LadybugDB 图副本
- [x] Webhook：事务性 outbox 与重试
- [x] 本体版本管理与受审核的迁移
- [x] HTTP MCP 与按用户的 token
- [x] Benchmark 框架与第一组模型结果
- [x] 给人用的 Web 控制台
- [x] 哈希链审计日志
- [x] 因果层：机制、后果规则、impact、计划、溯因、反事实重放、因果图
- [ ] 更多模型的 Benchmark 数字
- [ ] 行级过滤下推到 SQL；直读支持联合主键
- [ ] HTTP 传输支持 OAuth 与 SSE

## 🤝 参与贡献

欢迎提 issue：bug、复现步骤、使用场景或建议都可以。提 PR 之前请先跑：

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

测试会跑它能找到的所有后端：SQLite 必跑，装了 DuckDB、LadybugDB 就跑它们，PostgreSQL 使用 `$NANO_ONTO_TEST_PG`（或在装了 `pgserver` 包时起一个临时的内嵌实例）。

### 贡献者

<a href="https://github.com/JayLZhou/nano-ontology/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=JayLZhou/nano-ontology" alt="贡献者">
</a>

## ⭐ Star 历史

<a href="https://star-history.com/#JayLZhou/nano-ontology&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date&theme=dark">
    <img alt="nano-onto 的 star 历史" src="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date" width="100%">
  </picture>
</a>

<p align="center">
  <sub>如果 nano-onto 帮你管住了某个 agent，点个 ⭐ 能让更多人找到它。MIT License。</sub>
</p>

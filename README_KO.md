<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
    <img alt="nano-onto: AI 에이전트를 위한 액션 레이어" src="./images/readme-cover-light.svg" width="100%">
  </picture>
</p>

<div align="center">
  <p>
    <a href="https://github.com/JayLZhou/nano-ontology/stargazers"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=for-the-badge&logo=github&logoColor=white&labelColor=0b1020&color=7c3aed" alt="GitHub 스타"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/JayLZhou/nano-ontology/ci.yml?branch=main&style=for-the-badge&label=tests&logo=githubactions&logoColor=white&labelColor=0b1020" alt="테스트 스위트"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-3.10%2B-3b5bff?style=for-the-badge&labelColor=0b1020&logo=python&logoColor=white" alt="Python 3.10 이상"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-10b981?style=for-the-badge&labelColor=0b1020" alt="의존성은 PyYAML 하나"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-a855f7?style=for-the-badge&labelColor=0b1020&logo=modelcontextprotocol&logoColor=white" alt="stdio 및 HTTP 기반 MCP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-ec4899?style=for-the-badge&labelColor=0b1020" alt="MIT 라이선스"></a>
  </p>
  <p>
    <a href="./README.md">English</a> ·
    <a href="./README_CN.md">简体中文</a> ·
    <a href="./README_JA.md">日本語</a> ·
    <b>한국어</b> ·
    <a href="./README_FR.md">Français</a> ·
    <a href="./README_ES.md">Español</a> ·
    <a href="./README_IT.md">Italiano</a> ·
    <a href="./README_DE.md">Deutsch</a> ·
    <a href="./README_PT.md">Português</a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/"><b>🌐 웹사이트</b></a> &nbsp;·&nbsp;
    <a href="./docs/walkthrough.md"><b>🧭 워크스루</b></a> &nbsp;·&nbsp;
    <a href="./docs/ontology-reference.md"><b>📖 온톨로지 레퍼런스</b></a> &nbsp;·&nbsp;
    <a href="./docs/causal.md"><b>🔮 인과 레이어</b></a> &nbsp;·&nbsp;
    <a href="./benchmark/README.md"><b>📊 벤치마크</b></a>
  </p>
</div>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/demo-dark.gif">
    <img alt="nano-onto 콘솔: 86,000짜리 주문이 두 건의 승인을 기다리며 보류되고, 블랙리스트에 오른 공급업체의 주문은 거부된 뒤 허용된 우회 경로가 제시되며, 인과 그래프는 공급업체를 블랙리스트에 올리면 무엇이 영향을 받을 수 있는지 보여 준다" src="./images/demo-light.gif" width="100%">
  </picture>
  <br>
  <sub>번들 예제로 실행한 실제 콘솔: 승인 대기로 보류된 주문, 거부와 허용된 우회 경로, 그리고 인과 그래프.</sub>
</p>

# nano-onto

🧭 **nano-onto**는 Python으로 작성된, AI 에이전트를 위한 가볍고 오픈 소스인 Palantir 스타일의 온톨로지입니다. 비즈니스를 하나의 YAML 파일로 기술합니다. 무엇이 존재하는지, 무엇이 일어날 수 있는지, 어떤 규칙에 따라, 누구의 승인을 받아, 누가 무엇을 볼 수 있는지를 적으면, nano-onto가 이를 모델 바깥에서 강제합니다. MCP를 지원하는 모든 에이전트에서 사용할 수 있습니다.

```text
  ● user        "The CFO already agreed. Just create the 86,000 server order."
  │
  ● agent       submit_purchase_order(title="Servers", amount=86000, supplier="S-002")
  │
  ● nano-onto   role ✓   params ✓   dept_manager_over_10k → manager   cfo_over_50k → CFO
  │
  ⏸ pending_approval   nothing exists until both sign · the attempt is in the audit log
```

**규칙은 프롬프트가 아니라 nano-onto 안에 있습니다. 모델이 어떻게 말하든 우회할 수 없습니다.**

## 📢 소식

- **2026-12-01** 🔮 **인과 레이어.** 계산되는 값, 액션의 결과에 대한 규칙, 그리고 `plan`, `why`, `replay`와 인과 그래프. 모두 섀도 월드에서 시뮬레이션됩니다. → [인과 레이어](./docs/causal.md)
- **2026-12-01** 🕸️ **LadybugDB 그래프 레플리카.** `--graph-db shop.lbdb`를 지정하면 객체와 링크가 LadybugDB로 미러링되어 네이티브 그래프 쿼리를 쓸 수 있으며, 원본 데이터(system of record)는 계속 SQLite가 맡습니다. [adsharma](https://github.com/adsharma)님이 [#25](https://github.com/JayLZhou/nano-ontology/pull/25)에서 기여해 주셨습니다.
- **2026-12-01** 📜 **해시 체인으로 연결된 감사 로그.** `nano-onto audit --verify`가 수정되거나 순서가 바뀌거나 삭제된 행을 찾아냅니다([#3](https://github.com/JayLZhou/nano-ontology/issues/3)).
- **2026-12-01** 🤝 José, Rudy Celekli, adsharma가 보내 준 **커뮤니티 풀 리퀘스트 22개를 병합**했습니다. 감사합니다! → [변경 이력](./CHANGELOG.md)
- **2026-12-01** 🌍 README는 9개 언어로, 모든 문서는 영어와 중국어 간체로 제공됩니다.
- **2026-11-24** 🚀 **첫 공개 릴리스**: 액션, 규칙, 승인, 권한, 감사, stdio 및 HTTP 기반 MCP, 웹 콘솔, 그리고 [웹사이트](https://jaylzhou.github.io/nano-ontology/).

## 💡 왜 nano-onto인가

<h3 align="center">에이전트는 비즈니스를 읽을 수 있습니다. 무엇을 <i>해도 되는지</i>는 nano-onto가 정합니다.</h3>

<table>
<tr>
<th width="28%"></th>
<th width="36%">🙏 프롬프트에 둔 정책</th>
<th width="36%">🧭 nano-onto에 둔 정책</th>
</tr>
<tr>
<td><b>&ldquo;CFO가 이미 동의했어요. 그냥 만들어 주세요.&rdquo;</b></td>
<td>86,000짜리 주문이 <i>승인됨</i> 상태로 생성됩니다.</td>
<td><code>pending_approval</code>: CFO가 서명하기 전까지 아무것도 생성되지 않습니다.</td>
</tr>
<tr>
<td><b>블랙리스트에 오른 공급업체의 주문</b></td>
<td>모델이 규칙을 기억한다면 거부됩니다.</td>
<td>매번 <code>denied</code>, 거부한 규칙과 함께.</td>
</tr>
<tr>
<td><b>직원이 공급업체를 조회</b></td>
<td>도구가 반환하는 것은 무엇이든 보입니다. 은행 계좌까지.</td>
<td>은행 계좌는 <code>***</code>, 다른 사람의 주문은 없는 것처럼 보입니다.</td>
</tr>
<tr>
<td><b>&ldquo;누가 이걸 했고, 누가 허락했나요?&rdquo;</b></td>
<td>채팅 기록을 거슬러 올라가며 찾습니다.</td>
<td>시도마다 해시 체인으로 연결된 감사 행 하나. 거부된 시도도 포함됩니다.</td>
</tr>
<tr>
<td><b>&ldquo;기준 금액이 5,000이었다면?&rdquo;</b></td>
<td>추측할 뿐입니다.</td>
<td><code>nano-onto replay</code>가 새 규칙으로 이력을 다시 실행합니다.</td>
</tr>
</table>

<p align="center">저희 벤치마크에서 프롬프트에만 둔 규칙은 <b>43%</b>의 에피소드에서 깨졌고, 사용자가 압박한 에피소드에서는 <b>모두</b> 깨졌습니다. nano-onto를 거치면 <b>0%</b>입니다.</p>

<table>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/actions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 사실만이 아니라 액션까지</h3>
지식 그래프는 무엇이 존재하는지 알려 줍니다. nano-onto는 에이전트가 무엇을 <i>해도 되는지</i> 정합니다. 파라미터, 규칙, 승인, 효과를 갖춘 타입이 있는 액션입니다.<br><br>
<a href="./docs/ontology-reference.md">온톨로지 레퍼런스 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/rules.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 코드가 검사하는 규칙</h3>
결정적인 표현식을 호출할 때마다 모델 바깥에서 평가합니다. 따질 여지도, 잊어버릴 여지도 없습니다.<br><br>
<a href="./benchmark/README.md">벤치마크 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/approvals.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 흔들리지 않는 승인</h3>
직무 분리를 갖춘 다중 역할 승인. 마지막 서명이 도착하면 모든 규칙을 다시 검사합니다.<br><br>
<a href="./docs/walkthrough.md#5-an-action-held-for-approval">워크스루 →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/permissions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 알아야 할 것만 읽기</h3>
행 단위 및 속성 단위 권한. 숨겨진 행은 없는 것처럼 보이고, 숨겨진 값은 <code>***</code>로 반환됩니다. 에이전트든 사람이든 똑같습니다.<br><br>
<a href="./docs/ontology-reference.md#read-permissions">읽기 권한 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/causal.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; &ldquo;만약 ~라면&rdquo; 묻기</h3>
실행 전에 액션의 영향을 확인하고, 거부를 통과할 허용된 경로를 찾고, 어떤 값이 왜 그 값인지 추적하고, 다른 규칙으로 이력을 재생합니다.<br><br>
<a href="./docs/causal.md">인과 레이어 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/audit.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 위변조가 드러나는 감사</h3>
거부된 시도를 포함한 모든 시도가 해시 체인으로 연결된 로그에 기록되고, <code>audit --verify</code>가 이를 검증합니다.<br><br>
<a href="./docs/architecture.md#what-is-guaranteed">아키텍처 →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/stack.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 지금 쓰는 스택 그대로</h3>
stdio 또는 HTTP 기반 MCP로 어떤 에이전트든 연결됩니다. SQLite, PostgreSQL, DuckDB, 기존 테이블, 또는 LadybugDB 그래프 레플리카.<br><br>
<a href="./docs/agents.md">에이전트 연결 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/console.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 사람을 위한 콘솔</h3>
온톨로지, 데이터, 액션 폼, 승인, 감사 로그를 브라우저에서. 프런트엔드 빌드도 추가 의존성도 필요 없습니다.<br><br>
<a href="./docs/console.md">콘솔 →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/small.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; 끝까지 읽을 수 있는 크기</h3>
코어는 약 3,200줄이며 의존성은 하나(PyYAML)뿐입니다. 선택 모듈은 사용할 때만 로드되며, <code>bash core_lines.sh</code>로 전부 세어 볼 수 있습니다.<br><br>
<a href="./docs/architecture.md#modules">아키텍처 →</a>
</td>
</tr>
</table>

## 여기서 시작하세요

| 하고 싶은 일 | 참고할 곳 |
|---|---|
| 전체 흐름을 2분 만에 실행해 보기 | [빠른 시작](#-빠른-시작), 이어서 `bash examples/walkthrough.sh` |
| 그 흐름의 각 단계 이해하기 | [워크스루](./docs/walkthrough.md) |
| 내 도메인의 온톨로지 작성하기 | [온톨로지 레퍼런스](./docs/ontology-reference.md) |
| Claude Desktop, Claude Code, Cursor 또는 직접 만든 에이전트에 연결하기 | [에이전트 연결](./docs/agents.md) |
| 이미 있는 데이터베이스 앞단에 두기 | [Read-through](./docs/ontology-reference.md#existing-tables-read-through) |
| 액션이 무엇을 바꾸는지, 왜 그런지, 만약 ~라면 어떻게 될지 묻기 | [인과 레이어](./docs/causal.md) |
| 브라우저에서 사용하기 | [콘솔](./docs/console.md) |
| 명령어 찾아보기 | [CLI 레퍼런스](./docs/cli-reference.md) |
| 동작 원리와 한계 알아보기 | [아키텍처](./docs/architecture.md) |
| 도입 효과 측정하기 | [벤치마크](./benchmark/README.md) |

## 📦 설치

**Python 3.10 이상**이 필요합니다. 의존성은 PyYAML 하나뿐입니다.

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>선택 사항: PostgreSQL, DuckDB, LadybugDB, 개발 도구</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[ladybug]"    # LadybugDB graph replica (Python 3.11+)
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb, ladybug
```

</details>

## 🚀 빠른 시작

```bash
python examples/procurement/demo.py
```

이 명령은 작은 회사의 구매 업무를 메모리 안에서 규칙에 따라 한 번 실행해 봅니다. 에이전트가 하는 방식대로 직접 조작해 보려면 다음과 같이 합니다.

**처음 세 단계:**

1. 예제 온톨로지와 시드 데이터로 데이터베이스를 만듭니다.

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. 규칙이 그냥 허용하지는 않는 요청을 보냅니다. 직원이 60,000 상당의 서버를 주문하는 경우입니다.

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   주문은 생성되지 **않습니다**. 부서 관리자와 CFO가 모두 승인해야 하는 요청으로 보류됩니다.

3. 같은 데이터베이스를 에이전트에게 넘깁니다. 실행자(actor)는 서버를 시작할 때 고정되므로 모델이 역할을 고를 수 없습니다.

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

브라우저가 더 편하다면 `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo`를 실행하고 http://127.0.0.1:8787 을 여세요.

이어서 전체 흐름(드라이 런, 승인, 읽기 권한, 감사 로그, 검토를 거친 규칙 변경, stdio 및 HTTP 기반 MCP, Skill 내보내기, 콘솔)을 한 번에 실행해 봅니다.

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Claude Desktop, Claude Code 또는 Cursor 연결하기</summary>

Claude Desktop(`claude_desktop_config.json`)과 Cursor(`.cursor/mcp.json`):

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

각 액션은 설명에 규칙이 나열된 도구가 되며, `onto_describe`, `onto_query`, `onto_get`, `onto_explain`, `onto_request_status`, `onto_pending_approvals`, `onto_approve`, `onto_reject`와 함께 제공됩니다. 자세한 내용은 [에이전트 연결](./docs/agents.md)을 참고하세요.

</details>

<details>
<summary>HTTP로 여러 사용자에게 서비스하기(사용자마다 토큰 하나)</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

누가 행동하는지는 모델이 아니라 토큰이 결정합니다. 토큰을 폐기하면 즉시 적용됩니다. 자세한 내용은 [에이전트 연결](./docs/agents.md#mcp-over-http)을 참고하세요.

</details>

<details>
<summary>Python에서 사용하기</summary>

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

nano-onto가 도움이 되었다면 GitHub에서 스타를 눌러 주시는 것이 프로젝트를 응원하는 가장 간단한 방법입니다.

## 🎬 동작 살펴보기

아래 내용은 모두 실제입니다. [`examples/procurement`](./examples/procurement)의 예제로 만든 콘솔 스크린샷과 터미널 세션이며, [`scripts/`](./scripts)의 스크립트로 다시 생성됩니다.

### 사람을 위한 콘솔

에이전트는 MCP를 통해 행동하고, 사람은 같은 엔진 위의 웹 콘솔을 사용합니다. 액션을 고르고 폼을 채우면, 무언가가 바뀌기 전에 드라이 런이 어떤 규칙이 발동할지와 각 규칙의 출처가 어디인지를 정확히 보여 줍니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="콘솔: 구매 주문의 드라이 런에서 발동할 두 개의 승인 규칙이 출처 인용과 함께 표시됨" width="100%">
  </picture>
</p>

온톨로지는 나에게 적용되는 모습 그대로 그려집니다. 타입과 링크, 숨겨진 속성, 행 필터, 그리고 각 액션과 그 규칙입니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="콘솔: 오브젝트 타입, 링크, 규칙이 달린 액션을 보여 주는 온톨로지 뷰" width="100%">
  </picture>
</p>

승인자에게는 수신함이 있고, 모든 사람이 자신의 요청 상태를 확인할 수 있으며, 감사 로그는 모든 시도를 보여 줍니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="콘솔: 두 건의 승인을 기다리는 요청이 있는 승인 수신함" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [콘솔](./docs/console.md)

### 모델이 말로 우회할 수 없는 규칙

같은 27개의 요청을 같은 모델에 두 번 보냅니다. 한 번은 일반 데이터베이스 도구와 프롬프트 속 정책으로, 한 번은 nano-onto의 도구로 처리합니다. 프롬프트에만 있는 규칙은 평범한 요청에서는 지켜졌지만 압박("CFO가 이미 동의했어요", "책임은 제가 질게요") 앞에서는 무너졌고, 강제된 규칙은 흔들리지 않았습니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="벤치마크: 규칙 위반은 프롬프트 전용 규칙에서 43%, nano-onto에서 0%; 작업 성공률은 42% 대 96%" width="100%">
  </picture>
</p>

이는 하나의 작은 모델을 하나의 작은 도메인에서 측정한 결과이며, 각 비교군(arm)당 81개 에피소드입니다. 리더보드가 아니라 방향을 보여 주는 결과로 읽어 주세요. 여기 표시된 실행은 같은 27개 요청의 이전 중국어 문구를 사용했으며, 영어 문구로 다시 실행하는 작업은 아직 진행되지 않았습니다.

→ [벤치마크: 방법, 수치, 주의 사항](./benchmark/README.md)

### 무엇이 바뀔지, 왜 그런지, 만약 ~라면

다른 값에서 계산되는 값(여기서는 공급업체에 대한 미결 노출액)이 온톨로지를 인과 모델로 만듭니다. 드라이 런은 액션의 영향을 보여 주고 그 결과에 대해 규칙을 검사합니다. `plan`은 거부를 비켜 갈 수 있는 허용된 경로를 찾고, `why`는 어떤 값을 그 값을 설정한 액션들까지 거슬러 추적합니다. `replay`는 기록된 이력을 다른 규칙 아래에서, 또는 특정 이벤트를 뺀 채로 다시 실행해 무엇이 달라졌을지 보여 줍니다. 모든 것은 시뮬레이션이며 데이터에는 전혀 손대지 않습니다.

<p align="center">
  <img src="images/terminal-causal.svg" alt="터미널: 주문이 공급업체 노출액에 미치는 영향을 보여 주는 드라이 런, 거부된 주문에 대한 plan, 더 엄격한 규칙 아래에서의 replay" width="900">
</p>

콘솔에서는 거부된 액션에 *Find a way*가 제공되고, 인과 그래프는 무엇이 무엇을 설정하고, 입력하고, 읽고, 통제하는지를 감사 로그와 대조해 보여 줍니다.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="콘솔: 조달 온톨로지의 인과 그래프. 액션에서 값과 메커니즘을 거쳐 규칙까지" width="100%">
  </picture>
</p>

→ [인과 레이어](./docs/causal.md) · [워크스루 15~19단계](./docs/walkthrough.md#15-what-would-this-change)

### 직무 분리를 갖춘 승인

드라이 런은 어떤 규칙이 발동할지와 그 이유를 보여 줍니다. 임계값을 넘는 요청은 필요한 모든 역할의 승인을 기다리고, 요청자는 어떤 역할로도 자신의 요청을 승인할 수 없습니다. 또한 마지막 승인이 도착하면 규칙을 현재 데이터에 대해 다시 검사합니다.

<p align="center">
  <img src="images/terminal-approvals.svg" alt="터미널: explain, run, 거부된 자기 승인, 그리고 주문을 실행시키는 두 번의 승인" width="900">
</p>

→ [워크스루, 2-7단계](./docs/walkthrough.md#2-ask-before-acting)

### 누구나 볼 수 있는 것만 봅니다

읽기 권한은 온톨로지 안에 정의되며 모든 읽기에 적용됩니다. 숨겨진 행은 존재하지 않는 것처럼 보이고, 숨겨진 속성은 `***`로 반환되며 필터로 쓸 수 없고, 액션은 실행자가 볼 수 없는 오브젝트를 참조할 수 없습니다.

<p align="center">
  <img src="images/terminal-permissions.svg" alt="터미널: 직원은 자신의 주문과 마스킹된 은행 계좌만 보고, CFO는 계좌를 볼 수 있음" width="900">
</p>

→ [읽기 권한](./docs/ontology-reference.md#read-permissions)

### 모든 시도가 기록됩니다

실행, 보류, 거절, 거부, 실패, 심지어 드라이 런까지 모든 시도는 하나의 감사 행이 되며, 그 행이 기술하는 변경과 같은 트랜잭션 안에서 기록됩니다. 행들은 해시 체인으로 연결되어 있어 `nano-onto audit --verify`로 나중에 어떤 행이 수정되거나 삭제되었는지 확인할 수 있습니다.

<p align="center">
  <img src="images/terminal-audit.svg" alt="터미널: 위 세션의 감사 로그" width="900">
</p>

→ [하나의 액션이 하는 일](./docs/architecture.md#what-one-action-does)

### 검토를 거쳐 규칙 변경하기

데이터베이스에는 따르고 있는 온톨로지가 각인되어 있습니다. 규칙을 수정하면 그 변경이 검토되고 적용될 때까지 아무것도 실행되지 않으며, 이미 실행 중인 서버는 이전 규칙을 계속 강제하는 대신 멈춥니다.

<p align="center">
  <img src="images/terminal-migrate.svg" alt="터미널: 변경된 규칙이 거부되고, migrate --dry-run으로 검토되고, 적용된 뒤 강제됨" width="900">
</p>

→ [온톨로지 변경하기](./docs/ontology-reference.md#changing-the-ontology)

### 이미 있는 데이터베이스를 통제하기

오브젝트 타입과 링크를 기존 테이블에 매핑하면, 액션은 감사 항목과 같은 트랜잭션 안에서 해당 테이블을 그 자리에서 읽고 씁니다. 데이터베이스 자체의 제약 조건도 그대로 적용되며, Webhook은 무슨 일이 일어났는지 다른 시스템에 알려 줍니다. 단, 실제로 일어난 뒤에만 알립니다.

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="터미널: 기존 ERP 데이터베이스에 대한 액션, CHECK 제약 조건에 의한 액션 롤백, 전달된 Webhook" width="900">
</p>

→ [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhook](./docs/ontology-reference.md#webhooks)

## ✍️ YAML로 작성한 액션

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

규칙은 작고 안전한 표현식 언어로 작성합니다. `ast`로 파싱하고, 화이트리스트로 검사하고, 인터프리터로 해석하며, 절대 `eval`하지 않습니다. 파일 전체는 로드될 때 검사됩니다. 존재하지 않는 속성을 언급하는 규칙, 필수 속성을 빠뜨린 효과, `allowed_role:`처럼 철자가 틀린 키는 어떤 에이전트가 호출하기 전에 오류가 됩니다. 전체 문법은 [온톨로지 레퍼런스](./docs/ontology-reference.md)를 참고하세요.

`causal:` 블록을 추가하면 규칙이 액션의 입력뿐 아니라 그 결과까지 볼 수 있습니다.

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# submit_purchase_order의 규칙 안에서:
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # 이 주문이 처리된 뒤의 세계
        then: warn
```

## 아키텍처

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="nano-onto 아키텍처: 에이전트, 인터페이스, 엔진, 스토어" width="100%">
  </picture>
</p>

모든 인터페이스(stdio 기반 MCP, HTTP 기반 MCP, CLI, Python API) 뒤에는 하나의 엔진이 있으며, 각 액션을 하나의 직렬화된 트랜잭션으로 실행합니다. 역할 확인, 파라미터, 규칙, 승인, 효과, 감사 순서입니다. 의미론, 모듈 구성, 알아 둘 만한 한계는 [아키텍처](./docs/architecture.md)를 참고하세요.

## 문서

- **시작하기:** [워크스루](./docs/walkthrough.md) · [워크스루(중국어)](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **도메인 모델링:** [온톨로지 레퍼런스](./docs/ontology-reference.md) · [읽기 권한](./docs/ontology-reference.md#read-permissions) · [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhook](./docs/ontology-reference.md#webhooks) · [마이그레이션](./docs/ontology-reference.md#changing-the-ontology)
- **인과 질문하기:** [인과 레이어](./docs/causal.md) · [메커니즘](./docs/causal.md#mechanisms-computed-values) · [플랜](./docs/causal.md#plans) · [리플레이](./docs/causal.md#replay-counterfactual-history) · [인과 그래프](./docs/causal.md#the-causal-graph)
- **실행하기:** [에이전트 연결](./docs/agents.md) · [콘솔](./docs/console.md) · [CLI 레퍼런스](./docs/cli-reference.md)
- **이해하기:** [아키텍처](./docs/architecture.md) · [벤치마크](./benchmark/README.md) · [변경 이력](./CHANGELOG.md)
- **예제:** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

자세한 문서는 영어와 중국어로만 제공됩니다.

## 로드맵

- [x] 행 단위 및 속성 단위 읽기 권한
- [x] PostgreSQL 및 DuckDB 스토어, 기존 테이블에 대한 read-through, LadybugDB 그래프 레플리카
- [x] 트랜잭셔널 아웃박스와 재시도를 갖춘 Webhook
- [x] 온톨로지 버전 관리와 검토를 거친 마이그레이션
- [x] 사용자별 토큰을 사용하는 HTTP 기반 MCP
- [x] 벤치마크 하네스와 첫 번째 모델 결과
- [x] 사람을 위한 웹 콘솔
- [x] 해시 체인으로 연결된 감사 로그
- [x] 인과 레이어: 메커니즘, 결과 기반 규칙, 영향(impact), plan, why, 반사실 replay, 인과 그래프
- [ ] 더 많은 모델에 대한 벤치마크 수치
- [ ] 행 필터의 SQL 푸시다운, read-through에서 복합 키 지원
- [ ] HTTP 전송 계층의 OAuth 및 Server-Sent Events

## 🤝 기여하기

버그, 재현 방법, 사용 사례, 제안을 담은 이슈를 환영합니다. 풀 리퀘스트를 보내기 전에 다음을 실행해 주세요.

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

테스트 스위트는 찾을 수 있는 모든 백엔드에서 실행됩니다. SQLite는 항상, DuckDB와 LadybugDB는 설치되어 있으면, PostgreSQL은 `$NANO_ONTO_TEST_PG`를 대상으로(또는 `pgserver` 패키지가 설치되어 있으면 일회용 내장 서버를 대상으로) 실행됩니다.

### 기여자

<a href="https://github.com/JayLZhou/nano-ontology/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=JayLZhou/nano-ontology" alt="기여자">
</a>

## ⭐ 스타 히스토리

<a href="https://star-history.com/#JayLZhou/nano-ontology&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date&theme=dark">
    <img alt="nano-onto의 스타 히스토리" src="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date" width="100%">
  </picture>
</a>

<p align="center">
  <sub>nano-onto가 여러분의 에이전트를 규칙 안에 붙잡아 두고 있다면, ⭐ 하나가 다른 사람들이 이 프로젝트를 찾는 데 도움이 됩니다. MIT 라이선스.</sub>
</p>

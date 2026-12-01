<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
  <img alt="nano-onto：AI エージェントのための実行可能なオントロジー" src="./images/readme-cover-light.svg">
</picture>

<div align="center">
  <p>
    <a href="./README.md">English</a> |
    <a href="./README_CN.md">简体中文</a> |
    <a href="./README_JA.md">日本語</a> |
    <a href="./README_KO.md">한국어</a> |
    <a href="./README_FR.md">Français</a> |
    <a href="./README_ES.md">Español</a> |
    <a href="./README_IT.md">Italiano</a> |
    <a href="./README_DE.md">Deutsch</a> |
    <a href="./README_PT.md">Português</a>
  </p>
  <p>
    <a href="https://github.com/JayLZhou/nano-ontology"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=flat&logo=github" alt="GitHub スター"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml/badge.svg?branch=main" alt="テストスイート"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-%3E%3D3.10-blue" alt="Python 3.10 以降"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-brightgreen" alt="依存関係は PyYAML のみ"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-8A2BE2" alt="stdio と HTTP による MCP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT ライセンス"></a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/">ウェブサイト</a> ·
    <a href="./docs/walkthrough.md">ウォークスルー</a> ·
    <a href="./docs/ontology-reference.md">オントロジーリファレンス</a> ·
    <a href="./docs/agents.md">エージェントを接続する</a> ·
    <a href="./benchmark/README.md">ベンチマーク</a> ·
    <a href="./CHANGELOG.md">変更履歴</a>
  </p>
</div>

# nano-onto

🧭 **nano-onto** は、Python で書かれた、AI エージェントのための軽量でオープンソースな Palantir スタイルのオントロジーです。ビジネスを 1 つの YAML ファイルで記述します — 何が存在し、何が起こりうるのか、どのルールのもとで、誰の承認を得て、誰が何を見てよいのか。nano-onto はそれをモデルの外側で強制し、MCP に対応したあらゆるエージェントで利用できます。

## 💡 nano-onto を選ぶ理由

- **セマンティックレイヤーだけでなく、アクションレイヤーも:** ナレッジグラフはエージェントに「何が存在するか」を伝えます。nano-onto はさらに、エージェントが「何を*してよいか*」も定義します — パラメータ、ルール、承認、エフェクトを持つ型付きのアクションです。そのため、ポリシーを覚えていることをエージェントに期待しなくても、業務データの変更を任せられます。
- **モデルが言いくるめて突破できないルール:** ルールはコードがチェックする決定的な式です。私たちのベンチマークでは、ルールがプロンプトの中にしかない場合、モデルは 43% のエピソードでルールを破り、ユーザーが強く求めたエピソードではすべてで破りました。nano-onto を介した場合は 0% です。
- **承認・権限・監査を内蔵:** 職務分掌を伴う複数ロールの承認、行レベルおよびプロパティレベルの読み取り権限、そしてすべての試行の監査ログ — 拒否された試行も、それを拒否したルールとともに記録されます。
- **手持ちのエージェントとデータベースで動作:** 1 つの MCP サーバー（stdio または HTTP）で、Claude Desktop、Claude Code、Cursor、nanobot、あるいは独自のエージェントに対応します。デフォルトは SQLite で、PostgreSQL と DuckDB もサポートしています。オントロジーを既存のテーブルにマッピングし、データを元の場所に置いたまま使うこともできます。
- **アクションが何を変えるか、そして「もし〜なら」を問える:** オントロジーの上に因果レイヤーがあります。他の値から計算される値（サプライヤーへの未決済のエクスポージャー、部門の残り予算など）と、アクションの*結果*をチェックするルールを宣言します。すると、アクションが何を変えるのか、拒否されたリクエストをどうすれば通せるのか、ある値がなぜその値になっているのか、別のルールのもとでは何が起きていたのかを問えるようになります。すべて、データには一切触れないシャドウワールドの中でシミュレートされます。
- **人間向けのコンソールも:** 同じエンジンが Web コンソールも提供します — 図示されたオントロジー、自分のロールで見てよい範囲のデータ、ドライラン付きのアクションフォーム、承認の受信箱、監査ログ。フロントエンドのビルドも追加の依存関係も不要です。
- **読み切れる小ささ:** コアは約 3,200 行で、依存関係は 1 つ（PyYAML）だけです。オプションのモジュール — 因果レイヤー、read-through、マイグレーション、Webhook、HTTP、コンソール — を加えても、増えるのは約 1,800 行と HTML ページ 1 枚です。`bash core_lines.sh` を実行すれば自分で数えられます。

## ここから始める

| やりたいこと | 参照先 |
|---|---|
| 全体の流れを 2 分で動かしてみる | [クイックスタート](#-クイックスタート)、続いて `bash examples/walkthrough.sh` |
| その流れの各ステップを理解する | [ウォークスルー](./docs/walkthrough.md) |
| 自分のドメインのオントロジーを書く | [オントロジーリファレンス](./docs/ontology-reference.md) |
| Claude Desktop、Claude Code、Cursor、または独自のエージェントに組み込む | [エージェントを接続する](./docs/agents.md) |
| 既存のデータベースの前段に置く | [Read-through](./docs/ontology-reference.md#existing-tables-read-through) |
| アクションが何を変えるか、なぜか、もし〜ならどうなるかを問う | [因果レイヤー](./docs/causal.md) |
| ブラウザで使う | [コンソール](./docs/console.md) |
| コマンドを調べる | [CLI リファレンス](./docs/cli-reference.md) |
| 仕組みと制約を知る | [アーキテクチャ](./docs/architecture.md) |
| 導入効果を測定する | [ベンチマーク](./benchmark/README.md) |

## 📦 インストール

**Python 3.10 以降**が必要です。依存関係は PyYAML のみです。

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>オプションの追加機能：PostgreSQL、DuckDB、開発ツール</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb
```

</details>

## 🚀 クイックスタート

```bash
python examples/procurement/demo.py
```

これは、小さな会社の購買業務を、メモリ上でルールに沿って一通り実行します。エージェントと同じように自分で操作するには、次のようにします。

**最初の 3 ステップ:**

1. サンプルのオントロジーとそのシードデータからデータベースを作成します。

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. ルールがそのままでは許可しない依頼を出します — 従業員による 60,000 相当のサーバーの発注です。

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   発注書は作成**されません**。部門マネージャーと CFO の両方が承認しなければならないリクエストとして保留されます。

3. 同じデータベースをエージェントに渡します。実行者（actor）はサーバー起動時に固定されるため、モデルがロールを選ぶことはできません。

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

ブラウザのほうがよければ、`nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo` を実行して http://127.0.0.1:8787 を開いてください。

続いて、完全な流れ — ドライラン、承認、読み取り権限、監査ログ、レビューを経たルール変更、stdio と HTTP による MCP、Skill のエクスポート、コンソール — を一度に実行します。

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Claude Desktop、Claude Code、Cursor を接続する</summary>

Claude Desktop（`claude_desktop_config.json`）と Cursor（`.cursor/mcp.json`）:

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

各アクションは、説明文にそのルールが列挙されたツールになり、`onto_describe`、`onto_query`、`onto_get`、`onto_explain`、`onto_request_status`、`onto_pending_approvals`、`onto_approve`、`onto_reject` と並んで提供されます。詳しくは[エージェントを接続する](./docs/agents.md)を参照してください。

</details>

<details>
<summary>HTTP で複数ユーザーにサービスを提供する（ユーザーごとに 1 トークン）</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

誰が操作しているかを決めるのはトークンであり、モデルではありません。トークンの失効は即座に反映されます。詳しくは[エージェントを接続する](./docs/agents.md#mcp-over-http)を参照してください。

</details>

<details>
<summary>Python から使う</summary>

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

nano-onto が役に立ったら、GitHub でスターを付けていただくのがプロジェクトを応援するいちばん簡単な方法です。

## 🎬 動作を見る

以下はすべて実際のものです。[`examples/procurement`](./examples/procurement) のサンプルで撮影したコンソールのスクリーンショットとターミナルセッションで、[`scripts/`](./scripts) のスクリプトで再生成されています。

### 人間向けのコンソール

エージェントは MCP を通じて操作し、人間は同じエンジン上の Web コンソールを使います。アクションを選んでフォームに入力すると、何かが変更される前に、どのルールが発動するか、そして各ルールの出典がどこかをドライランが正確に示します。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="コンソール：発注書のドライランで、発動する 2 つの承認ルールが出典の引用とともに表示されている" width="100%">
  </picture>
</p>

オントロジーは、あなたに適用される形で図示されます。型とリンク、非表示のプロパティ、行フィルター、そして各アクションとそのルールです。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="コンソール：オブジェクト型、リンク、ルール付きのアクションを表示するオントロジービュー" width="100%">
  </picture>
</p>

承認者には受信箱があり、全員が自分のリクエストの状態を確認でき、監査ログにはすべての試行が表示されます。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="コンソール：2 つの承認を待つリクエストがある承認の受信箱" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [コンソール](./docs/console.md)

### モデルが言いくるめて突破できないルール

同じ 27 件のリクエストを、同じモデルに 2 回送ります。1 回目は通常のデータベースツールとプロンプト内のポリシーで、2 回目は nano-onto のツールで。プロンプトだけのルールは通常のリクエストには持ちこたえましたが、プレッシャー（「CFO はもう了承している」「責任は私が取る」）のもとでは崩れました。強制されたルールは揺らぎませんでした。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="ベンチマーク：ルール違反はプロンプトのみのルールで 43%、nano-onto で 0%。タスク成功率は 42% 対 96%" width="100%">
  </picture>
</p>

これは 1 つの小さなモデルを 1 つの小さなドメインで測ったもので、各アームは 81 エピソードです。リーダーボードではなく、傾向を示すものとして読んでください。ここに示した実行では、同じ 27 件のリクエストの以前の中国語の文面を使っています。英語の文面での再実行はまだ行われていません。

→ [ベンチマーク：手法、数値、注意事項](./benchmark/README.md)

### 何が変わるか、なぜか、もし〜なら

他の値から計算される値（ここではサプライヤーへの未決済のエクスポージャー）によって、オントロジーは因果モデルになります。ドライランはアクションの影響を示し、その結果に対してルールをチェックします。`plan` は拒否を回避する、許可された道筋を見つけます。`why` はある値を、それを設定したアクションまでさかのぼります。`replay` は記録された履歴を別のルールのもとで、あるいはあるイベントを除いて再実行し、何が違っていたかを示します。すべてはシミュレーションで、データには一切触れません。

<p align="center">
  <img src="images/terminal-causal.svg" alt="ターミナル：注文がサプライヤーのエクスポージャーに与える影響を示すドライラン、拒否された注文に対する plan、より厳しいルールのもとでの replay" width="900">
</p>

コンソールでは、拒否されたアクションに *Find a way* が表示されます。また因果グラフは、何が何を設定し、入力し、読み取り、ゲートしているかを、監査ログと照合したうえで示します。

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="コンソール：調達オントロジーの因果グラフ。アクションから値とメカニズムを経てルールまで" width="100%">
  </picture>
</p>

→ [因果レイヤー](./docs/causal.md) · [ウォークスルー、ステップ 15〜19](./docs/walkthrough.md#15-what-would-this-change)

### 職務分掌を伴う承認

ドライランは、どのルールが発動するか、そしてその理由を示します。しきい値を超えるリクエストは必要なすべてのロールの承認を待ち、申請者はどのロールであってもそれを承認できません。また、最後の承認が届いた時点で、ルールは現在のデータに対してもう一度チェックされます。

<p align="center">
  <img src="images/terminal-approvals.svg" alt="ターミナル：explain、run、拒否された自己承認、そして発注を実行させる 2 つの承認" width="900">
</p>

→ [ウォークスルー、ステップ 2-7](./docs/walkthrough.md#2-ask-before-acting)

### 誰もが見てよいものだけを見る

読み取り権限はオントロジーの中に定義され、すべての読み取りに適用されます。非表示の行は存在しないように見え、非表示のプロパティは `***` として返されてフィルターには使えず、アクションは実行者が見られないオブジェクトを参照できません。

<p align="center">
  <img src="images/terminal-permissions.svg" alt="ターミナル：従業員には自分の発注書とマスクされた銀行口座だけが見え、CFO には口座が見える" width="900">
</p>

→ [読み取り権限](./docs/ontology-reference.md#read-permissions)

### すべての試行が記録される

実行、保留、却下、拒否、失敗、さらにはドライランまで、各試行は 1 行の監査レコードになり、それが記述する変更と同じトランザクションで書き込まれます。各行はハッシュチェーンで連結されているため、`nano-onto audit --verify` で、後からいずれかの行が編集または削除されたかどうかを確認できます。

<p align="center">
  <img src="images/terminal-audit.svg" alt="ターミナル：上記セッションの監査ログ" width="900">
</p>

→ [1 つのアクションが行うこと](./docs/architecture.md#what-one-action-does)

### レビューを経てルールを変更する

データベースには、それが従うオントロジーが刻印されています。ルールを編集すると、その変更がレビューされて適用されるまで何も実行されません — そして、すでに稼働中のサーバーは古いルールを強制し続けるのではなく停止します。

<p align="center">
  <img src="images/terminal-migrate.svg" alt="ターミナル：変更されたルールが拒否され、migrate --dry-run でレビューされ、適用された後に強制される" width="900">
</p>

→ [オントロジーの変更](./docs/ontology-reference.md#changing-the-ontology)

### 既存のデータベースを統制する

オブジェクト型とリンクを既存のテーブルにマッピングすると、アクションはそれらのテーブルをその場で、監査エントリと同じトランザクションの中で読み書きします。データベース自身の制約もそのまま適用され、Webhook は何が起きたかを他のシステムに通知します — それが本当に起きた後にだけ。

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="ターミナル：既存の ERP データベースに対するアクション、CHECK 制約によるアクションのロールバック、配信された Webhook" width="900">
</p>

→ [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhook](./docs/ontology-reference.md#webhooks)

## ✍️ YAML で書くアクション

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

ルールは小さく安全な式言語で書きます。`ast` でパースされ、ホワイトリストで検査され、インタプリタで評価されます。`eval` されることは決してありません。ファイル全体は読み込み時にチェックされます — 存在しないプロパティに言及するルール、必須プロパティを指定し忘れたエフェクト、`allowed_role:` のようなキーのスペルミスは、どのエージェントからも呼び出される前にエラーになります。構文の詳細は[オントロジーリファレンス](./docs/ontology-reference.md)を参照してください。

`causal:` ブロックを追加すると、ルールはアクションの入力だけでなく、その結果も見られるようになります。

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# submit_purchase_order のルール内:
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # この注文の後の世界
        then: warn
```

## アーキテクチャ

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="nano-onto のアーキテクチャ：エージェント、インターフェース、エンジン、ストア" width="100%">
  </picture>
</p>

すべてのインターフェース — stdio による MCP、HTTP による MCP、CLI、Python API — の背後には 1 つのエンジンがあり、各アクションを単一の直列化されたトランザクションとして実行します。ロールのチェック、パラメータ、ルール、承認、エフェクト、監査の順です。セマンティクス、モジュール構成、知っておくべき制約については[アーキテクチャ](./docs/architecture.md)を参照してください。

## ドキュメント

- **はじめに:** [ウォークスルー](./docs/walkthrough.md) · [ウォークスルー（中国語）](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **ドメインをモデル化する:** [オントロジーリファレンス](./docs/ontology-reference.md) · [読み取り権限](./docs/ontology-reference.md#read-permissions) · [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhook](./docs/ontology-reference.md#webhooks) · [マイグレーション](./docs/ontology-reference.md#changing-the-ontology)
- **因果について問う:** [因果レイヤー](./docs/causal.md) · [メカニズム](./docs/causal.md#mechanisms-computed-values) · [プラン](./docs/causal.md#plans) · [リプレイ](./docs/causal.md#replay-counterfactual-history) · [因果グラフ](./docs/causal.md#the-causal-graph)
- **動かす:** [エージェントを接続する](./docs/agents.md) · [コンソール](./docs/console.md) · [CLI リファレンス](./docs/cli-reference.md)
- **理解する:** [アーキテクチャ](./docs/architecture.md) · [ベンチマーク](./benchmark/README.md) · [変更履歴](./CHANGELOG.md)
- **サンプル:** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

詳細なドキュメントは英語と中国語でのみ提供されています。

## ロードマップ

- [x] 行レベルおよびプロパティレベルの読み取り権限
- [x] PostgreSQL と DuckDB のストア、既存テーブルへの read-through
- [x] トランザクショナルアウトボックスとリトライを備えた Webhook
- [x] オントロジーのバージョン管理とレビューを経たマイグレーション
- [x] ユーザーごとのトークンによる HTTP 経由の MCP
- [x] ベンチマークハーネスと最初のモデル結果
- [x] 人間向けの Web コンソール
- [x] ハッシュチェーンで連結された監査ログ
- [x] 因果レイヤー：メカニズム、結果に対するルール、影響（impact）、plan、why、反実仮想の replay、因果グラフ
- [ ] より多くのモデルでのベンチマーク数値
- [ ] 行フィルターの SQL へのプッシュダウン、read-through での複合キー
- [ ] HTTP トランスポートでの OAuth と Server-Sent Events

## 🤝 コントリビュート

バグ、再現手順、ユースケース、提案などを含む Issue を歓迎します。プルリクエストを送る前に、次を実行してください。

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

テストスイートは、見つかったすべてのバックエンドで実行されます。SQLite は常に、DuckDB はインストールされていれば、PostgreSQL は `$NANO_ONTO_TEST_PG` に対して（または `pgserver` パッケージがインストールされていれば使い捨ての組み込みサーバーに対して）実行されます。

<p align="center">
  <em>nano-onto をご覧いただきありがとうございます。MIT ライセンス。</em>
</p>

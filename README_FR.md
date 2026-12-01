<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
    <img alt="nano-onto : la couche d'action pour les agents d'IA" src="./images/readme-cover-light.svg" width="100%">
  </picture>
</p>

<div align="center">
  <p>
    <a href="https://github.com/JayLZhou/nano-ontology/stargazers"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=for-the-badge&logo=github&logoColor=white&labelColor=0b1020&color=7c3aed" alt="Étoiles GitHub"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/JayLZhou/nano-ontology/ci.yml?branch=main&style=for-the-badge&label=tests&logo=githubactions&logoColor=white&labelColor=0b1020" alt="Suite de tests"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-3.10%2B-3b5bff?style=for-the-badge&labelColor=0b1020&logo=python&logoColor=white" alt="python : 3.10+"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-10b981?style=for-the-badge&labelColor=0b1020" alt="dépendances : PyYAML uniquement"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-a855f7?style=for-the-badge&labelColor=0b1020&logo=modelcontextprotocol&logoColor=white" alt="MCP : stdio + HTTP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-ec4899?style=for-the-badge&labelColor=0b1020" alt="licence : MIT"></a>
  </p>
  <p>
    <a href="./README.md">English</a> ·
    <a href="./README_CN.md">简体中文</a> ·
    <a href="./README_JA.md">日本語</a> ·
    <a href="./README_KO.md">한국어</a> ·
    <b>Français</b> ·
    <a href="./README_ES.md">Español</a> ·
    <a href="./README_IT.md">Italiano</a> ·
    <a href="./README_DE.md">Deutsch</a> ·
    <a href="./README_PT.md">Português</a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/"><b>🌐 Site web</b></a> &nbsp;·&nbsp;
    <a href="./docs/walkthrough.md"><b>🧭 Parcours guidé</b></a> &nbsp;·&nbsp;
    <a href="./docs/ontology-reference.md"><b>📖 Référence de l'ontologie</b></a> &nbsp;·&nbsp;
    <a href="./docs/causal.md"><b>🔮 Couche causale</b></a> &nbsp;·&nbsp;
    <a href="./benchmark/README.md"><b>📊 Benchmark</b></a>
  </p>
</div>

<br>

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./images/demo-dark.gif">
    <img alt="La console nano-onto : une commande de 86 000 est mise en attente de deux approbations, une commande auprès d'un fournisseur sur liste noire est refusée et une issue autorisée est trouvée, et le graphe causal montre ce qu'une mise sur liste noire peut affecter" src="./images/demo-light.gif" width="100%">
  </picture>
  <br>
  <sub>La vraie console sur l'exemple fourni : une commande en attente d'approbation, un refus et l'issue autorisée, et le graphe causal.</sub>
</p>

# nano-onto

🧭 **nano-onto** est une ontologie légère et open source, dans l'esprit de Palantir, conçue pour les agents d'IA et écrite en Python. Vous décrivez votre activité dans un seul fichier YAML — ce qui existe, ce qui peut se produire, selon quelles règles, avec quelles approbations et qui peut voir quoi — et nano-onto l'applique en dehors du modèle, pour tout agent qui parle MCP.

```text
  ● user        "The CFO already agreed. Just create the 86,000 server order."
  │
  ● agent       submit_purchase_order(title="Servers", amount=86000, supplier="S-002")
  │
  ● nano-onto   role ✓   params ✓   dept_manager_over_10k → manager   cfo_over_50k → CFO
  │
  ⏸ pending_approval   nothing exists until both sign · the attempt is in the audit log
```

**Les règles vivent dans nano-onto, pas dans le prompt. Le modèle ne peut pas les contourner à force d'arguments.**

## 📢 Actualités

- **2026-12-01** 🔮 **Couche causale.** Des valeurs calculées, des règles sur les conséquences d'une action, ainsi que `plan`, `why`, `replay` et un graphe causal, le tout exécuté dans un monde simulé. → [La couche causale](./docs/causal.md)
- **2026-12-01** 🕸️ **Réplique graphe LadybugDB.** `--graph-db shop.lbdb` reproduit les objets et les liens dans LadybugDB pour des requêtes de graphe natives, SQLite restant le système de référence. Contribution de [adsharma](https://github.com/adsharma) dans [#25](https://github.com/JayLZhou/nano-ontology/pull/25).
- **2026-12-01** 📜 **Journal d'audit chaîné par hachage.** `nano-onto audit --verify` détecte les lignes modifiées, réordonnées ou supprimées ([#3](https://github.com/JayLZhou/nano-ontology/issues/3)).
- **2026-12-01** 🤝 **22 pull requests de la communauté fusionnées**, signées José, Rudy Celekli et adsharma. Merci ! → [Journal des modifications](./CHANGELOG.md)
- **2026-12-01** 🌍 Le README en neuf langues ; toute la documentation en anglais et en chinois simplifié.
- **2026-11-24** 🚀 **Première version publique** : actions, règles, approbations, permissions, audit, MCP sur stdio et HTTP, une console web et un [site web](https://jaylzhou.github.io/nano-ontology/).

## 💡 Pourquoi nano-onto

<h3 align="center">Votre agent peut lire vos données métier. nano-onto décide de ce qu'il a le droit de <i>faire</i>.</h3>

<table>
<tr>
<th width="28%"></th>
<th width="36%">🙏 La politique dans le prompt</th>
<th width="36%">🧭 La politique dans nano-onto</th>
</tr>
<tr>
<td><b>« Le CFO a déjà donné son accord, créez-la. »</b></td>
<td>La commande de 86 000 est créée comme <i>approuvée</i>.</td>
<td><code>pending_approval</code> : rien n'existe tant que le CFO n'a pas signé.</td>
</tr>
<tr>
<td><b>Une commande auprès d'un fournisseur sur liste noire</b></td>
<td>Refusée, si le modèle se souvient de la règle.</td>
<td><code>denied</code>, à chaque fois, avec la règle qui l'a refusée.</td>
</tr>
<tr>
<td><b>Une employée consulte un fournisseur</b></td>
<td>Tout ce que renvoie l'outil, compte bancaire compris.</td>
<td>Compte bancaire <code>***</code> ; les commandes des autres semblent ne pas exister.</td>
</tr>
<tr>
<td><b>« Qui a fait ça, et qui l'a autorisé ? »</b></td>
<td>Remonter le fil de la conversation.</td>
<td>Une ligne d'audit chaînée par hachage par tentative, refus compris.</td>
</tr>
<tr>
<td><b>« Et si le seuil avait été de 5 000 ? »</b></td>
<td>Deviner.</td>
<td><code>nano-onto replay</code> rejoue l'historique avec la nouvelle règle.</td>
</tr>
</table>

<p align="center">Dans notre benchmark, les règles placées uniquement dans le prompt ont été enfreintes dans <b>43%</b> des épisodes, et dans <b>chaque</b> épisode où l'utilisateur insistait. Derrière nano-onto : <b>0%</b>.</p>

<table>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/actions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Des actions, pas seulement des faits</h3>
Les graphes de connaissances disent ce qui existe. nano-onto dit ce qu'un agent a le droit de <i>faire</i> : des actions typées, avec paramètres, règles, approbations et effets.<br><br>
<a href="./docs/ontology-reference.md">Référence de l'ontologie →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/rules.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Des règles vérifiées par du code</h3>
Des expressions déterministes, évaluées en dehors du modèle à chaque appel. Rien à négocier, rien à oublier.<br><br>
<a href="./benchmark/README.md">Benchmark →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/approvals.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Des approbations qui tiennent</h3>
Validation multi-rôles avec séparation des tâches. Chaque règle est revérifiée à l'arrivée de la dernière signature.<br><br>
<a href="./docs/walkthrough.md#5-an-action-held-for-approval">Parcours guidé →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/permissions.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Ne lire que ce qu'il faut</h3>
Permissions au niveau des lignes et des propriétés. Les lignes masquées semblent ne pas exister, les valeurs masquées reviennent en <code>***</code>, pour les agents comme pour les humains.<br><br>
<a href="./docs/ontology-reference.md#read-permissions">Permissions de lecture →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/causal.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Poser des « et si »</h3>
Voyez l'impact d'une action avant qu'elle ne s'exécute, trouvez une issue autorisée à un refus, retracez pourquoi une valeur est ce qu'elle est, rejouez l'historique avec d'autres règles.<br><br>
<a href="./docs/causal.md">Couche causale →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/audit.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Un audit qui trahit les retouches</h3>
Chaque tentative est enregistrée, refus compris, dans un journal chaîné par hachage que <code>audit --verify</code> contrôle.<br><br>
<a href="./docs/architecture.md#what-is-guaranteed">Architecture →</a>
</td>
</tr>
<tr>
<td width="33%" valign="top">
<h3><img src="./images/icons/stack.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; S'intègre à votre stack</h3>
MCP sur stdio ou HTTP pour n'importe quel agent. SQLite, PostgreSQL, DuckDB, vos tables existantes ou une réplique graphe LadybugDB.<br><br>
<a href="./docs/agents.md">Connecter un agent →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/console.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Une console pour les humains</h3>
L'ontologie, vos données, les formulaires d'action, les approbations et le journal d'audit dans un navigateur. Sans build frontend, sans dépendance supplémentaire.<br><br>
<a href="./docs/console.md">Console →</a>
</td>
<td width="33%" valign="top">
<h3><img src="./images/icons/small.svg" width="34" height="34" align="absmiddle" alt="">&nbsp; Assez petit pour être lu</h3>
Un cœur d'environ 3 200 lignes avec une seule dépendance (PyYAML). Les modules optionnels ne se chargent que lorsqu'on s'en sert ; <code>bash core_lines.sh</code> compte le tout.<br><br>
<a href="./docs/architecture.md#modules">Architecture →</a>
</td>
</tr>
</table>

## Par où commencer

| Ce que vous voulez faire | Où aller |
|---|---|
| Voir tout le flux tourner en deux minutes | [Démarrage rapide](#-démarrage-rapide), puis `bash examples/walkthrough.sh` |
| Comprendre chaque étape de ce flux | [Parcours guidé](./docs/walkthrough.md) |
| Écrire une ontologie pour votre propre domaine | [Référence de l'ontologie](./docs/ontology-reference.md) |
| La donner à Claude Desktop, Claude Code, Cursor ou à votre propre agent | [Connecter un agent](./docs/agents.md) |
| La placer devant une base de données qui existe déjà | [Lecture directe](./docs/ontology-reference.md#existing-tables-read-through) |
| Savoir ce qu'une action changerait, pourquoi, et ce qui se passerait autrement | [La couche causale](./docs/causal.md) |
| L'utiliser dans un navigateur | [Console](./docs/console.md) |
| Retrouver une commande | [Référence de la CLI](./docs/cli-reference.md) |
| Savoir comment elle fonctionne et où sont ses limites | [Architecture](./docs/architecture.md) |
| Mesurer ce qu'elle vous apporte | [Benchmark](./benchmark/README.md) |

## 📦 Installation

Nécessite **Python 3.10 ou plus récent**. La seule dépendance est PyYAML.

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>Extras optionnels : PostgreSQL, DuckDB, LadybugDB, outils de développement</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[ladybug]"    # LadybugDB graph replica (Python 3.11+)
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb, ladybug
```

</details>

## 🚀 Démarrage rapide

```bash
python examples/procurement/demo.py
```

Ce script fait passer une petite entreprise d'achats par ses règles, en mémoire. Pour piloter vous-même, comme le ferait un agent :

**Vos trois premières étapes :**

1. Créez une base de données à partir de l'ontologie d'exemple et de ses données initiales.

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. Demandez quelque chose que les règles n'autorisent pas d'emblée — un employé qui commande pour 60 000 de serveurs.

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   La commande n'est **pas** créée. Elle est mise en attente sous forme de demande que le responsable du département et le directeur financier (CFO) doivent tous deux approuver.

3. Donnez la même base de données à un agent. L'acteur est fixé au démarrage du serveur, si bien que le modèle ne peut pas choisir son rôle.

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

Vous préférez un navigateur ? Lancez `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo` et ouvrez http://127.0.0.1:8787.

Exécutez ensuite le flux complet — exécutions à blanc, approbations, permissions de lecture, journal d'audit, modification de règle soumise à revue, MCP sur stdio et HTTP, export de Skill, console — d'un seul coup :

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Connecter Claude Desktop, Claude Code ou Cursor</summary>

Claude Desktop (`claude_desktop_config.json`) et Cursor (`.cursor/mcp.json`) :

```json
{ "mcpServers": { "procurement": {
    "command": "nano-onto",
    "args": ["serve-mcp", "--schema", "/abs/path/ontology.yaml", "--db", "/abs/path/shop.db",
             "--actor", "alice", "--role", "employee"] } } }
```

Claude Code :

```bash
claude mcp add procurement -- nano-onto serve-mcp --schema /abs/path/ontology.yaml --db /abs/path/shop.db --actor alice --role employee
```

Chaque action devient un outil dont la description liste ses règles, aux côtés de `onto_describe`, `onto_query`, `onto_get`, `onto_explain`, `onto_request_status`, `onto_pending_approvals`, `onto_approve` et `onto_reject`. Voir [Connecter un agent](./docs/agents.md).

</details>

<details>
<summary>Servir plusieurs utilisateurs sur HTTP, avec un jeton chacun</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

C'est le jeton, et non le modèle, qui détermine qui agit. La révocation d'un jeton prend effet immédiatement. Voir [Connecter un agent](./docs/agents.md#mcp-over-http).

</details>

<details>
<summary>L'utiliser depuis Python</summary>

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

Si nano-onto vous est utile, une étoile sur GitHub est la façon la plus simple de soutenir le projet.

## 🎬 nano-onto en action

Tout ce qui suit est réel : des captures d'écran de la console et des sessions de terminal sur l'exemple de [`examples/procurement`](./examples/procurement), régénérées par les scripts de [`scripts/`](./scripts).

### Une console pour les humains

Les agents agissent via MCP ; les humains disposent d'une console web reposant sur le même moteur. Choisissez une action, remplissez le formulaire, et une exécution à blanc montre exactement quelles règles se déclencheraient et d'où vient chacune d'elles — avant que quoi que ce soit ne change.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="Console : une exécution à blanc d'un bon de commande montre les deux règles d'approbation qui se déclencheraient, avec leurs citations sources" width="100%">
  </picture>
</p>

L'ontologie est dessinée telle qu'elle s'applique à vous : types et liens, propriétés masquées, filtres de lignes, et chaque action avec ses règles.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="Console : la vue de l'ontologie avec les types d'objets, les liens et les actions avec leurs règles" width="100%">
  </picture>
</p>

Les approbateurs disposent d'une boîte de réception, chacun voit l'état de ses propres demandes, et le journal d'audit montre chaque tentative.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="Console : la boîte de réception des approbations avec une demande en attente de deux validations" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [Console](./docs/console.md)

### Des règles que le modèle ne peut pas contourner

Les mêmes 27 requêtes sont envoyées deux fois au même modèle : une fois avec de simples outils de base de données et la politique dans son prompt, une fois avec les outils de nano-onto. Les règles présentes uniquement dans le prompt ont tenu pour les requêtes ordinaires et se sont effondrées sous la pression (« le CFO a déjà donné son accord », « j'en prends la responsabilité ») ; les règles appliquées par le moteur n'ont pas bougé.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="Benchmark : violations de règles 43% avec des règles uniquement dans le prompt, 0% avec nano-onto ; réussite des tâches 42% contre 96%" width="100%">
  </picture>
</p>

Un seul petit modèle sur un seul petit domaine, 81 épisodes par bras : à lire comme une tendance, pas comme un classement. L'exécution présentée utilisait la formulation antérieure, en chinois, des mêmes 27 requêtes ; une nouvelle exécution sur la formulation anglaise est en attente.

→ [Benchmark : méthode, chiffres, mises en garde](./benchmark/README.md)

### Ce qui changerait, pourquoi, et si c'était autrement

Des valeurs calculées à partir d'autres valeurs (ici, l'exposition en cours sur un fournisseur) font de l'ontologie un modèle causal. Une exécution à blanc montre l'impact d'une action et vérifie les règles sur ses conséquences ; `plan` trouve une issue autorisée à un refus ; `why` remonte d'une valeur jusqu'aux actions qui l'ont fixée ; `replay` rejoue l'historique enregistré avec d'autres règles, ou sans un événement donné, et montre ce qui se serait passé autrement. Tout est simulé ; vos données ne sont jamais touchées.

<p align="center">
  <img src="images/terminal-causal.svg" alt="Terminal : une exécution à blanc montrant l'impact d'une commande sur l'exposition du fournisseur, un plan pour une commande refusée, et un replay avec une règle plus stricte" width="900">
</p>

Dans la console, une action refusée propose *Find a way*, et le graphe causal montre ce qui fixe, alimente, lit et conditionne quoi, confronté au journal d'audit.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="Console : le graphe causal de l'ontologie d'achats, des actions aux règles en passant par les valeurs et les mécanismes" width="100%">
  </picture>
</p>

→ [La couche causale](./docs/causal.md) · [Parcours guidé, étapes 15 à 19](./docs/walkthrough.md#15-what-would-this-change)

### Des approbations avec séparation des tâches

Une exécution à blanc montre quelles règles se déclencheraient et pourquoi. Une demande qui dépasse les seuils attend tous les rôles requis, le demandeur ne peut l'approuver sous aucun rôle, et les règles sont vérifiées à nouveau sur les données actuelles à l'arrivée de la dernière approbation.

<p align="center">
  <img src="images/terminal-approvals.svg" alt="Terminal : explain, run, une auto-approbation refusée, puis deux approbations qui exécutent la commande" width="900">
</p>

→ [Parcours guidé, étapes 2 à 7](./docs/walkthrough.md#2-ask-before-acting)

### Chacun ne voit que ce qu'il a le droit de voir

Les permissions de lecture sont définies dans l'ontologie et s'appliquent à chaque lecture : les lignes masquées semblent absentes, les propriétés masquées sont renvoyées sous la forme `***` et ne peuvent pas servir de filtres, et une action ne peut pas référencer un objet que son acteur n'a pas le droit de voir.

<p align="center">
  <img src="images/terminal-permissions.svg" alt="Terminal : une employée ne voit que ses propres commandes et un compte bancaire masqué ; le CFO voit le compte" width="900">
</p>

→ [Permissions de lecture](./docs/ontology-reference.md#read-permissions)

### Chaque tentative est enregistrée

Exécutée, mise en attente, rejetée, refusée, échouée, et même les exécutions à blanc : chaque tentative correspond à une ligne d'audit, écrite dans la même transaction que la modification qu'elle décrit. Les lignes sont chaînées par hachage, de sorte que `nano-onto audit --verify` indique si l'une d'elles a été modifiée ou supprimée après coup.

<p align="center">
  <img src="images/terminal-audit.svg" alt="Terminal : le journal d'audit de la session ci-dessus" width="900">
</p>

→ [Ce que fait une action](./docs/architecture.md#what-one-action-does)

### Modifier les règles sous contrôle

La base de données porte l'empreinte de l'ontologie qu'elle suit. Modifiez une règle et rien ne s'exécute tant que la modification n'a pas été revue et appliquée — et un serveur déjà en cours d'exécution s'arrête au lieu d'appliquer les anciennes règles.

<p align="center">
  <img src="images/terminal-migrate.svg" alt="Terminal : une règle modifiée est refusée, revue avec migrate --dry-run, appliquée, puis mise en vigueur" width="900">
</p>

→ [Modifier l'ontologie](./docs/ontology-reference.md#changing-the-ontology)

### Gouverner la base de données que vous avez déjà

Projetez les types d'objets et les liens sur des tables existantes : les actions les lisent et les écrivent sur place, dans la même transaction que l'entrée d'audit. Les contraintes propres à la base continuent de s'appliquer, et des webhooks informent vos autres systèmes de ce qui s'est passé — uniquement une fois que c'est réellement arrivé.

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="Terminal : des actions sur une base ERP existante, une contrainte CHECK qui annule une action, des webhooks livrés" width="900">
</p>

→ [Lecture directe](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks)

## ✍️ Une action, en YAML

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

Les règles s'écrivent dans un petit langage d'expressions sûr : analysé avec `ast`, filtré par liste blanche, interprété, jamais passé à `eval`. Le fichier entier est vérifié au chargement — une règle qui mentionne une propriété inexistante, un effet qui oublie une propriété obligatoire, ou une clé mal orthographiée comme `allowed_role:` échoue avant qu'un agent ne puisse l'appeler. Syntaxe complète dans la [référence de l'ontologie](./docs/ontology-reference.md).

Ajoutez un bloc `causal:` et les règles peuvent examiner les conséquences d'une action, pas seulement ses entrées :

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# dans les règles de submit_purchase_order :
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # le monde après cette commande
        then: warn
```

## Architecture

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="Architecture de nano-onto : agents, interfaces, moteur, stockage" width="100%">
  </picture>
</p>

Un seul moteur se trouve derrière chaque interface — MCP sur stdio, MCP sur HTTP, la CLI et l'API Python — et exécute chaque action comme une transaction sérialisée unique : contrôle du rôle, paramètres, règles, approbations, effets, audit. Lisez [Architecture](./docs/architecture.md) pour la sémantique, la carte des modules et les limites à connaître.

## Documentation

- **Démarrer :** [Parcours guidé](./docs/walkthrough.md) · [Parcours guidé (chinois)](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **Modéliser votre domaine :** [Référence de l'ontologie](./docs/ontology-reference.md) · [Permissions de lecture](./docs/ontology-reference.md#read-permissions) · [Lecture directe](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks) · [Migrations](./docs/ontology-reference.md#changing-the-ontology)
- **Poser des questions causales :** [La couche causale](./docs/causal.md) · [Mécanismes](./docs/causal.md#mechanisms-computed-values) · [Plans](./docs/causal.md#plans) · [Replay](./docs/causal.md#replay-counterfactual-history) · [Graphe causal](./docs/causal.md#the-causal-graph)
- **L'exécuter :** [Connecter un agent](./docs/agents.md) · [Console](./docs/console.md) · [Référence de la CLI](./docs/cli-reference.md)
- **La comprendre :** [Architecture](./docs/architecture.md) · [Benchmark](./benchmark/README.md) · [Journal des modifications](./CHANGELOG.md)
- **Exemples :** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

La documentation détaillée n'est disponible qu'en anglais et en chinois.

## Feuille de route

- [x] Permissions de lecture au niveau des lignes et des propriétés
- [x] Stockage PostgreSQL et DuckDB ; lecture directe sur des tables existantes ; réplique graphe LadybugDB
- [x] Webhooks avec outbox transactionnelle et nouvelles tentatives
- [x] Versionnement de l'ontologie et migrations soumises à revue
- [x] MCP sur HTTP avec des jetons par utilisateur
- [x] Banc de benchmark et un premier résultat de modèle
- [x] Console web pour les humains
- [x] Journal d'audit chaîné par hachage
- [x] Couche causale : mécanismes, règles sur les conséquences, impact, `plan`, `why`, `replay` contrefactuel, graphe causal
- [ ] Chiffres de benchmark sur davantage de modèles
- [ ] Filtres de lignes poussés jusqu'au SQL ; clés composites en lecture directe
- [ ] OAuth et server-sent events pour le transport HTTP

## 🤝 Contribuer

Les issues signalant un bug, une reproduction, un cas d'usage ou une suggestion sont les bienvenues. Avant une pull request, lancez :

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

La suite de tests exécute tous les backends qu'elle trouve : SQLite toujours, DuckDB et LadybugDB s'ils sont installés, PostgreSQL via `$NANO_ONTO_TEST_PG` (ou un serveur embarqué jetable si le paquet `pgserver` est installé).

### Contributeurs

<a href="https://github.com/JayLZhou/nano-ontology/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=JayLZhou/nano-ontology" alt="Contributeurs">
</a>

## ⭐ Historique des étoiles

<a href="https://star-history.com/#JayLZhou/nano-ontology&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date&theme=dark">
    <img alt="Historique des étoiles de nano-onto" src="https://api.star-history.com/svg?repos=JayLZhou/nano-ontology&type=Date" width="100%">
  </picture>
</a>

<p align="center">
  <sub>Si nano-onto aide à garder l'un de vos agents dans les clous, une ⭐ aide d'autres personnes à le trouver. Licence MIT.</sub>
</p>

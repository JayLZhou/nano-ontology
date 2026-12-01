<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
  <img alt="nano-onto: ausführbare Ontologie für KI-Agenten" src="./images/readme-cover-light.svg">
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
    <a href="https://github.com/JayLZhou/nano-ontology"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=flat&logo=github" alt="GitHub-Sterne"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml/badge.svg?branch=main" alt="Testsuite"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-%3E%3D3.10-blue" alt="Python 3.10 oder neuer"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-brightgreen" alt="Eine Abhängigkeit: PyYAML"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-8A2BE2" alt="MCP über stdio und HTTP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT-Lizenz"></a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/">Website</a> ·
    <a href="./docs/walkthrough.md">Walkthrough</a> ·
    <a href="./docs/ontology-reference.md">Ontologie-Referenz</a> ·
    <a href="./docs/agents.md">Agent anbinden</a> ·
    <a href="./benchmark/README.md">Benchmark</a> ·
    <a href="./CHANGELOG.md">Changelog</a>
  </p>
</div>

# nano-onto

🧭 **nano-onto** ist eine schlanke, quelloffene Ontologie im Stil von Palantir für KI-Agenten, geschrieben in Python. Das eigene Geschäft wird in einer einzigen YAML-Datei beschrieben – was existiert, was geschehen darf, nach welchen Regeln, mit wessen Genehmigung und wer was sehen darf –, und nano-onto setzt das außerhalb des Modells durch, für jeden Agenten, der MCP spricht.

## 💡 Warum nano-onto

- **Die Aktionsebene, nicht nur die semantische Ebene:** Wissensgraphen sagen einem Agenten, was existiert. nano-onto legt außerdem fest, was er *tun* darf – typisierte Aktionen mit Parametern, Regeln, Genehmigungen und Effekten –, sodass ein Agent Geschäftsdaten ändern kann, ohne dass man sich darauf verlassen muss, dass er sich an die Richtlinien erinnert.
- **Regeln, die sich das Modell nicht wegreden kann:** Regeln sind deterministische Ausdrücke, die von Code geprüft werden. Standen die Regeln nur im Prompt, brach ein Modell in unserem Benchmark in 43% der Episoden eine davon, und zwar in jeder Episode, in der der Nutzer Druck machte; hinter nano-onto: 0%.
- **Genehmigungen, Berechtigungen und Audit eingebaut:** Genehmigungen durch mehrere Rollen mit Funktionstrennung, Leseberechtigungen auf Zeilen- und Eigenschaftsebene und ein Audit-Log jedes Versuchs – auch der abgelehnten, samt der Regel, die sie abgelehnt hat.
- **Funktioniert mit vorhandenen Agenten und Datenbanken:** Ein MCP-Server (stdio oder HTTP) für Claude Desktop, Claude Code, Cursor, nanobot oder einen eigenen Agenten. Standardmäßig SQLite, PostgreSQL und DuckDB werden unterstützt; alternativ lässt sich die Ontologie auf bestehende Tabellen abbilden, und die Daten bleiben, wo sie sind.
- **Fragen, was eine Aktion ändern würde – und was wäre, wenn:** Eine kausale Ebene über der Ontologie. Man deklariert Werte, die aus anderen berechnet werden (das offene Bestellvolumen bei einem Lieferanten, das Restbudget einer Abteilung), und Regeln, die die *Folgen* einer Aktion prüfen. Dann lässt sich fragen, was eine Aktion ändern würde, wie ein abgelehnter Antrag doch noch durchgehen könnte, warum ein Wert so ist, wie er ist, und was unter anderen Regeln passiert wäre – alles simuliert in einer Schattenwelt, die die eigenen Daten nie berührt.
- **Auch eine Konsole für Menschen:** Dieselbe Engine stellt eine Web-Konsole bereit – die Ontologie als Diagramm, die Daten so, wie die eigene Rolle sie sehen darf, Aktionsformulare mit Probelauf, ein Genehmigungs-Posteingang und das Audit-Log – ohne Frontend-Build und ohne zusätzliche Abhängigkeit.
- **Klein genug zum Lesen:** Ein Kern von rund 3.200 Zeilen mit einer einzigen Abhängigkeit (PyYAML); optionale Module – die kausale Ebene, Read-through, Migrationen, Webhooks, HTTP, die Konsole – kommen auf etwa 1.800 Zeilen und eine HTML-Seite. Mit `bash core_lines.sh` lässt sich das selbst nachzählen.

## Einstieg

| Ziel | Wo es weitergeht |
|---|---|
| Den ganzen Ablauf in zwei Minuten laufen sehen | [Schnellstart](#-schnellstart), danach `bash examples/walkthrough.sh` |
| Jeden Schritt dieses Ablaufs verstehen | [Walkthrough](./docs/walkthrough.md) |
| Eine Ontologie für die eigene Domäne schreiben | [Ontologie-Referenz](./docs/ontology-reference.md) |
| Claude Desktop, Claude Code, Cursor oder einem eigenen Agenten zur Verfügung stellen | [Agent anbinden](./docs/agents.md) |
| Einer bereits bestehenden Datenbank vorschalten | [Read-through](./docs/ontology-reference.md#existing-tables-read-through) |
| Fragen, was eine Aktion ändern würde, warum, und was wäre, wenn | [Die kausale Ebene](./docs/causal.md) |
| Im Browser verwenden | [Konsole](./docs/console.md) |
| Einen Befehl nachschlagen | [CLI-Referenz](./docs/cli-reference.md) |
| Verstehen, wie es funktioniert und wo seine Grenzen liegen | [Architektur](./docs/architecture.md) |
| Messen, was es bringt | [Benchmark](./benchmark/README.md) |

## 📦 Installation

Voraussetzung ist **Python 3.10 oder neuer**. Die einzige Abhängigkeit ist PyYAML.

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>Optionale Extras: PostgreSQL, DuckDB, Entwicklungswerkzeuge</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb
```

</details>

## 🚀 Schnellstart

```bash
python examples/procurement/demo.py
```

Damit durchläuft ein kleines Einkaufsunternehmen seine Regeln im Arbeitsspeicher. Wer es selbst steuern möchte, so wie ein Agent es täte:

**Die ersten drei Schritte:**

1. Eine Datenbank aus der Beispiel-Ontologie und ihren Seed-Daten anlegen.

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. Etwas anfordern, das die Regeln nicht ohne Weiteres erlauben – ein Mitarbeiter bestellt Server im Wert von 60.000.

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   Die Bestellung wird **nicht** angelegt. Sie wird als Antrag zurückgehalten, den sowohl der Abteilungsleiter als auch der CFO genehmigen müssen.

3. Dieselbe Datenbank einem Agenten übergeben. Der Akteur wird beim Start des Servers festgelegt, sodass das Modell keine Rolle wählen kann.

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

Lieber im Browser? `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo` ausführen und http://127.0.0.1:8787 öffnen.

Anschließend den kompletten Ablauf in einem Durchgang ausführen – Probeläufe, Genehmigungen, Leseberechtigungen, das Audit-Log, eine geprüfte Regeländerung, MCP über stdio und HTTP, ein Skill-Export, die Konsole:

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Claude Desktop, Claude Code oder Cursor anbinden</summary>

Claude Desktop (`claude_desktop_config.json`) und Cursor (`.cursor/mcp.json`):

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

Jede Aktion wird zu einem Tool, dessen Beschreibung ihre Regeln auflistet, neben `onto_describe`, `onto_query`, `onto_get`, `onto_explain`, `onto_request_status`, `onto_pending_approvals`, `onto_approve` und `onto_reject`. Siehe [Agent anbinden](./docs/agents.md).

</details>

<details>
<summary>Viele Nutzer über HTTP bedienen, mit je einem Token</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

Wer handelt, entscheidet das Token, nicht das Modell. Ein widerrufenes Token verliert sofort seine Gültigkeit. Siehe [Agent anbinden](./docs/agents.md#mcp-over-http).

</details>

<details>
<summary>Aus Python verwenden</summary>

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

Wer nano-onto nützlich findet, kann das Projekt am einfachsten mit einem Stern auf GitHub unterstützen.

## 🎬 In Aktion

Alles Folgende ist echt: Screenshots der Konsole und Terminal-Sitzungen mit dem Beispiel in [`examples/procurement`](./examples/procurement), neu erzeugt von den Skripten in [`scripts/`](./scripts).

### Eine Konsole für Menschen

Agenten handeln über MCP; Menschen bekommen eine Web-Konsole auf derselben Engine. Eine Aktion auswählen, das Formular ausfüllen – und ein Probelauf zeigt genau, welche Regeln greifen würden und woher jede einzelne stammt, bevor sich irgendetwas ändert.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="Konsole: Ein Probelauf einer Bestellung zeigt die beiden Genehmigungsregeln, die greifen würden, mit ihren Quellzitaten" width="100%">
  </picture>
</p>

Die Ontologie wird so dargestellt, wie sie für die eigene Rolle gilt: Typen und Links, verborgene Eigenschaften, Zeilenfilter und jede Aktion mit ihren Regeln.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="Konsole: die Ontologie-Ansicht mit Objekttypen, Links und Aktionen samt ihren Regeln" width="100%">
  </picture>
</p>

Genehmigende erhalten einen Posteingang, alle sehen den Status ihrer eigenen Anträge, und das Audit-Log zeigt jeden Versuch.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="Konsole: der Genehmigungs-Posteingang mit einem Antrag, der auf zwei Freigaben wartet" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [Konsole](./docs/console.md)

### Regeln, die sich das Modell nicht wegreden kann

Dieselben 27 Anfragen gehen zweimal an dasselbe Modell: einmal mit einfachen Datenbank-Tools und der Richtlinie im Prompt, einmal mit den Tools von nano-onto. Regeln, die nur im Prompt standen, hielten bei gewöhnlichen Anfragen und brachen unter Druck ein („der CFO hat schon zugestimmt“, „ich nehme das auf meine Kappe“); durchgesetzte Regeln gaben nicht nach.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="Benchmark: Regelverstöße 43% mit Regeln nur im Prompt, 0% mit nano-onto; Aufgabenerfolg 42% gegenüber 96%" width="100%">
  </picture>
</p>

Ein kleines Modell auf einer kleinen Domäne, 81 Episoden pro Arm – als Tendenz zu lesen, nicht als Rangliste. Der gezeigte Lauf verwendete die frühere chinesischsprachige Formulierung derselben 27 Anfragen; ein erneuter Lauf mit der englischen Formulierung steht noch aus.

→ [Benchmark: Methode, Zahlen, Einschränkungen](./benchmark/README.md)

### Fragen, was sich ändern würde, warum, und was wäre, wenn

Werte, die aus anderen Werten berechnet werden (hier das offene Bestellvolumen bei einem Lieferanten), machen die Ontologie zu einem kausalen Modell. Ein Probelauf zeigt die Auswirkungen einer Aktion und prüft Regeln anhand ihrer Folgen; `plan` findet einen zulässigen Weg an einer Ablehnung vorbei; `why` führt einen Wert auf die Aktionen zurück, die ihn gesetzt haben; `replay` spielt die aufgezeichnete Historie unter anderen Regeln oder ohne ein bestimmtes Ereignis erneut ab und zeigt, was anders gelaufen wäre. Alles ist simuliert; die Daten selbst werden nie angerührt.

<p align="center">
  <img src="images/terminal-causal.svg" alt="Terminal: Ein Probelauf zeigt die Auswirkung einer Bestellung auf das offene Bestellvolumen beim Lieferanten, dazu ein Plan für eine abgelehnte Bestellung und ein Replay unter einer strengeren Regel" width="900">
</p>

In der Konsole bietet eine abgelehnte Aktion *Find a way* an, und der Kausalgraph zeigt, was was setzt, speist, liest und absichert – abgeglichen mit dem Audit-Log.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="Konsole: der Kausalgraph der Beschaffungs-Ontologie, von den Aktionen über Werte und Mechanismen bis zu den Regeln" width="100%">
  </picture>
</p>

→ [Die kausale Ebene](./docs/causal.md) · [Walkthrough, Schritte 15–19](./docs/walkthrough.md#15-what-would-this-change)

### Genehmigungen mit Funktionstrennung

Ein Probelauf zeigt, welche Regeln greifen würden und warum. Ein Antrag oberhalb der Schwellenwerte wartet auf jede erforderliche Rolle, der Antragsteller kann ihn unter keiner Rolle selbst genehmigen, und wenn die letzte Genehmigung eintrifft, werden die Regeln erneut gegen die aktuellen Daten geprüft.

<p align="center">
  <img src="images/terminal-approvals.svg" alt="Terminal: explain, run, eine abgelehnte Selbstgenehmigung, dann zwei Genehmigungen, die die Bestellung ausführen" width="900">
</p>

→ [Walkthrough, Schritte 2-7](./docs/walkthrough.md#2-ask-before-acting)

### Alle sehen nur, was sie sehen dürfen

Leseberechtigungen sind in der Ontologie festgelegt und gelten für jeden Lesezugriff: Verborgene Zeilen erscheinen als nicht vorhanden, verborgene Eigenschaften kommen als `***` zurück und lassen sich nicht als Filter verwenden, und eine Aktion kann kein Objekt referenzieren, das ihr Akteur nicht sehen darf.

<p align="center">
  <img src="images/terminal-permissions.svg" alt="Terminal: Eine Mitarbeiterin sieht nur ihre eigenen Bestellungen und ein maskiertes Bankkonto; der CFO sieht das Konto" width="900">
</p>

→ [Leseberechtigungen](./docs/ontology-reference.md#read-permissions)

### Jeder Versuch wird protokolliert

Ausgeführt, zurückgehalten, verweigert, abgelehnt, fehlgeschlagen, sogar Probeläufe: Jeder Versuch ist eine Audit-Zeile, geschrieben in derselben Transaktion wie die Änderung, die sie beschreibt. Die Zeilen sind per Hash verkettet, sodass `nano-onto audit --verify` zeigt, ob eine davon nachträglich bearbeitet oder entfernt wurde.

<p align="center">
  <img src="images/terminal-audit.svg" alt="Terminal: das Audit-Log der obigen Sitzung" width="900">
</p>

→ [Was eine einzelne Aktion tut](./docs/architecture.md#what-one-action-does)

### Regeln nur nach Prüfung ändern

Die Datenbank trägt einen Stempel der Ontologie, der sie folgt. Wird eine Regel bearbeitet, läuft nichts mehr, bis die Änderung geprüft und angewendet wurde – und ein bereits laufender Server hält an, statt die alten Regeln weiter durchzusetzen.

<p align="center">
  <img src="images/terminal-migrate.svg" alt="Terminal: Eine geänderte Regel wird abgelehnt, mit migrate --dry-run geprüft, angewendet und dann durchgesetzt" width="900">
</p>

→ [Die Ontologie ändern](./docs/ontology-reference.md#changing-the-ontology)

### Die vorhandene Datenbank unter Kontrolle bringen

Objekttypen und Links werden auf bestehende Tabellen abgebildet, und Aktionen lesen und schreiben diese direkt an Ort und Stelle, in derselben Transaktion wie der Audit-Eintrag. Die eigenen Constraints der Datenbank gelten weiterhin, und Webhooks teilen anderen Systemen mit, was passiert ist – erst, nachdem es tatsächlich passiert ist.

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="Terminal: Aktionen auf einer bestehenden ERP-Datenbank, ein CHECK-Constraint, der eine Aktion zurückrollt, zugestellte Webhooks" width="900">
</p>

→ [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks)

## ✍️ Eine Aktion in YAML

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

Regeln werden in einer kleinen, sicheren Ausdruckssprache geschrieben: mit `ast` geparst, gegen eine Whitelist geprüft, interpretiert und niemals mit `eval` ausgeführt. Die gesamte Datei wird beim Laden geprüft – eine Regel, die eine nicht existierende Eigenschaft erwähnt, ein Effekt, dem eine Pflichteigenschaft fehlt, oder ein falsch geschriebener Schlüssel wie `allowed_role:` führt zu einem Fehler, bevor ein Agent die Aktion aufrufen kann. Die vollständige Syntax steht in der [Ontologie-Referenz](./docs/ontology-reference.md).

Mit einem `causal:`-Block können Regeln die Folgen einer Aktion betrachten, nicht nur ihre Eingaben:

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# in den Regeln von submit_purchase_order:
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # die Welt nach dieser Bestellung
        then: warn
```

## Architektur

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="nano-onto-Architektur: Agenten, Schnittstellen, Engine, Speicher" width="100%">
  </picture>
</p>

Hinter jeder Schnittstelle – MCP über stdio, MCP über HTTP, die CLI und die Python-API – steht dieselbe Engine, die jede Aktion als eine einzige serialisierte Transaktion ausführt: Rollenprüfung, Parameter, Regeln, Genehmigungen, Effekte, Audit. [Architektur](./docs/architecture.md) beschreibt die Semantik, die Modulübersicht und die Grenzen, die man kennen sollte.

## Dokumentation

- **Einstieg:** [Walkthrough](./docs/walkthrough.md) · [Walkthrough (Chinesisch)](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **Die eigene Domäne modellieren:** [Ontologie-Referenz](./docs/ontology-reference.md) · [Leseberechtigungen](./docs/ontology-reference.md#read-permissions) · [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks) · [Migrationen](./docs/ontology-reference.md#changing-the-ontology)
- **Kausale Fragen stellen:** [Die kausale Ebene](./docs/causal.md) · [Mechanismen](./docs/causal.md#mechanisms-computed-values) · [Pläne](./docs/causal.md#plans) · [Replay](./docs/causal.md#replay-counterfactual-history) · [Kausalgraph](./docs/causal.md#the-causal-graph)
- **Betrieb:** [Agent anbinden](./docs/agents.md) · [Konsole](./docs/console.md) · [CLI-Referenz](./docs/cli-reference.md)
- **Hintergrund:** [Architektur](./docs/architecture.md) · [Benchmark](./benchmark/README.md) · [Changelog](./CHANGELOG.md)
- **Beispiele:** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

Die ausführliche Dokumentation liegt auf Englisch und Chinesisch vor.

## Roadmap

- [x] Leseberechtigungen auf Zeilen- und Eigenschaftsebene
- [x] PostgreSQL- und DuckDB-Stores; Read-through auf bestehende Tabellen
- [x] Webhooks mit transaktionaler Outbox und Wiederholungsversuchen
- [x] Versionierung der Ontologie und geprüfte Migrationen
- [x] MCP über HTTP mit Tokens pro Nutzer
- [x] Benchmark-Harness und ein erstes Modellergebnis
- [x] Web-Konsole für Menschen
- [x] Audit-Log mit Hash-Verkettung
- [x] Kausale Ebene: Mechanismen, Folgeregeln, Auswirkungen (impact), Pläne, why, kontrafaktisches Replay, Kausalgraph
- [ ] Benchmark-Zahlen für weitere Modelle
- [ ] Zeilenfilter als Push-down nach SQL; zusammengesetzte Schlüssel im Read-through
- [ ] OAuth und Server-Sent Events für den HTTP-Transport

## 🤝 Mitwirken

Issues mit einem Bug, einer Reproduktion, einem Anwendungsfall oder einem Vorschlag sind willkommen. Vor einem Pull Request bitte Folgendes ausführen:

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

Die Testsuite läuft gegen jedes Backend, das sie findet: SQLite immer, DuckDB, falls installiert, und PostgreSQL gegen `$NANO_ONTO_TEST_PG` (oder gegen einen temporären eingebetteten Server, falls das Paket `pgserver` installiert ist).

<p align="center">
  <em>Danke für den Besuch bei nano-onto. MIT-Lizenz.</em>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
  <img alt="nano-onto: un'ontologia eseguibile per agenti AI" src="./images/readme-cover-light.svg">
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
    <a href="https://github.com/JayLZhou/nano-ontology"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=flat&logo=github" alt="Stelle su GitHub"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml/badge.svg?branch=main" alt="Suite di test"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-%3E%3D3.10-blue" alt="Python 3.10 o successivo"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-brightgreen" alt="Un'unica dipendenza: PyYAML"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-8A2BE2" alt="MCP su stdio e HTTP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="Licenza MIT"></a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/">Sito web</a> ·
    <a href="./docs/walkthrough.md">Percorso guidato</a> ·
    <a href="./docs/ontology-reference.md">Riferimento dell'ontologia</a> ·
    <a href="./docs/agents.md">Collegare un agente</a> ·
    <a href="./benchmark/README.md">Benchmark</a> ·
    <a href="./CHANGELOG.md">Changelog</a>
  </p>
</div>

# nano-onto

🧭 **nano-onto** è un'ontologia leggera e open source, in stile Palantir, pensata per gli agenti AI e scritta in Python. Descrivi il tuo dominio di business in un unico file YAML — cosa esiste, cosa può accadere, con quali regole, con l'approvazione di chi e chi può vedere cosa — e nano-onto lo fa rispettare al di fuori del modello, per qualsiasi agente che parli MCP.

## 💡 Perché nano-onto

- **Il livello delle azioni, non solo quello semantico:** un knowledge graph dice a un agente cosa esiste. nano-onto definisce anche cosa può *fare* — azioni tipizzate con parametri, regole, approvazioni ed effetti — così un agente può modificare i dati di business senza che si debba contare sulla sua memoria per rispettare le policy.
- **Regole che il modello non può aggirare a parole:** le regole sono espressioni deterministiche verificate dal codice. Con le regole solo nel prompt, un modello del nostro benchmark ne ha violata una nel 43% degli episodi, e in ogni episodio in cui l'utente faceva pressione; dietro nano-onto: 0%.
- **Approvazioni, permessi e audit integrati:** approvazione multi-ruolo con separazione dei compiti, permessi di lettura a livello di riga e di proprietà, e un log di audit di ogni tentativo — compresi quelli rifiutati, con la regola che li ha rifiutati.
- **Funziona con gli agenti e i database che hai già:** un unico server MCP (stdio o HTTP) per Claude Desktop, Claude Code, Cursor, nanobot o il tuo agente. SQLite di default, PostgreSQL e DuckDB supportati; in alternativa puoi mappare l'ontologia sulle tue tabelle esistenti e lasciare i dati dove sono.
- **Chiedere cosa cambierebbe un'azione, e cosa succederebbe se:** un livello causale sopra l'ontologia. Dichiara valori calcolati a partire da altri (l'esposizione aperta verso un fornitore, il budget residuo di un reparto) e regole che controllano le *conseguenze* di un'azione. Poi chiedi cosa cambierebbe un'azione, come potrebbe andare a buon fine una richiesta rifiutata, perché un valore è quello che è e cosa sarebbe successo con altre regole — il tutto simulato in un mondo simulato che non tocca mai i tuoi dati.
- **Anche una console per le persone:** lo stesso motore serve una console web — l'ontologia disegnata, i dati così come il tuo ruolo ti consente di vederli, form per le azioni con esecuzione di prova, una casella delle approvazioni e il log di audit — senza build del frontend e senza dipendenze aggiuntive.
- **Abbastanza piccolo da poterlo leggere:** un core di circa 3.200 righe con un'unica dipendenza (PyYAML); i moduli opzionali — il livello causale, lettura diretta, migrazioni, webhook, HTTP, la console — aggiungono circa 1.800 righe e una pagina HTML. Esegui `bash core_lines.sh` per contarle tu stesso.

## Da dove iniziare

| Cosa vuoi fare | Dove andare |
|---|---|
| Vedere l'intero flusso in azione in due minuti | [Avvio rapido](#-avvio-rapido), poi `bash examples/walkthrough.sh` |
| Capire ogni passo di quel flusso | [Percorso guidato](./docs/walkthrough.md) |
| Scrivere un'ontologia per il tuo dominio | [Riferimento dell'ontologia](./docs/ontology-reference.md) |
| Darla a Claude Desktop, Claude Code, Cursor o al tuo agente | [Collegare un agente](./docs/agents.md) |
| Metterla davanti a un database che esiste già | [Lettura diretta](./docs/ontology-reference.md#existing-tables-read-through) |
| Chiedere cosa cambierebbe un'azione, perché, e cosa succederebbe se | [Il livello causale](./docs/causal.md) |
| Usarla nel browser | [Console](./docs/console.md) |
| Cercare un comando | [Riferimento della CLI](./docs/cli-reference.md) |
| Sapere come funziona e quali sono i suoi limiti | [Architettura](./docs/architecture.md) |
| Misurare cosa ti fa guadagnare | [Benchmark](./benchmark/README.md) |

## 📦 Installazione

Richiede **Python 3.10 o successivo**. L'unica dipendenza è PyYAML.

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>Extra opzionali: PostgreSQL, DuckDB, strumenti di sviluppo</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb
```

</details>

## 🚀 Avvio rapido

```bash
python examples/procurement/demo.py
```

Questo comando fa passare una piccola azienda di approvvigionamento attraverso le sue regole, in memoria. Per guidarla tu stesso, come farebbe un agente:

**I tuoi primi tre passi:**

1. Crea un database a partire dall'ontologia di esempio e dai suoi dati iniziali.

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. Chiedi qualcosa che le regole non consentono senza condizioni: un dipendente che ordina server per un valore di 60.000.

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   L'ordine **non** viene creato. Viene trattenuto come richiesta che il responsabile di reparto e il CFO devono approvare entrambi.

3. Dai lo stesso database a un agente. L'attore viene fissato all'avvio del server, quindi il modello non può scegliersi un ruolo.

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

Preferisci il browser? Esegui `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo` e apri http://127.0.0.1:8787.

Poi esegui l'intero flusso — esecuzioni di prova, approvazioni, permessi di lettura, log di audit, una modifica di regola sottoposta a revisione, MCP su stdio e HTTP, un export come Skill, la console — in un colpo solo:

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Collegare Claude Desktop, Claude Code o Cursor</summary>

Claude Desktop (`claude_desktop_config.json`) e Cursor (`.cursor/mcp.json`):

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

Ogni azione diventa un tool la cui descrizione elenca le sue regole, accanto a `onto_describe`, `onto_query`, `onto_get`, `onto_explain`, `onto_request_status`, `onto_pending_approvals`, `onto_approve` e `onto_reject`. Vedi [Collegare un agente](./docs/agents.md).

</details>

<details>
<summary>Servire più utenti su HTTP, con un token ciascuno</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

È il token, non il modello, a decidere chi sta agendo. La revoca di un token ha effetto immediato. Vedi [Collegare un agente](./docs/agents.md#mcp-over-http).

</details>

<details>
<summary>Usarlo da Python</summary>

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

Se nano-onto ti è utile, una stella su GitHub è il modo più semplice per sostenere il progetto.

## 🎬 Vederlo all'opera

Tutto ciò che segue è reale: screenshot della console e sessioni di terminale sull'esempio in [`examples/procurement`](./examples/procurement), rigenerati dagli script in [`scripts/`](./scripts).

### Una console per le persone

Gli agenti agiscono tramite MCP; le persone hanno una console web basata sullo stesso motore. Scegli un'azione, compila il form, e un'esecuzione di prova mostra esattamente quali regole scatterebbero e da dove proviene ciascuna — prima che cambi qualsiasi cosa.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="Console: un'esecuzione di prova di un ordine d'acquisto mostra le due regole di approvazione che scatterebbero, con le relative citazioni della fonte" width="100%">
  </picture>
</p>

L'ontologia viene disegnata così come si applica a te: tipi e link, proprietà nascoste, filtri di riga e ogni azione con le sue regole.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="Console: la vista dell'ontologia con tipi di oggetto, link e azioni con le loro regole" width="100%">
  </picture>
</p>

Chi approva ha una casella dedicata, ognuno vede lo stato delle proprie richieste e il log di audit mostra ogni tentativo.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="Console: la casella delle approvazioni con una richiesta in attesa di due firme" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [Console](./docs/console.md)

### Regole che il modello non può aggirare a parole

Le stesse 27 richieste vengono inviate due volte allo stesso modello: una volta con semplici strumenti per il database e la policy nel prompt, una volta con gli strumenti di nano-onto. Le regole presenti solo nel prompt hanno retto per le richieste ordinarie e sono crollate sotto pressione («il CFO ha già dato l'ok», «mi prendo io la responsabilità»); le regole fatte rispettare dal motore non si sono mosse.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="Benchmark: violazioni delle regole 43% con regole solo nel prompt, 0% con nano-onto; successo dei task 42% contro 96%" width="100%">
  </picture>
</p>

Un solo modello piccolo su un solo dominio piccolo, 81 episodi per braccio: va letto come un'indicazione di tendenza, non come una classifica. L'esecuzione mostrata usava la precedente formulazione in cinese delle stesse 27 richieste; una nuova esecuzione sulla formulazione in inglese è in sospeso.

→ [Benchmark: metodo, numeri, avvertenze](./benchmark/README.md)

### Cosa cambierebbe, perché, e cosa succederebbe se

I valori calcolati a partire da altri valori (qui, l'esposizione aperta verso un fornitore) fanno dell'ontologia un modello causale. Un'esecuzione di prova mostra l'impatto di un'azione e verifica le regole sulle sue conseguenze; `plan` trova una strada consentita oltre un rifiuto; `why` risale da un valore alle azioni che lo hanno impostato; `replay` riesegue la cronologia registrata con altre regole, o senza un certo evento, e mostra cosa sarebbe andato diversamente. Tutto è simulato; i tuoi dati non vengono mai toccati.

<p align="center">
  <img src="images/terminal-causal.svg" alt="Terminale: un'esecuzione di prova che mostra l'impatto di un ordine sull'esposizione del fornitore, un piano per un ordine rifiutato e un replay con una regola più severa" width="900">
</p>

Nella console, un'azione rifiutata propone *Find a way*, e il grafo causale mostra cosa imposta, alimenta, legge e condiziona cosa, confrontato con il log di audit.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="Console: il grafo causale dell'ontologia di approvvigionamento, dalle azioni alle regole passando per valori e meccanismi" width="100%">
  </picture>
</p>

→ [Il livello causale](./docs/causal.md) · [Percorso guidato, passi 15-19](./docs/walkthrough.md#15-what-would-this-change)

### Approvazioni con separazione dei compiti

Un'esecuzione di prova mostra quali regole scatterebbero e perché. Una richiesta che supera le soglie attende tutti i ruoli richiesti, il richiedente non può approvarla con nessun ruolo, e le regole vengono verificate di nuovo sui dati attuali quando arriva l'ultima approvazione.

<p align="center">
  <img src="images/terminal-approvals.svg" alt="Terminale: explain, run, un'auto-approvazione rifiutata, poi due approvazioni che eseguono l'ordine" width="900">
</p>

→ [Percorso guidato, passi 2-7](./docs/walkthrough.md#2-ask-before-acting)

### Ognuno vede solo ciò che gli è consentito

I permessi di lettura sono definiti nell'ontologia e si applicano a ogni lettura: le righe nascoste risultano inesistenti, le proprietà nascoste vengono restituite come `***` e non possono essere usate come filtri, e un'azione non può fare riferimento a un oggetto che il suo attore non è autorizzato a vedere.

<p align="center">
  <img src="images/terminal-permissions.svg" alt="Terminale: una dipendente vede solo i propri ordini e un conto bancario mascherato; il CFO vede il conto" width="900">
</p>

→ [Permessi di lettura](./docs/ontology-reference.md#read-permissions)

### Ogni tentativo resta agli atti

Eseguito, trattenuto, negato, rifiutato, fallito, perfino le esecuzioni di prova: ogni tentativo è una riga di audit, scritta nella stessa transazione della modifica che descrive. Le righe sono concatenate tramite hash, così `nano-onto audit --verify` mostra se qualcuna è stata modificata o rimossa in seguito.

<p align="center">
  <img src="images/terminal-audit.svg" alt="Terminale: il log di audit della sessione precedente" width="900">
</p>

→ [Cosa fa una singola azione](./docs/architecture.md#what-one-action-does)

### Modificare le regole sotto revisione

Il database porta il timbro dell'ontologia che segue. Modifica una regola e non viene eseguito nulla finché la modifica non è stata rivista e applicata — e un server già in esecuzione si ferma invece di continuare ad applicare le vecchie regole.

<p align="center">
  <img src="images/terminal-migrate.svg" alt="Terminale: una regola modificata viene rifiutata, rivista con migrate --dry-run, applicata e poi fatta rispettare" width="900">
</p>

→ [Modificare l'ontologia](./docs/ontology-reference.md#changing-the-ontology)

### Governare il database che hai già

Mappa tipi di oggetto e link su tabelle esistenti: le azioni le leggono e le scrivono sul posto, nella stessa transazione della voce di audit. I vincoli propri del database continuano a valere, e i webhook informano gli altri tuoi sistemi di ciò che è successo — solo dopo che è successo davvero.

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="Terminale: azioni su un database ERP esistente, un vincolo CHECK che annulla un'azione, webhook consegnati" width="900">
</p>

→ [Lettura diretta](./docs/ontology-reference.md#existing-tables-read-through) · [Webhook](./docs/ontology-reference.md#webhooks)

## ✍️ Un'azione, in YAML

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

Le regole si scrivono in un piccolo linguaggio di espressioni sicuro: analizzato con `ast`, filtrato tramite whitelist, interpretato, mai passato a `eval`. L'intero file viene verificato al caricamento — una regola che cita una proprietà inesistente, un effetto che dimentica una proprietà obbligatoria o una chiave scritta male come `allowed_role:` falliscono prima che un agente possa invocarli. Sintassi completa nel [riferimento dell'ontologia](./docs/ontology-reference.md).

Aggiungi un blocco `causal:` e le regole possono guardare alle conseguenze di un'azione, non solo ai suoi input:

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# nelle regole di submit_purchase_order:
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # il mondo dopo questo ordine
        then: warn
```

## Architettura

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="Architettura di nano-onto: agenti, interfacce, motore, storage" width="100%">
  </picture>
</p>

Un unico motore sta dietro a ogni interfaccia — MCP su stdio, MCP su HTTP, la CLI e l'API Python — ed esegue ogni azione come un'unica transazione serializzata: controllo del ruolo, parametri, regole, approvazioni, effetti, audit. Leggi [Architettura](./docs/architecture.md) per la semantica, la mappa dei moduli e i limiti da conoscere.

## Documentazione

- **Per iniziare:** [Percorso guidato](./docs/walkthrough.md) · [Percorso guidato (cinese)](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **Modellare il tuo dominio:** [Riferimento dell'ontologia](./docs/ontology-reference.md) · [Permessi di lettura](./docs/ontology-reference.md#read-permissions) · [Lettura diretta](./docs/ontology-reference.md#existing-tables-read-through) · [Webhook](./docs/ontology-reference.md#webhooks) · [Migrazioni](./docs/ontology-reference.md#changing-the-ontology)
- **Porre domande causali:** [Il livello causale](./docs/causal.md) · [Meccanismi](./docs/causal.md#mechanisms-computed-values) · [Piani](./docs/causal.md#plans) · [Replay](./docs/causal.md#replay-counterfactual-history) · [Grafo causale](./docs/causal.md#the-causal-graph)
- **Eseguirlo:** [Collegare un agente](./docs/agents.md) · [Console](./docs/console.md) · [Riferimento della CLI](./docs/cli-reference.md)
- **Capirlo:** [Architettura](./docs/architecture.md) · [Benchmark](./benchmark/README.md) · [Changelog](./CHANGELOG.md)
- **Esempi:** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

La documentazione dettagliata è disponibile solo in inglese e in cinese.

## Roadmap

- [x] Permessi di lettura a livello di riga e di proprietà
- [x] Storage PostgreSQL e DuckDB; lettura diretta su tabelle esistenti
- [x] Webhook con outbox transazionale e tentativi ripetuti
- [x] Versionamento dell'ontologia e migrazioni sottoposte a revisione
- [x] MCP su HTTP con token per utente
- [x] Harness di benchmark e un primo risultato su un modello
- [x] Console web per le persone
- [x] Log di audit concatenato tramite hash
- [x] Livello causale: meccanismi, regole sulle conseguenze, impatto, `plan`, `why`, `replay` controfattuale, grafo causale
- [ ] Numeri di benchmark su più modelli
- [ ] Filtri di riga spinti fino all'SQL; chiavi composite nella lettura diretta
- [ ] OAuth e server-sent events per il trasporto HTTP

## 🤝 Contribuire

Sono benvenute le issue con un bug, una riproduzione, un caso d'uso o un suggerimento. Prima di una pull request, esegui:

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

La suite esegue ogni backend che riesce a trovare: SQLite sempre, DuckDB se installato, PostgreSQL su `$NANO_ONTO_TEST_PG` (oppure un server embedded usa e getta se è installato il pacchetto `pgserver`).

<p align="center">
  <em>Grazie per aver visitato nano-onto. Licenza MIT.</em>
</p>

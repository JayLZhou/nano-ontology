<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./images/readme-cover-dark.svg">
  <img alt="nano-onto: ontología ejecutable para agentes de IA" src="./images/readme-cover-light.svg">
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
    <a href="https://github.com/JayLZhou/nano-ontology"><img src="https://img.shields.io/github/stars/JayLZhou/nano-ontology?style=flat&logo=github" alt="Estrellas en GitHub"></a>
    <a href="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml"><img src="https://github.com/JayLZhou/nano-ontology/actions/workflows/ci.yml/badge.svg?branch=main" alt="Batería de pruebas"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/python-%3E%3D3.10-blue" alt="Python 3.10 o superior"></a>
    <a href="./pyproject.toml"><img src="https://img.shields.io/badge/dependencies-PyYAML%20only-brightgreen" alt="Una sola dependencia: PyYAML"></a>
    <a href="./docs/agents.md"><img src="https://img.shields.io/badge/MCP-stdio%20%2B%20HTTP-8A2BE2" alt="MCP sobre stdio y HTTP"></a>
    <a href="./LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="Licencia MIT"></a>
  </p>
  <p>
    <a href="https://jaylzhou.github.io/nano-ontology/">Sitio web</a> ·
    <a href="./docs/walkthrough.md">Recorrido</a> ·
    <a href="./docs/ontology-reference.md">Referencia de la ontología</a> ·
    <a href="./docs/agents.md">Conectar un agente</a> ·
    <a href="./benchmark/README.md">Benchmark</a> ·
    <a href="./CHANGELOG.md">Registro de cambios</a>
  </p>
</div>

# nano-onto

🧭 **nano-onto** es una ontología ligera, de código abierto y al estilo de Palantir para agentes de IA, escrita en Python. Describes tu negocio en un único archivo YAML (qué existe, qué puede ocurrir, con qué reglas, con la aprobación de quién y quién puede ver qué) y nano-onto lo hace cumplir fuera del modelo, para cualquier agente que hable MCP.

## 💡 Por qué nano-onto

- **La capa de acciones, no solo la capa semántica:** Los grafos de conocimiento le dicen a un agente qué existe. nano-onto define además qué puede *hacer*: acciones tipadas con parámetros, reglas, aprobaciones y efectos. Así, un agente puede modificar datos de negocio sin que tengas que confiar en que recuerde la política.
- **Reglas que el modelo no puede sortear con argumentos:** Las reglas son expresiones deterministas que comprueba el código. Con las reglas solo en su prompt, un modelo de nuestro benchmark incumplió alguna en el 43% de los episodios, y en todos los episodios en los que el usuario presionó; detrás de nano-onto: 0%.
- **Aprobaciones, permisos y auditoría incluidos:** Aprobación por varios roles con separación de funciones, permisos de lectura por fila y por propiedad, y un registro de auditoría de cada intento, incluidos los rechazados, junto con la regla que los rechazó.
- **Funciona con los agentes y las bases de datos que ya usas:** Un único servidor MCP (stdio o HTTP) para Claude Desktop, Claude Code, Cursor, nanobot o tu propio agente. SQLite por defecto, con soporte para PostgreSQL y DuckDB; o bien mapea la ontología sobre tus tablas existentes y deja los datos donde están.
- **Pregunta qué cambiaría una acción, y qué pasaría si…:** Una capa causal sobre la ontología. Declara valores calculados a partir de otros (la exposición pendiente con un proveedor, el presupuesto que le queda a un departamento) y reglas que comprueban las *consecuencias* de una acción. Después pregunta qué cambiaría una acción, cómo podría salir adelante una solicitud rechazada, por qué un valor es el que es y qué habría pasado con otras reglas, todo ello simulado en un mundo aparte que nunca toca tus datos.
- **También una consola para personas:** El mismo motor sirve una consola web (la ontología dibujada, los datos tal como tu rol puede verlos, formularios de acciones con simulación previa o *dry run*, una bandeja de aprobaciones y el registro de auditoría) sin compilar ningún frontend y sin dependencias adicionales.
- **Lo bastante pequeño para leerlo entero:** Un núcleo de ~3200 líneas con una sola dependencia (PyYAML); los módulos opcionales (la capa causal, read-through, migraciones, webhooks, HTTP, la consola) suman unas 1800 líneas y una página HTML. Ejecuta `bash core_lines.sh` para contarlas tú mismo.

## Por dónde empezar

| Qué quieres hacer | Adónde ir |
|---|---|
| Ver el flujo completo funcionando en dos minutos | [Inicio rápido](#-inicio-rápido), y después `bash examples/walkthrough.sh` |
| Entender cada paso de ese flujo | [Recorrido](./docs/walkthrough.md) |
| Escribir una ontología para tu propio dominio | [Referencia de la ontología](./docs/ontology-reference.md) |
| Dárselo a Claude Desktop, Claude Code, Cursor o a tu propio agente | [Conectar un agente](./docs/agents.md) |
| Ponerlo delante de una base de datos que ya existe | [Read-through](./docs/ontology-reference.md#existing-tables-read-through) |
| Preguntar qué cambiaría una acción, por qué y qué pasaría si… | [La capa causal](./docs/causal.md) |
| Usarlo desde el navegador | [Consola](./docs/console.md) |
| Consultar un comando | [Referencia de la CLI](./docs/cli-reference.md) |
| Saber cómo funciona y dónde están sus límites | [Arquitectura](./docs/architecture.md) |
| Medir lo que te aporta | [Benchmark](./benchmark/README.md) |

## 📦 Instalación

Requiere **Python 3.10 o superior**. La única dependencia es PyYAML.

```bash
git clone https://github.com/JayLZhou/nano-ontology.git
cd nano-ontology
python -m pip install -e .
```

<details>
<summary>Extras opcionales: PostgreSQL, DuckDB, herramientas de desarrollo</summary>

```bash
python -m pip install -e ".[postgres]"   # postgresql:// stores (psycopg)
python -m pip install -e ".[duckdb]"     # duckdb:// stores
python -m pip install -e ".[dev]"        # pytest, ruff, duckdb
```

</details>

## 🚀 Inicio rápido

```bash
python examples/procurement/demo.py
```

Esto hace pasar a una pequeña empresa de compras por sus reglas, en memoria. Para manejarlo tú mismo, igual que lo haría un agente:

**Tus tres primeros pasos:**

1. Crea una base de datos a partir de la ontología de ejemplo y sus datos iniciales.

   ```bash
   export NANO_ONTO_SCHEMA=examples/procurement/ontology.yaml NANO_ONTO_DB=shop.db
   nano-onto init --seed examples/procurement/seed.json
   ```

2. Pide algo que las reglas no permiten sin más: una empleada que encarga servidores por valor de 60 000.

   ```bash
   nano-onto run submit_purchase_order -p title=Servers -p amount=60000 -p supplier=S-002 --actor alice --role employee
   ```

   El pedido **no** se crea. Queda retenido como una solicitud que deben aprobar tanto el jefe del departamento como el director financiero (CFO).

3. Entrega la misma base de datos a un agente. El actor queda fijado al arrancar el servidor, así que el modelo no puede elegir un rol.

   ```bash
   nano-onto serve-mcp --actor alice --role employee
   ```

¿Prefieres el navegador? Ejecuta `nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo` y abre http://127.0.0.1:8787.

Después, ejecuta el flujo completo de una sola vez: simulaciones, aprobaciones, permisos de lectura, el registro de auditoría, un cambio de reglas revisado, MCP sobre stdio y HTTP, la exportación a un Skill y la consola:

```bash
bash examples/walkthrough.sh
```

<details>
<summary>Conectar Claude Desktop, Claude Code o Cursor</summary>

Claude Desktop (`claude_desktop_config.json`) y Cursor (`.cursor/mcp.json`):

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

Cada acción se convierte en una herramienta (tool) cuya descripción enumera sus reglas, junto a `onto_describe`, `onto_query`, `onto_get`, `onto_explain`, `onto_request_status`, `onto_pending_approvals`, `onto_approve` y `onto_reject`. Consulta [Conectar un agente](./docs/agents.md).

</details>

<details>
<summary>Servir a muchos usuarios por HTTP, con un token para cada uno</summary>

```bash
nano-onto token --tokens tokens.yaml --actor alice --role employee      # prints the token once; only its hash is stored
nano-onto serve-http --tokens tokens.yaml --port 8765
# POST http://127.0.0.1:8765/mcp      Authorization: Bearer nonto_...
```

Quién actúa lo decide el token, no el modelo. Revocar un token surte efecto de inmediato. Consulta [Conectar un agente](./docs/agents.md#mcp-over-http).

</details>

<details>
<summary>Usarlo desde Python</summary>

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

Si nano-onto te resulta útil, darle una estrella en GitHub es la forma más sencilla de apoyar el proyecto.

## 🎬 Míralo en acción

Todo lo que sigue es real: capturas de la consola y sesiones de terminal sobre el ejemplo de [`examples/procurement`](./examples/procurement), regeneradas con los scripts de [`scripts/`](./scripts).

### Una consola para personas

Los agentes actúan a través de MCP; las personas tienen una consola web sobre el mismo motor. Elige una acción, rellena el formulario y una simulación te muestra exactamente qué reglas se activarían y de dónde sale cada una, antes de que cambie nada.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-action-dark.png">
    <img src="images/console-action-light.png" alt="Consola: la simulación de una orden de compra muestra las dos reglas de aprobación que se activarían, con las citas de su fuente" width="100%">
  </picture>
</p>

La ontología se dibuja tal como se aplica a ti: tipos y vínculos, propiedades ocultas, filtros de filas y cada acción con sus reglas.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-ontology-dark.png">
    <img src="images/console-ontology-light.png" alt="Consola: la vista de la ontología con tipos de objeto, vínculos y acciones con sus reglas" width="100%">
  </picture>
</p>

Quienes aprueban tienen una bandeja de entrada, todo el mundo ve el estado de sus propias solicitudes y el registro de auditoría muestra cada intento.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-approvals-dark.png">
    <img src="images/console-approvals-light.png" alt="Consola: la bandeja de aprobaciones con una solicitud que espera dos firmas" width="100%">
  </picture>
</p>

```bash
nano-onto console --demo alice:employee --demo bob:dept_manager --demo carol:cfo --auditor cfo   # try it locally, no sign-in
nano-onto console --tokens tokens.yaml --auditor cfo                                              # real use: one token per user
```

→ [Consola](./docs/console.md)

### Reglas que el modelo no puede sortear con argumentos

Las mismas 27 solicitudes se envían dos veces al mismo modelo: una vez con herramientas de base de datos simples y la política en su prompt, y otra con las herramientas de nano-onto. Las reglas que solo estaban en el prompt aguantaron con las solicitudes normales y se vinieron abajo bajo presión ("el director financiero ya dio el visto bueno", "yo asumo la responsabilidad"); las reglas aplicadas por el motor no se movieron.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/benchmark-dark.svg">
    <img src="images/benchmark-light.svg" alt="Benchmark: infracciones de reglas del 43% con reglas solo en el prompt y del 0% con nano-onto; éxito en las tareas del 42% frente al 96%" width="100%">
  </picture>
</p>

Es un único modelo pequeño en un único dominio pequeño, con 81 episodios por condición: tómalo como una tendencia, no como una clasificación. La ejecución mostrada usó la redacción anterior en chino de esas mismas 27 solicitudes; queda pendiente repetirla con la redacción en inglés.

→ [Benchmark: método, cifras y salvedades](./benchmark/README.md)

### Qué cambiaría, por qué y qué pasaría si…

Los valores calculados a partir de otros valores (aquí, la exposición pendiente con un proveedor) convierten la ontología en un modelo causal. Una simulación muestra el impacto de una acción y comprueba las reglas sobre sus consecuencias; `plan` encuentra una salida permitida ante un rechazo; `why` rastrea un valor hasta las acciones que lo fijaron; `replay` vuelve a ejecutar el historial registrado con otras reglas, o sin un evento concreto, y muestra qué habría ocurrido de otra manera. Todo es simulado; tus datos nunca se tocan.

<p align="center">
  <img src="images/terminal-causal.svg" alt="Terminal: una simulación que muestra el impacto de un pedido en la exposición del proveedor, un plan para un pedido rechazado y un replay con una regla más estricta" width="900">
</p>

En la consola, una acción rechazada ofrece *Find a way*, y el grafo causal muestra qué fija, alimenta, lee y condiciona qué, contrastado con el registro de auditoría.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/console-graph-dark.png">
    <img src="images/console-graph-light.png" alt="Consola: el grafo causal de la ontología de compras, de las acciones a las reglas pasando por los valores y los mecanismos" width="100%">
  </picture>
</p>

→ [La capa causal](./docs/causal.md) · [Recorrido, pasos 15-19](./docs/walkthrough.md#15-what-would-this-change)

### Aprobaciones con separación de funciones

Una simulación muestra qué reglas se activarían y por qué. Una solicitud que supera los umbrales espera a todos los roles requeridos, quien la pidió no puede aprobarla con ningún rol, y las reglas se vuelven a comprobar con los datos actuales cuando llega la última aprobación.

<p align="center">
  <img src="images/terminal-approvals.svg" alt="Terminal: explain, run, una autoaprobación rechazada y después dos aprobaciones que ejecutan el pedido" width="900">
</p>

→ [Recorrido, pasos 2-7](./docs/walkthrough.md#2-ask-before-acting)

### Cada uno ve solo lo que le corresponde

Los permisos de lectura viven en la ontología y se aplican a toda lectura: las filas ocultas parecen no existir, las propiedades ocultas se devuelven como `***` y no se pueden usar como filtros, y una acción no puede hacer referencia a un objeto que su actor no tiene permiso para ver.

<p align="center">
  <img src="images/terminal-permissions.svg" alt="Terminal: una empleada ve solo sus propios pedidos y una cuenta bancaria enmascarada; el director financiero ve la cuenta" width="900">
</p>

→ [Permisos de lectura](./docs/ontology-reference.md#read-permissions)

### Cada intento queda registrado

Ejecutado, retenido, denegado, rechazado, fallido, incluso las simulaciones: cada intento es una fila de auditoría, escrita en la misma transacción que el cambio que describe. Las filas están encadenadas por hash, así que `nano-onto audit --verify` muestra si alguna se modificó o se eliminó después.

<p align="center">
  <img src="images/terminal-audit.svg" alt="Terminal: el registro de auditoría de la sesión anterior" width="900">
</p>

→ [Qué hace una acción](./docs/architecture.md#what-one-action-does)

### Cambios de reglas bajo revisión

La base de datos lleva el sello de la ontología que sigue. Si editas una regla, no se ejecuta nada hasta que el cambio se ha revisado y aplicado, y un servidor que ya está en marcha se detiene en lugar de seguir aplicando las reglas antiguas.

<p align="center">
  <img src="images/terminal-migrate.svg" alt="Terminal: una regla modificada se rechaza, se revisa con migrate --dry-run, se aplica y a partir de ahí se hace cumplir" width="900">
</p>

→ [Cambiar la ontología](./docs/ontology-reference.md#changing-the-ontology)

### Gobierna la base de datos que ya tienes

Mapea tipos de objeto y vínculos sobre tablas existentes, y las acciones las leerán y escribirán directamente, en la misma transacción que la entrada de auditoría. Las restricciones propias de la base de datos se siguen aplicando, y los webhooks avisan a tus otros sistemas de lo que ha ocurrido, pero solo cuando de verdad ha ocurrido.

<p align="center">
  <img src="images/terminal-readthrough.svg" alt="Terminal: acciones sobre una base de datos ERP existente, una restricción CHECK que revierte una acción y webhooks entregados" width="900">
</p>

→ [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks)

## ✍️ Una acción, en YAML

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

Las reglas se escriben en un lenguaje de expresiones pequeño y seguro: se analizan con `ast`, se validan contra una lista blanca y se interpretan, nunca se pasan a `eval`. El archivo entero se comprueba al cargarlo: una regla que menciona una propiedad inexistente, un efecto que olvida una propiedad obligatoria o una clave mal escrita como `allowed_role:` fallan antes de que ningún agente pueda invocarlos. La sintaxis completa está en la [referencia de la ontología](./docs/ontology-reference.md).

Añade un bloque `causal:` y las reglas podrán fijarse en las consecuencias de una acción, no solo en sus datos de entrada:

```yaml
causal:
  Supplier:
    open_exposure: {sum: amount, over: supplier, where: "obj.status == 'approved'"}

# en las reglas de submit_purchase_order:
      - id: supplier_exposure
        when: after.params.supplier.open_exposure > 75000   # el mundo después de este pedido
        then: warn
```

## Arquitectura

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/architecture-dark.svg">
    <img src="images/architecture-light.svg" alt="Arquitectura de nano-onto: agentes, interfaces, motor y almacenamiento" width="100%">
  </picture>
</p>

Un único motor está detrás de todas las interfaces (MCP sobre stdio, MCP sobre HTTP, la CLI y la API de Python) y ejecuta cada acción como una única transacción serializada: control de rol, parámetros, reglas, aprobaciones, efectos y auditoría. Lee [Arquitectura](./docs/architecture.md) para conocer la semántica, el mapa de módulos y los límites que conviene tener en cuenta.

## Documentación

- **Primeros pasos:** [Recorrido](./docs/walkthrough.md) · [Recorrido en chino](./docs/walkthrough_cn.md) · [`examples/walkthrough.sh`](./examples/walkthrough.sh)
- **Modela tu dominio:** [Referencia de la ontología](./docs/ontology-reference.md) · [Permisos de lectura](./docs/ontology-reference.md#read-permissions) · [Read-through](./docs/ontology-reference.md#existing-tables-read-through) · [Webhooks](./docs/ontology-reference.md#webhooks) · [Migraciones](./docs/ontology-reference.md#changing-the-ontology)
- **Haz preguntas causales:** [La capa causal](./docs/causal.md) · [Mecanismos](./docs/causal.md#mechanisms-computed-values) · [Planes](./docs/causal.md#plans) · [Replay](./docs/causal.md#replay-counterfactual-history) · [Grafo causal](./docs/causal.md#the-causal-graph)
- **Ponlo en marcha:** [Conectar un agente](./docs/agents.md) · [Consola](./docs/console.md) · [Referencia de la CLI](./docs/cli-reference.md)
- **Entiende cómo funciona:** [Arquitectura](./docs/architecture.md) · [Benchmark](./benchmark/README.md) · [Registro de cambios](./CHANGELOG.md)
- **Ejemplos:** [`examples/procurement`](./examples/procurement) · [`examples/erp_readthrough`](./examples/erp_readthrough)

La documentación detallada solo está disponible en inglés y en chino.

## Hoja de ruta

- [x] Permisos de lectura por fila y por propiedad
- [x] Almacenamiento en PostgreSQL y DuckDB; read-through sobre tablas existentes
- [x] Webhooks con outbox transaccional y reintentos
- [x] Versionado de la ontología y migraciones revisadas
- [x] MCP sobre HTTP con tokens por usuario
- [x] Entorno de benchmark y un primer resultado con un modelo
- [x] Consola web para personas
- [x] Registro de auditoría encadenado por hash
- [x] Capa causal: mecanismos, reglas sobre consecuencias, impacto, `plan`, `why`, `replay` contrafactual, grafo causal
- [ ] Cifras de benchmark con más modelos
- [ ] Filtros de filas delegados a SQL; claves compuestas en read-through
- [ ] OAuth y server-sent events para el transporte HTTP

## 🤝 Contribuir

Los issues con un bug, una reproducción, un caso de uso o una sugerencia son bienvenidos. Antes de abrir un pull request, ejecuta:

```bash
python -m pip install -e ".[dev]"
ruff check . && pytest && bash examples/walkthrough.sh
```

La batería de pruebas ejecuta todos los backends que encuentra: SQLite siempre, DuckDB si está instalado y PostgreSQL contra `$NANO_ONTO_TEST_PG` (o contra un servidor embebido desechable si está instalado el paquete `pgserver`).

<p align="center">
  <em>Gracias por visitar nano-onto. Licencia MIT.</em>
</p>

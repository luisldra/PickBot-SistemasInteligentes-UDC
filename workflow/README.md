# Nivel 1 — Flujo N8n (RAG visual)

Esta carpeta contiene el flujo de **N8n** que implementa el Nivel 1 de PickBot: un agente
conversacional de bodega construido de forma **visual (low-code)** que responde consultas
sobre el catálogo y las políticas usando **RAG**, y que delega el cálculo de rutas al
algoritmo **A\*** del Nivel 3 a través de una herramienta HTTP.

Archivo principal: [`pickbot_n8n.json`](pickbot_n8n.json) — flujo importable en N8n.

> Volver al [README raíz](../README.md) · Ver también el [Nivel 2/3 (notebook)](../notebook/README.md)
> y la [justificación de diseño](../docs/DESIGN.md).

---

## 1. Qué hace el flujo

1. El usuario escribe en un **chat** (webhook público).
2. El **AI Agent** recibe el mensaje, mantiene el contexto de la conversación con memoria,
   y decide qué herramienta usar:
   - Si la pregunta es sobre **ubicaciones, categorías, políticas u horarios**, consulta la
     base de conocimiento ([`data/catalogo_bodega.md`](../data/catalogo_bodega.md))
     mediante el **Supabase Vector Store** (RAG).
   - Si el usuario pide la **ruta de picking** de varios productos, llama a la herramienta
     HTTP `Planificar_Ruta`, que invoca el planificador A\* del Nivel 3.
3. La respuesta se devuelve en el mismo chat.

---

## 2. Nodos reales del flujo y cómo se conectan

El flujo tiene **6 nodos** (más el trigger). Los nombres y tipos son exactamente los del
JSON:

| Nodo | Tipo (N8n) | Rol |
|---|---|---|
| **When chat message received** | `chatTrigger` | Trigger de chat (webhook público) que arranca el flujo |
| **AI Agent** | `agent` | Cerebro del flujo; orquesta LLM, memoria y herramientas |
| **OpenAI Chat Model** | `lmChatOpenAi` | Modelo de lenguaje (`gpt-4o-mini`, `temperature: 0`) |
| **Postgres Chat Memory** | `memoryPostgresChat` | Memoria conversacional (tabla `pickbot_chat_memory`) |
| **Supabase Vector Store** | `vectorStoreSupabase` | RAG en modo `retrieve-as-tool` (`Catalogo_Bodega`, `topK: 4`) |
| **Embeddings OpenAI** | `embeddingsOpenAi` | Genera los embeddings que usa el Vector Store |
| **Planificar Ruta (HTTP Tool)** | `toolHttpRequest` | Herramienta `Planificar_Ruta` que llama al A\* por HTTP |

### Conexiones (puertos del AI Agent)

```
When chat message received ──main──▶ AI Agent
OpenAI Chat Model          ──ai_languageModel──▶ AI Agent
Postgres Chat Memory       ──ai_memory─────────▶ AI Agent
Supabase Vector Store      ──ai_tool───────────▶ AI Agent
Embeddings OpenAI          ──ai_embedding──────▶ Supabase Vector Store
Planificar Ruta (HTTP Tool)──ai_tool───────────▶ AI Agent
```

Puntos a notar:

- El **AI Agent** recibe el mensaje del usuario por su puerto `main` y se nutre de cuatro
  conexiones de tipo IA: el modelo (`ai_languageModel`), la memoria (`ai_memory`) y **dos
  herramientas** (`ai_tool`): el Vector Store RAG y la HTTP Tool.
- El nodo **Embeddings OpenAI** no se conecta al agente: se enchufa al **Supabase Vector
  Store** por el puerto `ai_embedding`, porque el vector store necesita embeddings para
  buscar.
- El **system message** del agente le indica responder en español, usar la base de
  conocimiento para consultas y llamar a `Planificar_Ruta` cuando se pida la ruta de varios
  productos.

---

## 3. Cómo importarlo en N8n

1. Abre tu instancia de N8n.
2. Menú **⋮ → Import from File** (o *Import from URL*) y selecciona
   [`pickbot_n8n.json`](pickbot_n8n.json).
3. El flujo aparecerá con los 6 nodos y sus conexiones ya armadas.

### Configurar credenciales

El JSON referencia credenciales por nombre, pero **debes crearlas/seleccionarlas** en tu
instancia (los IDs `OPENAI_CRED`, `PG_CRED`, `SUPABASE_CRED` son placeholders):

| Credencial | Nodos que la usan | Qué necesitas |
|---|---|---|
| **OpenAI account** | OpenAI Chat Model, Embeddings OpenAI | Tu API key de OpenAI |
| **Postgres account** | Postgres Chat Memory | Host, puerto, base, usuario y contraseña de Postgres |
| **Supabase account** | Supabase Vector Store | URL del proyecto y service key de Supabase |

> Antes de usar el RAG debes **cargar el catálogo en Supabase** (insertar los chunks de
> [`data/catalogo_bodega.md`](../data/catalogo_bodega.md) con sus embeddings) para que el
> Vector Store tenga qué recuperar. Ver [`data/README.md`](../data/README.md).

Tras configurar las credenciales, **activa** el workflow y prueba con preguntas reales.

---

## 4. Integración con el Nivel 3 (planificador A\*)

La herramienta **Planificar Ruta (HTTP Tool)** hace un `POST` a:

```
http://localhost:8000/planificar_ruta
```

con un cuerpo JSON `{"productos": [...] }`, donde la lista la genera el propio LLM con la
expresión `$fromAI('productos', ...)`. Ese endpoint lo expone
[`src/api.py`](../src/api.py), que envuelve la función `planificar_ruta_impl` de
[`src/agent.py`](../src/agent.py) (el A\* vive en [`src/search.py`](../src/search.py) y el
espacio de estados en [`src/warehouse.py`](../src/warehouse.py)).

### Levantar el servidor del planificador

Antes de probar la ruta en N8n, arranca la API desde la carpeta `src/`:

```bash
cd src
uvicorn api:app --port 8000
```

Comprobaciones rápidas:

- `GET http://localhost:8000/` → `{"status": "ok", ...}`
- `POST http://localhost:8000/planificar_ruta` con
  `{"productos": ["monitor", "leche", "copa de vidrio"]}` → devuelve el orden óptimo, el
  costo en pasos y la mejora frente a la ruta naive.

> Nota: la HTTP Tool apunta a `localhost`. Si tu N8n corre en Docker o en otra máquina,
> ajusta la URL del nodo para que pueda alcanzar el servidor (por ejemplo
> `http://host.docker.internal:8000/planificar_ruta`).

---

## 5. Recordatorios de la rúbrica

- **Exporta tu propio JSON** una vez que montes y pruebes el flujo en tu instancia
  (N8n → ⋮ → **Download**) y deja ese archivo en esta carpeta. El JSON aquí incluido es la
  plantilla de referencia; la rúbrica pide tu export real.
- **Graba el video** del Nivel 1 (3–8 min, narrado): recorre los 6 nodos, muestra una
  consulta RAG, una que use la memoria y una que dispare la ruta A\*. El guion está en
  [`docs/guiones.md`](../docs/guiones.md) (sección A) y el enlace va en la diapositiva 6
  ([`docs/contenido_pptx.md`](../docs/contenido_pptx.md)).

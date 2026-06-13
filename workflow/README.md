# Nivel 1 — Flujo N8n (Gemini + Google Sheets)

Esta carpeta contiene el flujo de **N8n** que implementa el Nivel 1 de PickBot: un agente
conversacional de bodega construido de forma **visual (low-code)** que:

1. responde consultas sobre el catálogo y las políticas de la bodega,
2. delega el cálculo de rutas al algoritmo **A\*** del Nivel 3 (vía HTTP),
3. **registra cada interacción en una hoja de Google Sheets** (historial/inventario), y
4. expone un **webhook** que consume la página web estática (ver [`docs/`](../docs/README.md)).

Archivos:
- [`pickbot_n8n.json`](pickbot_n8n.json) — flujo importable en N8n.
- [`catalogo_seed.csv`](catalogo_seed.csv) — los 24 productos para sembrar la hoja `Catalogo`.

> Volver al [README raíz](../README.md) · Ver también [Nivel 2/3 (notebook)](../notebook/README.md)
> y la [justificación de diseño](../documentation/DESIGN.md).

---

## 1. Qué hace el flujo

1. La **página web** (o cualquier cliente) hace un `POST` al **webhook** con
   `{ "sessionId": "...", "message": "..." }`.
2. El **AI Agent** (cerebro del flujo) recibe el mensaje, mantiene el contexto con memoria de
   ventana por sesión y, usando **Google Gemini**, decide qué herramienta usar:
   - **Consultar_Catalogo** → lee la hoja `Catalogo` de Google Sheets para responder dónde
     está un producto, su pasillo, categoría, stock o peso.
   - **Planificar_Ruta** → llama por HTTP al planificador **A\*** del Nivel 3 cuando el
     usuario pide la ruta de picking de varios productos.
   - Las **políticas** (horarios, frágiles, frío, capacidad, zona en mantenimiento) están en
     el *system message*, así que las responde directamente.
3. Tras producir la respuesta, el flujo **agrega una fila a la hoja `Historial`** con la
   fecha, la sesión, la pregunta y la respuesta.
4. El flujo se **bifurca** en dos ramas:
   - **Respond to Webhook** devuelve `{ "respuesta": "..." }` a la página web.
   - **Check Route Planned** (filtro): si la respuesta del agente corresponde a una ruta de
     picking, deja pasar el item; en caso contrario lo descarta. Cuando pasa, **Send Pickup
     Notification** envía un **correo por Gmail** al operario con la ruta. Es decir, **el
     correo solo se manda cuando se planificó una ruta**, no en consultas de catálogo o
     políticas.

---

## 2. Por qué Gemini y por qué Google Sheets (decisiones de diseño)

### Gemini en vez de OpenAI
El agente usa **Google Gemini** (`models/gemini-2.5-flash`, `temperature: 0`) como modelo de
lenguaje. Es gratuito para el volumen de la demo y se integra nativamente con el resto del
ecosistema Google (Sheets), lo que simplifica las credenciales.

> **Nota de cuota (importante para la demo):** el free tier de Gemini limita las peticiones
> **por día y por modelo** (p. ej. `gemini-2.5-flash` ≈ 20/día), y **cada mensaje del chat
> consume 2–3 llamadas** (razonar + herramienta + responder). En 2026 `gemini-1.5-flash` está
> **deprecado** y `gemini-2.0-flash*` puede dar `429 limit: 0`. Recomendado:
> **`gemini-flash-lite-latest`** (cuota diaria mayor) o `gemini-2.5-flash-lite`.
>
> Si se te agota un modelo, **cambia a otro** (cada uno tiene su propio cupo) o **habilita
> billing** en el proyecto para el día de la demo. Para ver los modelos de tu key:
> `GET https://generativelanguage.googleapis.com/v1beta/models?key=TU_KEY`.

### Google Sheets como catálogo + historial (en lugar de un Vector Store / RAG)
**No usamos RAG con vector store (Supabase/FAISS) en este flujo, y es una decisión deliberada:**

- La base de conocimiento del catálogo es **estructurada** (una tabla de 24 filas con SKU,
  ubicación, categoría, stock…). Para datos tabulares, una **consulta/lookup determinista**
  es **más exacta** que la recuperación semántica por similitud de embeddings, que está
  pensada para texto libre y puede traer fragmentos parciales o irrelevantes.
- Mantener el catálogo en **Google Sheets** lo hace **editable por cualquiera** sin tocar
  código ni reindexar embeddings, y la **misma hoja sirve de inventario** vivo.
- Las **políticas** (texto corto y estable) caben de sobra en el *system message*, donde el
  modelo las tiene siempre disponibles sin coste de recuperación.

> En resumen: usamos RAG en el Nivel 2 (FAISS) para demostrar la técnica, pero en el Nivel 1
> elegimos la herramienta correcta para datos estructurados (Sheets). Si se prefiere conservar
> el RAG aquí, basta con sustituir el nodo *Consultar_Catalogo* por un *Vector Store* con
> embeddings de Gemini.

### Webhook en vez de Chat Trigger
Usamos un nodo **Webhook** + **Respond to Webhook** (en lugar del *Chat Trigger* con UI
propia) para que **nuestra página web estática** controle el formato de la petición y la
respuesta, y para poder mostrar una interfaz propia.

---

## 3. Nodos del flujo y cómo se conectan

| Nodo | Tipo (N8n) | Rol |
|---|---|---|
| **Webhook (chat)** | `webhook` | Recibe `POST {sessionId, message}` y arranca el flujo |
| **AI Agent** | `agent` | Orquesta LLM, memoria y herramientas |
| **Google Gemini Chat Model** | `lmChatGoogleGemini` | Modelo de lenguaje (Gemini, `temp 0`) |
| **Simple Memory** | `memoryBufferWindow` | Memoria de ventana por `sessionId` (10 turnos) |
| **Consultar Catalogo (Sheets Tool)** | `googleSheetsTool` | Lee la hoja `Catalogo` como herramienta |
| **Planificar Ruta (HTTP Tool)** | `toolHttpRequest` | Llama al A\* del Nivel 3 por HTTP |
| **Registrar Historial (Sheets)** | `googleSheets` (append) | Agrega una fila a la hoja `Historial` |
| **Respond to Webhook** | `respondToWebhook` | Devuelve `{respuesta}` a la web |
| **Check Route Planned** | `filter` | Deja pasar solo si la respuesta es una ruta de picking |
| **Send Pickup Notification** | `gmail` (send) | Envía un correo al operario con la ruta |

### Conexiones

```
Webhook (chat) ──main──▶ AI Agent ──main──▶ Registrar Historial ──┬──main──▶ Respond to Webhook
                                                                  └──main──▶ Check Route Planned ──main──▶ Send Pickup Notification
Google Gemini Chat Model ──ai_languageModel──▶ AI Agent
Simple Memory            ──ai_memory─────────▶ AI Agent
Consultar Catalogo       ──ai_tool───────────▶ AI Agent
Planificar Ruta (HTTP)   ──ai_tool───────────▶ AI Agent
```

El AI Agent recibe el mensaje por `main`, se nutre del modelo, la memoria y **dos
herramientas** (`ai_tool`). Su salida pasa al historial y de ahí se **bifurca**: una rama
responde a la web y la otra, **solo si se planificó una ruta**, dispara el correo de
notificación.

#### Filtro "Check Route Planned"
Detecta que hubo ruta comprobando si la salida del agente **contiene la palabra `"ruta"`**
(`{{ $('AI Agent').first().json.output }}`). Es simple y suficiente para la demo; para una
detección más estricta puedes activar *Return Intermediate Steps* en el agente y filtrar por
uso de la herramienta `Planificar_Ruta`.

#### Correo "Send Pickup Notification"
Nodo **Gmail** (operación *Send a message*). Usa la credencial `gmailOAuth2` y envía al
administrador (`sendTo: luisldra99@gmail.com`). El cuerpo incluye la consulta del usuario y la
respuesta del agente con la ruta.

---

## 4. Cómo importarlo y configurarlo en N8n

### 4.1 Crear la hoja de Google Sheets
1. Crea una hoja de cálculo nueva en Google Sheets. Copia su **ID** (el tramo largo de la URL
   `.../spreadsheets/d/<ESTE_ID>/edit`).
2. Crea dos pestañas:
   - **`Catalogo`**: pega el contenido de [`catalogo_seed.csv`](catalogo_seed.csv)
     (Archivo → Importar, o copiar/pegar). La primera fila son los encabezados.
   - **`Historial`**: una fila de encabezados con: `fecha | sesion | pregunta | respuesta`.

### 4.2 Importar el flujo
Menú **⋮ → Import from File** y selecciona [`pickbot_n8n.json`](pickbot_n8n.json).

### 4.3 Configurar credenciales y parámetros
Los IDs del JSON son **placeholders**; debes crear/seleccionar lo tuyo:

| Credencial / parámetro | Dónde | Qué necesitas |
|---|---|---|
| **Google Gemini (PaLM) account** | Google Gemini Chat Model | Tu API key de Google AI Studio (Gemini) |
| **Google Sheets account** | Consultar Catalogo, Registrar Historial | OAuth2 de Google con acceso a Sheets |
| **Gmail account** | Send Pickup Notification | OAuth2 de Gmail (enviar correo) |
| **`GOOGLE_SHEET_ID`** | nodos de Sheets (campo *Document*) | El ID de tu hoja del paso 4.1 |
| **Destinatario** | Send Pickup Notification (`sendTo`) | El correo que recibe la ruta (configurado: `luisldra99@gmail.com`) |

Tras configurarlo, **activa** el workflow. La URL del webhook aparece en el nodo *Webhook*
(producción) o usa la de *Test* mientras desarrollas.

---

## 5. Integración con el Nivel 3 (planificador A\*)

La herramienta **Planificar Ruta (HTTP Tool)** hace un `POST` a
`http://localhost:8000/planificar_ruta` con `{"productos": [...]}`. Ese endpoint lo expone
[`src/api.py`](../src/api.py) (el A\* vive en [`src/search.py`](../src/search.py) y el espacio
de estados en [`src/warehouse.py`](../src/warehouse.py)).

Levanta el servidor antes de probar la ruta:

```bash
cd src
uvicorn api:app --port 8000
```

> **⚠️ Importante con n8n cloud:** este proyecto usa una instancia en la nube
> (`https://luisldra99.app.n8n.cloud`), que **NO puede ver tu `localhost`**. Para que la
> herramienta `Planificar_Ruta` funcione tienes que **exponer la API local con un túnel
> público** y poner esa URL en el nodo. Lo más rápido:
>
> ```bash
> # en otra terminal, con la API ya corriendo en :8000
> ngrok http 8000        # o: cloudflared tunnel --url http://localhost:8000
> ```
>
> Copia la URL pública que te da (p. ej. `https://xxxx.ngrok-free.app`) y cambia el campo
> *URL* del nodo **Planificar Ruta (HTTP Tool)** a
> `https://xxxx.ngrok-free.app/planificar_ruta`.
>
> Alternativas: desplegar `api.py` en un host público (Render, Railway, Fly.io) y usar esa
> URL fija, o autoalojar n8n en tu máquina para que sí alcance `localhost`. Las consultas de
> catálogo y el historial (Google Sheets) **sí** funcionan sin túnel; solo la ruta A\* lo
> necesita.

---

## 6. Probar el webhook (sin la web)

URLs del webhook de este proyecto (n8n cloud):
- **Producción** (workflow activo): `https://luisldra99.app.n8n.cloud/webhook/pickbot`
- **Test** (pulsa *Execute workflow* en el editor antes de cada llamada):
  `https://luisldra99.app.n8n.cloud/webhook-test/pickbot`

```bash
curl -X POST "https://luisldra99.app.n8n.cloud/webhook/pickbot" \
  -H "Content-Type: application/json" \
  -d '{"sessionId":"demo-1","message":"Arma un pedido con un monitor, una copa de vidrio y leche, dame la ruta"}'
```

Debe devolver `{"respuesta": "..."}` **y** agregar una fila en la hoja `Historial`.

---

## 7. Recordatorios de la rúbrica

- **Exporta tu propio JSON** una vez montado y probado (N8n → ⋮ → **Download**) y deja ese
  archivo aquí. El JSON incluido es la plantilla de referencia.
- **Graba el video** del Nivel 1 (3–8 min, narrado): recorre los nodos, muestra una consulta
  de catálogo, una que use la memoria, una que dispare la ruta A\*, y enseña cómo se llena la
  hoja `Historial`. Guion en [`documentation/guiones.md`](../documentation/guiones.md).

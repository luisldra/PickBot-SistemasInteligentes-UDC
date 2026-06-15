# Guía del Nivel 2 (LangChain): qué hace, cómo funciona, cómo se ejecuta y se prueba

Tres partes: **(1)** explicación (archivos, funciones, conexiones), **(2)** cómo ejecutarlo y
probarlo paso a paso, y **(3)** guion para grabar el video.

---

# PARTE 1 — Qué hace y cómo funciona

## 1.1 Qué hace
Un **asistente conversacional** de bodega, en código Python con **LangChain + Google Gemini**,
que:
1. **Responde sobre el catálogo y las políticas** (dónde está un producto, horarios, frágiles,
   frío…) usando **RAG**.
2. **Planifica la ruta de picking** óptima de un pedido con el algoritmo **A\*** y reporta el
   ahorro frente a no optimizar.

Replica el flujo del Nivel 1 (n8n), pero en código: además **registra cada interacción** en un
CSV y **notifica** cuando se arma una ruta.

## 1.2 Archivos que intervienen

| Archivo | Rol |
|---|---|
| [`src/agent.py`](../src/agent.py) | **El agente** completo (LangChain) |
| [`src/search.py`](../src/search.py) | A\*/BFS y construcción de la ruta |
| [`src/warehouse.py`](../src/warehouse.py) | El plano (grid, obstáculos, ubicaciones) |
| [`data/catalogo_bodega.md`](../data/catalogo_bodega.md) | Base de conocimiento del RAG |
| [`notebook/PickBot.ipynb`](../notebook/PickBot.ipynb) | Demo ejecutable (entregable) |
| `.env` | Tu `GOOGLE_API_KEY` (no se sube al repo) |

**Dependencias entre módulos:**
```
warehouse.py   (plano, PRODUCT_LOCATIONS, manhattan)
     ▲ importa
search.py      (astar, route_pedido)
     ▲ importa
agent.py  ── usa ─► data/catalogo_bodega.md (RAG) y .env (GOOGLE_API_KEY)
     ▲ importa
notebook / api.py
```
Clave: `agent.py` importa de `search.py`, pero `search.py` **no depende de LangChain**. Por eso
la planificación de rutas es testeable y reutilizable por sí sola.

## 1.3 Recorrido de `agent.py` (las funciones)

**Al cargar el módulo:**
- `load_dotenv(find_dotenv())` → lee tu `GOOGLE_API_KEY` del `.env`.
- Constantes: `CATALOGO`, `HISTORIAL_CSV`, `NOTIF_LOG`.
- `NOMBRE_A_SKU` / `SKU_A_NOMBRE` → mapas nombre↔SKU. `SYSTEM_MSG` → instrucciones del agente
  (rol, políticas y la **regla de no inventar la mejora**).

**Funciones puras (sin IA, testeables):**
- `resolver_skus(items)` → nombres/SKUs → SKUs válidos; deduplica e ignora acentos/mayúsculas.
- `planificar_ruta_impl(items)` → **el cálculo de la ruta**: resuelve SKUs, llama a
  `route_pedido` (A\*), calcula la **mejora %** y devuelve un JSON con `orden_optimo`,
  `orden_detallado` (con nombres), `costo_pasos`, `mejora_vs_naive_pct` y `no_reconocidos`.
- `registrar_historial(...)` → anexa una fila a `data/historial.csv` (réplica de la hoja
  Historial del n8n).
- `notificar_ruta(...)` → emite la notificación de ruta (imprime + `data/notificaciones.log`;
  réplica del correo Gmail).
- `_texto_respuesta(...)` → limpia la salida de Gemini a texto plano.

**Funciones de LangChain:**
- `build_agent(model, temperature)` → arma el agente (imports de LangChain perezosos):
  1. Indexa el catálogo en **FAISS** con `GoogleGenerativeAIEmbeddings` → `buscar_producto` (RAG).
  2. Define `planificar_ruta` (Tool) que llama a `planificar_ruta_impl` **y dispara
     `notificar_ruta` si hubo ruta**.
  3. Crea el LLM `ChatGoogleGenerativeAI` (Gemini) y devuelve `create_agent(...)`.
- `chat(executor, mensaje, session_id, chat_history)` → **el punto de entrada**: invoca el
  agente, limpia la respuesta, **registra** en el CSV y mantiene la memoria.

## 1.4 El recorrido de UN mensaje
```
chat(ex, "arma un pedido con monitor y leche, dame la ruta")
  → el agente (Gemini) razona y decide: "esto es una ruta" → llama planificar_ruta
       → planificar_ruta_impl → resolver_skus → route_pedido (A* en search.py)
       → devuelve {orden, mejora...} y dispara notificar_ruta()  → notificaciones.log
  → el agente redacta la respuesta citando la mejora EXACTA
  → chat() guarda la fila en historial.csv
  → te devuelve el texto
```
Para una pregunta de catálogo, igual pero llama a `buscar_producto` (RAG) y no notifica.

## 1.5 El RAG: cómo se hizo, cómo se usa y por qué

**RAG (Retrieval-Augmented Generation)** = en vez de que el modelo "se invente" la respuesta,
primero **recupera** los fragmentos relevantes de nuestros documentos y luego **responde con
base en ellos**. Así el bot contesta con datos reales del catálogo, no de su memoria.

### Cómo se construye (en `build_agent()`, una sola vez al iniciar)
Pipeline de indexación, paso a paso:

1. **Cargar el documento:** `TextLoader("data/catalogo_bodega.md")` lee el catálogo + manual.
2. **Trocear (chunking):** `RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)`
   parte el texto en fragmentos de ~500 caracteres, con 80 de solape.
   - *Por qué:* trozos pequeños → recuperación más precisa; el solape evita cortar una idea a
     la mitad entre dos fragmentos.
3. **Embeddings (vectorizar):** `GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")`
   convierte cada fragmento en un vector numérico que captura su **significado**.
   - *Por qué Gemini:* mismo proveedor que el LLM → una sola `GOOGLE_API_KEY` para todo.
4. **Índice vectorial:** `FAISS.from_documents(chunks, embeddings)` guarda esos vectores en un
   índice **FAISS** que corre **en el propio proceso** (en memoria), sin servicios externos.
5. **Retriever:** `vs.as_retriever(search_kwargs={"k": 4})` → buscador que, dada una consulta,
   devuelve los **4 fragmentos más parecidos**.

### Cómo se usa (en cada pregunta)
El retriever se expone como la herramienta **`buscar_producto`**:
```python
@tool
def buscar_producto(consulta: str) -> str:
    hits = retriever.invoke(consulta)              # 1) embebe la consulta
    return "\n---\n".join(d.page_content for d in hits)  # 2) une los 4 trozos top
```
Flujo en una pregunta de catálogo:
```
Usuario: "¿dónde está el café y qué pasa con los refrigerados?"
  → el agente decide llamar a buscar_producto("café / refrigerados")
  → FAISS busca por SIMILITUD SEMÁNTICA (no por palabra exacta) y devuelve los 4 fragmentos
    más relevantes del catálogo (la fila del café + la política FRIO)
  → el LLM redacta la respuesta APOYÁNDOSE en esos fragmentos (RAG)
```
Por eso reconoce sinónimos: "refrigerados" recupera la política "FRIO" aunque no use esa
palabra exacta — eso es lo que aporta la búsqueda **semántica** frente a un `Ctrl+F`.

### Justificación (por qué RAG aquí, y por qué así)
- **Por qué RAG en el Nivel 2:** demuestra la **recuperación semántica**, una técnica central de
  los asistentes con IA, y mantiene las respuestas **ancladas al catálogo** (reduce
  alucinaciones). En el Nivel 1 (n8n) el catálogo es un *lookup* de Google Sheets; aquí usamos
  RAG porque el manual tiene **texto libre** (políticas, procedimientos) donde la búsqueda
  semántica sí aporta.
- **Por qué FAISS local:** es **gratis y reproducible** (no requiere base de datos ni
  servidor); ideal para el notebook y la demo.
- **Por qué `k=4` y `chunk_size=500/overlap=80`:** equilibran **contexto vs. precisión** —
  suficientes fragmentos para responder sin meter ruido irrelevante.
- **Honestidad:** el RAG se reconstruye al vuelo desde `catalogo_bodega.md`, así que si editas
  el catálogo, el conocimiento del agente se actualiza sin tocar código.

---

# PARTE 2 — Cómo lo ejecuto y lo pruebo

## 2.1 Preparación (una sola vez)
```powershell
cd "d:\ArchivosLaptop\Universidad\Sistemas Inteligentes\Proyecto\PickBot-SistemasInteligentes-UDC"
pip install -r requirements.txt
# Crea el archivo .env en la raíz con tu clave de Google AI Studio:
#   GOOGLE_API_KEY=AIza...
```
> El `.env` ya está creado en este proyecto. Si lo pierdes, copia `.env.example` → `.env`.

## 2.2 Opción A — Demo rápida por terminal (recomendada para probar)
```powershell
cd src
python agent.py
```
Corre: la herramienta de ruta **sin LLM** + dos preguntas reales al agente (catálogo y ruta).
Al terminar, revisa `data/historial.csv` y `data/notificaciones.log`.

**Salida esperada (ejemplo real):**
```
P1 (RAG): El café molido (1kg) se encuentra en el pasillo P3, ubicación (7, 9).
          Refrigerados (FRIO): máx 15 min fuera de cámara; se recogen al final.

[NOTIFICACIÓN] Nueva ruta de picking lista — orden=['A-1001','C-3002','D-4002'] mejora=0.0%
P2 (ruta): La ruta ya estaba en orden óptimo (0% de mejora). Orden:
           1. Teclado mecánico (P1)  2. Leche larga vida (P3)  3. Bombilla LED (P4)
           Costo total: 43 pasos.
```

## 2.3 Opción B — Notebook (lo entregable, celda a celda)
```powershell
jupyter lab     # abre notebook/PickBot.ipynb y ejecuta de arriba a abajo
```
Recorre: planificación de rutas (A\* vs BFS, métricas, figuras) → agente RAG → ruta con
notificación → lectura del historial.

## 2.4 Opción C — Tu propia pregunta (interactivo)
```powershell
cd src
python -c "import agent; ex=agent.build_agent(); h=[]; print(agent.chat(ex,'arma un pedido con monitor, leche y vajilla, dame la ruta',chat_history=h))"
```

## 2.5 Opción D — Pruebas automáticas (sin gastar cuota de Gemini)
```powershell
python -m pytest -q       # 44 tests: A*, rutas, historial, resolución de productos
```

> **Cuota de Gemini:** las opciones A–C consumen llamadas del *free tier* (limitado por día).
> La opción D **no** usa el LLM. Si A–C fallan con error 429, espera el reset diario o cambia
> el modelo en `build_agent`.

## 2.6 Cómo sé que funciona
- **RAG:** pregunta "¿dónde está X?" → responde la ubicación correcta del catálogo.
- **Memoria:** pregunta "¿y la copa?" después → entiende el contexto sin repetir.
- **Ruta:** pide un pedido → da el orden, el costo y la **mejora exacta**, y dispara la
  notificación (la verás en consola y en `data/notificaciones.log`).
- **Historial:** cada interacción aparece como fila en `data/historial.csv`.
- **Tests:** `pytest` en verde (44/44).

---

# PARTE 3 — Guion para el video del Nivel 2 (~5–7 min)

> **Checklist:** `.env` con la clave · `pip install -r requirements.txt` hecho · cuota de
> Gemini disponible · notebook abierto.

## 0:00 – Intro (20 s)
> "Somos [nombres]. En el Nivel 2 reimplementamos el **mismo asistente de bodega** en **código
> con LangChain y Google Gemini**. Ventaja: control total, pruebas automáticas, y el algoritmo
> de rutas A\* corre en el mismo proceso."

## 0:20 – Qué se hizo (40 s)
**EN PANTALLA:** `src/agent.py`.
> "Todo el agente está en `agent.py`. Usa **Gemini**, un **RAG con FAISS** sobre el catálogo, y
> una **herramienta** que llama al algoritmo **A\*** para planificar rutas. Replica lo del n8n:
> guarda **historial en CSV** y **notifica** al armar una ruta."

## 1:00 – Recorrer el código (2 min)
**EN PANTALLA:** baja por `agent.py`.
> - "`build_agent()`: indexamos el catálogo en **FAISS** con embeddings de Gemini (el **RAG**)
>   y definimos las dos **herramientas**."
> - "El **system prompt** obliga a **citar la mejora exacta**, nunca inventarla."
> - "`create_agent` es el agente de LangChain (razonamiento **ReAct**)."
> - "`chat()` invoca al agente, **registra** en `historial.csv` y mantiene la memoria."
> - "La herramienta de ruta llama a `planificar_ruta_impl`, que usa el **A\*** de `search.py`."

## 3:00 – Demo en el notebook (2–3 min)
**EN PANTALLA:** `notebook/PickBot.ipynb`.
- **Sección 1 (sin clave):** A\* vs BFS + métricas → "El algoritmo solo, sin IA."
- **Sección 1.2:** figuras de la ruta y A\* vs BFS.
- **Sección 2 — RAG:** pregunta del monitor + horario → "Responde consultando el catálogo."
- **Sección 2.1 — Ruta:** pedido → "Da el orden y la **mejora exacta**; salta la **notificación**."
- **Celda de historial:** muestra `historial.csv` → "Cada interacción quedó registrada."

## 5:30 – Cómo se ejecuta (30 s)
> "Se instala `requirements.txt`, se pone la `GOOGLE_API_KEY` en un `.env`, y se corre el
> notebook o `python agent.py`. Las pruebas con `pytest` corren sin clave."

## 6:00 – Cierre (20 s)
> "Mismo caso que el n8n, pero en código y con pruebas: agente Gemini + RAG + A\* como
> herramienta, con historial y notificación. La separación entre la IA (que orquesta) y el
> algoritmo (que resuelve) es nuestra decisión de diseño clave."

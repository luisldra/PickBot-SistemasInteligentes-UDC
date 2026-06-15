# PickBot — Asistente inteligente de picking en bodega

**Proyecto Integrador · Sistemas Inteligentes 1 · Universidad de Caldas — 2026**

PickBot es un asistente para una bodega de logística que (1) responde preguntas sobre el
catálogo y las políticas mediante **RAG** y (2) **planifica la ruta óptima de picking**
de un pedido usando el algoritmo de búsqueda informada **A\***.

El proyecto se entrega en dos implementaciones del **mismo caso de uso**. La
**planificación de rutas (A\*)** es una funcionalidad integrada en ambas (como herramienta del
agente):

| Nivel | Tecnología | Qué hace | Carpeta |
|---|---|---|---|
| **1** | N8n + Gemini | Agente visual (webhook → AI Agent → catálogo en Google Sheets) con **log de historial** y **aviso por Gmail** al planificar ruta; lo consume una **web estática** | [`workflow/`](workflow/), [`docs/`](docs/) |
| **2** | LangChain | Mismo agente en Python con Tools, RAG (FAISS) y razonamiento ReAct | [`src/agent.py`](src/agent.py), [`notebook/`](notebook/) |

## Arquitectura

```
Usuario (chat)
     │
     ▼
┌──────────────┐  catálogo ┌────────────────────┐
│  AI Agent    │◄─────────►│ N1: Google Sheets  │  catálogo + historial
│ (N8n+Gemini /│           │ N2: FAISS (RAG)    │  (N2: catalogo_bodega.md)
│  LangChain)  │  mem. N2  │ N2: memoria código │  (solo Nivel 2; N1 stateless)
└──────┬───────┘◄─────────►└────────────────────┘
       │ Tool: planificar_ruta
       ▼
┌──────────────────────────┐
│  A* (planificación ruta) │  grid 18×12, heurística Manhattan admisible
│  src/search.py + api.py  │  → orden óptimo, costo, métricas
└──────────────────────────┘
```

## Estructura del repositorio

```
proyecto/
├── data/catalogo_bodega.md     # base de conocimiento del RAG
├── src/
│   ├── warehouse.py            # espacio de estados (grid, obstáculos, heurística)
│   ├── search.py               # A*, BFS y ruta de pedido (planificación de rutas)
│   ├── visualize.py            # figuras del plano y la ruta
│   ├── benchmark.py            # tablas de métricas (A* vs BFS, ruta opt vs naive)
│   ├── agent.py                # agente LangChain (Nivel 2) + Tools
│   └── api.py                  # endpoint HTTP del planificador (lo usa N8n)
├── tests/                      # suite pytest (A*, heurística, rutas, agente)
├── notebook/PickBot.ipynb      # notebook entregable (Nivel 2)
├── workflow/
│   ├── pickbot_n8n.json        # flujo N8n importable (Nivel 1, Gemini + Sheets)
│   └── catalogo_seed.csv       # 24 productos para sembrar la hoja Catalogo
├── docs/                       # página web estática (Nivel 1) — publicada en GitHub Pages
├── assets/                     # figuras generadas (PNG)
├── documentation/              # contenido del PPTX y guiones
├── render.yaml                 # despliegue de la API A* en Render
├── requirements.txt
└── README.md
```

## Cómo ejecutar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GOOGLE_API_KEY="AIza..."         # Gemini (LLM y embeddings) — Google AI Studio

# Pruebas (no requieren clave): 44 tests de A*, heurística, rutas y agente
pip install pytest && python -m pytest -v

# Planificación de rutas (sin clave): algoritmos y métricas
cd src && python search.py && python benchmark.py && python visualize.py

# Nivel 2: agente completo (Gemini, requiere GOOGLE_API_KEY)
python agent.py

# API para integrar con N8n (Nivel 1)
uvicorn api:app --port 8000
```

Importa `workflow/pickbot_n8n.json` en tu instancia de N8n y configura las credenciales de
**Google Gemini** y **Google Sheets** (con el ID de tu hoja; siembra la pestaña `Catalogo`
con `workflow/catalogo_seed.csv` y crea la pestaña `Historial`). La herramienta HTTP del
agente apunta a la API del planificador desplegada en **Render**:
`https://pickbot-api.onrender.com/planificar_ruta` (config en [`render.yaml`](render.yaml)).

```bash
# Página web estática (Nivel 1): consume el webhook de n8n
cd docs && python -m http.server 5500   # abre http://localhost:5500
```

Detalles del flujo en [`workflow/README.md`](workflow/README.md) y de la web en
[`docs/README.md`](docs/README.md).

## Despliegue (entornos en vivo)

| Componente | Plataforma | URL |
|---|---|---|
| **Web estática** (Nivel 1) | GitHub Pages (`main` /docs) | `https://luisldra.github.io/PickBot-SistemasInteligentes-UDC/` |
| **API del planificador A\*** | Render ([`render.yaml`](render.yaml)) | `https://pickbot-api.onrender.com` |
| **Flujo n8n** | n8n cloud | `https://luisldra99.app.n8n.cloud/webhook/pickbot` |

> La API en Render usa el plan free: **duerme tras ~15 min** sin tráfico (arranque en frío
> ~50 s). Despiértala con `GET https://pickbot-api.onrender.com/` antes de una demo.

## Resultados de la planificación de rutas

- **A\* vs BFS:** mismo costo óptimo, **~33 % menos nodos explorados** en promedio.
- **Ruta optimizada vs naive:** **~27 % menos distancia** de recorrido.

Las cifras exactas y las gráficas se generan con `python benchmark.py` y `python visualize.py`.

## Comparativa N8n vs LangChain

| Aspecto | N8n (Nivel 1) | LangChain (Nivel 2) |
|---|---|---|
| Paradigma | Visual, low-code | Programático (Python) |
| LLM | Google Gemini | Google Gemini (vía LangChain) |
| Velocidad de prototipado | Muy alta | Media |
| Control fino del flujo | Limitado a nodos | Total (LCEL, callbacks) |
| Memoria | Sin memoria (sesión stateless) | Historial de chat en código |
| Catálogo | Google Sheets (lookup estructurado) | FAISS + retriever (RAG semántico) |
| Historial / inventario | Hoja de Google Sheets (append) | — |
| Notificaciones | Correo Gmail al planificar ruta | — |
| Integrar A\* | Vía HTTP a la API | Tool nativa en proceso |
| Versionado / pruebas | Exportar JSON | Git + tests |

## Integridad académica y uso de IA

La estructura inicial del código fue **asistida por IA generativa (Claude)** y luego
**adaptada, comprendida y documentada** por el grupo. Cada integrante puede explicar el
componente que implementó (RAG, agente, A\*, flujo N8n). Ningún fragmento se presenta sin
comprensión.

## Referencias

- Russell & Norvig (2022). *Artificial Intelligence: A Modern Approach*, 4ª ed.
- Hart, Nilsson & Raphael (1968). *A formal basis for the heuristic determination of minimum cost paths.*
- LangChain Python Docs — https://python.langchain.com/docs/
- N8n Documentation — https://docs.n8n.io

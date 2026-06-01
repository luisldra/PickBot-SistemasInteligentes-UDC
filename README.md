# PickBot — Asistente inteligente de picking en bodega

**Proyecto Integrador · Sistemas Inteligentes 1 · Universidad de Caldas — 2026**

PickBot es un asistente para una bodega de logística que (1) responde preguntas sobre el
catálogo y las políticas mediante **RAG** y (2) **planifica la ruta óptima de picking**
de un pedido usando el algoritmo de búsqueda informada **A\***.

El proyecto se desarrolla en tres niveles acumulativos sobre el **mismo caso de uso**:

| Nivel | Tecnología | Qué hace | Carpeta |
|---|---|---|---|
| **1** | N8n | Agente RAG visual (chat → AI Agent → memoria + vector store) | [`workflow/`](workflow/) |
| **2** | LangChain | Mismo agente en Python con Tools, RAG y razonamiento ReAct | [`src/agent.py`](src/agent.py), [`notebook/`](notebook/) |
| **3** | Búsqueda A\* | Planificador de ruta integrado como Tool del agente | [`src/search.py`](src/search.py) |

## Arquitectura

```
Usuario (chat)
     │
     ▼
┌──────────────┐   RAG    ┌────────────────────┐
│  AI Agent    │◄────────►│ Vector Store +     │  catálogo_bodega.md
│ (N8n /       │  memoria │ Embeddings         │
│  LangChain)  │◄────────►│ Postgres / buffer  │
└──────┬───────┘          └────────────────────┘
       │ Tool: planificar_ruta
       ▼
┌──────────────────────────┐
│  A*  (Nivel 3)           │  grid 12×8, heurística Manhattan admisible
│  src/search.py + api.py  │  → orden óptimo, costo, métricas
└──────────────────────────┘
```

## Estructura del repositorio

```
proyecto/
├── data/catalogo_bodega.md     # base de conocimiento del RAG
├── src/
│   ├── warehouse.py            # espacio de estados (grid, obstáculos, heurística)
│   ├── search.py               # A*, BFS y ruta de pedido (Nivel 3)
│   ├── visualize.py            # figuras del plano y la ruta
│   ├── benchmark.py            # tablas de métricas (A* vs BFS, ruta opt vs naive)
│   ├── agent.py                # agente LangChain (Nivel 2) + Tools
│   └── api.py                  # endpoint HTTP del planificador (lo usa N8n)
├── tests/                      # suite pytest (A*, heurística, rutas, agente)
├── notebook/PickBot.ipynb      # notebook entregable (Niveles 2 y 3)
├── workflow/pickbot_n8n.json   # flujo N8n importable (Nivel 1)
├── assets/                     # figuras generadas (PNG)
├── docs/                       # contenido del PPTX y guiones
├── requirements.txt
└── README.md
```

## Cómo ejecutar

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export OPENAI_API_KEY="sk-..."          # necesario para el LLM y los embeddings

# Pruebas (no requieren clave): 36 tests de A*, heurística, rutas y agente
pip install pytest && python -m pytest -v

# Nivel 3 (sin clave): algoritmos y métricas
cd src && python search.py && python benchmark.py && python visualize.py

# Nivel 2: agente completo (requiere clave)
python agent.py

# API para integrar con N8n (Nivel 1)
uvicorn api:app --port 8000
```

Importa `workflow/pickbot_n8n.json` en tu instancia de N8n y configura las credenciales
de OpenAI, Postgres y Supabase. La herramienta HTTP del agente apunta a
`http://localhost:8000/planificar_ruta`.

## Resultados (Nivel 3)

- **A\* vs BFS:** mismo costo óptimo, **~40 % menos nodos explorados** en promedio.
- **Ruta optimizada vs naive:** **~25 % menos distancia** de recorrido.

Las cifras exactas y las gráficas se generan con `python benchmark.py` y `python visualize.py`.

## Comparativa N8n vs LangChain

| Aspecto | N8n (Nivel 1) | LangChain (Nivel 2) |
|---|---|---|
| Paradigma | Visual, low-code | Programático (Python) |
| Velocidad de prototipado | Muy alta | Media |
| Control fino del flujo | Limitado a nodos | Total (LCEL, callbacks) |
| Memoria | Nodo Postgres | Historial en código |
| RAG | Vector Store node | FAISS + retriever |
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

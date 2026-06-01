# Contenido para la plantilla PPTX (12 diapositivas)

> Copia cada bloque en el campo correspondiente de la plantilla oficial.
> Reemplaza los `<...>` con tus datos reales. Ningún placeholder gris debe quedar.

---

## Diapositiva 1 — Portada
- **Título:** PickBot — Asistente inteligente de picking en bodega
- **Integrantes:** <Nombre Apellido — correo> · <Nombre Apellido — correo>
- **Docente:** Luis Fernando Castillo O. / Jorge Alberto Jaramillo G.
- **Asignatura:** Sistemas Inteligentes 1 — Ing. de Sistemas y Computación
- **Período:** Junio 2026
- Niveles abordados: **1 (N8n) + 2 (LangChain) + 3 (A\*) → meta 5.0**

---

## Diapositiva 2 — Justificación
**🎯 Problema identificado**
En una bodega, los operarios pierden tiempo (1) consultando dónde está cada producto y
qué políticas aplican (frágil, refrigerado, horarios) y (2) recorriendo rutas no óptimas
al armar pedidos. Esto eleva el tiempo de picking y los errores.

**💡 Propuesta de solución**
PickBot combina **automatización + IA conversacional (RAG)** para responder al instante
sobre el catálogo y las políticas, y **búsqueda informada (A\*)** para calcular la ruta de
recolección más corta. N8n da el prototipo visual; LangChain lo lleva a código controlable.

**🏫 Relevancia académica**
Aplica competencias de SI1: agentes, RAG, razonamiento (ReAct), y **búsqueda informada con
heurística admisible**, evaluada con métricas cuantitativas estándar.

---

## Diapositiva 3 — Introducción
- **Contexto:** logística de bodega; reducir tiempo y errores de picking.
- **Objetivo general:** construir un asistente que responda consultas y optimice rutas.
- **Objetivos específicos:** (1) flujo RAG en N8n; (2) reimplementación en LangChain con
  Tools; (3) integrar A\* y medir su mejora.
- **Arquitectura general:** Usuario → AI Agent (RAG + memoria) → Tool `planificar_ruta` (A\*).
  *(Insertar diagrama del README.)*

---

## Diapositiva 4 — N8n: Descripción del Pipeline  *(Nivel 1 ≤ 3.5)*
- **1) Trigger:** `Chat Trigger` (webhook público de chat).
- **2) Procesamiento:** `AI Agent` con `OpenAI Chat Model` (gpt-4o-mini, temp=0),
  `Postgres Chat Memory` (memoria conversacional) y `Supabase Vector Store` + `Embeddings
  OpenAI` como herramienta RAG sobre el catálogo. Herramienta HTTP `Planificar_Ruta`.
- **3) Salida:** respuesta del agente en el propio chat.
- **Captura:** *(insertar screenshot del flujo completo)*.
- **Métricas generales:** nodos activos = 6 · trigger = Chat/Webhook ·
  tiempo medio de ejecución ≈ `<X>` s · tasa de éxito en pruebas = `<X>` %.

---

## Diapositiva 5 — N8n: Paso a Paso  *(Nivel 1 ≤ 3.5)*
1. **Acceder a N8n** e iniciar un nuevo workflow.
2. **Crear el workflow** y añadir el nodo `Chat Trigger` (modo público).
3. **Configurar el trigger** y conectar el `AI Agent`.
4. **Nodos de procesamiento:** enlazar `OpenAI Chat Model`, `Postgres Chat Memory`,
   `Supabase Vector Store` (+ `Embeddings OpenAI`) y la herramienta HTTP `Planificar_Ruta`.
5. **Salida:** el `Chat Trigger` público devuelve la respuesta del agente.
6. **Activar** el workflow y probar con preguntas reales.
*(Adjuntar captura por paso.)*

---

## Diapositiva 6 — N8n: Video + JSON  *(Nivel 1 ≤ 3.5)*
- **Video (3–8 min, narrado):** `<enlace YouTube / Drive>`
- **JSON exportado:** ver `workflow/pickbot_n8n.json` en el repositorio (también pegar el
  bloque JSON aquí). Exportado desde N8n → ⋮ → Download.

---

## Diapositiva 7 — LangChain: Arquitectura y Componentes  *(Nivel 2 ≤ 4.5)*
- **LLM:** `ChatOpenAI(model="gpt-4o-mini", temperature=0)`.
- **ChatPromptTemplate:** system message (rol PickBot) + `MessagesPlaceholder("chat_history")`
  + `{input}` + `agent_scratchpad`.
- **Tools:** `buscar_producto` (RAG/retriever FAISS) y `planificar_ruta` (A\*).
- **Agent:** `create_tool_calling_agent` + `AgentExecutor` (razonamiento tipo ReAct).
- *(Insertar fragmento del `ChatPromptTemplate` de `src/agent.py`.)*

---

## Diapositiva 8 — LangChain: Código, CoT y RAG  *(Nivel 2 ≤ 4.5)*
- **Fragmento de código:** definición de las Tools y del `AgentExecutor` (`src/agent.py`).
- **Cadena de pensamiento:** ReAct — con `verbose=True` se ve cómo el agente decide
  qué Tool invocar (ej. detecta "ruta de pedido" → llama `planificar_ruta`).
- **Persistencia / RAG:** vector store **FAISS** sobre `data/catalogo_bodega.md`
  (chunk 500, overlap 80), retriever k=4. Memoria de chat en el historial.

---

## Diapositiva 9 — LangChain: Video  *(Nivel 2 ≤ 4.5)*
- **Video (4–10 min):** `<enlace>` — demostrar el agente respondiendo una consulta de
  catálogo y luego planificando una ruta, narrando cada componente.

---

## Diapositiva 10 — Técnica SI1: Diseño (A\*)  *(Nivel 3 = 5.0)*
- **Selección justificada:** la ruta de picking es un problema de **camino de costo mínimo
  en un grafo**; A\* es óptimo y eficiente con una heurística admisible → ideal frente a
  búsqueda ciega.
- **Espacio de estados:** cuadrícula 12×8; estados = celdas de pasillo; estanterías =
  obstáculos; sucesores 4-conexos con costo 1.
- **Heurística h(n):** distancia **Manhattan** al objetivo. Admisible (nunca sobreestima en
  grid 4-conexo) y consistente → A\* óptimo.
- **Condición de meta:** llegar a la ubicación del producto / a PACKING.
- **Algoritmo:** A\* con `f(n)=g(n)+h(n)`. Para pedidos multi-parada: orden por vecino más
  cercano + A\* por tramo.

---

## Diapositiva 11 — Técnica SI1: Resultados y Análisis  *(Nivel 3 = 5.0)*

**Métrica 1 — A\* (informada) vs BFS (ciega):** *(salida real de `benchmark.py`)*

| Tramo | Costo | Nodos A* | Nodos BFS | Reducción | t A* (ms) | t BFS (ms) |
|---|---|---|---|---|---|---|
| DEPOT→A-1003 | 2 | 4 | 5 | 20% | 0.023 | 0.011 |
| DEPOT→C-3001 | 13 | 32 | 47 | 32% | 0.055 | 0.045 |
| DEPOT→D-4003 | 12 | 21 | 42 | 50% | 0.036 | 0.039 |
| A-1003→D-4001 | 16 | 45 | 58 | 22% | 0.081 | 0.060 |
| B-2002→PACKING | 11 | 12 | 51 | 76% | 0.022 | 0.046 |

→ **Reducción media de nodos explorados: ~40 %** con el **mismo costo óptimo**.

**Métrica 2 — Ruta optimizada vs naive** (pedido de 5 productos):

| Estrategia | Costo (pasos) | Nodos A* |
|---|---|---|
| Naive (Nivel 2) | 49 | 95 |
| A\* + nearest (Nivel 3) | 37 | 62 |

→ **Mejora de distancia ≈ 24.5 %** frente al Nivel 2.

- **Visualización:** insertar `assets/ruta_pedido.png` y `assets/astar_vs_bfs.png`.
- **Análisis crítico:** A\* se integra como Tool del agente; el LLM traduce lenguaje natural
  a una lista de SKUs y A\* devuelve la ruta. Limitación: el orden multi-parada usa una
  heurística greedy (nearest), no óptima globalmente (TSP).
- **Mejora futura:** resolver el orden de paradas con una **metaheurística** (AG/PSO) o
  A\* multiobjetivo (distancia + reglas de frágiles/refrigerados) → apuntaría a ★★★★.

---

## Diapositiva 12 — Conclusiones
- **Nivel 1:** el flujo N8n resuelve el caso con RAG en minutos (prototipo visual).
- **Nivel 2:** LangChain replica y **supera** el caso añadiendo la Tool de ruta y control fino.
- **Nivel 3:** A\* reduce ~40 % los nodos vs BFS y ~25 % la distancia vs la ruta naive.
- **Aprendizajes:** integración LLM ↔ algoritmo clásico; importancia de heurísticas admisibles.
- **Trabajo futuro:** metaheurística para el TSP completo; despliegue de la API; dataset real.

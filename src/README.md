# Código fuente de PickBot (`src/`)

Esta guía explica **el código** de PickBot para que puedas entenderlo y, sobre todo,
**defenderlo en la sustentación oral (Q&A individual)**. Es complementaria al
[README raíz](../README.md) (visión general del proyecto) y a
[documentation/DESIGN.md](../documentation/DESIGN.md) (justificación de las decisiones de diseño).

> Recordatorio: **N1** = flujo N8n (RAG visual), **N2** = agente LangChain. La **planificación
> de rutas (A\*)** es una funcionalidad integrada en ambos. Mismo caso de uso (una bodega).

---

## 1. Mapa de módulos

| Módulo | Qué hace | Funciones / clases clave | Nivel |
|---|---|---|---|
| [warehouse.py](warehouse.py) | Modela el **espacio de estados**: la bodega como cuadrícula 18×12 con estanterías (obstáculos), **zonas bloqueadas** (restricciones operativas) y puntos logísticos. Define la heurística. | `Warehouse` (`in_bounds`, `passable`, `neighbors`, `cost`), `manhattan()`, constantes `WIDTH/HEIGHT`, `SHELVES`, `BLOCKED`, `DEPOT`, `PACKING`, `PRODUCT_LOCATIONS` | rutas |
| [search.py](search.py) | Algoritmos de búsqueda y construcción de la ruta de un pedido. | `astar()`, `bfs()`, `route_pedido()`, dataclasses `SearchResult` y `RouteResult`, `_reconstruct()` | rutas |
| [agent.py](agent.py) | Agente LangChain con RAG + razonamiento ReAct. Expone A\* como **Tool**. | `build_agent()`, `planificar_ruta_impl()`, `resolver_skus()`, `_reconocido()`, mapa `NOMBRE_A_SKU` | N2 |
| [api.py](api.py) | Micro-API HTTP (FastAPI) que expone el planificador A\* para que N8n lo consuma. | `app`, `planificar_ruta()` (POST), `health()` (GET), modelo `Pedido` | N1 ↔ rutas |
| [visualize.py](visualize.py) | Genera figuras PNG del plano, la ruta y la comparativa A\* vs BFS. | `plot_route()`, `plot_astar_vs_bfs()`, `_draw_grid()` | rutas |
| [benchmark.py](benchmark.py) | Imprime en Markdown las tablas de métricas (A\* vs BFS, ruta optimizada vs naive). | `tabla_astar_vs_bfs()`, `tabla_ruta()` | rutas |

---

## 2. Cómo se relacionan los módulos

`warehouse.py` es la base (no depende de nadie). Todo lo demás lo importa, directa o
indirectamente.

```
                         warehouse.py
                   (grid, obstáculos, manhattan)
                              ▲
                              │ import
                          search.py
                  (astar, bfs, route_pedido)
                              ▲
        ┌──────────────┬──────┴───────┬──────────────┐
        │              │              │              │
    agent.py      visualize.py    benchmark.py       │
 (Tool + RAG)     (figuras PNG)   (tablas MD)        │
        ▲                                            │
        │ import planificar_ruta_impl                │
     api.py ◄────────────────────────────────────────┘
   (HTTP, lo llama N8n)
```

Lecturas clave de esta gráfica:

- La **lógica de A\* no depende de LangChain**. `search.py` solo importa de
  `warehouse.py`. Por eso se puede testear y demostrar sin clave de API.
- `agent.py` importa `route_pedido` y `astar` de `search.py` y los envuelve en una Tool.
- `api.py` reutiliza `planificar_ruta_impl` de `agent.py` (la misma función que usa la Tool),
  garantizando que el agente y el endpoint HTTP devuelven exactamente lo mismo.

---

## 3. A\* y la heurística Manhattan (el núcleo evaluado)

### 3.1 El espacio de estados — `warehouse.py`

- **Estado**: una celda transitable `(x, y)` de la cuadrícula 18×12.
- **Inicial**: `DEPOT = (0, 0)`. **Meta**: una `PRODUCT_LOCATIONS[sku]` o `PACKING = (17, 0)`.
- **Sucesores**: `Warehouse.neighbors()` devuelve los vecinos 4-conexos (arriba, abajo,
  izquierda, derecha) que estén `in_bounds()` y sean `passable()` (ni estantería ni zona
  bloqueada).
- **Costo de acción**: `Warehouse.cost()` siempre vale **1** (costo uniforme).

### 3.2 A\* — `astar()` en `search.py`

A\* es búsqueda informada con función de evaluación **`f(n) = g(n) + h(n)`**:

- `g(n)` = costo real acumulado desde el inicio. En el código es `g_score[n]` y se actualiza
  en la línea `tentative = g_score[current] + wh.cost(current, nxt)`.
- `h(n)` = estimación al objetivo, vía `manhattan(nxt, goal)`.
- `f` es la prioridad con que se empuja a la frontera: `heapq.heappush(frontier, (f, counter, nxt))`.

Detalles que conviene poder explicar:

- La **frontera** es un *min-heap* (`heapq`): siempre se expande el nodo con menor `f`.
- `counter` es un desempate **FIFO estable**: si dos nodos tienen igual `f`, gana el que
  entró primero (evita comparar tuplas por la coordenada y da resultados deterministas).
- `closed` es el conjunto de nodos ya expandidos. Como la heurística es **consistente**, un
  nodo cerrado nunca necesita reabrirse; por eso `if current in closed: continue`.
- Al llegar a la meta se reconstruye el camino con `_reconstruct()`, que sigue el diccionario
  `came_from` hacia atrás desde `goal` hasta `start`.
- Si la frontera se vacía sin alcanzar la meta, devuelve un `SearchResult` con `path = []`
  y `cost = inf` (meta inalcanzable).

### 3.3 ¿Por qué la heurística Manhattan es admisible? — `manhattan()`

`h(n) = |x_n − x_meta| + |y_n − y_meta|`

Una heurística es **admisible** si nunca sobreestima el costo real: `h(n) ≤ h*(n)`.

- En un grid 4-conexo con costo 1, el costo real mínimo entre dos celdas **sin obstáculos**
  es **exactamente** `|dx| + |dy|` (hay que recorrer esa diferencia en x y en y).
- **Con** obstáculos (estanterías) el costo real solo puede ser **mayor o igual**, porque
  hay que rodearlas.
- Por tanto `h(n) ≤ h*(n)` siempre ⇒ **A\* encuentra el camino óptimo**.

Además es **consistente / monótona** (`h(n) ≤ c(n, n') + h(n')`): al pasar a un vecino, el
costo real sube 1 y la Manhattan cambia a lo sumo en 1. La demostración está resumida en el
docstring de `manhattan()` en [warehouse.py](warehouse.py).

### 3.4 Métricas — `SearchResult`

Tanto `astar()` como `bfs()` devuelven un `SearchResult` con las métricas habituales de búsqueda:
`cost`, `nodes_expanded` (sacados de la frontera), `nodes_generated`, `max_frontier`
(memoria) y `elapsed_ms`. El método `.summary()` las imprime en una línea.

### 3.5 Ruta de un pedido completo — `route_pedido()`

Un pedido con varias paradas es un problema de **ruta (tipo TSP)**, no un único camino:

- El **orden de visita** se decide con una heurística *nearest-neighbor* (greedy) cuando
  `order_strategy="nearest"`, o se respeta el orden de entrada con `"input"` (línea base
  "naive" del Nivel 2).
- El **camino entre cada par de paradas** se resuelve con A\* (óptimo por tramo).
- Devuelve un `RouteResult` con el orden, los `waypoints`, el `full_path` concatenado y la
  lista de `legs` (un `SearchResult` por tramo).

> **Honestidad metodológica (clave en Q&A):** la mejora de la "ruta optimizada vs naive"
> proviene del **ordenamiento nearest-neighbor**, no de A\*. A\* aporta el camino óptimo de
> cada tramo y la reducción de nodos frente a BFS. Nearest-neighbor **no** garantiza el
> óptimo global del TSP. Ver §2.5 de [documentation/DESIGN.md](../documentation/DESIGN.md).

---

## 4. Cómo `agent.py` integra A\* como Tool de LangChain

El flujo de integración del agente con la planificación de rutas (A\*) es:

1. El LLM recibe lenguaje natural ("arma un pedido con un monitor, una copa y leche").
2. Decide llamar a la Tool `planificar_ruta`, definida dentro de `build_agent()` con el
   decorador `@tool`. Su docstring le dice al modelo cuándo usarla.
3. La Tool delega en `planificar_ruta_impl(productos)`, que es **Python puro**:
   - `resolver_skus()` traduce nombres o SKUs a SKUs válidos usando `NOMBRE_A_SKU`, y
     **deduplica preservando el orden** con `dict.fromkeys` ("monitor" y "A-1003" cuentan
     una vez).
   - calcula `route_pedido(..., "nearest")` y `route_pedido(..., "input")` para comparar.
   - reporta en `no_reconocidos` los items del input que no se pudieron resolver (vía
     `_reconocido()`), incluso en pedidos parcialmente válidos.
   - devuelve un **JSON** con orden óptimo, costo, nodos A\*, tiempo y mejora vs naive.
4. El agente (`create_agent` de LangChain 1.x / LangGraph, razonamiento ReAct) integra esa
   respuesta en su contestación final. El helper `chat()` registra cada interacción en
   `data/historial.csv` (réplica de la hoja `Historial` del N8n) y la Tool `planificar_ruta`
   emite una notificación al producir una ruta (réplica del correo Gmail).

La otra Tool, `buscar_producto`, es el **RAG**: indexa `data/catalogo_bodega.md` con
`FAISS` + embeddings y recupera los fragmentos relevantes (`retriever`).

> Punto fino que vale oro en la sustentación: LangChain se importa **de forma perezosa**
> dentro de `build_agent()`. Por eso `planificar_ruta_impl` (y sus tests) funcionan **sin
> tener LangChain ni clave de API instalados**. Esto desacopla el algoritmo de rutas del agente.

---

## 5. Cómo ejecutar cada módulo

Activa el entorno virtual primero (los algoritmos de ruta no requieren clave):

```bash
source .venv/bin/activate          # desde la raíz del proyecto
cd src
```

| Comando | Qué produce | ¿Requiere `GOOGLE_API_KEY`? |
|---|---|---|
| `python search.py` | Demo de A\* y BFS en un tramo + ruta de un pedido (nearest vs naive). | No |
| `python benchmark.py` | Tablas Markdown: A\* vs BFS y ruta optimizada vs naive. | No |
| `python visualize.py` | Figuras PNG en `assets/` (plano + ruta, y A\* vs BFS). | No |
| `python agent.py` | Demo de `planificar_ruta_impl` sin LLM; si hay clave, corre el agente completo (Gemini). | Solo para el agente completo |
| `uvicorn api:app --port 8000` | Levanta la API; `POST /planificar_ruta` con `{"productos": [...]}`. | No |

`warehouse.py` no tiene bloque ejecutable propio: es la librería que importan los demás.

---

## 6. Preguntas típicas de sustentación y dónde está la respuesta en el código

| Pregunta probable | Respuesta corta | Dónde verla |
|---|---|---|
| ¿Por qué A\* y no BFS o DFS? | A\* es óptimo y completo con heurística admisible, y explora menos nodos que BFS al usar información del objetivo (`f=g+h`). | `astar()` en [search.py](search.py); §2.2 de [DESIGN.md](../documentation/DESIGN.md) |
| ¿Por qué la heurística es admisible? | Nunca sobreestima: en grid 4-conexo con costo 1 el costo real es `≥ |dx|+|dy|`. | docstring de `manhattan()` en [warehouse.py](warehouse.py); §3.3 aquí |
| ¿Qué es consistencia y por qué importa? | `h(n) ≤ c(n,n') + h(n')`; permite no reabrir nodos cerrados. | uso de `closed` en `astar()` ([search.py](search.py)) |
| ¿Cómo modelaste el espacio de estados? | Cuadrícula 18×12, estados = celdas transitables, sucesores 4-conexos, costo 1, estanterías y zonas bloqueadas = obstáculos. | `Warehouse` en [warehouse.py](warehouse.py) |
| ¿Cómo garantizas que el camino es válido? | `_reconstruct()` sigue `came_from`; los tests verifican adyacencia y celdas transitables. | `_reconstruct()` ([search.py](search.py)), `_camino_valido()` en [../tests/test_search.py](../tests/test_search.py) |
| ¿Qué métricas mides y dónde? | costo, nodos explorados/generados, frontera máx, tiempo. | dataclass `SearchResult` ([search.py](search.py)) |
| ¿De dónde sale la mejora del ~27 %? | Del **ordenamiento nearest-neighbor**, no de A\*. A\* da el camino óptimo por tramo. | `route_pedido()` ([search.py](search.py)); §2.5 de [DESIGN.md](../documentation/DESIGN.md) |
| ¿Cómo se integra A\* en el agente? | Como Tool `planificar_ruta` que llama `planificar_ruta_impl` (Python puro). | `build_agent()` y `planificar_ruta_impl()` ([agent.py](agent.py)) |
| ¿Qué pasa con productos repetidos o inválidos? | Se deduplican; los inválidos se reportan en `no_reconocidos`. | `resolver_skus()` y `_reconocido()` ([agent.py](agent.py)) |
| ¿Qué pasa con un pedido vacío o todo-inválido? | Devuelve `RouteResult` vacío, sin "ruta fantasma" DEPOT→PACKING. | guarda al inicio de `route_pedido()` ([search.py](search.py)) |
| ¿Cómo usa N8n tu algoritmo? | Por HTTP, vía el endpoint `POST /planificar_ruta`. | [api.py](api.py) |
| ¿Funciona sin clave de API? | Sí, toda la planificación de rutas (importación perezosa de LangChain). | `build_agent()` ([agent.py](agent.py)) |

# Diseño y justificación técnica — PickBot

Documento de decisiones de diseño del Proyecto Integrador de Sistemas Inteligentes 1.
Justifica **por qué** cada componente está construido como está, con el rigor que exige la
rúbrica (dimensión "Justificación de decisiones" y la Q&A individual).

---

## 1. Visión general y coherencia entre niveles

El requisito central de la propuesta es que los **tres niveles compartan el mismo caso de
uso**. PickBot lo cumple así:

| Nivel | Implementación | Reutiliza del nivel anterior |
|---|---|---|
| 1 — N8n | Agente RAG visual sobre el catálogo | — |
| 2 — LangChain | Mismo agente RAG en código + Tools | misma base de conocimiento y rol |
| 3 — A\* | Tool de planificación de ruta | se invoca desde el agente del Nivel 2 |

**Decisión clave:** la técnica de SI1 (A\*) no es un anexo, sino una **herramienta del
agente**. El LLM traduce el lenguaje natural ("arma un pedido con X, Y, Z") a una lista de
SKUs y delega el cálculo de la ruta al algoritmo clásico. Esto evidencia la integración
"ingeniería de software ↔ fundamentos teóricos" que pide el Nivel 3.

---

## 2. Nivel 3 — Búsqueda informada A\* (el núcleo evaluado)

### 2.1 Modelado del espacio de estados (`warehouse.py`)
- **Estado:** una celda transitable `(x, y)` de una cuadrícula 12×8.
- **Estado inicial:** `DEPOT (0,0)`. **Meta:** ubicación de un producto o `PACKING (11,0)`.
- **Acciones / sucesores:** movimiento 4-conexo (N, S, E, O) con **costo uniforme 1**.
- **Obstáculos:** las estanterías (`SHELVES`) no son transitables; modelan los pasillos
  reales de una bodega.

> **Justificación:** una cuadrícula es la abstracción estándar y defendible de un almacén
> con pasillos. El costo uniforme refleja que cada paso entre celdas cuesta lo mismo.

### 2.2 Elección del algoritmo: ¿por qué A\*?
- El problema es **camino de costo mínimo en un grafo** con un objetivo conocido.
- A\* es **óptimo y completo** con una heurística admisible, y **más eficiente que la
  búsqueda ciega** porque usa información del objetivo (`f(n) = g(n) + h(n)`).
- Alternativas y por qué no: BFS/UCS son óptimas pero exploran a ciegas (más nodos);
  DFS/Greedy no garantizan el óptimo. A\* es el punto óptimo entre garantía y eficiencia.

### 2.3 Heurística: distancia Manhattan (admisible y consistente)
`h(n) = |x_n - x_meta| + |y_n - y_meta|`

- **Admisible** (`h(n) ≤ h*(n)`): en un grid 4-conexo con costo 1, el costo real mínimo
  entre dos celdas SIN obstáculos es exactamente `|dx| + |dy|`. Con obstáculos solo puede
  ser **mayor o igual**. Por tanto la heurística nunca sobreestima ⇒ **A\* es óptimo**.
- **Consistente / monótona** (`h(n) ≤ c(n, n') + h(n')`): al moverse a un vecino el costo
  real aumenta 1 y la Manhattan cambia a lo sumo en 1 ⇒ se cumple. La consistencia permite
  cerrar nodos sin reabrirlos (lo que hace `closed` en `astar`).

> Esta es **la pregunta de Q&A más probable**. La demostración de admisibilidad está en el
> docstring de `manhattan()` y resumida aquí.

### 2.4 Métricas instrumentadas (`SearchResult`)
Se miden las métricas que pide la rúbrica para "Búsqueda Informada":
- **Nodos explorados** (`nodes_expanded`): sacados de la frontera.
- **Nodos generados** y **frontera máxima** (uso de memoria).
- **Costo del camino** y **tiempo de ejecución**.

La **comparativa A\* vs BFS** (`benchmark.py`) evidencia el valor de la heurística: mismo
costo óptimo, ~40 % menos nodos explorados.

### 2.5 Pedido multi-parada: alcance y honestidad metodológica
Un pedido con varias paradas es un problema de **ruta (TSP)**, no un único camino. Decisión:
- El **camino entre dos puntos** se resuelve con A\* (óptimo).
- El **orden de las paradas** se decide con una heurística *nearest-neighbor* (greedy).

> **Importante para la sustentación (evita sobre-afirmar):** la mejora del ~25 % de la "ruta
> optimizada vs naive" proviene del **ordenamiento nearest-neighbor**, no de A\* en sí. A\*
> aporta el camino óptimo de cada tramo y la reducción de nodos vs BFS. Son dos resultados
> distintos y así se presentan en la diapositiva 11. El nearest-neighbor **no garantiza el
> óptimo global** del TSP; por eso la "mejora futura" propuesta es una metaheurística
> (AG/PSO) o A\* multiobjetivo.

---

## 3. Nivel 2 — Agente LangChain (`agent.py`)

- **LLM:** `ChatOpenAI(temperature=0)` → respuestas deterministas, mejor para una bodega
  donde se quiere precisión, no creatividad.
- **RAG con FAISS:** vector store local, sin servicios externos → reproducible y gratis para
  el notebook. `chunk_size=500, overlap=80` equilibra contexto y precisión de recuperación.
- **Tools:**
  - `buscar_producto` → recuperación semántica del catálogo (consultas en lenguaje natural).
  - `planificar_ruta` → invoca el A\* del Nivel 3. **Es Python puro: funciona sin LLM**, lo
    que permite testear y demostrar el Nivel 3 aunque no haya clave de API.
- **Agente:** `create_tool_calling_agent` + `AgentExecutor` con razonamiento **ReAct**
  (Reason+Act): el modelo decide qué herramienta usar. `handle_parsing_errors=True` da
  robustez ante salidas mal formadas.
- **Mapa nombre→SKU:** el usuario habla de "monitor", no de "A-1003". `resolver_skus()`
  traduce y valida, reportando lo no reconocido en vez de fallar en silencio.

> **Diseño desacoplado:** la lógica del Nivel 3 vive en `search.py` (sin dependencias de
> LangChain) y se expone como Tool y como API HTTP (`api.py`). Esto permite probar cada capa
> por separado y reutilizar el algoritmo desde N8n.

---

## 4. Nivel 1 — Flujo N8n (`workflow/pickbot_n8n.json`)

Replica el patrón mostrado en clase (chat trigger → AI Agent → memoria + vector store) y
añade una **herramienta HTTP** que llama a `api.py`, integrando A\* también en el flujo
visual. Así el mismo caso de uso es coherente de extremo a extremo.

---

## 5. Trazabilidad con la rúbrica

| Requisito de la propuesta | Dónde se cumple |
|---|---|
| Heurística admisible documentada | `warehouse.py::manhattan`, §2.3 |
| Espacio de estados definido | `warehouse.py`, §2.1 |
| Comparativa vs búsqueda ciega | `benchmark.py`, §2.4 |
| Nodos explorados / costo / tiempo | `SearchResult` en `search.py` |
| Visualización pertinente | `visualize.py` (plano + ruta + A\* vs BFS) |
| Integración en el pipeline LangChain | `agent.py::planificar_ruta` |
| Mejora cuantificable vs Nivel 2 | `benchmark.py::tabla_ruta`, §2.5 |
| Limitaciones y mejora futura | §2.5 y diapositiva 11 |

---

## 6. Riesgos conocidos y mitigaciones
- **SKU duplicado en un pedido:** `resolver_skus()` **deduplica** preservando el orden de
  primera aparición (`dict.fromkeys`), así "monitor" y "A-1003" cuentan una sola vez.
  Verificado en `tests/test_agent.py`.
- **Producto inexistente:** `planificar_ruta_impl()` lo descarta de la ruta pero lo **reporta**
  en la clave `no_reconocidos` de la salida, incluso en pedidos parcialmente válidos.
  Verificado en `tests/test_agent.py`.
- **Pedido vacío o todo-inválido:** `route_pedido()` devuelve un `RouteResult` vacío
  (`order=[]`, `total_cost=0`) en lugar de una "ruta fantasma" DEPOT→PACKING.
  Verificado en `tests/test_search.py`.
- **Sin clave de API:** el Nivel 3 sigue siendo demostrable (Tool pura). El agente completo
  requiere `OPENAI_API_KEY`.

> Todas estas garantías están cubiertas por la suite `tests/` (pytest, 36 casos). Ejecuta
> `python -m pytest -v` desde la raíz del proyecto.

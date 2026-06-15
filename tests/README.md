# Suite de pruebas de PickBot (`tests/`)

Pruebas automatizadas con **pytest**. La suite valida la correctitud de la planificación de
rutas (A\*, heurística, rutas) y de las funciones puras del agente (Nivel 2). Es complementaria al
[README de src/](../src/README.md) y a [documentation/DESIGN.md](../documentation/DESIGN.md).

Total: **44 casos** (algunos parametrizados sobre 6 pares origen-destino).

---

## 1. Cómo ejecutarla

Con el entorno virtual `.venv` activado, desde la raíz del proyecto:

```bash
cd /home/susuerte/Descargas/Universidad/Inteligentes/proyecto
source .venv/bin/activate
python -m pytest -v
```

No requiere clave de API (ni Gemini ni otra): los tests cubren solo la lógica de Python pura
(A\*, rutas, historial/notificación y las funciones del agente que no llaman al LLM). [conftest.py](conftest.py) añade `../src` al
`sys.path` para que se pueda hacer `from warehouse import ...` y `from search import ...`.

---

## 2. Qué cubre cada archivo

### [test_search.py](test_search.py) — algoritmos de búsqueda (planificación de rutas)

| Test | Qué verifica |
|---|---|
| `test_astar_optimo_igual_que_bfs` (×6) | A\* da el **mismo costo** que BFS, que es óptimo con costo uniforme ⇒ **A\* es óptimo**. |
| `test_astar_camino_valido` (×6) | El camino empieza en `start`, termina en `goal`, todas las celdas son transitables y consecutivas son adyacentes; `cost == len(path)-1`. |
| `test_heuristica_admisible` (×6) | `manhattan(start, goal) ≤ costo real` ⇒ la heurística **no sobreestima** (admisibilidad empírica). |
| `test_start_igual_goal` | Caso borde: `start == goal` ⇒ costo 0 y `path == [start]`. |
| `test_meta_inalcanzable` | Caso borde: una estantería no es transitable ⇒ `found is False` y `path == []`. |
| `test_nodes_expanded_positivo` (×6) | La métrica `nodes_expanded` se instrumenta y es `> 0`. |
| `test_astar_explora_menos_o_igual_que_bfs` | En algún tramo, A\* expande **≤** nodos que BFS (valor de la heurística). |
| `test_route_optimizada_no_peor_que_naive` | La ruta `nearest` cuesta **≤** que la `input` (naive). |
| `test_route_full_path_contiguo` | El `full_path` concatenado es contiguo: cada par consecutivo es adyacente. |
| `test_route_pedido_vacio` | Pedido vacío ⇒ `RouteResult` vacío (sin ruta fantasma DEPOT→PACKING). |
| `test_route_pedido_todo_invalido` | Pedido todo-inválido ⇒ `RouteResult` vacío. |
| `test_zona_bloqueada_no_transitable` | Las celdas en `blocked` no son `passable()` y nunca aparecen en un camino. |
| `test_zona_bloqueada_fuerza_desvio` | Con la zona en mantenimiento, `DEPOT→PACKING` cuesta **más** que la distancia recta (hay desvío). |
| `test_zona_abierta_permite_ruta_recta` | Al abrir la zona (`Warehouse(blocked=set())`), `DEPOT→PACKING` vuelve a costar exactamente la Manhattan. |

### [test_agent.py](test_agent.py) — funciones puras del agente (Nivel 2, sin LLM)

| Test | Qué verifica |
|---|---|
| `test_resolver_skus_deduplica_preservando_orden` | "monitor", "monitor" y "A-1003" resuelven al mismo SKU ⇒ un solo elemento. |
| `test_resolver_skus_deduplica_varios` | Deduplicación con varios productos, preservando el orden de primera aparición. |
| `test_resolver_skus_ignora_invalidos` | Los nombres no reconocidos se descartan de la lista de SKUs. |
| `test_planificar_ruta_reporta_no_reconocidos` | En un pedido parcialmente válido, los inválidos aparecen en `no_reconocidos`. |
| `test_planificar_ruta_sin_invalidos_no_lista_falsos_positivos` | Sin inválidos, `no_reconocidos` queda vacío (no hay falsos positivos). |
| `test_resolver_skus_insensible_a_acentos_y_mayusculas` | "vajilla ceramica", "CAFÉ", "Sartén"… se reconocen sin importar acentos/caja. |
| `test_norm_quita_acentos_y_baja_caja` | `_norm()` normaliza acentos y mayúsculas. |
| `test_registrar_historial_crea_encabezado_y_fila` | El historial CSV crea encabezados y escribe la fila (fecha/sesion/pregunta/respuesta). |
| `test_registrar_historial_anexa_sin_duplicar_encabezado` | Anexa filas sucesivas sin repetir el encabezado. |
| `test_notificar_ruta_escribe_log` | La notificación de ruta devuelve el mensaje y lo anexa al log. |

### [conftest.py](conftest.py)

No contiene tests: configura `sys.path` para que `src/` sea importable durante la ejecución.

---

## 3. Qué garantías dan los tests

- **A\* es óptimo.** Su costo coincide con el de BFS (óptimo con costo uniforme) en los 6
  pares de prueba — `test_astar_optimo_igual_que_bfs`.
- **La heurística Manhattan es admisible** en la práctica: nunca supera el costo real —
  `test_heuristica_admisible`. (La demostración teórica está en `manhattan()` y en
  [DESIGN.md §2.3](../documentation/DESIGN.md).)
- **Los caminos son físicamente válidos:** dentro de límites, sobre celdas transitables y
  con pasos adyacentes — `test_astar_camino_valido`, `test_route_full_path_contiguo`.
- **A\* explora ≤ nodos que BFS** ⇒ la heurística aporta eficiencia sin perder optimalidad —
  `test_astar_explora_menos_o_igual_que_bfs`.
- **Casos borde controlados:** origen = meta y meta inalcanzable no rompen el algoritmo —
  `test_start_igual_goal`, `test_meta_inalcanzable`.
- **Deduplicación de pedidos:** SKUs repetidos o equivalentes (nombre vs SKU) cuentan una
  sola vez, preservando el orden — `test_resolver_skus_*`.
- **Reporte de no reconocidos:** los productos inválidos se informan en `no_reconocidos` sin
  detener la planificación y sin falsos positivos — `test_planificar_ruta_*`.
- **Sin rutas fantasma:** un pedido vacío o todo-inválido devuelve un resultado vacío, no un
  recorrido espurio — `test_route_pedido_vacio`, `test_route_pedido_todo_invalido`.

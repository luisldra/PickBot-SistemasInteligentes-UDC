"""
Algoritmos de búsqueda para el Nivel 3 (Sistemas Inteligentes 1).

Se implementan:
  - A*  (búsqueda informada, heurística Manhattan admisible)
  - BFS (búsqueda ciega / no informada, para la comparativa exigida por la rúbrica)

Ambos devuelven un objeto SearchResult con las MÉTRICAS que pide la propuesta:
nodos explorados, costo del camino y tiempo de ejecución.

Para un pedido con varias paradas, route_pedido() encadena tramos punto-a-punto
(DEPOT -> productos en orden nearest-neighbor -> PACKING) usando A* en cada tramo.
"""
from __future__ import annotations
import heapq
import time
from collections import deque
from dataclasses import dataclass, field

from warehouse import Warehouse, manhattan, Coord, DEPOT, PACKING, PRODUCT_LOCATIONS


@dataclass
class SearchResult:
    path: list[Coord]
    cost: float
    nodes_expanded: int          # nodos sacados de la frontera (explorados)
    nodes_generated: int         # inserciones a la frontera que mejoran g
                                 # (no todos los sucesores: solo los empujados)
    max_frontier: int            # tamaño máximo de la frontera (memoria)
    elapsed_ms: float
    algorithm: str

    @property
    def found(self) -> bool:
        return bool(self.path)

    def summary(self) -> str:
        if not self.found:
            return f"[{self.algorithm}] sin solución"
        return (f"[{self.algorithm}] costo={self.cost:.0f}  "
                f"nodos_explorados={self.nodes_expanded}  "
                f"generados={self.nodes_generated}  "
                f"frontera_max={self.max_frontier}  "
                f"tiempo={self.elapsed_ms:.3f} ms")


def _reconstruct(came_from: dict, start: Coord, goal: Coord) -> list[Coord]:
    if goal not in came_from and goal != start:
        return []
    path = [goal]
    while path[-1] != start:
        path.append(came_from[path[-1]])
    path.reverse()
    return path


def astar(wh: Warehouse, start: Coord, goal: Coord) -> SearchResult:
    """Búsqueda informada A* con f(n) = g(n) + h(n), h = Manhattan."""
    t0 = time.perf_counter()
    frontier: list[tuple[int, int, Coord]] = []
    counter = 0  # desempate FIFO estable
    heapq.heappush(frontier, (manhattan(start, goal), counter, start))
    came_from: dict[Coord, Coord] = {}
    g_score: dict[Coord, int] = {start: 0}
    nodes_expanded = 0
    nodes_generated = 1
    max_frontier = 1
    closed: set[Coord] = set()

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        _, _, current = heapq.heappop(frontier)
        if current in closed:
            continue
        closed.add(current)
        nodes_expanded += 1

        if current == goal:
            path = _reconstruct(came_from, start, goal)
            return SearchResult(path, g_score[goal], nodes_expanded,
                                nodes_generated, max_frontier,
                                (time.perf_counter() - t0) * 1000, "A*")

        for nxt in wh.neighbors(current):
            tentative = g_score[current] + wh.cost(current, nxt)
            if tentative < g_score.get(nxt, float("inf")):
                came_from[nxt] = current
                g_score[nxt] = tentative
                counter += 1
                nodes_generated += 1
                f = tentative + manhattan(nxt, goal)
                heapq.heappush(frontier, (f, counter, nxt))

    return SearchResult([], float("inf"), nodes_expanded, nodes_generated,
                        max_frontier, (time.perf_counter() - t0) * 1000, "A*")


def bfs(wh: Warehouse, start: Coord, goal: Coord) -> SearchResult:
    """Búsqueda ciega en anchura (no informada). Óptima con costos uniformes."""
    t0 = time.perf_counter()
    frontier: deque[Coord] = deque([start])
    came_from: dict[Coord, Coord] = {}
    visited: set[Coord] = {start}
    nodes_expanded = 0
    nodes_generated = 1
    max_frontier = 1

    while frontier:
        max_frontier = max(max_frontier, len(frontier))
        current = frontier.popleft()
        nodes_expanded += 1

        if current == goal:
            path = _reconstruct(came_from, start, goal)
            return SearchResult(path, len(path) - 1, nodes_expanded,
                                nodes_generated, max_frontier,
                                (time.perf_counter() - t0) * 1000, "BFS")

        for nxt in wh.neighbors(current):
            if nxt not in visited:
                visited.add(nxt)
                came_from[nxt] = current
                nodes_generated += 1
                frontier.append(nxt)

    return SearchResult([], float("inf"), nodes_expanded, nodes_generated,
                        max_frontier, (time.perf_counter() - t0) * 1000, "BFS")


# ----------------------------------------------------------------------------
# Ruta de picking de un pedido completo (varias paradas)
# ----------------------------------------------------------------------------
@dataclass
class RouteResult:
    order: list[str]                 # SKUs en el orden de visita
    waypoints: list[Coord]           # DEPOT, ubicaciones..., PACKING
    full_path: list[Coord]           # camino celda a celda concatenado
    total_cost: float
    legs: list[SearchResult] = field(default_factory=list)

    @property
    def total_nodes_expanded(self) -> int:
        return sum(l.nodes_expanded for l in self.legs)

    @property
    def total_ms(self) -> float:
        return sum(l.elapsed_ms for l in self.legs)


def route_pedido(wh: Warehouse, skus: list[str], algorithm=astar,
                 order_strategy: str = "nearest") -> RouteResult:
    """Calcula la ruta de picking de un pedido.

    order_strategy:
      - "nearest": orden por vecino más cercano (heurística greedy) -> ruta corta.
      - "input":   respeta el orden recibido (línea base "naive" del Nivel 2).
    """
    locations = {s: PRODUCT_LOCATIONS[s] for s in skus if s in PRODUCT_LOCATIONS}
    # Sin ubicaciones (pedido vacío o todo-inválido): no hay ruta que calcular.
    # Devolvemos un RouteResult vacío en lugar de una "ruta fantasma" DEPOT->PACKING.
    if not locations:
        return RouteResult(order=[], waypoints=[], full_path=[],
                           total_cost=0.0, legs=[])

    pending = list(locations.keys())
    ordered: list[str] = []

    if order_strategy == "nearest":
        current = DEPOT
        while pending:
            nxt = min(pending, key=lambda s: manhattan(current, locations[s]))
            ordered.append(nxt)
            current = locations[nxt]
            pending.remove(nxt)
    else:
        ordered = pending

    waypoints = [DEPOT] + [locations[s] for s in ordered] + [PACKING]
    full_path: list[Coord] = [DEPOT]
    legs: list[SearchResult] = []
    total = 0.0
    for a, b in zip(waypoints, waypoints[1:]):
        leg = algorithm(wh, a, b)
        legs.append(leg)
        full_path += leg.path[1:]
        total += leg.cost

    return RouteResult(ordered, waypoints, full_path, total, legs)


if __name__ == "__main__":
    wh = Warehouse()
    print("== Tramo simple DEPOT -> Vajilla cerámica (10,2) ==")
    print(astar(wh, DEPOT, PRODUCT_LOCATIONS["D-4003"]).summary())
    print(bfs(wh, DEPOT, PRODUCT_LOCATIONS["D-4003"]).summary())

    print("\n== Pedido completo (A* + nearest vs orden de entrada) ==")
    pedido = ["A-1003", "D-4001", "C-3002", "B-2002"]
    opt = route_pedido(wh, pedido, astar, "nearest")
    naive = route_pedido(wh, pedido, astar, "input")
    print(f"Optimizada (nearest): costo={opt.total_cost:.0f}  "
          f"nodos={opt.total_nodes_expanded}  orden={opt.order}")
    print(f"Naive (orden entrada): costo={naive.total_cost:.0f}  "
          f"nodos={naive.total_nodes_expanded}  orden={naive.order}")
    if naive.total_cost:
        mejora = 100 * (naive.total_cost - opt.total_cost) / naive.total_cost
        print(f"Mejora de distancia: {mejora:.1f}%")

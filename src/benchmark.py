"""
Benchmark de métricas para la diapositiva 11 (Resultados y Análisis).
Genera una tabla A* vs BFS sobre varios tramos y la mejora de la ruta
optimizada vs naive. Imprime en Markdown para pegar en el PPTX/README.
"""
from __future__ import annotations
import statistics
from warehouse import Warehouse, DEPOT, PACKING, PRODUCT_LOCATIONS
from search import astar, bfs, route_pedido

wh = Warehouse()

TRAMOS = [
    ("DEPOT->A-1003", DEPOT, PRODUCT_LOCATIONS["A-1003"]),
    ("DEPOT->C-3001", DEPOT, PRODUCT_LOCATIONS["C-3001"]),
    ("DEPOT->F-6001", DEPOT, PRODUCT_LOCATIONS["F-6001"]),
    ("DEPOT->PACKING (cruza zona bloqueada)", DEPOT, PACKING),
    ("A-1003->D-4001", PRODUCT_LOCATIONS["A-1003"], PRODUCT_LOCATIONS["D-4001"]),
    ("B-2002->PACKING", PRODUCT_LOCATIONS["B-2002"], PACKING),
]


def tabla_astar_vs_bfs() -> str:
    lines = ["| Tramo | Costo | Nodos A* | Nodos BFS | Reducción nodos | t A* (ms) | t BFS (ms) |",
             "|---|---|---|---|---|---|---|"]
    red = []
    for nombre, a, b in TRAMOS:
        ra, rb = astar(wh, a, b), bfs(wh, a, b)
        r = 100 * (rb.nodes_expanded - ra.nodes_expanded) / rb.nodes_expanded
        red.append(r)
        lines.append(f"| {nombre} | {ra.cost:.0f} | {ra.nodes_expanded} | "
                     f"{rb.nodes_expanded} | {r:.0f}% | {ra.elapsed_ms:.3f} | "
                     f"{rb.elapsed_ms:.3f} |")
    lines.append(f"\n**Reducción media de nodos explorados (A* vs BFS): "
                 f"{statistics.mean(red):.1f}%** (mismo costo óptimo).")
    return "\n".join(lines)


def tabla_ruta() -> str:
    pedido = ["A-1003", "D-4001", "C-3002", "B-2002", "C-3003"]
    opt = route_pedido(wh, pedido, astar, "nearest")
    naive = route_pedido(wh, pedido, astar, "input")
    mejora = 100 * (naive.total_cost - opt.total_cost) / naive.total_cost
    return (f"Pedido de prueba: {pedido}\n\n"
            f"| Estrategia | Orden | Costo (pasos) | Nodos A* | Tiempo (ms) |\n"
            f"|---|---|---|---|---|\n"
            f"| Naive (Nivel 2) | {naive.order} | {naive.total_cost:.0f} | "
            f"{naive.total_nodes_expanded} | {naive.total_ms:.3f} |\n"
            f"| A* + nearest (Nivel 3) | {opt.order} | {opt.total_cost:.0f} | "
            f"{opt.total_nodes_expanded} | {opt.total_ms:.3f} |\n\n"
            f"**Mejora de distancia vs Nivel 2: {mejora:.1f}%**")


if __name__ == "__main__":
    print("### Métrica 1 — A* (informada) vs BFS (ciega)\n")
    print(tabla_astar_vs_bfs())
    print("\n\n### Métrica 2 — Ruta optimizada vs naive\n")
    print(tabla_ruta())

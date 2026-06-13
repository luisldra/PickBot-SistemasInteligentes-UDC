"""
Visualización de la bodega y las rutas (para la diapositiva 11 y el video).
Genera figuras PNG en assets/.
"""
from __future__ import annotations
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

from warehouse import Warehouse, WIDTH, HEIGHT, DEPOT, PACKING, PRODUCT_LOCATIONS
from search import astar, bfs, route_pedido

ASSETS = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(ASSETS, exist_ok=True)


def _draw_grid(ax, wh: Warehouse):
    for (x, y) in wh.shelves:
        ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1, 1,
                                   color="#5b6b7a", zorder=1))
    # Zonas bloqueadas (restricción operativa) en rojo rayado.
    for (x, y) in wh.blocked:
        ax.add_patch(plt.Rectangle((x - 0.5, y - 0.5), 1, 1,
                                   facecolor="#c1121f", edgecolor="white",
                                   hatch="xx", alpha=0.7, zorder=1))
    for sku, (x, y) in PRODUCT_LOCATIONS.items():
        ax.plot(x, y, "s", color="#f0a500", markersize=10, zorder=3)
        ax.annotate(sku, (x, y), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=6)
    ax.plot(*DEPOT, "o", color="#2a9d8f", markersize=14, zorder=4)
    ax.annotate("DEPOT", DEPOT, textcoords="offset points",
                xytext=(0, -14), ha="center", fontsize=8, weight="bold")
    ax.plot(*PACKING, "o", color="#e76f51", markersize=14, zorder=4)
    ax.annotate("PACKING", PACKING, textcoords="offset points",
                xytext=(0, -14), ha="center", fontsize=8, weight="bold")
    ax.set_xlim(-1, WIDTH); ax.set_ylim(-1, HEIGHT)
    ax.set_xticks(range(WIDTH)); ax.set_yticks(range(HEIGHT))
    ax.set_aspect("equal"); ax.grid(True, alpha=0.25)


def plot_route(skus, filename="ruta_pedido.png", title="Ruta de picking A* (optimizada)"):
    wh = Warehouse()
    res = route_pedido(wh, skus, astar, "nearest")
    fig, ax = plt.subplots(figsize=(9, 6))
    _draw_grid(ax, wh)
    xs = [c[0] for c in res.full_path]
    ys = [c[1] for c in res.full_path]
    ax.plot(xs, ys, "-", color="#264653", linewidth=2.5, zorder=2,
            label=f"Ruta (costo={res.total_cost:.0f})")
    ax.set_title(f"{title}\norden={res.order}  costo={res.total_cost:.0f}  "
                 f"nodos A*={res.total_nodes_expanded}")
    ax.legend(loc="upper left")
    out = os.path.join(ASSETS, filename)
    fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)
    return out, res


def plot_astar_vs_bfs(start, goal, filename="astar_vs_bfs.png"):
    """Dibuja lado a lado los nodos explorados por A* y BFS en un tramo."""
    wh = Warehouse()
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))
    for ax, algo, name in ((axes[0], astar, "A*"), (axes[1], bfs, "BFS")):
        res = algo(wh, start, goal)
        _draw_grid(ax, wh)
        xs = [c[0] for c in res.path]; ys = [c[1] for c in res.path]
        ax.plot(xs, ys, "-", color="#264653", linewidth=2.5, zorder=2)
        ax.set_title(f"{name}: costo={res.cost:.0f}  "
                     f"nodos explorados={res.nodes_expanded}  "
                     f"t={res.elapsed_ms:.3f} ms")
    fig.suptitle("Comparativa búsqueda informada (A*) vs ciega (BFS)", fontsize=13)
    out = os.path.join(ASSETS, filename)
    fig.tight_layout(); fig.savefig(out, dpi=130); plt.close(fig)
    return out


if __name__ == "__main__":
    pedido = ["A-1003", "D-4001", "C-3002", "B-2002"]
    out1, _ = plot_route(pedido)
    out2 = plot_astar_vs_bfs(DEPOT, PRODUCT_LOCATIONS["D-4003"])
    print("Figuras generadas:")
    print(" -", out1)
    print(" -", out2)

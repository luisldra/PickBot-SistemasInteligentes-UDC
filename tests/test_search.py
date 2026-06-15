"""Tests de los algoritmos de búsqueda (planificación de rutas).

Cobertura:
  A. A* correcto y óptimo (costo == BFS, camino válido).
  B. Admisibilidad empírica de la heurística Manhattan.
  C. Casos borde (start == goal, meta inalcanzable).
  D. Métricas (nodes_expanded > 0, A* <= BFS en algún tramo).
  E. route_pedido (optimizada <= naive, full_path contiguo).
"""
import pytest

from warehouse import (Warehouse, manhattan, DEPOT, PACKING,
                       PRODUCT_LOCATIONS)
from search import astar, bfs, route_pedido, RouteResult


@pytest.fixture
def wh():
    return Warehouse()


# Pares (start, goal) variados para los tests parametrizados.
PARES = [
    (DEPOT, PRODUCT_LOCATIONS["A-1003"]),
    (DEPOT, PRODUCT_LOCATIONS["C-3001"]),
    (DEPOT, PRODUCT_LOCATIONS["D-4003"]),
    (PRODUCT_LOCATIONS["A-1003"], PRODUCT_LOCATIONS["D-4001"]),
    (PRODUCT_LOCATIONS["B-2002"], PACKING),
    (PRODUCT_LOCATIONS["C-3002"], PRODUCT_LOCATIONS["A-1001"]),
]


def _camino_valido(wh, path, start, goal):
    """Comprueba que un camino es válido: empieza en start, termina en goal,
    todas las celdas transitables y cada par consecutivo es adyacente."""
    assert path[0] == start
    assert path[-1] == goal
    for c in path:
        assert wh.in_bounds(c)
        assert wh.passable(c)
    for a, b in zip(path, path[1:]):
        assert manhattan(a, b) == 1, f"{a} y {b} no son adyacentes"


# --------------------------------------------------------------------------
# A. A* correcto y óptimo
# --------------------------------------------------------------------------
@pytest.mark.parametrize("start,goal", PARES)
def test_astar_optimo_igual_que_bfs(wh, start, goal):
    ra = astar(wh, start, goal)
    rb = bfs(wh, start, goal)
    assert ra.found and rb.found
    # Ambos óptimos con costo unitario -> mismo costo.
    assert ra.cost == rb.cost


@pytest.mark.parametrize("start,goal", PARES)
def test_astar_camino_valido(wh, start, goal):
    ra = astar(wh, start, goal)
    assert ra.found
    _camino_valido(wh, ra.path, start, goal)
    # El costo coincide con la longitud del camino (costo unitario).
    assert ra.cost == len(ra.path) - 1


# --------------------------------------------------------------------------
# B. Admisibilidad empírica de la heurística
# --------------------------------------------------------------------------
@pytest.mark.parametrize("start,goal", PARES)
def test_heuristica_admisible(wh, start, goal):
    real = astar(wh, start, goal).cost
    assert manhattan(start, goal) <= real


# --------------------------------------------------------------------------
# C. Casos borde
# --------------------------------------------------------------------------
def test_start_igual_goal(wh):
    r = astar(wh, DEPOT, DEPOT)
    assert r.cost == 0
    assert r.path == [DEPOT]
    assert r.found


def test_meta_inalcanzable(wh):
    # Una celda de estantería no es transitable -> no se puede alcanzar.
    estanteria = next(iter(wh.shelves))
    r = astar(wh, DEPOT, estanteria)
    assert r.found is False
    assert r.path == []


# --------------------------------------------------------------------------
# D. Métricas
# --------------------------------------------------------------------------
@pytest.mark.parametrize("start,goal", PARES)
def test_nodes_expanded_positivo(wh, start, goal):
    r = astar(wh, start, goal)
    assert r.nodes_expanded > 0


def test_astar_explora_menos_o_igual_que_bfs(wh):
    # En al menos un tramo A* (informado) explora <= nodos que BFS (ciego).
    menos = False
    for start, goal in PARES:
        ra = astar(wh, start, goal)
        rb = bfs(wh, start, goal)
        if ra.nodes_expanded <= rb.nodes_expanded:
            menos = True
    assert menos


# --------------------------------------------------------------------------
# E. route_pedido
# --------------------------------------------------------------------------
def test_route_optimizada_no_peor_que_naive(wh):
    # Pedido donde el orden importa: la ruta nearest debe costar <= naive.
    pedido = ["D-4001", "A-1003", "C-3002", "B-2002", "C-3003"]
    opt = route_pedido(wh, pedido, astar, "nearest")
    naive = route_pedido(wh, pedido, astar, "input")
    assert opt.total_cost <= naive.total_cost


def test_route_full_path_contiguo(wh):
    pedido = ["A-1003", "D-4001", "C-3002", "B-2002"]
    res = route_pedido(wh, pedido, astar, "nearest")
    assert len(res.full_path) > 1
    for a, b in zip(res.full_path, res.full_path[1:]):
        assert manhattan(a, b) == 1, f"{a} y {b} no son adyacentes en full_path"


# --------------------------------------------------------------------------
# Bug 3: pedido vacío o todo-inválido -> RouteResult vacío (no "ruta fantasma")
# --------------------------------------------------------------------------
def test_route_pedido_vacio(wh):
    res = route_pedido(wh, [])
    assert isinstance(res, RouteResult)
    assert res.order == []
    assert res.total_cost == 0
    assert res.waypoints == []
    assert res.full_path == []
    assert res.legs == []


def test_route_pedido_todo_invalido(wh):
    res = route_pedido(wh, ["ZZZ"])
    assert isinstance(res, RouteResult)
    assert res.order == []
    assert res.total_cost == 0
    assert res.waypoints == []
    assert res.full_path == []
    assert res.legs == []


# --------------------------------------------------------------------------
# F. Restricción operativa: zonas bloqueadas
# --------------------------------------------------------------------------
def test_zona_bloqueada_no_transitable(wh):
    # Toda celda bloqueada debe ser intransitable y nunca aparecer en un camino.
    assert wh.blocked, "Se esperaba al menos una zona bloqueada en el escenario."
    for celda in wh.blocked:
        assert not wh.passable(celda)
    r = astar(wh, DEPOT, PACKING)
    assert r.found
    assert not (set(r.path) & wh.blocked), "El camino no debe pisar zonas bloqueadas."


def test_zona_bloqueada_fuerza_desvio(wh):
    # La zona bloqueada parte el corredor inferior: el camino DEPOT->PACKING
    # no puede ser la línea recta, así que su costo supera la cota Manhattan.
    r = astar(wh, DEPOT, PACKING)
    assert r.found
    assert r.cost > manhattan(DEPOT, PACKING), \
        "Con la zona bloqueada el recorrido debe ser mayor que la distancia recta."


def test_zona_abierta_permite_ruta_recta():
    # Si se 'abre' la zona (sin bloqueos), DEPOT->PACKING vuelve a ser la recta.
    wh_abierta = Warehouse(blocked=set())
    r = astar(wh_abierta, DEPOT, PACKING)
    assert r.cost == manhattan(DEPOT, PACKING)

"""
Modelo del espacio de estados de la bodega (para la planificación de rutas A*).

La bodega es una cuadrícula (grid) donde:
  - Las celdas transitables (pasillos) son estados.
  - Las estanterías son obstáculos ESTRUCTURALES (no transitables).
  - Las zonas bloqueadas son obstáculos OPERATIVOS temporales (mantenimiento,
    derrames, reabastecimiento en curso): bloquean el paso igual que un muro,
    pero son una restricción de operación, no parte de la estructura física.
  - El movimiento es en 4 direcciones (arriba, abajo, izq, der) con costo 1.

Este módulo define el grafo implícito sobre el que operan los algoritmos de búsqueda.

Layout (18x12): seis pasillos de picking verticales (x = 1,4,7,10,13,16) separados
por bloques de estanterías de doble cara, con corredores libres arriba (y=10,11),
abajo (y=0,1) y a los lados (x=0, x=17). Una ZONA BLOQUEADA en el corredor inferior
parte el almacén en dos y obliga a A* a calcular un desvío realista.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Iterator

# Dimensiones del plano (ver data/catalogo_bodega.md)
WIDTH = 18
HEIGHT = 12

# Estanterías = bloques de obstáculos estructurales. Bloques de doble cara entre
# los pasillos de picking; ocupan las filas y = 2..9.
SHELF_COLUMNS = (2, 3, 5, 6, 8, 9, 11, 12, 14, 15)
SHELVES = set()
for cx in SHELF_COLUMNS:
    for cy in range(2, 10):  # y = 2..9
        SHELVES.add((cx, cy))

# Zona bloqueada (restricción operativa): tramo del corredor inferior en
# mantenimiento. Separa la mitad izquierda (P1-P3) de la derecha (P4-P6) por
# abajo, forzando el desvío por el corredor superior o los laterales.
BLOCKED = {(8, 0), (8, 1), (9, 0), (9, 1)}

# Puntos logísticos fijos
DEPOT = (0, 0)     # muelle de entrada / inicio
PACKING = (17, 0)  # zona de empaque / salida

# Ubicación de recogida de cada SKU (celda de pasillo adyacente a la estantería).
# 6 pasillos x 4 alturas (y = 3,5,7,9) = 24 productos.
PRODUCT_LOCATIONS = {
    # P1 (x=1) ELECTRO
    "A-1001": (1, 9), "A-1002": (1, 7), "A-1003": (1, 5), "A-1004": (1, 3),
    # P2 (x=4) ACCESO
    "B-2001": (4, 9), "B-2002": (4, 7), "B-2003": (4, 5), "B-2004": (4, 3),
    # P3 (x=7) FRIO
    "C-3001": (7, 9), "C-3002": (7, 7), "C-3003": (7, 5), "C-3004": (7, 3),
    # P4 (x=10) FRAGIL
    "D-4001": (10, 9), "D-4002": (10, 7), "D-4003": (10, 5), "D-4004": (10, 3),
    # P5 (x=13) HOGAR
    "E-5001": (13, 9), "E-5002": (13, 7), "E-5003": (13, 5), "E-5004": (13, 3),
    # P6 (x=16) OFICINA
    "F-6001": (16, 9), "F-6002": (16, 7), "F-6003": (16, 5), "F-6004": (16, 3),
}

# Pasillo (columna de picking) según la coordenada x. Ver el layout de arriba.
PASILLO_POR_X = {1: "P1", 4: "P2", 7: "P3", 10: "P4", 13: "P5", 16: "P6"}

Coord = tuple[int, int]


@dataclass
class Warehouse:
    """Grafo de la bodega como cuadrícula con obstáculos.

    `shelves`  -> muros estructurales (estanterías).
    `blocked`  -> restricciones operativas temporales (zonas bloqueadas). Se
                  pasan por separado para poder simular escenarios (abrir/cerrar
                  una zona) sin tocar la estructura del almacén.
    """
    width: int = WIDTH
    height: int = HEIGHT
    shelves: set[Coord] = field(default_factory=lambda: set(SHELVES))
    blocked: set[Coord] = field(default_factory=lambda: set(BLOCKED))

    def in_bounds(self, c: Coord) -> bool:
        x, y = c
        return 0 <= x < self.width and 0 <= y < self.height

    def passable(self, c: Coord) -> bool:
        return c not in self.shelves and c not in self.blocked

    def neighbors(self, c: Coord) -> Iterator[Coord]:
        """Sucesores válidos (4-conexo). Devuelve solo celdas transitables."""
        x, y = c
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nxt = (x + dx, y + dy)
            if self.in_bounds(nxt) and self.passable(nxt):
                yield nxt

    @staticmethod
    def cost(a: Coord, b: Coord) -> int:
        """Costo de moverse entre celdas adyacentes (uniforme = 1)."""
        return 1


def manhattan(a: Coord, b: Coord) -> int:
    """Heurística admisible para grid 4-conexo: distancia Manhattan.

    Es admisible porque nunca sobreestima: con movimientos de costo 1 en 4
    direcciones, el costo real mínimo entre a y b es exactamente |dx| + |dy|
    cuando no hay obstáculos, y mayor o igual cuando los hay (estanterías o
    zonas bloqueadas solo pueden alargar el camino). Por tanto h(n) <= h*(n)
    siempre. También es consistente (monótona).
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

"""
Modelo del espacio de estados de la bodega (Nivel 3 - Sistemas Inteligentes 1).

La bodega es una cuadrícula (grid) donde:
  - Las celdas transitables (pasillos) son estados.
  - Las estanterías son obstáculos (no transitables).
  - El movimiento es en 4 direcciones (arriba, abajo, izq, der) con costo 1.

Este módulo define el grafo implícito sobre el que operan los algoritmos de búsqueda.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Iterator

# Dimensiones del plano (ver data/catalogo_bodega.md)
WIDTH = 12
HEIGHT = 8

# Estanterías = bloques de obstáculos. Coinciden con la descripción del catálogo.
SHELVES = set()
for cx in (2, 3, 5, 6, 8, 9):
    for cy in range(1, 7):  # y = 1..6
        SHELVES.add((cx, cy))

# Puntos logísticos fijos
DEPOT = (0, 0)    # muelle de entrada / inicio
PACKING = (11, 0) # zona de empaque / salida

# Ubicación de recogida de cada SKU (celda de pasillo adyacente a la estantería)
PRODUCT_LOCATIONS = {
    "A-1001": (1, 5), "A-1002": (1, 3), "A-1003": (1, 1),   # P1
    "B-2001": (4, 6), "B-2002": (4, 4), "B-2003": (4, 2),   # P2
    "C-3001": (7, 6), "C-3002": (7, 4), "C-3003": (7, 2),   # P3
    "D-4001": (10, 6), "D-4002": (10, 4), "D-4003": (10, 2), # P4
}

Coord = tuple[int, int]


@dataclass
class Warehouse:
    """Grafo de la bodega como cuadrícula con obstáculos."""
    width: int = WIDTH
    height: int = HEIGHT
    shelves: set[Coord] = field(default_factory=lambda: set(SHELVES))

    def in_bounds(self, c: Coord) -> bool:
        x, y = c
        return 0 <= x < self.width and 0 <= y < self.height

    def passable(self, c: Coord) -> bool:
        return c not in self.shelves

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
    cuando no hay obstáculos, y mayor o igual cuando los hay. Por tanto
    h(n) <= h*(n) siempre. También es consistente (monótona).
    """
    return abs(a[0] - b[0]) + abs(a[1] - b[1])

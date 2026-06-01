"""Configuración de pytest: añade src/ al sys.path.

Los módulos de src/ se importan por nombre simple (p. ej. `from warehouse import ...`),
por lo que necesitamos que src/ esté en el path al ejecutar los tests.
"""
import os
import sys

SRC = os.path.join(os.path.dirname(__file__), "..", "src")
sys.path.insert(0, os.path.abspath(SRC))

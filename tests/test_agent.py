"""Tests de las funciones puras del agente (sin invocar el LLM).

Cubre los bugs:
  1. resolver_skus debe deduplicar preservando orden.
  2. planificar_ruta_impl debe reportar productos no reconocidos
     en pedidos parcialmente válidos.
"""
import json

from agent import resolver_skus, planificar_ruta_impl


# --------------------------------------------------------------------------
# Bug 1: resolver_skus debe deduplicar preservando el orden
# --------------------------------------------------------------------------
def test_resolver_skus_deduplica_preservando_orden():
    out = resolver_skus(["monitor", "monitor", "A-1003"])
    # "monitor" y "A-1003" son el mismo SKU (A-1003) -> un solo elemento.
    assert out == ["A-1003"]


def test_resolver_skus_deduplica_varios():
    out = resolver_skus(["copa", "leche", "copa", "monitor", "leche"])
    assert out == ["D-4001", "C-3002", "A-1003"]


def test_resolver_skus_ignora_invalidos():
    out = resolver_skus(["monitor", "xyzzy"])
    assert out == ["A-1003"]


# --------------------------------------------------------------------------
# Bug 2: planificar_ruta_impl debe reportar los no reconocidos
# --------------------------------------------------------------------------
def test_planificar_ruta_reporta_no_reconocidos():
    res = json.loads(planificar_ruta_impl(["monitor", "xyzzy", "leche"]))
    assert "no_reconocidos" in res
    assert res["no_reconocidos"] == ["xyzzy"]


def test_planificar_ruta_sin_invalidos_no_lista_falsos_positivos():
    res = json.loads(planificar_ruta_impl(["monitor", "leche"]))
    # No hay inválidos -> la lista debe estar vacía (o ausente).
    assert res.get("no_reconocidos", []) == []

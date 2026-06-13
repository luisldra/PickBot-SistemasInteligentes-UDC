"""Tests de las funciones puras del agente (sin invocar el LLM).

Cubre:
  1. resolver_skus deduplica preservando orden y es insensible a acentos/caja.
  2. planificar_ruta_impl reporta productos no reconocidos en pedidos
     parcialmente válidos.
  3. registrar_historial (CSV) y notificar_ruta (log): la réplica en código del
     historial y el correo del flujo N8n (Nivel 1).
"""
import csv
import json

from agent import (resolver_skus, planificar_ruta_impl, _norm,
                   registrar_historial, notificar_ruta)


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


# --------------------------------------------------------------------------
# Acentos: resolver_skus reconoce nombres sin tilde / en mayúsculas
# --------------------------------------------------------------------------
def test_resolver_skus_insensible_a_acentos_y_mayusculas():
    assert resolver_skus(["vajilla ceramica"]) == ["D-4003"]
    assert resolver_skus(["CAFÉ", "Sartén", "BOLIGRAFOS"]) == ["C-3001", "E-5003", "F-6004"]


def test_norm_quita_acentos_y_baja_caja():
    assert _norm("Vajilla Cerámica") == "vajilla ceramica"
    assert _norm("  CAFÉ ") == "cafe"


# --------------------------------------------------------------------------
# Historial (réplica en CSV de la hoja 'Historial' del Nivel 1)
# --------------------------------------------------------------------------
def test_registrar_historial_crea_encabezado_y_fila(tmp_path):
    csv_path = str(tmp_path / "historial.csv")
    registrar_historial("s1", "¿dónde está el monitor?", "En P1 (1,5).", csv_path)
    with open(csv_path, encoding="utf-8") as f:
        filas = list(csv.reader(f))
    assert filas[0] == ["fecha", "sesion", "pregunta", "respuesta"]
    assert filas[1][1:] == ["s1", "¿dónde está el monitor?", "En P1 (1,5)."]
    assert filas[1][0]  # la fecha no está vacía


def test_registrar_historial_anexa_sin_duplicar_encabezado(tmp_path):
    csv_path = str(tmp_path / "historial.csv")
    registrar_historial("s1", "p1", "r1", csv_path)
    registrar_historial("s1", "p2", "r2", csv_path)
    with open(csv_path, encoding="utf-8") as f:
        filas = list(csv.reader(f))
    # 1 encabezado + 2 filas, sin repetir encabezado.
    assert len(filas) == 3
    assert filas[0][0] == "fecha"
    assert filas[2][2:] == ["p2", "r2"]


def test_notificar_ruta_escribe_log(tmp_path):
    log_path = str(tmp_path / "notif.log")
    msg = notificar_ruta("orden=['A-1003'] costo=10 mejora=0.0%", log_path)
    assert "NOTIFICACIÓN" in msg
    with open(log_path, encoding="utf-8") as f:
        contenido = f.read()
    assert "orden=['A-1003']" in contenido

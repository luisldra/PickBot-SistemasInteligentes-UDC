"""
Micro-API para exponer el planificador de ruta A* (Nivel 3) como endpoint HTTP.
Permite que el flujo N8n (Nivel 1) y cualquier cliente invoquen la técnica SI1.

Ejecutar:  uvicorn api:app --port 8000   (desde la carpeta src/)
Endpoint:  POST /planificar_ruta  body: {"productos": ["monitor", "leche"]}
"""
from __future__ import annotations
from fastapi import FastAPI
from pydantic import BaseModel

from agent import planificar_ruta_impl
import json

app = FastAPI(title="PickBot - Planificador de Ruta (A*)")


class Pedido(BaseModel):
    # Aceptamos lista o string: si el LLM (n8n $fromAI) manda "monitor, leche"
    # como texto en vez de ["monitor","leche"], lo normalizamos en vez de fallar.
    productos: list[str] | str


def _normalizar(productos: list[str] | str) -> list[str]:
    if isinstance(productos, str):
        productos = productos.replace(";", ",").split(",")
    return [p.strip() for p in productos if str(p).strip()]


@app.get("/")
def health():
    return {"status": "ok", "servicio": "PickBot A* route planner"}


@app.post("/planificar_ruta")
def planificar_ruta(pedido: Pedido):
    return json.loads(planificar_ruta_impl(_normalizar(pedido.productos)))

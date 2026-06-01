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
    productos: list[str]


@app.get("/")
def health():
    return {"status": "ok", "servicio": "PickBot A* route planner"}


@app.post("/planificar_ruta")
def planificar_ruta(pedido: Pedido):
    return json.loads(planificar_ruta_impl(pedido.productos))

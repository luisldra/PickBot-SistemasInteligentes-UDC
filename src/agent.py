"""
Agente PickBot en LangChain (Nivel 2 + integración del Nivel 3).

Arquitectura:
  - LLM:               ChatOpenAI (modelo configurable, temperatura baja).
  - ChatPromptTemplate: system message + historial + entrada del usuario.
  - Tools:
        * buscar_producto -> RAG sobre data/catalogo_bodega.md (FAISS + embeddings).
        * planificar_ruta -> A* sobre el grid de la bodega (Nivel 3, src/search.py).
  - Agent:             create_tool_calling_agent + AgentExecutor (razonamiento ReAct).
  - Memoria:           historial de chat en memoria (equivalente al Postgres del N8n).

Requisitos: definir OPENAI_API_KEY en el entorno (o en un archivo .env).
La tool planificar_ruta funciona sin LLM (es Python puro), por lo que el Nivel 3
es demostrable aunque no haya clave de API.
"""
from __future__ import annotations
import os
import json

from search import route_pedido, astar
from warehouse import PRODUCT_LOCATIONS

CATALOGO = os.path.join(os.path.dirname(__file__), "..", "data", "catalogo_bodega.md")

# Mapa nombre->SKU para que el LLM pueda pasar nombres o SKUs indistintamente
NOMBRE_A_SKU = {
    "teclado": "A-1001", "teclado mecánico": "A-1001",
    "mouse": "A-1002", "mouse inalámbrico": "A-1002",
    "monitor": "A-1003", 'monitor 24"': "A-1003", "monitor 24": "A-1003",
    "cable hdmi": "B-2001", "hdmi": "B-2001",
    "adaptador usb-c": "B-2002", "usb-c": "B-2002",
    "hub usb": "B-2003", "hub": "B-2003",
    "café": "C-3001", "cafe": "C-3001", "café molido": "C-3001",
    "leche": "C-3002", "yogurt": "C-3003", "yogurt griego": "C-3003",
    "copa": "D-4001", "copa de vidrio": "D-4001",
    "bombilla": "D-4002", "bombilla led": "D-4002",
    "vajilla": "D-4003", "vajilla cerámica": "D-4003",
}


def resolver_skus(items: list[str]) -> list[str]:
    """Convierte una lista de nombres o SKUs a SKUs válidos.

    Deduplica preservando el orden de primera aparición: dos entradas que
    resuelven al mismo SKU (p. ej. "monitor" y "A-1003") cuentan una sola vez.
    """
    out = []
    for it in items:
        key = it.strip()
        if key.upper() in PRODUCT_LOCATIONS:
            out.append(key.upper())
        else:
            sku = NOMBRE_A_SKU.get(key.lower())
            if sku:
                out.append(sku)
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------------------
# TOOL 2 (Nivel 3): planificador de ruta con A*  -- no requiere LLM
# ---------------------------------------------------------------------------
def planificar_ruta_impl(items: list[str]) -> str:
    """Calcula la ruta óptima de picking (A*) para un pedido y la compara
    con la ruta naive (orden de entrada) para evidenciar la mejora."""
    from warehouse import Warehouse
    wh = Warehouse()
    skus = resolver_skus(items)
    # Productos del input que no se pudieron resolver a un SKU válido.
    reconocidos = set(skus)
    no_reconocidos = [it for it in items
                      if not _reconocido(it, reconocidos)]
    if not skus:
        return json.dumps({"error": "No se reconocieron productos válidos.",
                           "recibido": items}, ensure_ascii=False)
    opt = route_pedido(wh, skus, astar, "nearest")
    naive = route_pedido(wh, skus, astar, "input")
    mejora = (100 * (naive.total_cost - opt.total_cost) / naive.total_cost
              if naive.total_cost else 0.0)
    return json.dumps({
        "orden_optimo": opt.order,
        "costo_pasos": opt.total_cost,
        "nodos_explorados_astar": opt.total_nodes_expanded,
        "tiempo_ms": round(opt.total_ms, 3),
        "costo_naive": naive.total_cost,
        "mejora_vs_naive_pct": round(mejora, 1),
        "ubicaciones": {s: PRODUCT_LOCATIONS[s] for s in opt.order},
        "no_reconocidos": no_reconocidos,
    }, ensure_ascii=False)


def _reconocido(item: str, skus_resueltos: set[str]) -> bool:
    """Indica si un item del input se resolvió a alguno de los SKUs válidos."""
    key = item.strip()
    if key.upper() in skus_resueltos:
        return True
    return NOMBRE_A_SKU.get(key.lower()) in skus_resueltos


def build_agent(model: str = "gpt-4o-mini", temperature: float = 0.0):
    """Construye el AgentExecutor con RAG + planificador de ruta.

    Importa LangChain de forma perezosa para que el módulo se pueda usar
    (y testear la tool de ruta) sin tener LangChain/clave instalados.
    """
    from langchain_openai import ChatOpenAI, OpenAIEmbeddings
    from langchain_community.vectorstores import FAISS
    from langchain_community.document_loaders import TextLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langchain_core.tools import tool
    from langchain.agents import create_tool_calling_agent, AgentExecutor

    # ----- RAG: indexar el catálogo -----
    docs = TextLoader(CATALOGO, encoding="utf-8").load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    chunks = splitter.split_documents(docs)
    vs = FAISS.from_documents(chunks, OpenAIEmbeddings())
    retriever = vs.as_retriever(search_kwargs={"k": 4})

    @tool
    def buscar_producto(consulta: str) -> str:
        """Busca información del catálogo y manual de la bodega: ubicación de
        productos, categorías, políticas, horarios y procedimientos."""
        hits = retriever.invoke(consulta)
        return "\n---\n".join(d.page_content for d in hits)

    @tool
    def planificar_ruta(productos: list[str]) -> str:
        """Calcula la ruta ÓPTIMA de picking (algoritmo A*) para recoger una
        lista de productos (por nombre o SKU) desde el muelle hasta empaque.
        Devuelve el orden óptimo, el costo en pasos, métricas de A* y la mejora
        porcentual frente a la ruta sin optimizar."""
        return planificar_ruta_impl(productos)

    llm = ChatOpenAI(model=model, temperature=temperature)
    prompt = ChatPromptTemplate.from_messages([
        ("system",
         "Eres PickBot, asistente de una bodega de logística. Respondes en español, "
         "con precisión y de forma breve. Usa la herramienta 'buscar_producto' para "
         "consultas sobre ubicaciones, categorías, políticas u horarios. Usa "
         "'planificar_ruta' cuando el usuario pida armar un pedido o la ruta de picking "
         "de varios productos. Razona paso a paso qué herramienta necesitas antes de "
         "responder. Cita siempre el orden óptimo y la mejora cuando planifiques una ruta."),
        MessagesPlaceholder("chat_history", optional=True),
        ("human", "{input}"),
        MessagesPlaceholder("agent_scratchpad"),
    ])

    agent = create_tool_calling_agent(llm, [buscar_producto, planificar_ruta], prompt)
    return AgentExecutor(agent=agent,
                         tools=[buscar_producto, planificar_ruta],
                         verbose=True, handle_parsing_errors=True)


if __name__ == "__main__":
    # Demo sin LLM: la tool del Nivel 3 funciona sola.
    print("Demo planificar_ruta (sin LLM):")
    print(planificar_ruta_impl(["monitor", "copa de vidrio", "leche", "adaptador usb-c"]))

    if os.getenv("OPENAI_API_KEY"):
        print("\nDemo agente completo (con LLM):")
        ex = build_agent()
        chat_history = []
        for q in ["¿Dónde está el monitor 24 pulgadas?",
                  "Arma un pedido con un monitor, una copa de vidrio y leche, dame la ruta"]:
            print(f"\n>>> {q}")
            r = ex.invoke({"input": q, "chat_history": chat_history})
            print(r["output"])
    else:
        print("\n(Define OPENAI_API_KEY para probar el agente completo con LLM.)")

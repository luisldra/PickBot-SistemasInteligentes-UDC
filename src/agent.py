"""
Agente PickBot en LangChain (Nivel 2 + integración del Nivel 3).

Replica el flujo del Nivel 1 (N8n) en código, con el mismo proveedor (Google
Gemini):
  - LLM:               ChatGoogleGenerativeAI (Gemini, temperatura baja).
  - Embeddings:        GoogleGenerativeAIEmbeddings (para el RAG).
  - Agente:            create_agent (LangChain 1.x / LangGraph), razonamiento ReAct.
  - Tools:
        * buscar_producto -> RAG sobre data/catalogo_bodega.md (FAISS + embeddings).
        * planificar_ruta -> A* sobre el grid de la bodega (Nivel 3, src/search.py).
  - Memoria:           historial de chat en memoria (equivalente al buffer del N8n).
  - Historial:         cada interacción se registra en data/historial.csv
                       (equivalente a la hoja 'Historial' de Google Sheets).
  - Notificación:      al planificar una ruta se emite una notificación
                       (equivalente al correo Gmail del N8n). Aquí, por ser
                       reproducible y sin credenciales, se imprime y se anexa a
                       data/notificaciones.log.

Requisitos: definir GOOGLE_API_KEY en el entorno (o en un archivo .env).
La tool planificar_ruta funciona sin LLM (es Python puro), por lo que el Nivel 3
es demostrable aunque no haya clave de API.
"""
from __future__ import annotations
import os
import csv
import json
import unicodedata
from datetime import datetime

from search import route_pedido, astar
from warehouse import PRODUCT_LOCATIONS, PASILLO_POR_X

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
CATALOGO = os.path.join(DATA_DIR, "catalogo_bodega.md")
HISTORIAL_CSV = os.path.join(DATA_DIR, "historial.csv")
NOTIF_LOG = os.path.join(DATA_DIR, "notificaciones.log")

# Mapa nombre->SKU para que el LLM pueda pasar nombres o SKUs indistintamente
NOMBRE_A_SKU = {
    # P1 ELECTRO
    "teclado": "A-1001", "teclado mecánico": "A-1001",
    "mouse": "A-1002", "mouse inalámbrico": "A-1002",
    "monitor": "A-1003", 'monitor 24"': "A-1003", "monitor 24": "A-1003",
    "webcam": "A-1004", "webcam hd": "A-1004", "cámara web": "A-1004",
    # P2 ACCESO
    "cable hdmi": "B-2001", "hdmi": "B-2001",
    "adaptador usb-c": "B-2002", "usb-c": "B-2002",
    "hub usb": "B-2003", "hub": "B-2003",
    "cargador": "B-2004", "cargador 65w": "B-2004",
    # P3 FRIO
    "café": "C-3001", "cafe": "C-3001", "café molido": "C-3001",
    "leche": "C-3002", "yogurt": "C-3003", "yogurt griego": "C-3003",
    "mantequilla": "C-3004",
    # P4 FRAGIL
    "copa": "D-4001", "copa de vidrio": "D-4001",
    "bombilla": "D-4002", "bombilla led": "D-4002",
    "vajilla": "D-4003", "vajilla cerámica": "D-4003",
    "espejo": "D-4004", "espejo decorativo": "D-4004",
    # P5 HOGAR
    "toallas": "E-5001", "toalla": "E-5001",
    "detergente": "E-5002",
    "sartén": "E-5003", "sarten": "E-5003",
    "almohada": "E-5004",
    # P6 OFICINA
    "papel": "F-6001", "resma": "F-6001", "resma de papel": "F-6001",
    "grapadora": "F-6002",
    "carpeta": "F-6003", "archivador": "F-6003",
    "bolígrafos": "F-6004", "boligrafos": "F-6004", "lapiceros": "F-6004",
}

SYSTEM_MSG = (
    "Eres PickBot, asistente de una bodega de logística. Respondes en español, "
    "breve y preciso.\n\n"
    "Herramientas:\n"
    "- 'buscar_producto': RAG sobre el catálogo y manual. Úsala para ubicaciones, "
    "categorías, stock, políticas u horarios.\n"
    "- 'planificar_ruta': calcula la ruta ÓPTIMA de picking (A*) para una lista de "
    "productos. Úsala cuando el usuario pida armar un pedido o la ruta de varios "
    "productos.\n\n"
    "Razona qué herramienta necesitas antes de responder.\n\n"
    "REGLAS ESTRICTAS al reportar una ruta:\n"
    "1. Usa SOLO los valores que devuelve 'planificar_ruta' (orden_optimo, "
    "costo_pasos y mejora_vs_naive_pct). NUNCA inventes, estimes ni redondees "
    "números que la herramienta no haya devuelto.\n"
    "2. Reporta la mejora con el valor EXACTO de mejora_vs_naive_pct. Si es 0, di "
    "que la ruta solicitada ya estaba en orden óptimo (0%).\n"
    "2b. Para nombrar cada producto usa el campo 'nombre' de 'orden_detallado'; "
    "NO adivines el nombre a partir del SKU.\n"
    "3. El orden lo decide la herramienta por distancia (A* + vecino más cercano). "
    "No afirmes que reordenaste por frágil/frío salvo que el orden devuelto lo "
    "refleje realmente.\n"
    "4. Si la herramienta devuelve 'no_reconocidos', menciona esos productos como "
    "no encontrados."
)


def _norm(s: str) -> str:
    """Normaliza para comparar sin distinguir mayúsculas ni acentos.

    "Vajilla Cerámica", "vajilla ceramica" y "VAJILLA CERAMICA" se vuelven
    todas "vajilla ceramica", para que el usuario (o el LLM) pueda escribir
    los nombres sin tildes.
    """
    s = unicodedata.normalize("NFKD", s.strip().lower())
    return "".join(c for c in s if not unicodedata.combining(c))


# Índice normalizado (sin acentos) del mapa nombre->SKU, calculado una vez.
_NOMBRE_NORM = {_norm(k): v for k, v in NOMBRE_A_SKU.items()}

# Nombre canónico de cada SKU (coincide con el catálogo). Se incluye en la salida
# del planificador para que el LLM no invente la correspondencia SKU<->nombre.
SKU_A_NOMBRE = {
    "A-1001": "Teclado mecánico", "A-1002": "Mouse inalámbrico",
    "A-1003": 'Monitor 24"', "A-1004": "Webcam HD",
    "B-2001": "Cable HDMI 2m", "B-2002": "Adaptador USB-C",
    "B-2003": "Hub USB 4 puertos", "B-2004": "Cargador 65W",
    "C-3001": "Café molido 1kg", "C-3002": "Leche larga vida",
    "C-3003": "Yogurt griego", "C-3004": "Mantequilla 250g",
    "D-4001": "Copa de vidrio (set)", "D-4002": "Bombilla LED",
    "D-4003": "Vajilla cerámica", "D-4004": "Espejo decorativo",
    "E-5001": "Toallas (set)", "E-5002": "Detergente 3L",
    "E-5003": "Sartén antiadherente", "E-5004": "Almohada viscoelástica",
    "F-6001": "Resma de papel A4", "F-6002": "Grapadora metálica",
    "F-6003": "Carpeta archivador", "F-6004": "Bolígrafos (caja x50)",
}


def _texto_respuesta(content) -> str:
    """Normaliza la salida del LLM a texto plano.

    Gemini (vía LangChain) puede devolver el contenido como una lista de bloques
    [{'type':'text','text':...}, ...] en vez de un string; aquí lo aplanamos.
    """
    if isinstance(content, list):
        partes = [p.get("text", "") if isinstance(p, dict) else str(p)
                  for p in content]
        return "".join(partes).strip()
    return content or ""


def resolver_skus(items: list[str]) -> list[str]:
    """Convierte una lista de nombres o SKUs a SKUs válidos.

    Deduplica preservando el orden de primera aparición: dos entradas que
    resuelven al mismo SKU (p. ej. "monitor" y "A-1003") cuentan una sola vez.
    El nombre se reconoce sin distinguir mayúsculas ni acentos.
    """
    out = []
    for it in items:
        key = it.strip()
        if key.upper() in PRODUCT_LOCATIONS:
            out.append(key.upper())
        else:
            sku = _NOMBRE_NORM.get(_norm(key))
            if sku:
                out.append(sku)
    return list(dict.fromkeys(out))


# ---------------------------------------------------------------------------
# Historial y notificación (réplica en código de la hoja 'Historial' y el
# correo del flujo N8n del Nivel 1).
# ---------------------------------------------------------------------------
def registrar_historial(sesion: str, pregunta: str, respuesta: str,
                        csv_path: str = HISTORIAL_CSV) -> str:
    """Anexa una fila (fecha, sesion, pregunta, respuesta) a un CSV.

    Equivale al nodo 'Registrar Historial (Sheets)' del Nivel 1. Crea el archivo
    con encabezados si no existe.
    """
    nuevo = not os.path.exists(csv_path)
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nuevo:
            w.writerow(["fecha", "sesion", "pregunta", "respuesta"])
        w.writerow([datetime.now().isoformat(timespec="seconds"),
                    sesion, pregunta, respuesta])
    return csv_path


def notificar_ruta(resumen: str, log_path: str = NOTIF_LOG) -> str:
    """Emite la notificación de 'ruta planificada' (réplica del correo Gmail).

    Por ser reproducible y no requerir credenciales, imprime el aviso y lo anexa
    a un log. En producción aquí iría el envío real (SMTP/Gmail).
    """
    msg = f"[NOTIFICACIÓN] Nueva ruta de picking lista — {resumen}"
    print(msg)
    try:
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"{datetime.now().isoformat(timespec='seconds')}  {resumen}\n")
    except OSError:
        pass
    return msg


# ---------------------------------------------------------------------------
# TOOL (Nivel 3): planificador de ruta con A*  -- no requiere LLM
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
        "orden_detallado": [
            {"sku": s, "nombre": SKU_A_NOMBRE.get(s, s),
             "pasillo": PASILLO_POR_X.get(PRODUCT_LOCATIONS[s][0], "?"),
             "ubicacion": list(PRODUCT_LOCATIONS[s])}
            for s in opt.order
        ],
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
    return _NOMBRE_NORM.get(_norm(key)) in skus_resueltos


def build_agent(model: str = "gemini-flash-lite-latest", temperature: float = 0.0):
    """Construye el agente (LangGraph) con RAG + planificador de ruta (Gemini).

    Usa la API de LangChain 1.x: `create_agent` devuelve un grafo que razona y
    llama herramientas en bucle (ReAct). Importa LangChain de forma perezosa para
    que el módulo se pueda usar (y testear las funciones puras) sin tener
    LangChain/clave instalados.
    """
    from langchain_google_genai import (ChatGoogleGenerativeAI,
                                        GoogleGenerativeAIEmbeddings)
    from langchain_community.vectorstores import FAISS
    from langchain_community.document_loaders import TextLoader
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    from langchain_core.tools import tool
    from langchain.agents import create_agent

    # ----- RAG: indexar el catálogo con embeddings de Gemini -----
    docs = TextLoader(CATALOGO, encoding="utf-8").load()
    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    chunks = splitter.split_documents(docs)
    embeddings = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")
    vs = FAISS.from_documents(chunks, embeddings)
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
        salida = planificar_ruta_impl(productos)
        datos = json.loads(salida)
        # Notifica SOLO cuando hubo una ruta válida (equivale al correo del N8n).
        if datos.get("orden_optimo"):
            notificar_ruta(
                f"orden={datos['orden_optimo']} costo={datos['costo_pasos']} "
                f"mejora={datos['mejora_vs_naive_pct']}%")
        return salida

    llm = ChatGoogleGenerativeAI(model=model, temperature=temperature)
    return create_agent(llm, [buscar_producto, planificar_ruta],
                        system_prompt=SYSTEM_MSG)


def chat(executor, mensaje: str, session_id: str = "local",
         chat_history: list | None = None) -> str:
    """Invoca al agente, registra la interacción en el historial y mantiene la
    memoria de la conversación. Devuelve el texto de la respuesta.

    Es el equivalente en código al recorrido del Nivel 1:
    entrada -> agente -> registrar historial -> responder.
    """
    from langchain_core.messages import HumanMessage, AIMessage
    historial_chat = chat_history if chat_history is not None else []
    # create_agent (LangGraph) se invoca con la lista de mensajes; la respuesta
    # final es el último mensaje del agente.
    resultado = executor.invoke(
        {"messages": historial_chat + [HumanMessage(content=mensaje)]})
    salida = _texto_respuesta(resultado["messages"][-1].content)
    registrar_historial(session_id, mensaje, salida)
    historial_chat.extend([HumanMessage(content=mensaje),
                           AIMessage(content=salida)])
    return salida


if __name__ == "__main__":
    # Demo sin LLM: la tool del Nivel 3 funciona sola.
    print("Demo planificar_ruta (sin LLM):")
    print(planificar_ruta_impl(["monitor", "vajilla ceramica", "leche", "hub usb"]))

    if os.getenv("GOOGLE_API_KEY"):
        print("\nDemo agente completo (Gemini):")
        ex = build_agent()
        chat_history: list = []
        for q in ["¿Dónde está el monitor 24 pulgadas y qué horario hay para picking?",
                  "Arma un pedido con monitor, vajilla ceramica, hub usb y yogurt, dame la ruta"]:
            print(f"\n>>> {q}")
            print(chat(ex, q, session_id="demo", chat_history=chat_history))
        print(f"\nHistorial guardado en: {os.path.abspath(HISTORIAL_CSV)}")
    else:
        print("\n(Define GOOGLE_API_KEY para probar el agente completo con Gemini.)")

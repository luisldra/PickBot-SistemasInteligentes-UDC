# Datos — Base de conocimiento de PickBot

Esta carpeta contiene la **base de conocimiento** del asistente: el archivo
[`catalogo_bodega.md`](catalogo_bodega.md). Es el documento que alimenta el **RAG** en los
Niveles 1 y 2, y la fuente de verdad de las ubicaciones que usa el algoritmo A\* del
Nivel 3.

> Ver también: [Nivel 1 (N8n)](../workflow/README.md) · [Niveles 2/3 (notebook)](../notebook/README.md).

---

## 1. Qué contiene `catalogo_bodega.md`

Es un manual + catálogo de la bodega central, escrito en Markdown, con cinco secciones:

1. **Plano de la bodega:** cuadrícula de **12 columnas × 8 filas** con coordenadas `(x, y)`,
   origen `(0,0)` abajo a la izquierda. Define el **DEPOT** (muelle de entrada, `(0,0)`), el
   **PACKING** (zona de empaque, `(11,0)`) y las estanterías (obstáculos) en
   `x = 2,3 / 5,6 / 8,9` entre `y = 1..6`.
2. **Políticas de operación:** horario de picking (6:00–22:00), prioridad de pedidos
   urgentes, manejo de frágiles y refrigerados, capacidad del carro y reabastecimiento.
3. **Catálogo de productos:** tabla de **12 SKUs** con nombre, categoría
   (ELECTRO / ACCESO / FRIO / FRAGIL), **ubicación `(x,y)`**, pasillo (P1–P4), stock, stock
   mínimo y peso.
4. **Procedimiento de picking:** los pasos del operario (recibir pedido → validar →
   calcular ruta óptima → recorrer → empacar).
5. **Preguntas frecuentes:** ejemplos pensados para que el RAG recupere respuestas directas.

---

## 2. Cómo lo usa el RAG

El **mismo archivo** sirve a los dos niveles conversacionales:

### Nivel 1 — N8n (Supabase Vector Store)
El flujo de N8n indexa el catálogo en un **Supabase Vector Store** y lo expone al agente
como la herramienta RAG `Catalogo_Bodega` (modo `retrieve-as-tool`, `topK: 4`), con
embeddings de OpenAI. El agente lo consulta para responder sobre ubicaciones, categorías,
políticas y horarios. Detalles en [`workflow/README.md`](../workflow/README.md).

### Nivel 2 — LangChain (FAISS)
En [`src/agent.py`](../src/agent.py), `build_agent()` carga este archivo con `TextLoader`, lo
trocea con `RecursiveCharacterTextSplitter` (`chunk_size=500`, `chunk_overlap=80`) y construye
un índice **FAISS** con `OpenAIEmbeddings`. El `retriever` (k=4) alimenta la Tool
`buscar_producto`. Detalles en [`notebook/README.md`](../notebook/README.md).

En ambos casos la idea es la misma: el agente recupera fragmentos relevantes del catálogo y
responde con base en ellos (RAG).

---

## 3. Coherencia con el código del Nivel 3

Las **ubicaciones del catálogo coinciden exactamente** con las constantes de
[`src/warehouse.py`](../src/warehouse.py). Esto es lo que mantiene consistente el caso de uso
entre los tres niveles:

| Concepto en el catálogo | Constante en `warehouse.py` |
|---|---|
| Cuadrícula 12×8 | `WIDTH = 12`, `HEIGHT = 8` |
| Estanterías en `x = 2,3 / 5,6 / 8,9`, `y = 1..6` | `SHELVES` |
| DEPOT `(0,0)` | `DEPOT = (0, 0)` |
| PACKING `(11,0)` | `PACKING = (11, 0)` |
| Ubicación `(x,y)` de cada SKU (tabla §3) | `PRODUCT_LOCATIONS` |

Por ejemplo, el Monitor 24" (`A-1003`) está en `(1,1)` tanto en la tabla del catálogo como en
`PRODUCT_LOCATIONS`; la Vajilla cerámica (`D-4003`) en `(10,2)`, etc. Si modificas una
ubicación en el catálogo, actualiza también `PRODUCT_LOCATIONS` (y viceversa) para no romper
la coherencia que evalúa la rúbrica.

> El mapa de nombres coloquiales a SKU (p. ej. "monitor" → `A-1003`) vive en `NOMBRE_A_SKU`
> dentro de [`src/agent.py`](../src/agent.py), para que el usuario pueda pedir productos por
> nombre y el planificador los resuelva a la ubicación correcta.

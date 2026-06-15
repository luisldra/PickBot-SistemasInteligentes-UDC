# Datos — Base de conocimiento de PickBot

Esta carpeta contiene la **base de conocimiento** del asistente: el archivo
[`catalogo_bodega.md`](catalogo_bodega.md). Alimenta el **RAG (FAISS)** del Nivel 2 y es la
fuente de verdad de las ubicaciones que usa el algoritmo A\* de rutas. En el **Nivel 1**
el catálogo se gestiona como **hoja de Google Sheets** (ver
[`workflow/catalogo_seed.csv`](../workflow/catalogo_seed.csv)).

> Ver también: [Nivel 1 (N8n)](../workflow/README.md) · [Nivel 2 (notebook)](../notebook/README.md).

---

## 1. Qué contiene `catalogo_bodega.md`

Es un manual + catálogo de la bodega central, escrito en Markdown, con cinco secciones:

1. **Plano de la bodega:** cuadrícula de **18 columnas × 12 filas** con coordenadas `(x, y)`,
   origen `(0,0)` abajo a la izquierda. Define el **DEPOT** (muelle de entrada, `(0,0)`), el
   **PACKING** (zona de empaque, `(17,0)`), las estanterías (obstáculos) en
   `x = 2,3 / 5,6 / 8,9 / 11,12 / 14,15` entre `y = 2..9`, y una **zona bloqueada**
   (mantenimiento) en `(8,0),(8,1),(9,0),(9,1)`.
2. **Políticas de operación:** horario de picking (6:00–22:00), prioridad de pedidos
   urgentes, manejo de frágiles y refrigerados, capacidad del carro, reabastecimiento y
   zonas bloqueadas.
3. **Catálogo de productos:** tabla de **24 SKUs** con nombre, categoría
   (ELECTRO / ACCESO / FRIO / FRAGIL / HOGAR / OFICINA), **ubicación `(x,y)`**, pasillo
   (P1–P6), stock, stock mínimo y peso.
4. **Procedimiento de picking:** los pasos del operario (recibir pedido → validar →
   calcular ruta óptima → recorrer → empacar).
5. **Preguntas frecuentes:** ejemplos pensados para que el RAG recupere respuestas directas.

---

## 2. Cómo accede cada nivel al catálogo

### Nivel 1 — N8n (Google Sheets, lookup estructurado)
El flujo de N8n **no usa RAG**: el catálogo vive en una **hoja de Google Sheets** y el agente
la consulta con la herramienta `Consultar_Catalogo` (lectura de filas). Es una decisión
deliberada: para una **tabla estructurada** de 24 filas, un *lookup* determinista es más
exacto que la recuperación semántica por embeddings (pensada para texto libre); además la hoja
es editable por cualquiera y hace de inventario. Las políticas (texto corto) van en el *system
message*. Detalles y justificación en [`workflow/README.md`](../workflow/README.md).

### Nivel 2 — LangChain (FAISS, RAG semántico)
En [`src/agent.py`](../src/agent.py), `build_agent()` carga este archivo con `TextLoader`, lo
trocea con `RecursiveCharacterTextSplitter` (`chunk_size=500`, `chunk_overlap=80`) y construye
un índice **FAISS** con `GoogleGenerativeAIEmbeddings` (Gemini). El `retriever` (k=4) alimenta la Tool
`buscar_producto`. Aquí el RAG **sí** aporta: demuestra la técnica de recuperación semántica
sobre el manual completo. Detalles en [`notebook/README.md`](../notebook/README.md).

---

## 3. Coherencia con el código de planificación de rutas

Las **ubicaciones del catálogo coinciden exactamente** con las constantes de
[`src/warehouse.py`](../src/warehouse.py). Esto es lo que mantiene consistente el caso de uso
entre los niveles:

| Concepto en el catálogo | Constante en `warehouse.py` |
|---|---|
| Cuadrícula 18×12 | `WIDTH = 18`, `HEIGHT = 12` |
| Estanterías en `x = 2,3 / 5,6 / 8,9 / 11,12 / 14,15`, `y = 2..9` | `SHELVES` |
| Zona bloqueada `(8,0),(8,1),(9,0),(9,1)` | `BLOCKED` |
| DEPOT `(0,0)` | `DEPOT = (0, 0)` |
| PACKING `(17,0)` | `PACKING = (17, 0)` |
| Ubicación `(x,y)` de cada SKU (tabla §3) | `PRODUCT_LOCATIONS` |

Por ejemplo, el Monitor 24" (`A-1003`) está en `(1,5)` tanto en la tabla del catálogo como en
`PRODUCT_LOCATIONS`; la Vajilla cerámica (`D-4003`) en `(10,5)`, etc. Si modificas una
ubicación en el catálogo, actualiza también `PRODUCT_LOCATIONS` (y viceversa) para no romper
la coherencia que evalúa la rúbrica.

> El mapa de nombres coloquiales a SKU (p. ej. "monitor" → `A-1003`) vive en `NOMBRE_A_SKU`
> dentro de [`src/agent.py`](../src/agent.py), para que el usuario pueda pedir productos por
> nombre y el planificador los resuelva a la ubicación correcta.

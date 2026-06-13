# Contenido para la plantilla PPTX (12 diapositivas)

> Copia cada bloque en el campo correspondiente de la plantilla oficial.
> Reemplaza los `<...>` con tus datos reales. Ningún placeholder gris debe quedar.

---

## Diapositiva 1 — Portada
- **Título:** PickBot — Asistente inteligente de picking en bodega
- **Integrantes:** <Nombre Apellido — correo> · <Nombre Apellido — correo>
- **Docente:** Luis Fernando Castillo O. / Jorge Alberto Jaramillo G.
- **Asignatura:** Sistemas Inteligentes 1 — Ing. de Sistemas y Computación
- **Período:** Junio 2026
- Niveles abordados: **1 (N8n) + 2 (LangChain) + 3 (A\*) → meta 5.0**

---

## Diapositiva 2 — Justificación
**🎯 Problema identificado**
En una bodega, los operarios pierden tiempo (1) consultando dónde está cada producto y
qué políticas aplican (frágil, refrigerado, horarios) y (2) recorriendo rutas no óptimas
al armar pedidos. Esto eleva el tiempo de picking y los errores.

**💡 Propuesta de solución**
PickBot combina **automatización + IA conversacional (RAG)** para responder al instante
sobre el catálogo y las políticas, y **búsqueda informada (A\*)** para calcular la ruta de
recolección más corta. N8n da el prototipo visual; LangChain lo lleva a código controlable.

**🏫 Relevancia académica**
Aplica competencias de SI1: agentes, RAG, razonamiento (ReAct), y **búsqueda informada con
heurística admisible**, evaluada con métricas cuantitativas estándar.

---

## Diapositiva 3 — Introducción
- **Contexto:** logística de bodega; reducir tiempo y errores de picking.
- **Objetivo general:** construir un asistente que responda consultas y optimice rutas.
- **Objetivos específicos:** (1) flujo RAG en N8n; (2) reimplementación en LangChain con
  Tools; (3) integrar A\* y medir su mejora.
- **Arquitectura general:** Usuario → AI Agent (RAG + memoria) → Tool `planificar_ruta` (A\*).
  *(Insertar diagrama del README.)*

---

## Diapositiva 4 — N8n: Descripción del Pipeline  *(Nivel 1 ≤ 3.5)*
- **1) Trigger:** `Webhook` (POST `{sessionId, message}`), consumido por la página web.
- **2) Procesamiento:** `AI Agent` con `Google Gemini Chat Model` (gemini-flash-lite, temp=0),
  `Simple Memory` (ventana por sesión) y dos herramientas: `Consultar_Catalogo`
  (Google Sheets, lookup del inventario) y `Planificar_Ruta` (HTTP → A\*).
- **3) Registro:** nodo `Google Sheets` (append) escribe cada interacción en la hoja
  `Historial`.
- **4) Salida:** `Respond to Webhook` devuelve `{respuesta}` a la web.
- **5) Notificación:** filtro `Check Route Planned` → `Send Pickup Notification` (Gmail);
  envía un correo al operario **solo cuando se planificó una ruta**.
- **Captura:** *(insertar screenshot del flujo completo, la hoja Historial y el correo)*.
- **Métricas generales:** nodos = 10 · trigger = Webhook ·
  tiempo medio ≈ `<X>` s · tasa de éxito en pruebas = `<X>` %.

---

## Diapositiva 5 — N8n: Paso a Paso  *(Nivel 1 ≤ 3.5)*
1. **Crear la hoja de Google Sheets** (pestañas `Catalogo` con `catalogo_seed.csv` e
   `Historial`).
2. **Importar el workflow** y conectar credenciales de **Gemini**, **Google Sheets** (ID) y
   **Gmail**.
3. **Configurar el `Webhook`** y conectar el `AI Agent`.
4. **Nodos de procesamiento:** enlazar `Google Gemini Chat Model`, `Simple Memory`,
   `Consultar_Catalogo` (Sheets) y `Planificar_Ruta` (HTTP).
5. **Registro y salida:** `Google Sheets` (append a `Historial`) → `Respond to Webhook`.
6. **Notificación:** `Check Route Planned` (filtro) → `Send Pickup Notification` (Gmail), solo
   cuando hay ruta.
7. **Activar** el workflow, abrir la **web** (`docs/`) y probar con preguntas reales.
*(Adjuntar captura por paso.)*

---

## Diapositiva 6 — N8n: Video + JSON  *(Nivel 1 ≤ 3.5)*
- **Video (3–8 min, narrado):** `<enlace YouTube / Drive>`
- **JSON exportado:** ver `workflow/pickbot_n8n.json` en el repositorio (también pegar el
  bloque JSON aquí). Exportado desde N8n → ⋮ → Download.

---

## Diapositiva 7 — LangChain: Arquitectura y Componentes  *(Nivel 2 ≤ 4.5)*
- **LLM:** `ChatGoogleGenerativeAI(model="gemini-flash-lite-latest", temperature=0)` (Gemini,
  mismo proveedor que el Nivel 1).
- **System prompt** (rol PickBot) con reglas estrictas para citar la mejora EXACTA.
- **Tools:** `buscar_producto` (RAG/retriever FAISS con embeddings Gemini) y `planificar_ruta` (A\*).
- **Agent:** `create_agent` (LangChain 1.x / LangGraph, razonamiento ReAct).
- **Réplica del Nivel 1:** historial en `data/historial.csv` + notificación al planificar ruta.
- *(Insertar fragmento de `build_agent()` de `src/agent.py`.)*

---

## Diapositiva 8 — LangChain: Código, CoT y RAG  *(Nivel 2 ≤ 4.5)*
- **Fragmento de código:** definición de las Tools y de `create_agent` (`src/agent.py`).
- **Cadena de pensamiento:** ReAct — con `verbose=True` se ve cómo el agente decide
  qué Tool invocar (ej. detecta "ruta de pedido" → llama `planificar_ruta`).
- **Persistencia / RAG:** vector store **FAISS** sobre `data/catalogo_bodega.md`
  (chunk 500, overlap 80), retriever k=4. Memoria de chat en el historial.

---

## Diapositiva 9 — LangChain: Video  *(Nivel 2 ≤ 4.5)*
- **Video (4–10 min):** `<enlace>` — demostrar el agente respondiendo una consulta de
  catálogo y luego planificando una ruta, narrando cada componente.

---

## Diapositiva 10 — Técnica SI1: Diseño (A\*)  *(Nivel 3 = 5.0)*
- **Selección justificada:** la ruta de picking es un problema de **camino de costo mínimo
  en un grafo**; A\* es óptimo y eficiente con una heurística admisible → ideal frente a
  búsqueda ciega.
- **Espacio de estados:** cuadrícula 18×12 (6 pasillos, 24 productos); estados = celdas de
  pasillo; estanterías y **zonas bloqueadas** (mantenimiento) = obstáculos; sucesores
  4-conexos con costo 1.
- **Heurística h(n):** distancia **Manhattan** al objetivo. Admisible (nunca sobreestima en
  grid 4-conexo) y consistente → A\* óptimo.
- **Condición de meta:** llegar a la ubicación del producto / a PACKING.
- **Algoritmo:** A\* con `f(n)=g(n)+h(n)`. Para pedidos multi-parada: orden por vecino más
  cercano + A\* por tramo.

---

## Diapositiva 11 — Técnica SI1: Resultados y Análisis  *(Nivel 3 = 5.0)*

**Métrica 1 — A\* (informada) vs BFS (ciega):** *(salida real de `benchmark.py`)*

| Tramo | Costo | Nodos A* | Nodos BFS | Reducción |
|---|---|---|---|---|
| DEPOT→A-1003 | 6 | 12 | 22 | 45% |
| DEPOT→C-3001 | 16 | 48 | 59 | 19% |
| DEPOT→F-6001 | 27 | 68 | 93 | 27% |
| DEPOT→PACKING (cruza zona bloqueada) | 37 | 114 | 132 | 14% |
| A-1003→D-4001 | 15 | 24 | 71 | 66% |
| B-2002→PACKING | 26 | 92 | 132 | 30% |

→ **Reducción media de nodos explorados: ~33 %** con el **mismo costo óptimo**.

**Métrica 2 — Ruta optimizada vs naive** (pedido de 5 productos):

| Estrategia | Costo (pasos) | Nodos A* |
|---|---|---|
| Naive (Nivel 2) | 73 | 158 |
| A\* + nearest (Nivel 3) | 53 | 85 |

→ **Mejora de distancia ≈ 27.4 %** frente al Nivel 2.

- **Visualización:** insertar `assets/ruta_pedido.png` y `assets/astar_vs_bfs.png`.
- **Análisis crítico:** A\* se integra como Tool del agente; el LLM traduce lenguaje natural
  a una lista de SKUs y A\* devuelve la ruta. Limitación: el orden multi-parada usa una
  heurística greedy (nearest), no óptima globalmente (TSP).
- **Mejora futura:** resolver el orden de paradas con una **metaheurística** (AG/PSO) o
  A\* multiobjetivo (distancia + reglas de frágiles/refrigerados) → apuntaría a ★★★★.

---

## Diapositiva 12 — Conclusiones
- **Nivel 1:** el flujo N8n resuelve el caso con RAG en minutos (prototipo visual).
- **Nivel 2:** LangChain replica y **supera** el caso añadiendo la Tool de ruta y control fino.
- **Nivel 3:** A\* reduce ~33 % los nodos vs BFS y ~27 % la distancia vs la ruta naive.
- **Aprendizajes:** integración LLM ↔ algoritmo clásico; importancia de heurísticas admisibles.
- **Trabajo futuro:** metaheurística para el TSP completo; despliegue de la API; dataset real.

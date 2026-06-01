# Niveles 2 y 3 — Notebook PickBot

Esta carpeta contiene el **notebook entregable** que documenta los Niveles 2 y 3:

- **Nivel 2 (LangChain):** agente conversacional con RAG sobre el catálogo + Tools.
- **Nivel 3 (Técnica SI1):** búsqueda informada **A\*** integrada como Tool del agente, con
  métricas y comparativa frente a la búsqueda ciega (BFS).

Archivo principal: [`PickBot.ipynb`](PickBot.ipynb).

> Reusa el mismo caso de uso del [Nivel 1 (N8n)](../workflow/README.md), pero en código.
> Ver también la [justificación de diseño](../docs/DESIGN.md).

---

## 1. Qué demuestra el notebook, celda por celda

El notebook está organizado en cuatro secciones:

### 0. Instalación y configuración
- **Markdown (Sección 0):** indica ejecutar una sola vez e instalar dependencias.
- **Código:** añade `../src` al `sys.path` para importar los módulos del proyecto y deja
  comentada la línea para definir `OPENAI_API_KEY` (o usar un `.env`).

### 1. Nivel 3 — Espacio de estados y algoritmos de búsqueda (corre sin clave)
- **Código:** importa `Warehouse, DEPOT, PACKING, PRODUCT_LOCATIONS` y `astar, bfs,
  route_pedido`; calcula un tramo `DEPOT → D-4003` con **A\*** y con **BFS**, e imprime el
  `summary()` de cada uno para compararlos.
- **1.1 Métricas (A\* vs BFS):** importa `benchmark` e imprime `tabla_astar_vs_bfs()` y
  `tabla_ruta()` — evidencia que A\* logra el mismo costo óptimo explorando muchos menos
  nodos.
- **1.2 Visualización:** usa `visualize` para dibujar la ruta de un pedido de 5 productos
  (`plot_route`) y la comparativa `plot_astar_vs_bfs`, y muestra las imágenes generadas
  [`../assets/ruta_pedido.png`](../assets/ruta_pedido.png) y
  [`../assets/astar_vs_bfs.png`](../assets/astar_vs_bfs.png).

### 2. Nivel 2 — Agente LangChain (RAG + Tools)
- **Código (Tool A\* sin LLM):** importa `planificar_ruta_impl` y lo ejecuta directamente
  con un pedido por nombres (`['monitor', 'copa de vidrio', 'leche', 'adaptador usb-c']`).
  Demuestra que la herramienta del Nivel 3 **funciona sin clave de API**.
- **Código (agente completo):** llama a `build_agent(...)` para crear el `AgentExecutor`,
  define un helper `chat()` que mantiene `chat_history`, y hace una consulta de catálogo
  (ubicación del monitor + horario de picking) → **requiere clave**.
- **2.1 Cadena de pensamiento (ReAct):** una consulta que arma un pedido urgente y pide la
  ruta óptima; con `verbose=True` se observa cómo el agente decide usar la Tool
  `planificar_ruta` → **requiere clave**.

### 3. Conclusiones
- **Markdown:** resume que el agente replica el flujo del Nivel 1 y lo supera al añadir
  planificación de rutas (A\* ~40 % menos nodos que BFS; ruta optimizada ~25 % mejor que la
  naive) y remite a las diapositivas 10–11 para el análisis crítico y la mejora futura.

---

## 2. Cómo ejecutarlo

Desde la raíz del proyecto:

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Lanza Jupyter y abre [`PickBot.ipynb`](PickBot.ipynb) (`jupyter lab` o `jupyter notebook`).

### Clave de OpenAI

Las celdas que usan el LLM necesitan la variable de entorno `OPENAI_API_KEY`. Defínela
**antes** de lanzar Jupyter:

```bash
export OPENAI_API_KEY="sk-..."
```

o descomenta la línea correspondiente en la celda de la Sección 0 (o usa un archivo `.env`).

### Qué corre sin clave y qué la requiere

| Parte del notebook | ¿Necesita `OPENAI_API_KEY`? |
|---|---|
| Sección 1 — A\* vs BFS, summaries | No |
| Sección 1.1 — métricas (`benchmark`) | No |
| Sección 1.2 — figuras (`visualize`) | No |
| Sección 2 — `planificar_ruta_impl` (Tool A\* directa) | No |
| Sección 2 — `build_agent` / `chat(...)` (agente completo) | **Sí** |
| Sección 2.1 — consulta ReAct con la Tool | **Sí** |

Es decir, todo el **Nivel 3** (algoritmos, métricas, figuras y la Tool de ruta) es
demostrable aunque no tengas clave; solo el **agente conversacional completo** del Nivel 2
la necesita.

---

## 3. Qué partes sirven para grabar el video del Nivel 2

Para el video de LangChain (4–10 min, ver guion B en
[`docs/guiones.md`](../docs/guiones.md)):

1. **Arquitectura:** explica la Sección 2 (LLM, `ChatPromptTemplate`, Tools,
   `AgentExecutor`) apoyándote en [`src/agent.py`](../src/agent.py).
2. **RAG en acción:** ejecuta la celda de la consulta de catálogo (monitor + horario) y
   muestra la salida; con `verbose=True` se ve la cadena ReAct.
3. **Tool A\* (Nivel 3):** ejecuta la celda 2.1 (pedido + ruta óptima) y muestra el JSON con
   el orden óptimo y la mejora.
4. **Métricas y figuras:** muestra las tablas de la Sección 1.1 y las imágenes de la 1.2.
5. **Cierre:** comparativa N8n vs LangChain y mejora futura (ver [README raíz](../README.md)
   y diapositiva 11 en [`docs/contenido_pptx.md`](../docs/contenido_pptx.md)).

El enlace del video va en la diapositiva 9.

# Guiones de video y sustentación

## A. Guion del video N8n (Nivel 1) — 3 a 8 min
1. **(0:00) Intro:** "Somos <grupo>, este es PickBot, asistente de bodega. Nivel 1 en N8n con
   Google Gemini y Google Sheets, con una web propia."
2. **(0:30) Mostrar el flujo:** recorrer los nodos (Webhook → AI Agent → Google Gemini +
   Consultar_Catalogo (Sheets) + HTTP Request (A\*) → Registrar Historial
   (Sheets) → Respond to Webhook). Enseñar la hoja `Catalogo`.
3. **(2:00) Demo desde la web:** abrir `docs/`, preguntar "¿Dónde está el monitor 24'' y qué
   horario hay?" → respuesta consultando el catálogo en Sheets.
4. **(3:30) Ejecución 2 (políticas):** "¿qué pasa con los productos frágiles y el horario?"
   → el agente responde desde el *system message*, sin herramienta.
5. **(4:30) Ejecución 3 (ruta):** "arma un pedido con monitor, leche y copa, dame la ruta"
   → la herramienta HTTP llama a A\* y devuelve el orden óptimo y la mejora.
6. **(5:30) Historial:** abrir la hoja `Historial` y mostrar las filas que se fueron
   registrando con cada interacción.
7. **(6:00) Notificación por correo:** mostrar que, al planificar la ruta, llega un **correo
   (Gmail)** al operario con el recorrido (filtro `Check Route Planned` → `Send Pickup
   Notification`); y que en una consulta normal NO se envía.
8. **(7:00) Cierre:** mencionar el JSON exportado y métricas (nodos, tiempo, éxito).

## B. Guion del video LangChain (Nivel 2) — 4 a 10 min
1. **Intro y arquitectura** (LLM Gemini, system prompt, Tools, `create_agent`, RAG/FAISS).
2. **Correr el notebook** `PickBot.ipynb` celda por celda.
3. **RAG en acción:** consulta de catálogo; mostrar `verbose=True` y la cadena ReAct.
4. **Tool A\* (planificación de rutas):** planificar una ruta; mostrar el JSON con orden óptimo y mejora.
5. **Métricas:** ejecutar `benchmark.py` y mostrar las dos tablas + las figuras.
6. **Cierre:** comparativa N8n vs LangChain y mejora futura.

## C. Sustentación en vivo (10 + 5 + 5 min) — reparto por integrante
> La nota individual depende de que cada uno explique SU componente.

- **Integrante A — N8n (Nivel 1):** webhook, AI Agent (Gemini), catálogo en Sheets,
  historial, notificación por Gmail al planificar ruta, y la web; demo del flujo.
- **Integrante B — LangChain (Nivel 2):** Gemini, system prompt, Tools, `create_agent`, RAG/FAISS, historial + notificación.
- **Integrante C — Planificación de rutas (A\*):** espacio de estados, heurística Manhattan
  (por qué es admisible), A\* vs BFS, métricas y figuras.
- **Demo en vivo (5 min):** usar un **pedido NUEVO** (distinto al del video), por ejemplo
  `["teclado", "vajilla cerámica", "hub usb", "yogurt"]`, y mostrar la ruta resultante.

### Posibles preguntas del docente y respuestas clave
- **¿Por qué A\* y no Dijkstra/BFS?** A\* usa la heurística para guiar la búsqueda: mismo
  óptimo que BFS/Dijkstra pero explora ~33 % menos nodos (lo mostramos en la tabla).
- **¿Por qué Manhattan es admisible?** En un grid 4-conexo con costo 1, el costo real mínimo
  entre dos celdas es |dx|+|dy|; con obstáculos solo puede ser mayor. Nunca sobreestima.
- **¿Es óptima la ruta multi-parada?** El camino entre dos puntos sí (A\*); el ORDEN de
  paradas usa nearest-neighbor (greedy), que no garantiza el óptimo global (es TSP). Mejora
  futura: metaheurística.
- **¿Qué pasa si el LLM se equivoca al elegir la Tool?** `handle_parsing_errors=True` y el
  system message guían; la Tool valida los SKUs y reporta los no reconocidos.
- **¿Dónde está la "inteligencia"?** En el agente que decide qué herramienta usar (ReAct) y
  en A\* que razona sobre el espacio de estados con una heurística.

## D. Checklist de entrega (para no perder puntos)
- [ ] PPTX con las 12 diapositivas, **sin texto placeholder gris**.
- [ ] Repo Git con `notebook/`, `requirements.txt`, `README.md` y `workflow/` (JSON N8n).
- [ ] README con diagrama de arquitectura **y comparativa N8n vs LangChain**.
- [ ] Video N8n (3–8 min) y video LangChain (4–10 min), enlaces en diapositivas 6 y 9.
- [ ] Diapositiva 11 con **≥ 2 métricas**, **1 visualización** y análisis crítico.
- [ ] Declaración de uso de IA en README y PPTX.
- [ ] Cada integrante sabe explicar su componente (Q&A individual).
- [ ] Demo en vivo con un caso **nuevo**.

# Guion para grabar el video — Nivel 1 (n8n)

Guion narrado (~5–6 min) para explicar el flujo de n8n nodo por nodo y demostrarlo en vivo.
Basado en los nodos reales del flujo ([`workflow/pickbot_n8n.json`](../workflow/pickbot_n8n.json)).

> **Checklist antes de grabar:**
> - Workflow **activo** en n8n cloud.
> - La **API A\*** accesible (Render o túnel) y su URL puesta en el nodo *Planificar Ruta*.
> - La hoja de Google Sheets abierta en otra pestaña (pestañas `Catalogo` e `Historial`).
> - La **web** (`docs/`) abierta (o un cliente para llamar al webhook).
> - Tu correo (luisldra99@gmail.com) abierto para mostrar la notificación.

---

## 0:00 – Intro (20–30 s)
**EN PANTALLA:** el canvas de n8n con el flujo completo a la vista.

**NARRAS:**
> "Hola, somos [nombres]. Este es **PickBot**, nuestro asistente de bodega del Nivel 1, hecho
> en **n8n** con **Google Gemini** y **Google Sheets**. Recibe preguntas por un *webhook*,
> responde sobre el catálogo, planifica rutas de picking, guarda un historial y avisa por
> correo. Vamos a recorrer el flujo nodo por nodo y luego lo probamos en vivo."

---

## 0:30 – Vista general del flujo (30 s)
**EN PANTALLA:** señala con el cursor el recorrido de izquierda a derecha.

**NARRAS:**
> "El flujo va así: un **Webhook** recibe el mensaje → el **AI Agent** (el cerebro) lo procesa
> apoyándose en un modelo, una memoria y dos herramientas → se **registra** la interacción en
> una hoja → y se **responde**. Si además se planificó una ruta, se dispara un **correo**.
> Veámoslo pieza por pieza."

---

## 1:00 – Nodos uno por uno (2 min)

**1) Webhook (chat)** — *clic en el nodo*
> "Es la entrada. Recibe un `POST` con dos datos: `sessionId` (para identificar la
> conversación) y `message` (la pregunta). Tiene CORS abierto para que nuestra página web
> pueda llamarlo."

**2) AI Agent** — *clic*
> "Es el orquestador. Lee el mensaje y, según lo que se pida, decide qué herramienta usar. En
> su *system message* le dimos su rol, las **políticas de la bodega** (horarios, frágiles,
> frío) y una regla clave: al dar una ruta, **citar la mejora exacta**, sin inventar."

**3) Google Gemini Chat Model** — *clic*
> "Es el modelo de lenguaje, **Gemini flash-lite**, con temperatura 0 para respuestas precisas
> y repetibles. Es lo que le da el 'razonamiento' al agente."

**4) Simple Memory** — *clic*
> "La memoria de conversación, indexada por `sessionId`. Permite que el agente recuerde el
> contexto: si pregunto '¿y la copa?', sabe que sigo hablando de ubicaciones."

**5) Consultar Catalogo (Sheets Tool)** — *clic; muestra la pestaña `Catalogo`*
> "Primera herramienta: lee el **catálogo desde Google Sheets** (24 productos con SKU,
> ubicación, categoría, stock). La usa para responder *dónde está* un producto. Elegimos una
> hoja en vez de un buscador semántico porque el catálogo es **estructurado**: un *lookup*
> exacto es más fiable, y además la hoja sirve de inventario editable."

**6) Planificar Ruta (HTTP Tool)** — *clic*
> "Segunda herramienta: cuando se pide armar un pedido, hace un `POST` a nuestra **API del
> algoritmo A\*** y recibe el **orden óptimo** y la **mejora** frente a no optimizar. Aquí se
> conecta el algoritmo de rutas con el agente."

**7) Registrar Historial (Sheets)** — *clic; muestra la pestaña `Historial`*
> "Después de cada respuesta, agrega una fila a la hoja **Historial**: fecha, sesión, pregunta
> y respuesta. Queda una bitácora de todo lo que pasa."

**8) Respond to Webhook** — *clic*
> "Devuelve la respuesta del agente en formato JSON `{respuesta}`, que es lo que pinta nuestra
> página web."

**9) Check Route Planned (filtro) + 10) Send Pickup Notification (Gmail)** — *clic en ambos*
> "Esta rama solo se activa **si la respuesta contiene una ruta**. El filtro lo detecta y el
> nodo de **Gmail** envía un correo al administrador con el recorrido. Así el operario recibe
> la orden sin estar mirando el chat."

---

## 3:00 – Demo en vivo (2 min)
**EN PANTALLA:** la web (o el chat de prueba). Haz 3 preguntas:

**Demo 1 — Catálogo:**
> *Escribes:* "¿Dónde está el monitor 24 pulgadas y qué horario hay para picking?"
> **NARRAS:** "Responde la ubicación leyéndola de la hoja, y el horario desde las políticas."

**Demo 2 — Memoria:**
> *Escribes:* "¿y la vajilla cerámica?"
> **NARRAS:** "Fíjense que no repetí 'dónde está'; gracias a la memoria entiende que sigo
> preguntando ubicaciones."

**Demo 3 — Ruta + correo (el momento estrella):**
> *Escribes:* "Arma un pedido con teclado, café, copa de vidrio y bombilla y dame la ruta
> óptima con el orden y la mejora."
> **NARRAS:** "Aquí el agente llama al algoritmo A\*: nos da el **orden óptimo** y el
> **porcentaje de mejora** real."
> *Cambias a Gmail:* "Y como fue una ruta, llegó el **correo** de notificación."
> *Cambias a la hoja `Historial`:* "Y todas estas preguntas quedaron registradas en el
> **historial**."

---

## 5:00 – Cierre (20–30 s)
**EN PANTALLA:** vuelve al canvas completo.

**NARRAS:**
> "En resumen: un agente de bodega en n8n con Gemini, que consulta el catálogo en Sheets,
> planifica rutas con A\*, guarda historial y notifica por correo, todo consumido desde una web
> propia. El mismo caso de uso lo replicamos en código con LangChain en el Nivel 2. Gracias."

---

**Tips de grabación:** narra pausado, haz zoom al nodo que explicas, y ten las preguntas
escritas para copiar/pegar (evita errores de tipeo en vivo). Si la ruta tarda (API en Render
despertando del plan free), graba esa demo cuando ya respondió una vez.

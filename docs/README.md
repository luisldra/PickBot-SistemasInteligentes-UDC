# Web — Página estática de PickBot

Interfaz de chat **estática** (HTML + CSS + JS, sin framework ni build) que consume el
**webhook de n8n** del Nivel 1. Envía la pregunta del usuario y muestra la respuesta del
agente PickBot (Gemini + catálogo en Sheets + ruta A\*).

```
docs/                ← se publica en GitHub Pages (Pages → main /docs)
├── index.html   ← estructura de la página (chat)
├── style.css    ← estilos (tema oscuro)
├── app.js       ← lógica: POST al webhook y render de mensajes
└── .nojekyll    ← sirve los archivos tal cual (sin procesado Jekyll)
```

---

## 1. Cómo funciona

1. El usuario escribe un mensaje (o pulsa una sugerencia).
2. `app.js` hace `POST` al webhook de n8n con:
   ```json
   { "sessionId": "web-xxxx", "message": "texto del usuario" }
   ```
   - El `sessionId` se genera una vez por navegador y se guarda en `localStorage`; n8n lo
     registra en la columna `sesion` de la hoja `Historial` para identificar cada conversación.
3. n8n responde con `{ "respuesta": "..." }` y la página la pinta como burbuja del bot.

La URL del webhook se configura con el botón **⚙️** (se guarda en `localStorage`). Por defecto
apunta a la instancia de n8n cloud del proyecto:

- **Producción** (workflow activo): `https://luisldra99.app.n8n.cloud/webhook/pickbot`
- **Test** (mientras desarrollas, requiere pulsar *Execute workflow* en el editor antes de
  cada llamada): `https://luisldra99.app.n8n.cloud/webhook-test/pickbot`

---

## 2. Cómo probarla

La página es **estática**: ábrela con cualquier servidor de archivos (no requiere build).

```bash
cd docs
python -m http.server 5500
# luego abre http://localhost:5500
```

> Abrir `index.html` con doble clic (`file://`) también suele funcionar, pero un servidor
> local evita restricciones del navegador.

**Requisitos previos:**
1. El workflow de n8n debe estar **activo** (ver [`../workflow/README.md`](../workflow/README.md)).
2. La API del planificador A\* debe estar levantada si vas a pedir rutas:
   `cd ../src && uvicorn api:app --port 8000`.
3. Pulsa **⚙️** y pega la URL real de tu webhook.

---

## 3. CORS (importante)

El navegador bloquea las llamadas entre orígenes distintos salvo que el servidor lo permita.
El flujo de n8n ya está preparado para ello:

- El nodo **Webhook** tiene `allowedOrigins: "*"`.
- El nodo **Respond to Webhook** añade la cabecera `Access-Control-Allow-Origin: *`.

Si despliegas la web en un dominio (GitHub Pages, Netlify, etc.), puedes restringir ese `*`
al dominio concreto por seguridad.

---

## 4. Despliegue

Esta carpeta `docs/` se publica directamente en **GitHub Pages**:

1. En el repo: **Settings → Pages**.
2. *Source*: **Deploy from a branch**, branch **`main`**, carpeta **`/docs`**.
3. Guarda. La URL queda como `https://luisldra.github.io/PickBot-SistemasInteligentes-UDC/`.

El archivo `.nojekyll` evita que Pages procese el contenido con Jekyll y lo sirve tal cual.

> También sirve cualquier otro hosting estático (Netlify, Vercel) o el `python -m http.server`
> de arriba. Recuerda apuntar el webhook (⚙️) a una URL de n8n accesible públicamente (no
> `localhost`) si la web está en internet.

// PickBot — página web estática que consume el webhook de n8n.
// Envía { sessionId, message } por POST y muestra { respuesta }.

(() => {
  "use strict";

  // --- Configuración del webhook (persistida en el navegador) ---
  // Producción: workflow ACTIVO en n8n. Para probar con el botón "Execute workflow"
  // del editor usa la URL de test: .../webhook-test/pickbot (cámbiala con ⚙️).
  const DEFAULT_WEBHOOK = "https://luisldra99.app.n8n.cloud/webhook/pickbot";
  const LS_WEBHOOK = "pickbot.webhookUrl";
  const LS_SESSION = "pickbot.sessionId";

  const getWebhook = () => localStorage.getItem(LS_WEBHOOK) || DEFAULT_WEBHOOK;
  const setWebhook = (url) => localStorage.setItem(LS_WEBHOOK, url);

  // sessionId estable por navegador, para que la memoria de n8n agrupe la charla.
  const getSessionId = () => {
    let id = localStorage.getItem(LS_SESSION);
    if (!id) {
      id = "web-" + Math.random().toString(36).slice(2, 10) + "-" + Date.now().toString(36);
      localStorage.setItem(LS_SESSION, id);
    }
    return id;
  };

  // --- Referencias del DOM ---
  const chatEl = document.getElementById("chat");
  const formEl = document.getElementById("chat-form");
  const inputEl = document.getElementById("chat-input");
  const sendBtn = document.getElementById("send-btn");
  const configBtn = document.getElementById("config-btn");
  const configPanel = document.getElementById("config-panel");
  const webhookInput = document.getElementById("webhook-url");
  const configSave = document.getElementById("config-save");
  const suggestions = document.getElementById("suggestions");

  // --- Estado inicial de la UI ---
  webhookInput.value = getWebhook();
  showEmptyState();

  function showEmptyState() {
    chatEl.innerHTML =
      '<div class="empty">👋 Hola, soy <b>PickBot</b>.<br>' +
      "Pregúntame por un producto o pídeme la ruta de un pedido.</div>";
  }

  // --- Render de mensajes ---
  function addMessage(text, kind) {
    if (chatEl.querySelector(".empty")) chatEl.innerHTML = "";
    const div = document.createElement("div");
    div.className = "msg msg--" + kind;
    div.textContent = text;
    chatEl.appendChild(div);
    chatEl.scrollTop = chatEl.scrollHeight;
    return div;
  }

  function addTyping() {
    if (chatEl.querySelector(".empty")) chatEl.innerHTML = "";
    const div = document.createElement("div");
    div.className = "msg msg--bot msg--typing";
    div.innerHTML = 'PickBot está pensando<span class="dots"></span>';
    chatEl.appendChild(div);
    chatEl.scrollTop = chatEl.scrollHeight;
    return div;
  }

  // --- Llamada al webhook ---
  async function sendMessage(message) {
    addMessage(message, "user");
    const typing = addTyping();
    setBusy(true);

    try {
      const res = await fetch(getWebhook(), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sessionId: getSessionId(), message }),
      });

      if (!res.ok) {
        throw new Error("El webhook respondió " + res.status + " " + res.statusText);
      }

      // n8n puede responder como texto plano o como JSON ({respuesta}/{output}).
      // Leemos como texto y, si es JSON, extraemos el campo; si no, usamos el texto tal cual.
      const raw = (await res.text()).trim();
      let reply = raw;
      try {
        const data = JSON.parse(raw);
        reply =
          (data && (data.respuesta ?? data.output ?? data.text)) ??
          (typeof data === "string" ? data : raw);
      } catch (_) {
        /* no era JSON: dejamos el texto plano */
      }
      if (!reply) reply = "(Sin contenido en la respuesta)";

      typing.remove();
      addMessage(String(reply), "bot");
    } catch (err) {
      typing.remove();
      addMessage(
        "⚠️ No pude contactar el webhook.\n" +
          err.message +
          "\n\nRevisa que el workflow de n8n esté activo y que la URL (⚙️) sea correcta. " +
          "Si ves un error de CORS, habilita 'Access-Control-Allow-Origin: *' en el nodo " +
          "Respond to Webhook.",
        "error"
      );
    } finally {
      setBusy(false);
      inputEl.focus();
    }
  }

  function setBusy(busy) {
    sendBtn.disabled = busy;
    inputEl.disabled = busy;
  }

  // --- Eventos ---
  formEl.addEventListener("submit", (e) => {
    e.preventDefault();
    const msg = inputEl.value.trim();
    if (!msg) return;
    inputEl.value = "";
    sendMessage(msg);
  });

  suggestions.addEventListener("click", (e) => {
    const btn = e.target.closest(".chip");
    if (!btn) return;
    sendMessage(btn.dataset.msg);
  });

  configBtn.addEventListener("click", () => configPanel.classList.toggle("hidden"));

  configSave.addEventListener("click", () => {
    const url = webhookInput.value.trim();
    if (url) setWebhook(url);
    configPanel.classList.add("hidden");
    addMessage("✅ Webhook guardado: " + getWebhook(), "bot");
  });
})();

(function () {
  const messagesArea = document.getElementById("chat-page-messages");
  const form = document.getElementById("chat-page-form");
  const input = document.getElementById("chat-page-input");
  const sendBtn = document.getElementById("chat-page-send");

  if (!messagesArea || !form || !input || !sendBtn) return;

  const getCsrfToken = () => {
    const name = "csrftoken=";
    const decodedCookie = decodeURIComponent(document.cookie || "");
    const cookies = decodedCookie.split(";");
    for (let cookie of cookies) {
      cookie = cookie.trim();
      if (cookie.startsWith(name)) {
        return cookie.substring(name.length);
      }
    }
    return "";
  };

  const escapeHtml = (value) =>
    String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");

  const addMessage = (text, role) => {
    const row = document.createElement("div");
    row.className = `chat-row ${role}`;

    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${role}`;
    bubble.innerHTML = escapeHtml(text).replace(/\n/g, "<br>");

    row.appendChild(bubble);
    messagesArea.appendChild(row);
    messagesArea.scrollTop = messagesArea.scrollHeight;
  };

  const setSending = (isSending) => {
    input.disabled = isSending;
    sendBtn.disabled = isSending || input.value.trim() === "";
  };

  const loadHistory = async () => {
    try {
      const response = await fetch("/chatbot/api/", {
        method: "GET",
        headers: { Accept: "application/json" },
        credentials: "same-origin",
      });

      if (response.status === 401) {
        addMessage("Necesitas iniciar sesión para usar el chat.", "assistant");
        return;
      }

      const payload = await response.json().catch(() => null);
      const history = payload?.conversation?.history;
      if (!Array.isArray(history) || history.length === 0) {
        addMessage("👋 ¡Hola! Soy Mosafc. ¿En qué puedo ayudarte?", "assistant");
        return;
      }

      history.forEach((item) => {
        if (!item || typeof item !== "object") return;
        if (item.role !== "user" && item.role !== "assistant") return;
        if (typeof item.content !== "string" || !item.content.trim()) return;
        addMessage(item.content, item.role);
      });
    } catch {
      addMessage("No pude cargar el historial. Puedes escribir tu consulta igualmente.", "assistant");
    }
  };

  const sendMessage = async () => {
    const text = input.value.trim();
    if (!text) return;

    addMessage(text, "user");
    input.value = "";
    setSending(true);

    try {
      const response = await fetch("/chatbot/api/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        credentials: "same-origin",
        body: JSON.stringify({ message: text }),
      });

      const payload = await response.json().catch(() => null);

      if (response.status === 401) {
        addMessage(payload?.error || "Tu sesión caducó. Inicia sesión nuevamente.", "assistant");
        return;
      }

      if (!response.ok || payload?.error) {
        addMessage(payload?.error || "Ocurrió un error al procesar tu mensaje.", "assistant");
        return;
      }

      addMessage(payload?.response || "No recibí respuesta, intenta nuevamente.", "assistant");
    } catch {
      addMessage("No se pudo contactar al asistente. Intenta nuevamente.", "assistant");
    } finally {
      setSending(false);
      input.focus();
    }
  };

  input.addEventListener("input", () => {
    sendBtn.disabled = input.value.trim() === "";
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    sendMessage();
  });

  loadHistory();
  setSending(false);
})();

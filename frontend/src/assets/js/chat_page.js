(function () {
  const messagesArea = document.getElementById("chat-page-messages");
  const form = document.getElementById("chat-page-form");
  const input = document.getElementById("chat-page-input");
  const sendBtn = document.getElementById("chat-page-send");

  if (!messagesArea || !form || !input || !sendBtn) return;

  const CHAT_ENDPOINT = window.SALUD_IA_CHAT_ENDPOINT || "/chatbot/api/";
  const getAccessToken = () => window.SALUD_IA_ACCESS_TOKEN || "";
  const hasBackend = CHAT_ENDPOINT && !CHAT_ENDPOINT.includes("YOUR_PROJECT");
  const allowLocalChat = !hasBackend;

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
    if (allowLocalChat) {
      addMessage("👋 ¡Hola! Soy Mosafc. Puedes escribir tu consulta y te responderé en modo local.", "assistant");
      return;
    }
    try {
      const response = await fetch(CHAT_ENDPOINT, {
        method: "GET",
        headers: {
          Accept: "application/json",
          ...(getAccessToken() ? { "Authorization": `Bearer ${getAccessToken()}` } : {})
        }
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
      if (allowLocalChat) {
        addMessage(localResponse(text), "assistant");
        return;
      }
      const response = await fetch(CHAT_ENDPOINT, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(getAccessToken() ? { "Authorization": `Bearer ${getAccessToken()}` } : {})
        },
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

  const localResponse = (text) => {
    const lower = String(text || "").toLowerCase();
    if (lower.includes("fiebre") || lower.includes("temperatura")) {
      return "Si tienes fiebre, hidrátate, descansa y controla la temperatura. Si persiste más de 48 horas o supera los 39°C, busca atención médica.";
    }
    if (lower.includes("dolor")) {
      return "Para el dolor, evita esfuerzos, mantén reposo relativo y observa si empeora. Si el dolor es intenso, súbito o limita tus actividades, busca atención en un centro de salud.";
    }
    if (lower.includes("tos") || lower.includes("gripe") || lower.includes("resfriado")) {
      return "Para síntomas respiratorios leves: hidrátate, usa mascarilla si estás cerca de otras personas y ventila el ambiente. Si hay dificultad para respirar, acude de inmediato.";
    }
    if (lower.includes("embarazo") || lower.includes("gestante")) {
      return "Si estás embarazada y tienes molestias, consulta en tu unidad de salud. Evita automedicarte y prioriza controles prenatales.";
    }
    return "Gracias por tu consulta. Mantén hidratación, descanso y observa tus síntomas. Si notas señales de alarma (dolor intenso, dificultad para respirar, sangrado o desmayo), acude a un centro de salud.";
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

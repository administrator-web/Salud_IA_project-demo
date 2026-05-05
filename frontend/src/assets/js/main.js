document.addEventListener("DOMContentLoaded", () => {
  const widget = document.getElementById("chat-widget");
  if (!widget) return;

  const scrollBtn = document.getElementById("scroll-top");
  const openBtn = document.getElementById("open-chat");
  const closeBtn = document.getElementById("close-chat");
  const chatWindow = document.getElementById("chat-window");
  const messagesArea = document.getElementById("messages-area");
  const userInput = document.getElementById("user-input");
  const sendBtn = document.getElementById("send-btn");
  const authGate = document.getElementById("chat-auth-gate");
  const authMessage = document.getElementById("chat-auth-message");

  if (!messagesArea || !sendBtn || !userInput) {
    return;
  }

  const state = {
    typingIndicator: null,
    welcomeShown: false,
    isAuthenticated: widget.dataset.authenticated === "true",
    loadedHistory: false,
  };

  const USER_NAME = widget.dataset.username || "Visitante";
  const BOT_NAME = "Mosafc 👨‍⚕️";
  const MAP_BASE_URL_SEARCH = "https://maps.google.com/maps?q=";
  const MAP_END_PARAMS = "&t=&z=15&ie=UTF8&iwloc=&output=embed";
  const CHAT_ENDPOINT = window.SALUD_IA_CHAT_ENDPOINT || "/chatbot/api/";
  const getAccessToken = () => window.SALUD_IA_ACCESS_TOKEN || "";
  const hasBackend = CHAT_ENDPOINT && !CHAT_ENDPOINT.includes("YOUR_PROJECT");
  const allowLocalChat = !hasBackend;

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

  const showAuthGate = (message) => {
    if (authMessage) {
      if (message) {
        authMessage.textContent = message;
        authMessage.classList.remove("hidden");
      } else {
        authMessage.classList.add("hidden");
        authMessage.textContent = "";
      }
    }
    authGate?.classList.remove("hidden");
    userInput.value = "";
    userInput.disabled = true;
    sendBtn.disabled = true;
  };

  const ensureAuthenticated = () => {
    if (state.isAuthenticated || allowLocalChat) {
      userInput.disabled = false;
      sendBtn.disabled = userInput.value.trim() === "";
      authGate?.classList.add("hidden");
      return true;
    }
    showAuthGate("Necesitas iniciar sesión para continuar con el chat.");
    return false;
  };

  const addMessage = (text, fromUser = true) => {
    const msg = document.createElement("div");
    msg.className = `max-w-[85%] px-4 py-2 rounded-xl leading-relaxed shadow-md ${
      fromUser
        ? "self-end bg-emerald-500 text-white rounded-br-md whitespace-pre-wrap break-words"
        : "self-start bg-[#2E2F3A] text-gray-200 rounded-bl-md animate-fadeIn whitespace-pre-wrap break-words"
    }`;
    msg.innerHTML = String(text).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/\n/g, "<br>");
    messagesArea.appendChild(msg);
    messagesArea.scrollTop = messagesArea.scrollHeight;
  };

  const loadHistory = async () => {
    if (!state.isAuthenticated || state.loadedHistory) return;
    if (allowLocalChat) {
      state.loadedHistory = true;
      return;
    }
    try {
      const response = await fetch(CHAT_ENDPOINT, {
        method: "GET",
        headers: {
          "Accept": "application/json",
          ...(getAccessToken() ? { "Authorization": `Bearer ${getAccessToken()}` } : {})
        }
      });

      let payload = null;
      try {
        payload = await response.json();
      } catch {
        payload = null;
      }

      if (response.status === 401) {
        state.isAuthenticated = false;
        showAuthGate(payload?.error || "Debes iniciar sesión para continuar.");
        return;
      }

      if (!response.ok || !payload?.conversation?.history) {
        state.loadedHistory = true;
        return;
      }

      const history = payload.conversation.history;
      if (Array.isArray(history) && history.length) {
        messagesArea.innerHTML = "";
        history.forEach((item) => {
          if (!item || typeof item !== "object") return;
          const role = item.role;
          const content = item.content;
          if (role !== "user" && role !== "assistant") return;
          if (typeof content !== "string" || !content.trim()) return;
          addMessage(content, role === "user");
        });
        state.welcomeShown = true;
      }

      state.loadedHistory = true;
    } catch {
      state.loadedHistory = true;
    }
  };

  const createCard = () => {
    const card = document.createElement("div");
    card.className = "w-full bg-[#2E2F3A] p-4 rounded-xl rounded-bl-md shadow-xl self-start max-w-[85%] text-gray-200 animate-fadeIn space-y-3";
    return card;
  };

  const addMapComponent = (query, label, center = {}) => {
    const card = createCard();
    const title = document.createElement("p");
    title.className = "text-sm font-semibold text-gray-100";
    title.textContent = center.nombre || label || "Centro de salud";
    card.appendChild(title);

    if (center.direccion) {
      const address = document.createElement("p");
      address.className = "text-xs text-gray-300";
      address.textContent = `Dirección: ${center.direccion}`;
      card.appendChild(address);
    }

    if (center.telefono) {
      const phone = document.createElement("p");
      phone.className = "text-xs text-gray-300";
      phone.textContent = `Teléfono: ${center.telefono}`;
      card.appendChild(phone);
    }

    const wrapper = document.createElement("div");
    wrapper.className = "relative w-full h-48 bg-gray-800 rounded-lg overflow-hidden flex items-center justify-center";

    const loader = document.createElement("div");
    loader.className = "absolute inset-0 bg-gray-900 bg-opacity-75 flex items-center justify-center text-white text-sm z-10";
    loader.textContent = "Cargando mapa...";
    wrapper.appendChild(loader);

    const iframe = document.createElement("iframe");
    iframe.className = "w-full h-full border-none opacity-0 transition-opacity duration-700";
    iframe.setAttribute("loading", "lazy");
    iframe.setAttribute("referrerpolicy", "no-referrer-when-downgrade");
    iframe.src = `${MAP_BASE_URL_SEARCH}${encodeURIComponent(query)}${MAP_END_PARAMS}`;
    iframe.addEventListener("load", () => {
      loader.style.display = "none";
      iframe.classList.remove("opacity-0");
      iframe.classList.add("opacity-100");
    });
    wrapper.appendChild(iframe);

    const link = document.createElement("a");
    link.className = "absolute top-2 left-2 px-3 py-1 bg-white text-xs text-gray-800 font-medium rounded-full shadow-md hover:bg-gray-100 transition-colors";
    link.href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(query)}`;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = "Ampliar el mapa";
    wrapper.appendChild(link);

    card.appendChild(wrapper);
    messagesArea.appendChild(card);
    messagesArea.scrollTop = messagesArea.scrollHeight;
  };

  const renderPlan = (plan) => {
    if (!plan || typeof plan !== "object") return;
    const card = createCard();

    const title = document.createElement("h4");
    title.className = "text-sm font-semibold text-emerald-300";
    title.textContent = plan.titulo || `Plan de nutrición${plan.objetivo ? ` – ${plan.objetivo}` : ""}`;
    card.appendChild(title);

    const resumen = plan.resumen && typeof plan.resumen === "object" ? plan.resumen : null;
    if (resumen) {
      Object.entries(resumen).forEach(([dia, comidas]) => {
        const wrapper = document.createElement("div");
        const subtitle = document.createElement("p");
        subtitle.className = "text-sm font-semibold text-gray-100";
        const name = dia.replace(/dia/gi, "Día ").replace(/_/g, " ");
        subtitle.textContent = name.charAt(0).toUpperCase() + name.slice(1);
        wrapper.appendChild(subtitle);

        const list = document.createElement("ul");
        list.className = "list-disc list-inside space-y-1 text-xs text-gray-300";
        if (Array.isArray(comidas)) {
          comidas.forEach((item) => {
            const li = document.createElement("li");
            li.textContent = item;
            list.appendChild(li);
          });
        }
        wrapper.appendChild(list);
        card.appendChild(wrapper);
      });
    }

    if (plan.recomendaciones) {
      const tips = document.createElement("p");
      tips.className = "text-xs text-gray-400";
      tips.textContent = plan.recomendaciones;
      card.appendChild(tips);
    }

    messagesArea.appendChild(card);
    messagesArea.scrollTop = messagesArea.scrollHeight;
  };

  const renderRoutine = (routine) => {
    if (!routine || typeof routine !== "object") return;
    const card = createCard();

    const title = document.createElement("h4");
    title.className = "text-sm font-semibold text-emerald-300";
    title.textContent = routine.titulo || `Rutina sugerida${routine.objetivo ? ` – ${routine.objetivo}` : ""}`;
    card.appendChild(title);

    const resumen = routine.resumen && typeof routine.resumen === "object" ? routine.resumen : null;
    if (resumen) {
      Object.entries(resumen).forEach(([dia, ejercicios]) => {
        const wrapper = document.createElement("div");
        const subtitle = document.createElement("p");
        subtitle.className = "text-sm font-semibold text-gray-100";
        const name = dia.replace(/dia/gi, "Día ").replace(/_/g, " ");
        subtitle.textContent = name.charAt(0).toUpperCase() + name.slice(1);
        wrapper.appendChild(subtitle);

        const list = document.createElement("ul");
        list.className = "list-disc list-inside space-y-1 text-xs text-gray-300";
        if (Array.isArray(ejercicios)) {
          ejercicios.forEach((item) => {
            const li = document.createElement("li");
            li.textContent = item;
            list.appendChild(li);
          });
        }
        wrapper.appendChild(list);
        card.appendChild(wrapper);
      });
    }

    if (routine.recomendaciones) {
      const tips = document.createElement("p");
      tips.className = "text-xs text-gray-400";
      tips.textContent = routine.recomendaciones;
      card.appendChild(tips);
    }

    messagesArea.appendChild(card);
    messagesArea.scrollTop = messagesArea.scrollHeight;
  };

  const renderCenters = (centers) => {
    if (!Array.isArray(centers) || centers.length === 0) return;
    const card = createCard();

    const title = document.createElement("h4");
    title.className = "text-sm font-semibold text-emerald-300";
    title.textContent = "Centros de salud cercanos";
    card.appendChild(title);

    const list = document.createElement("ul");
    list.className = "space-y-2 text-xs text-gray-300";
    centers.forEach((center, index) => {
      const item = document.createElement("li");
      const name = document.createElement("p");
      name.className = "font-semibold text-gray-100";
      name.textContent = `${index + 1}. ${center.nombre || "Centro de salud"}`;
      item.appendChild(name);

      if (center.direccion) {
        const address = document.createElement("p");
        address.textContent = `📍 ${center.direccion}`;
        item.appendChild(address);
      }

      if (center.telefono) {
        const phone = document.createElement("p");
        phone.textContent = `📞 ${center.telefono}`;
        item.appendChild(phone);
      }

      list.appendChild(item);
    });
    card.appendChild(list);

    messagesArea.appendChild(card);
    messagesArea.scrollTop = messagesArea.scrollHeight;
  };

  const handleMetadata = (metadata) => {
    if (!metadata || typeof metadata !== "object") return;

    if (metadata.centros) {
      renderCenters(metadata.centros);
    }
    if (metadata.plan) {
      renderPlan(metadata.plan);
    }
    if (metadata.rutina) {
      renderRoutine(metadata.rutina);
    }
    if (metadata.map && metadata.map.query) {
      addMapComponent(metadata.map.query, metadata.map.label, metadata.centro);
    }
    if (metadata.aviso) {
      addMessage(`ℹ️ ${metadata.aviso}`, false);
    }
    if (metadata.legal_advice) {
      addMessage(`⚖️ ${metadata.legal_advice}`, false);
    }
    if (metadata.metrics) {
      const parts = [];
      if (metadata.metrics.hydration_liters) parts.push(`agua ${metadata.metrics.hydration_liters} L`);
      if (metadata.metrics.sleep_hours) parts.push(`sueño ${metadata.metrics.sleep_hours} h`);
      if (metadata.metrics.bmi) parts.push(`IMC ${metadata.metrics.bmi}`);
      if (parts.length) {
        addMessage(`📊 Registro actualizado: ${parts.join(" · ")}.`, false);
      }
    }
    if (metadata.mood_tone === "cuidado") {
      addMessage("💡 Estoy ajustando mis recomendaciones para mantener un tono cuidadoso contigo.", false);
    } else if (metadata.mood_tone === "positivo") {
      addMessage("🎉 Sigamos así, tus hábitos van por buen camino.", false);
    }
  };

  const showTypingIndicator = () => {
    const typing = document.createElement("div");
    typing.className = "self-start bg-[#2E2F3A] text-gray-200 rounded-xl rounded-bl-md animate-pulse px-4 py-2";
    typing.textContent = `${BOT_NAME.split(" ")[0]} está escribiendo...`;
    messagesArea.appendChild(typing);
    messagesArea.scrollTop = messagesArea.scrollHeight;
    state.typingIndicator = typing;
  };

  const hideTypingIndicator = () => {
    if (state.typingIndicator) {
      state.typingIndicator.remove();
      state.typingIndicator = null;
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

  const sendMessage = async () => {
    if (!ensureAuthenticated()) {
      return;
    }

    const text = userInput.value.trim();
    if (!text) return;

    addMessage(text, true);
    userInput.value = "";
    sendBtn.disabled = true;
    showTypingIndicator();

    try {
      if (allowLocalChat) {
        addMessage(localResponse(text), false);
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

      let payload = null;
      try {
        payload = await response.json();
      } catch (parseError) {
        if (response.status === 401) {
          state.isAuthenticated = false;
          showAuthGate("Tu sesión caducó. Inicia sesión nuevamente para continuar.");
          return;
        }
        throw new Error("No se pudo interpretar la respuesta del asistente.");
      }

      if (response.status === 401) {
        state.isAuthenticated = false;
        showAuthGate(payload?.error || "Debes iniciar sesión para continuar.");
        addMessage("⚠️ Necesitas iniciar sesión para seguir chateando.", false);
        return;
      }

      if (!response.ok || payload?.error) {
        addMessage(`⚠️ ${payload?.error || "Ocurrió un error al procesar tu mensaje."}`, false);
        return;
      }

      const assistantText = payload.response || "No recibí respuesta, intenta nuevamente.";
      addMessage(assistantText, false);
      handleMetadata(payload.metadata);
    } catch (error) {
      addMessage(`⚠️ No se pudo contactar al asistente. ${error.message || error}`, false);
    } finally {
      hideTypingIndicator();
      sendBtn.disabled = userInput.value.trim() === "";
      userInput.focus();
    }
  };

  openBtn?.addEventListener("click", () => {
    chatWindow?.classList.remove("hidden");
    chatWindow?.classList.add("flex");
    setTimeout(() => {
      chatWindow?.classList.remove("scale-95", "opacity-0");
      chatWindow?.classList.add("scale-100", "opacity-100");
    }, 10);

    if (!state.isAuthenticated) {
      showAuthGate();
      return;
    }

    loadHistory();

    if (!state.welcomeShown) {
      setTimeout(() => {
        const greeting = `👋 ¡Hola ${USER_NAME}! Soy ${BOT_NAME}, tu asistente virtual. ¿En qué puedo ayudarte?`;
        addMessage(greeting, false);
      }, 300);
      state.welcomeShown = true;
    }
  });

  closeBtn?.addEventListener("click", () => {
    chatWindow?.classList.remove("scale-100", "opacity-100");
    chatWindow?.classList.add("scale-95", "opacity-0");
    setTimeout(() => {
      chatWindow?.classList.add("hidden");
      chatWindow?.classList.remove("flex");
    }, 300);
  });

  userInput.addEventListener("input", () => {
    if (!state.isAuthenticated) return;
    sendBtn.disabled = userInput.value.trim() === "";
  });

  sendBtn.addEventListener("click", (event) => {
    event.preventDefault();
    sendMessage();
  });

  userInput.addEventListener("keypress", (event) => {
    if (event.key === "Enter" && !sendBtn.disabled) {
      event.preventDefault();
      sendMessage();
    }
  });

  window.addEventListener("scroll", () => {
    if (!scrollBtn) return;
    if (window.scrollY > 200) {
      scrollBtn.classList.remove("hidden");
      scrollBtn.classList.add("flex");
    } else {
      scrollBtn.classList.add("hidden");
      scrollBtn.classList.remove("flex");
    }
  });

  scrollBtn?.addEventListener("click", () => {
    window.scrollTo({ top: 0, behavior: "smooth" });
  });

  if (!state.isAuthenticated) {
    showAuthGate();
  }
});

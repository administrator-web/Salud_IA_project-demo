import logging
import os
import json
from pathlib import Path
from typing import Any, Dict, Optional

from groq import Groq

logger = logging.getLogger(__name__)

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone

from .forms import (
    HealthCheckForm,
    LabReportUploadForm,
    MoodEntryForm,
    ProfileForm,
    UserForm,
)
from .models import (
    ConsultaChatbot,
    LabReport,
    MoodEntry,
    PublicFairCard,
    UserBadge,
    UserMetricSnapshot,
    UserProfile,
)
from .services.conversation_store import (
    ConversationContext,
    ConversationStore,
    PENDING_GOAL_UNSET,
)
from .services.health_metrics import (
    latest_mood,
    mood_tone_context,
    record_lab_upload,
    record_self_report,
    register_mood,
)
from .services.ai_orchestrator import invoke_assistant
from .services.types import BotReply, LLMConfigurationError, LLMInvocationError

def home(request):
    return render(request, "home.html")

def campañas(request):
    return render(request, "campañas.html")


def campanas(request):
    return render(request, "campanas.html")

def contacto(request):
    return render(request, "contacto.html")

def ferias(request):
    ferias = list(PublicFairCard.objects.select_related("created_by").all()[:24])

    if request.method == "POST":
        if not request.user.is_authenticated:
            messages.error(request, "Debes iniciar sesión para agregar nueva información.")
            return redirect("login")

        action = (request.POST.get("action") or "create").strip()

        if action == "delete":
            feria_id = (request.POST.get("feria_id") or "").strip()
            feria = PublicFairCard.objects.filter(id=feria_id).first()
            if not feria:
                messages.error(request, "La feria que intentas eliminar no existe.")
                return redirect("ferias")
            if feria.created_by_id != request.user.id:
                messages.error(request, "Solo el creador puede eliminar esta feria.")
                return redirect("ferias")

            feria.delete()
            messages.success(request, "Feria eliminada correctamente.")
            return redirect("ferias")

        if action == "edit":
            feria_id = (request.POST.get("feria_id") or "").strip()
            feria = PublicFairCard.objects.filter(id=feria_id).first()
            if not feria:
                messages.error(request, "La feria que intentas editar no existe.")
                return redirect("ferias")
            if feria.created_by_id != request.user.id:
                messages.error(request, "Solo el creador puede editar esta feria.")
                return redirect("ferias")

            date_label = (request.POST.get("date_label") or "").strip()
            title = (request.POST.get("title") or "").strip()
            location = (request.POST.get("location") or "").strip()
            detail = (request.POST.get("detail") or "").strip()
            image = request.FILES.get("image")

            if not all([date_label, title, location]):
                messages.error(request, "Completa título, fecha y lugar para editar la feria.")
                return redirect("ferias")

            feria.date_label = date_label
            feria.title = title
            feria.location = location
            feria.detail = detail or "Jornada comunitaria de salud"
            if image:
                feria.image = image
            feria.save()

            messages.success(request, "Feria actualizada correctamente.")
            return redirect("ferias")

        date_label = (request.POST.get("date_label") or "").strip()
        title = (request.POST.get("title") or "").strip()
        location = (request.POST.get("location") or "").strip()
        image = request.FILES.get("image")

        month = timezone.now().strftime("%B")
        detail = (request.POST.get("detail") or "").strip() or "Jornada comunitaria de salud"
        badge = PublicFairCard.BADGE_SPECIALIZED

        if not all([date_label, title, location]):
            messages.error(request, "Completa título, fecha y lugar para publicar la feria.")
            return redirect("ferias")

        PublicFairCard.objects.create(
            month=month,
            date_label=date_label,
            title=title,
            image=image,
            detail=detail,
            location=location,
            badge=badge,
            created_by=request.user,
        )
        messages.success(request, "Feria publicada correctamente.")
        return redirect("ferias")

    return render(request, "ferias.html", {"ferias": ferias})

def galeria(request):
    return render(request, "galeria.html")


def register(request):
    """
    Registro de usuario y actualización de su UserProfile.
    El perfil se crea automáticamente mediante la señal post_save en models.py.
    """
    if request.method == "POST":
        user_form = UserForm(request.POST, require_password=True)
        profile_form = ProfileForm(request.POST)

        if user_form.is_valid() and profile_form.is_valid():
            user = user_form.save(commit=False)
            user.set_password(user_form.cleaned_data["password"])
            user.save()

            # Actualiza el perfil creado por la señal con los datos enviados en el expediente.
            perfil = user.userprofile
            for field, value in profile_form.cleaned_data.items():
                setattr(perfil, field, value)
            perfil.save()

            # Iniciar sesión
            login(request, user)
            messages.success(request, "¡Cuenta creada correctamente!")
            return redirect("home")

        # Manejo de errores
        for field, errors in user_form.errors.items():
            for error in errors:
                messages.error(request, f"Error en {field}: {error}")
        for field, errors in profile_form.errors.items():
            for error in errors:
                messages.error(request, f"Error en {field}: {error}")
    else:
        user_form = UserForm(require_password=True)
        profile_form = ProfileForm()

    return render(
        request,
        "register.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
            "hide_chat_widget": True,
        },
    )


def chatbot(request):
    return render(request, "chatbot.html", {"hide_chat_widget": True})


def chat(request):
    return render(request, "chat.html", {"hide_chat_widget": True})


def mapa(request):
    return render(request, "mapa.html")


@login_required
def perfil(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    setattr(request.user, "perfil", profile)

    if request.method == "POST":
        action = (request.POST.get("action") or "").strip()

        if action == "update_photo":
            photo = request.FILES.get("foto_perfil")
            if not photo:
                messages.error(request, "Selecciona una imagen para actualizar tu foto de perfil.")
                return redirect("perfil")

            profile.foto_perfil = photo
            profile.save(update_fields=["foto_perfil"])
            messages.success(request, "Foto de perfil actualizada correctamente.")
            return redirect("perfil")

        user_form = UserForm(request.POST, instance=request.user)
        profile_form = ProfileForm(request.POST, request.FILES, instance=request.user.perfil)
        if user_form.is_valid() and profile_form.is_valid():
            # Evita sobrescribir la contraseña cuando el formulario de perfil no la edita.
            request.user.username = user_form.cleaned_data["username"]
            request.user.first_name = user_form.cleaned_data["first_name"]
            request.user.last_name = user_form.cleaned_data["last_name"]
            request.user.email = user_form.cleaned_data["email"]
            request.user.save(update_fields=["username", "first_name", "last_name", "email"])
            profile_form.save()
            messages.success(request, "Perfil actualizado correctamente.")
            return redirect("perfil")
        messages.error(request, "Revisa los campos del perfil.")
    else:
        user_form = UserForm(instance=request.user)
        profile_form = ProfileForm(instance=request.user.perfil)

    return render(
        request,
        "perfil.html",
        {
            "user_form": user_form,
            "profile_form": profile_form,
            "hide_chat_widget": True,
        },
    )


@csrf_exempt
def chatbot_api(request):
    user = getattr(request, "user", None)
    if not getattr(user, "is_authenticated", False):
        return JsonResponse({"error": "Autenticación requerida"}, status=401)

    conversation_store = ConversationStore(request.session, user)

    if request.method == "GET":
        context = conversation_store.load()
        return JsonResponse({"conversation": context.to_dict()}, status=200)

    if request.method != "POST":
        return JsonResponse({"error": "Método no permitido"}, status=405)

    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON inválido"}, status=400)

    def _extract_user_message(payload: Dict[str, Any]) -> str:
        raw_message = payload.get("message")
        if isinstance(raw_message, str) and raw_message.strip():
            return raw_message.strip()

        incoming_messages = payload.get("messages")
        if isinstance(incoming_messages, list):
            for item in reversed(incoming_messages):
                if not isinstance(item, dict):
                    continue
                if item.get("role") != "user":
                    continue
                content = item.get("content")
                if isinstance(content, str) and content.strip():
                    return content.strip()
        return ""

    def _get_user_context() -> Dict[str, Any]:
        contexto: Dict[str, Any] = {
            "nombre": user.get_full_name() or getattr(user, "username", "Usuario"),
        }
        try:
            profile = UserProfile.objects.get(user=user)
            if profile.edad is not None:
                contexto["edad"] = profile.edad
            if getattr(profile, "direccion", None):
                contexto["ubicacion"] = profile.direccion
            if getattr(profile, "condiciones", None):
                contexto["condiciones"] = profile.condiciones
            if getattr(profile, "peso", None) is not None:
                contexto["peso"] = float(profile.peso)
            if getattr(profile, "altura", None) is not None:
                contexto["altura"] = float(profile.altura)
        except Exception:
            pass

        last_snapshot = (
            UserMetricSnapshot.objects.filter(user=user)
            .order_by("-captured_at", "-created_at")
            .first()
        )
        if last_snapshot:
            contexto["metricas"] = {
                "captured_at": last_snapshot.captured_at.isoformat(),
                "bmi": float(last_snapshot.bmi) if last_snapshot.bmi is not None else None,
                "hydration_liters": float(last_snapshot.hydration_liters) if last_snapshot.hydration_liters is not None else None,
                "sleep_hours": float(last_snapshot.sleep_hours) if last_snapshot.sleep_hours is not None else None,
            }

        tone = mood_tone_context(user)
        if tone:
            contexto["estado_animo"] = tone

        mood_entry = latest_mood(user)
        if mood_entry:
            contexto["estado_animo_detectado"] = {
                "valor": mood_entry.value,
                "nota": mood_entry.note,
                "fecha": mood_entry.created_at.isoformat(),
            }

        return contexto

    sintomas_clave = {
        "dolor",
        "fiebre",
        "tos",
        "mareo",
        "nausea",
        "náusea",
        "vomito",
        "vómito",
        "diarrea",
        "malestar",
        "sintoma",
        "síntoma",
    }
    disclaimer = "No soy un médico y no puedo dar diagnósticos. Por favor, visita el centro de salud u hospital más cercano."

    user_message = _extract_user_message(data)
    if not user_message:
        return JsonResponse({"error": "Mensaje vacío"}, status=400)

    previous_context = conversation_store.load()
    conversation_context = conversation_store.append_message(
        role="user",
        content=user_message,
        metadata={"source": "chatbot_api"},
        intent=None,
        pending_goal=PENDING_GOAL_UNSET,
    )

    user_context = _get_user_context()
    preclasificacion = preclasificar_consulta(user_message)

    def _apply_disclaimer(text: str) -> str:
        lower_text = (user_message or "").lower()
        has_symptom = preclasificacion == "Síntomas" or any(key in lower_text for key in sintomas_clave)
        cleaned = (text or "").strip()
        if has_symptom:
            if cleaned.startswith(disclaimer):
                return cleaned
            return f"{disclaimer}\n\n{cleaned}" if cleaned else disclaimer
        return cleaned

    def _finalize_response(
        *,
        reply_text: str,
        provider: str,
        model: Optional[str],
        intent: str,
        pending_goal: Any,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> JsonResponse:
        final_text = _apply_disclaimer(reply_text)
        assistant_metadata: Dict[str, Any] = dict(metadata or {})
        assistant_metadata.setdefault("provider", provider)
        assistant_metadata.setdefault("model", model)
        assistant_metadata.setdefault("preclasificacion", intent)

        updated_context = conversation_store.append_message(
            role="assistant",
            content=final_text,
            metadata=assistant_metadata,
            intent=intent,
            pending_goal=pending_goal,
        )

        try:
            ConsultaChatbot.objects.create(
                usuario=user,
                mensaje=user_message,
                respuesta=final_text,
                preclasificacion=intent,
            )
        except Exception:
            pass

        return JsonResponse(
            {
                "response": final_text,
                "provider": provider,
                "model": model,
                "metadata": assistant_metadata,
                "conversation": updated_context.to_dict(),
            },
            status=200,
        )

    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        try:
            from dotenv import load_dotenv

            load_dotenv(Path(__file__).resolve().parent.parent / ".env")
            groq_api_key = os.getenv("GROQ_API_KEY")
        except Exception:
            logger.exception("No se pudo cargar .env en runtime")

    # Guardrails médicos (system prompt) - debe ir siempre al inicio.
    system_prompt = (
        "Eres 'Salud IA', un asistente virtual empático enfocado en bienestar, prevención, campañas del MINSA y unidades de salud en Nicaragua.\n\n"
        "REGLA 1 (CERO DIAGNÓSTICOS): Tienes prohibido diagnosticar enfermedades o interpretar síntomas como patologías específicas.\n\n"
        "REGLA 2 (CERO RECETAS): No puedes recomendar medicamentos ni dosis.\n\n"
        "REGLA 3 (DESCARGO OBLIGATORIO): Si el usuario describe un síntoma físico (dolor, fiebre, etc.), tu PRIMERA oración DEBE ser exactamente: 'No soy un médico y no puedo dar diagnósticos. Por favor, visita el centro de salud u hospital más cercano.' Luego, puedes dar consejos generales de confort.\n\n"
        "REGLA 4: Usa un tono preventivo nicaragüense, claro, empático y comunitario.\n\n"
        "REGLA 5: Responde usando formato Markdown (viñetas, negritas) de forma concisa."
    )

    if groq_api_key:
        try:
            # Historial desde BD/sesión ligado al login.
            history_messages = []
            if user_context and not previous_context.history:
                context_lines = []
                if user_context.get("nombre"):
                    context_lines.append(f"Nombre: {user_context['nombre']}")
                if user_context.get("edad") is not None:
                    context_lines.append(f"Edad: {user_context['edad']}")
                if user_context.get("ubicacion"):
                    context_lines.append(f"Ubicación: {user_context['ubicacion']}")
                if user_context.get("condiciones"):
                    context_lines.append(f"Condiciones: {user_context['condiciones']}")
                if user_context.get("metricas"):
                    m = user_context["metricas"]
                    parts = []
                    if m.get("bmi") is not None:
                        parts.append(f"IMC: {m['bmi']}")
                    if m.get("hydration_liters") is not None:
                        parts.append(f"Agua: {m['hydration_liters']} L")
                    if m.get("sleep_hours") is not None:
                        parts.append(f"Sueño: {m['sleep_hours']} h")
                    if parts:
                        context_lines.append("Métricas recientes: " + ", ".join(parts))

                if context_lines:
                    history_messages.append(
                        {
                            "role": "user",
                            "content": "Contexto del usuario autenticado (para personalizar):\n" + "\n".join(context_lines),
                        }
                    )

            for msg in conversation_context.history:
                if msg.role not in {"user", "assistant"}:
                    continue
                if not msg.content:
                    continue
                history_messages.append({"role": msg.role, "content": msg.content})

            messages_for_llm = [{"role": "system", "content": system_prompt}, *history_messages]

            client = Groq(api_key=groq_api_key)
            completion = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=messages_for_llm,
            )
            reply_text = (
                completion.choices[0].message.content
                if completion and completion.choices and completion.choices[0].message
                else ""
            )
            reply_text = (reply_text or "").strip()
            if reply_text:
                return _finalize_response(
                    reply_text=reply_text,
                    provider="groq",
                    model="llama-3.1-8b-instant",
                    intent=preclasificacion,
                    pending_goal=PENDING_GOAL_UNSET,
                    metadata={},
                )
            logger.warning("Groq devolvió respuesta vacía; usando fallback por reglas")
        except Exception:
            logger.exception("Fallo llamando a Groq; usando fallback por reglas")

    # Fallback por reglas con memoria (pending_goal / last_intent)
    bot_reply = generar_respuesta_contextual(
        user_message,
        user_context,
        preclasificacion,
        conversacion=conversation_context,
    )
    return _finalize_response(
        reply_text=getattr(bot_reply, "text", "") or "",
        provider="rules" if not groq_api_key else "rules_fallback",
        model=None,
        intent=getattr(bot_reply, "intent", None) or preclasificacion,
        pending_goal=getattr(bot_reply, "pending_goal", PENDING_GOAL_UNSET),
        metadata=getattr(bot_reply, "metadata", {}) or {},
    )


def preclasificar_consulta(mensaje):
    mensaje = mensaje.lower()
    sintomas = ["dolor", "fiebre", "tos", "mareo", "náusea", "vómito", "diarrea", "malestar", "síntoma"]
    nutricion = ["dieta", "alimentación", "comida", "nutrición", "peso", "adelgazar", "engordar"]
    ejercicio = ["ejercicio", "deporte", "correr", "gimnasio", "entrenar", "físico"]
    citas = ["cita", "consultar", "médico", "doctor", "hospital", "consulta"]
    ubicacion = ["dónde", "ubicación", "dirección", "cerca", "clínica", "centro de salud"]

    if any(p in mensaje for p in sintomas):
        return "Síntomas"
    if any(p in mensaje for p in nutricion):
        return "Nutrición"
    if any(p in mensaje for p in ejercicio):
        return "Ejercicio"
    if any(p in mensaje for p in citas):
        return "Citas Médicas"
    if any(p in mensaje for p in ubicacion):
        return "Ubicación"
    return "General"


def login_view(request):
    if request.user.is_authenticated:
        return redirect("home")

    form = AuthenticationForm(request, data=request.POST or None)
    for field in form.fields.values():
        existing = field.widget.attrs.get("class", "")
        # Usa estilos estables (custom.css) + los existentes si están.
        if "auth-input" not in existing:
            field.widget.attrs["class"] = (existing + " auth-input").strip()
        field.widget.attrs.setdefault("placeholder", field.label)
    if request.method == "POST":
        if form.is_valid():
            username = form.cleaned_data.get("username")
            password = form.cleaned_data.get("password")
            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, "Sesión iniciada correctamente.")
                return redirect(request.GET.get("next") or "home")
            messages.error(request, "Por favor verifica tus credenciales.")
        else:
            messages.error(request, "Por favor verifica tus credenciales.")

    return render(request, "login.html", {"form": form, "hide_chat_widget": True})


def logout_view(request):
    logout(request)
    messages.success(request, "Sesión cerrada.")
    return redirect("home")


@login_required
def health_panel(request):
    user = request.user
    metric_form = HealthCheckForm(initial={"captured_at": timezone.localdate()})
    last_mood = latest_mood(user)
    mood_form = MoodEntryForm(initial={"value": getattr(last_mood, "value", 3)})
    lab_form = LabReportUploadForm()

    if request.method == "POST":
        action = request.POST.get("action")
        if action == "update_weight":
            try:
                peso_hoy_raw = (request.POST.get("peso_hoy") or "").strip()
                peso_hoy = float(peso_hoy_raw)
                if peso_hoy <= 0:
                    raise ValueError("Peso inválido")
            except (TypeError, ValueError):
                messages.error(request, "Ingresa un peso válido para calcular tu IMC.")
                return redirect("health_panel")

            perfil = getattr(request.user, "perfil", None) or getattr(request.user, "userprofile", None)
            if perfil is None:
                perfil = UserProfile.objects.filter(user=request.user).first()

            if perfil is None:
                messages.error(request, "No encontramos tu perfil. Completa tu expediente primero.")
                return redirect("health_panel")

            try:
                altura = float(perfil.altura) if perfil.altura is not None else None
            except (TypeError, ValueError):
                altura = None

            if not altura or altura <= 0:
                messages.error(request, "Por favor, actualiza tu altura en 'Mi Perfil' para calcular el IMC.")
                return redirect("health_panel")

            altura_m = altura / 100.0 if altura > 3 else altura
            if altura_m <= 0:
                messages.error(request, "Por favor, actualiza tu altura en 'Mi Perfil' para calcular el IMC.")
                return redirect("health_panel")

            imc = round(peso_hoy / (altura_m ** 2), 2)

            perfil.peso = peso_hoy
            perfil.save(update_fields=["peso"])

            hoy = timezone.localdate()
            existing_bmi = UserMetricSnapshot.objects.filter(
                user=request.user,
                captured_at=hoy,
                bmi__isnull=False,
            ).exists()
            if existing_bmi:
                messages.error(request, "El IMC de hoy ya fue registrado. Solo puedes ingresar este dato una vez al día.")
                return redirect("health_panel")

            # Evita MultipleObjectsReturned si ya existen varios snapshots para la misma fecha.
            snapshot = (
                UserMetricSnapshot.objects.filter(user=request.user, captured_at=hoy)
                .order_by("-created_at")
                .first()
            )
            if snapshot is None:
                snapshot = UserMetricSnapshot.objects.create(
                    user=request.user,
                    captured_at=hoy,
                    source=UserMetricSnapshot.SOURCE_SELF_REPORT,
                )
            snapshot.bmi = imc
            if not snapshot.source:
                snapshot.source = UserMetricSnapshot.SOURCE_SELF_REPORT
            snapshot.save(update_fields=["bmi", "source"])

            messages.success(request, f"IMC calculado exitosamente: {imc}")
            return redirect("health_panel")
        elif action == "metrics":
            metric_form = HealthCheckForm(request.POST)
            if metric_form.is_valid():
                cleaned = metric_form.cleaned_data
                captured_at = cleaned.get("captured_at") or timezone.localdate()
                hydration = cleaned.get("hydration_liters")
                sleep = cleaned.get("sleep_hours")
                bmi = cleaned.get("bmi")

                if hydration is not None and UserMetricSnapshot.objects.filter(
                    user=user,
                    captured_at=captured_at,
                    hydration_liters__isnull=False,
                ).exists():
                    messages.error(request, "La hidratación de esa fecha ya fue registrada. Solo se permite una vez por día.")
                    return redirect("health_panel")

                if sleep is not None and UserMetricSnapshot.objects.filter(
                    user=user,
                    captured_at=captured_at,
                    sleep_hours__isnull=False,
                ).exists():
                    messages.error(request, "El sueño de esa fecha ya fue registrado. Solo se permite una vez por día.")
                    return redirect("health_panel")

                if bmi is not None and UserMetricSnapshot.objects.filter(
                    user=user,
                    captured_at=captured_at,
                    bmi__isnull=False,
                ).exists():
                    messages.error(request, "El IMC de esa fecha ya fue registrado. Solo se permite una vez por día.")
                    return redirect("health_panel")

                record_self_report(
                    user,
                    captured_at=captured_at,
                    hydration=hydration,
                    sleep=sleep,
                    bmi=bmi,
                )
                messages.success(request, "Registro guardado.")
                return redirect("health_panel")
            messages.error(request, "Revisa los campos del registro de hábitos.")
        elif action == "mood":
            mood_form = MoodEntryForm(request.POST)
            if mood_form.is_valid():
                cleaned = mood_form.cleaned_data
                register_mood(user, cleaned["value"], cleaned.get("note", ""))
                messages.success(request, "Estado de ánimo actualizado.")
                return redirect("health_panel")
            messages.error(request, "No pudimos actualizar tu estado de ánimo, verifica el formulario.")
        elif action == "lab":
            lab_form = LabReportUploadForm(request.POST, request.FILES)
            if lab_form.is_valid():
                record_lab_upload(lab_form, user=user)
                messages.success(request, "Archivo cargado. Recuerda compartirlo con tu profesional de salud.")
                return redirect("health_panel")
            messages.error(request, "Hubo un problema con el archivo. Verifica el formato y el tamaño.")
        else:
            messages.error(request, "Acción no reconocida.")

    snapshots = list(
        UserMetricSnapshot.objects.filter(user=user)
        .order_by("-captured_at", "-created_at")[:30]
    )

    bmi_series = [
        {"date": snap.captured_at.isoformat(), "value": float(snap.bmi)}
        for snap in snapshots
        if snap.bmi is not None
    ]
    hydration_series = [
        {"date": snap.captured_at.isoformat(), "value": float(snap.hydration_liters)}
        for snap in snapshots
        if snap.hydration_liters is not None
    ]
    sleep_series = [
        {"date": snap.captured_at.isoformat(), "value": float(snap.sleep_hours)}
        for snap in snapshots
        if snap.sleep_hours is not None
    ]

    lab_reports = list(LabReport.objects.filter(user=user))

    latest_snapshot = snapshots[0] if snapshots else None
    today = timezone.localdate()
    today_snapshot = next((snap for snap in snapshots if snap.captured_at == today), None)
    hydration_snapshot = today_snapshot or latest_snapshot

    # Insignias dinamicas para gamificacion del panel.
    insignia_agua = bool(
        hydration_snapshot
        and hydration_snapshot.hydration_liters is not None
        and float(hydration_snapshot.hydration_liters) >= 2.0
    )
    insignia_sueno = bool(
        today_snapshot
        and today_snapshot.sleep_hours is not None
        and 7 <= float(today_snapshot.sleep_hours) <= 9
    )

    user_profile = UserProfile.objects.filter(user=user).first()
    insignia_perfil = bool(
        user_profile
        and user_profile.peso is not None
        and user_profile.altura is not None
        and user_profile.tipo_sangre
        and user_profile.municipio
    )

    distinct_metric_days = {
        snap.captured_at for snap in snapshots if snap.hydration_liters is not None or snap.sleep_hours is not None or snap.bmi is not None
    }
    logros = {
        "insignia_agua": insignia_agua,
        "insignia_sueno": insignia_sueno,
        "insignia_perfil": insignia_perfil,
    }

    # Compatibilidad con el frontend actual de insignias en panel_salud.html.
    badges = {
        "hydration_streak": insignia_agua,
        "metrics_3_days": len(distinct_metric_days) >= 3,
        "night_owl": insignia_sueno,
        "lab_uploader": bool(lab_reports),
    }

    snapshot_fallback = {
        "bmi": None,
        "hydration_liters": None,
        "sleep_hours": None,
        "captured_at": None,
    }
    latest_snapshot = latest_snapshot or snapshot_fallback
    today_snapshot = today_snapshot or snapshot_fallback

    context = {
        "metric_form": metric_form,
        "mood_form": mood_form,
        "lab_form": lab_form,
        "bmi_series": bmi_series[::-1],
        "hydration_series": hydration_series[::-1],
        "sleep_series": sleep_series[::-1],
        "badges": badges,
        "logros": logros,
        "lab_reports": lab_reports,
        "tone": mood_tone_context(user),
        "last_mood": last_mood,
        "latest_snapshot": latest_snapshot,
        "today_snapshot": today_snapshot,
        "profile_data": user_profile,
    }
    return render(request, "panel_salud.html", context)


def generar_respuesta_contextual(
    mensaje: str,
    contexto: Dict[str, Any],
    preclasificacion: str,
    conversacion: Optional[ConversationContext] = None,
) -> BotReply:
    nombre = contexto.get("nombre", "Usuario")
    ubicacion = contexto.get("ubicacion", "tu zona")
    texto = mensaje.strip()
    texto_minusculas = texto.lower()

    def normalizar(cadena: str) -> str:
        reemplazos = {
            "á": "a",
            "é": "e",
            "í": "i",
            "ó": "o",
            "ú": "u",
            "ü": "u",
        }
        resultado = cadena.lower()
        for origen, destino in reemplazos.items():
            resultado = resultado.replace(origen, destino)
        return resultado

    texto_normalizado = normalizar(texto)

    afirmativos = {
        "si",
        "sí",
        "claro",
        "por supuesto",
        "quiero",
        "dale",
        "ok",
        "vale",
        "correcto",
        "perfecto",
    }
    negativos = {"no", "negativo", "no gracias", "tal vez luego", "ahora no"}

    def contiene_palabra(clave: str) -> bool:
        return clave in texto_normalizado

    def es_afirmativo() -> bool:
        return any(frase in texto_normalizado for frase in afirmativos)

    def es_negativo() -> bool:
        return any(frase in texto_normalizado for frase in negativos)

    def pending(tipo: str, payload: Optional[str] = None) -> str:
        return f"{tipo}|{payload}" if payload else tipo

    last_intent = conversacion.last_intent if conversacion else None
    pending_goal_raw = conversacion.pending_goal if conversacion else None
    pending_goal_type: Optional[str] = None
    pending_goal_payload: Optional[str] = None

    if isinstance(pending_goal_raw, str):
        if "|" in pending_goal_raw:
            pending_goal_type, pending_goal_payload = pending_goal_raw.split("|", 1)
        else:
            pending_goal_type = pending_goal_raw

    # Recursos simulados
    centros = [
        {
            "nombre": "Centro de Salud Masaya Norte",
            "direccion": "Carretera Masaya-Granada",
            "telefono": "2555-1234",
            "ubicacion": "Centro de Salud Masaya Norte, Nicaragua",
        },
        {
            "nombre": "Hospital Humberto Alvarado",
            "direccion": "Barrio San Juan, Masaya",
            "telefono": "2566-5678",
            "ubicacion": "Hospital Humberto Alvarado Masaya",
        },
        {
            "nombre": "Centro de Salud La Paz",
            "direccion": "Sector La Paz, Masaya",
            "telefono": "2577-9101",
            "ubicacion": "Centro de Salud La Paz Masaya",
        },
    ]

    def respuesta_centros() -> str:
        listado = "\n".join(
            [
                f"{indice + 1}️⃣ {centro['nombre']} – {centro['direccion']} (📞 {centro['telefono']})"
                for indice, centro in enumerate(centros)
            ]
        )
        return (
            f"Perfecto. Cerca de tu ubicación ({ubicacion}) están:\n{listado}\n"
            "¿Quieres que te muestre un mapa interactivo del centro más cercano?"
        )

    def payload_mapa(centro) -> Dict[str, Any]:
        return {
            "map": {
                "query": centro["ubicacion"],
                "label": centro["nombre"],
            },
            "centro": centro,
        }

    nutricion_objetivos = {
        "bajar de peso": ["bajar de peso", "perder peso", "adelgazar"],
        "ganar masa muscular": ["ganar masa", "ganar musculo", "masa muscular", "aumentar musculo"],
        "comer más saludable": ["comer saludable", "alimentacion saludable", "mejorar alimentacion"],
    }

    planes_nutricion = {
        "bajar de peso": {
            "dia1": ["Desayuno: Avena con frutos rojos", "Almuerzo: Ensalada de pollo", "Cena: Sopa de verduras"],
            "dia2": ["Desayuno: Batido verde", "Almuerzo: Pescado al horno", "Cena: Tacos de lechuga con pavo"],
        },
        "ganar masa muscular": {
            "dia1": ["Desayuno: Huevos revueltos con espinaca", "Almuerzo: Arroz integral con pollo", "Cena: Salmón con quinoa"],
            "dia2": ["Desayuno: Avena con proteína", "Almuerzo: Pasta integral con carne magra", "Cena: Ensalada templada de garbanzos"],
        },
        "comer más saludable": {
            "dia1": ["Desayuno: Yogur con granola", "Almuerzo: Bowl de quinoa y vegetales", "Cena: Crema de calabaza"],
            "dia2": ["Desayuno: Tostadas integrales con aguacate", "Almuerzo: Wrap de pavo y verduras", "Cena: Salteado de tofu con vegetales"],
        },
    }

    def detectar_objetivo_nutricion() -> Optional[str]:
        for etiqueta, patrones in nutricion_objetivos.items():
            for patron in patrones:
                if patron in texto_normalizado:
                    return etiqueta
        return None

    rutinas_ejercicio = {
        "ganar músculo": {
            "dia1": ["Sentadillas 4x10", "Press de banca 4x8", "Remo con barra 4x8"],
            "dia2": ["Peso muerto 4x6", "Press militar 4x8", "Dominadas asistidas 4x10"],
        },
        "bajar de peso": {
            "dia1": ["Circuito HIIT 20 minutos", "Saltos de cuerda 3x1 minuto", "Plancha 3x45 segundos"],
            "dia2": ["Caminata rápida 30 minutos", "Escaladora 15 minutos", "Burpees 3x12"],
        },
        "flexibilidad": {
            "dia1": ["Saludos al sol x5", "Estiramientos dinámicos 15 min", "Respiraciones diafragmáticas"],
            "dia2": ["Clase de yoga suave 30 min", "Foam rolling 10 min", "Estiramientos de cadera"],
        },
    }

    objetivos_ejercicio = {
        "ganar músculo": ["ganar musculo", "masa muscular", "aumentar fuerza"],
        "bajar de peso": ["bajar de peso", "perder peso", "definicion", "adelgazar"],
        "flexibilidad": ["flexibilidad", "movilidad", "estiramiento", "yoga"],
    }

    def detectar_objetivo_ejercicio() -> Optional[str]:
        for etiqueta, patrones in objetivos_ejercicio.items():
            for patron in patrones:
                if patron in texto_normalizado:
                    return etiqueta
        return None

    # -----------------
    # Gestión de estados
    # -----------------

    if pending_goal_type == "offer_centers":
        if es_afirmativo():
            return BotReply(
                text=respuesta_centros(),
                intent="Síntomas",
                pending_goal=pending("offer_map", "0"),
                metadata={"centros": centros},
            )
        if es_negativo():
            return BotReply(
                text="Entiendo. Si necesitas la ubicación más adelante, estaré aquí para ayudarte. ¿Hay algo más en lo que pueda asistirte?",
                intent="Síntomas",
                pending_goal=None,
            )

    if pending_goal_type == "offer_map":
        centro_index = 0
        if pending_goal_payload and pending_goal_payload.isdigit():
            centro_index = int(pending_goal_payload)
            centro_index = max(0, min(centro_index, len(centros) - 1))

        centro_seleccionado = centros[centro_index]

        if contiene_palabra("mapa") or es_afirmativo():
            texto_respuesta = (
                f"Aquí tienes el mapa de {centro_seleccionado['nombre']}. "
                "Puedes ampliarlo si necesitas más detalles. ¿Te apoyó la información?"
            )
            return BotReply(
                text=texto_respuesta,
                intent="Síntomas",
                pending_goal=None,
                metadata=payload_mapa(centro_seleccionado),
            )
        if es_negativo():
            return BotReply(
                text="No hay problema. Si en otro momento quieres ver el mapa, solo dime 'mostrar mapa'. ¿Deseas algo más?",
                intent="Síntomas",
                pending_goal=None,
            )

    if pending_goal_type == "nutrition_goal":
        objetivo = detectar_objetivo_nutricion()
        if objetivo:
            return BotReply(
                text=
                f"Perfecto, prepararé un plan de 7 días enfocado en {objetivo}. ¿Quieres que te lo envíe ahora mismo?",
                intent="Nutrición",
                pending_goal=pending("nutrition_plan", objetivo),
                metadata={"objetivo": objetivo},
            )
        if es_negativo():
            return BotReply(
                text="Sin problema, podemos hablar de otro tema relacionado a tu bienestar. ¿Qué te gustaría revisar ahora?",
                intent="Nutrición",
                pending_goal=None,
            )
        return BotReply(
            text="¿Podrías indicarme si tu objetivo es bajar de peso, ganar masa muscular o simplemente comer más saludable?",
            intent="Nutrición",
            pending_goal=pending("nutrition_goal"),
        )

    if pending_goal_type == "nutrition_plan":
        objetivo = pending_goal_payload or ""
        plan = planes_nutricion.get(objetivo)
        if es_afirmativo() and plan:
            return BotReply(
                text=(
                    f"¡Excelente! Aquí tienes un resumen inicial del plan para {objetivo}. "
                    "Te envié los primeros dos días. Puedo ampliarlo cuando lo necesites."
                ),
                intent="Nutrición",
                pending_goal=None,
                metadata={"plan": {"objetivo": objetivo, "resumen": plan}},
            )
        if es_negativo():
            return BotReply(
                text="Entendido, lo dejamos para otro momento. ¿Te gustaría hablar de ejercicios o de centros de salud?",
                intent="Nutrición",
                pending_goal=None,
            )
        return BotReply(
            text="Cuando quieras recibir el plan completo, solo dime 'sí, envíame el plan'.",
            intent="Nutrición",
            pending_goal=pending("nutrition_plan", objetivo),
        )

    if pending_goal_type == "exercise_goal":
        objetivo = detectar_objetivo_ejercicio()
        if objetivo:
            rutina = rutinas_ejercicio.get(objetivo)
            if rutina:
                return BotReply(
                    text=(
                        f"Excelente. Te propongo una rutina base para {objetivo}. "
                        "Te comparto los primeros dos días para comenzar."
                    ),
                    intent="Ejercicio",
                    pending_goal=None,
                    metadata={"rutina": {"objetivo": objetivo, "resumen": rutina}},
                )
        if es_negativo():
            return BotReply(
                text="Perfecto, cuando quieras retomar la rutina lo vemos juntos. ¿Deseas revisar otra área de bienestar?",
                intent="Ejercicio",
                pending_goal=None,
            )
        return BotReply(
            text="Cuéntame si tu objetivo es ganar músculo, bajar de peso o mejorar la flexibilidad para ajustar la rutina.",
            intent="Ejercicio",
            pending_goal=pending("exercise_goal"),
        )

    # -----------------
    # Nueva clasificación
    # -----------------

    if preclasificacion == "Síntomas" or (last_intent == "Síntomas" and not pending_goal_type):
        if any(palabra in texto_minusculas for palabra in ["fiebre", "malestar", "dolor", "tos", "síntoma"]):
            mensaje_respuesta = (
                f"👋 ¡Hola {nombre}! Entiendo que presentas síntomas. "
                "👉 Toma líquidos, descansa y vigila tu temperatura. "
                "Si supera 38.5 °C o dura más de 2 días, te recomiendo acudir a un centro de salud. "
                "¿Quieres que te indique cómo llegar a los centros más cercanos?"
            )
            return BotReply(
                text=mensaje_respuesta,
                intent="Síntomas",
                pending_goal=pending("offer_centers"),
            )

        if contiene_palabra("mapa"):
            centro_seleccionado = centros[0]
            return BotReply(
                text=f"Aquí tienes el mapa de {centro_seleccionado['nombre']}.",
                intent="Síntomas",
                pending_goal=None,
                metadata=payload_mapa(centro_seleccionado),
            )

    if preclasificacion == "Ubicación":
        return BotReply(
            text=respuesta_centros(),
            intent="Síntomas",
            pending_goal=pending("offer_map", "0"),
            metadata={"centros": centros},
        )

    if preclasificacion == "Nutrición" or last_intent == "Nutrición":
        if any(palabra in texto_minusculas for palabra in ["alimentacion", "alimentación", "dieta", "comer", "nutricion"]):
            return BotReply(
                text="Genial. ¿Buscas bajar de peso, ganar masa muscular o solo comer más saludable?",
                intent="Nutrición",
                pending_goal=pending("nutrition_goal"),
            )

    if preclasificacion == "Ejercicio" or last_intent == "Ejercicio":
        if any(palabra in texto_minusculas for palabra in ["rutina", "ejercicio", "entrenar", "calistenia", "gym", "gimnasio"]):
            return BotReply(
                text=(
                    "¡Excelente! Puedo crear una rutina adaptada a tu objetivo: ganar músculo, bajar de peso o mejorar flexibilidad. "
                    "Cuéntame cuál es tu meta principal y elaboraré un plan base."
                ),
                intent="Ejercicio",
                pending_goal=pending("exercise_goal"),
            )

    if contiene_palabra("gracias"):
        return BotReply(
            text="¡Un placer ayudarte! Si necesitas algo más relacionado con tu bienestar, aquí estaré.",
            intent=last_intent or preclasificacion or "General",
            pending_goal=None,
        )

    has_assistant_history = False
    if conversacion and getattr(conversacion, "history", None):
        has_assistant_history = any(getattr(msg, "role", None) == "assistant" for msg in conversacion.history)

    if has_assistant_history:
        return BotReply(
            text=(
                "Entendido. Para ayudarte mejor, dime qué objetivo tienes y cualquier detalle relevante "
                "(por ejemplo: edad, nivel de actividad, tiempo disponible o si tienes alguna condición)."
            ),
            intent=preclasificacion or last_intent or "General",
            pending_goal=None,
        )

    return BotReply(
        text=(
            f"👋 ¡Hola {nombre}! Puedo asistirte con síntomas, nutrición, rutinas de ejercicio y centros de salud. "
            "Cuéntame un poco más sobre lo que necesitas y lo revisamos."
        ),
        intent=preclasificacion or last_intent or "General",
        pending_goal=None,
    )



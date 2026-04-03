from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
import re
from typing import Dict, Iterable, Optional

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from saludapp.models import (
    BadgeType,
    ChatMessage,
    LabReport,
    MoodEntry,
    UserBadge,
    UserMetricSnapshot,
)

# Reglas básicas de insignias gestionadas sin un motor de reglas complejo.
BADGE_RULES = [
    {
        "slug": "hydration_streak_3",
        "name": "3 días hidratados",
        "description": "Registraste hidratación adecuada tres días seguidos.",
        "criteria": {"kind": "hydration_streak", "days": 3, "threshold": "2.0"},
    },
    {
        "slug": "sleep_consistency_7",
        "name": "Sueño consistente",
        "description": "Dormiste al menos 7 horas durante cinco días recientes.",
        "criteria": {"kind": "sleep_consistency", "days": 5, "threshold": "7.0"},
    },
]


def ensure_badge_catalog() -> Dict[str, BadgeType]:
    catalog = {badge.slug: badge for badge in BadgeType.objects.all()}
    missing = [rule for rule in BADGE_RULES if rule["slug"] not in catalog]
    if not missing:
        return catalog

    with transaction.atomic():
        for rule in missing:
            badge, _ = BadgeType.objects.get_or_create(
                slug=rule["slug"],
                defaults={
                    "name": rule["name"],
                    "description": rule["description"],
                    "criteria": rule["criteria"],
                },
            )
            catalog[badge.slug] = badge
    return catalog


def extract_metrics(metadata: Optional[Dict]) -> Dict[str, Decimal]:
    if not isinstance(metadata, dict):
        return {}
    metrics = metadata.get("metrics")
    if not isinstance(metrics, dict):
        return {}

    payload: Dict[str, Decimal] = {}
    for key in ("bmi", "hydration_liters", "sleep_hours"):
        value = metrics.get(key)
        if value is None:
            continue
        try:
            payload[key] = Decimal(str(value))
        except Exception:
            continue
    return payload


def record_message_snapshot(message: ChatMessage) -> None:
    metrics = extract_metrics(message.metadata)
    if not metrics:
        return

    UserMetricSnapshot.objects.create(
        user=message.conversation.user,
        captured_at=timezone.localdate(),
        source=UserMetricSnapshot.SOURCE_CHAT,
        metadata={"message_id": message.id},
        **metrics,
    )
    evaluate_badges(message.conversation.user)


def _parse_decimal(value: str) -> Optional[Decimal]:
    try:
        return Decimal(str(value).replace(",", "."))
    except (ValueError, TypeError, InvalidOperation):
        return None


def parse_metrics_from_text(text: str) -> Dict[str, Decimal]:
    if not text:
        return {}
    lowered = text.lower()
    payload: Dict[str, Decimal] = {}

    hydration_match = re.search(r"(\d+[\.,]?\d*)\s*(?:l|litro|litros)", lowered)
    if hydration_match:
        hydration_value = _parse_decimal(hydration_match.group(1))
        if hydration_value is not None:
            payload["hydration_liters"] = hydration_value

    sleep_match = re.search(r"(\d+[\.,]?\d*)\s*(?:h|hora|horas)", lowered)
    if sleep_match:
        sleep_value = _parse_decimal(sleep_match.group(1))
        if sleep_value is not None:
            payload["sleep_hours"] = sleep_value

    bmi_match = re.search(r"imc\s*(?:es|=|:)?\s*(\d+[\.,]?\d*)", lowered)
    if bmi_match:
        bmi_value = _parse_decimal(bmi_match.group(1))
        if bmi_value is not None:
            payload["bmi"] = bmi_value

    return payload


def record_user_message_metrics(message: ChatMessage) -> None:
    metrics = parse_metrics_from_text(message.content)
    if not metrics:
        return

    snapshot = UserMetricSnapshot.objects.create(
        user=message.conversation.user,
        captured_at=timezone.localdate(),
        source=UserMetricSnapshot.SOURCE_SELF_REPORT,
        metadata={"message_id": message.id, "origin": "user_text"},
        **metrics,
    )
    evaluate_badges(snapshot.user)


def record_self_report(user, *, captured_at: date, hydration: Optional[Decimal], sleep: Optional[Decimal], bmi: Optional[Decimal]) -> UserMetricSnapshot:
    snapshot = UserMetricSnapshot.objects.create(
        user=user,
        captured_at=captured_at,
        hydration_liters=hydration,
        sleep_hours=sleep,
        bmi=bmi,
        source=UserMetricSnapshot.SOURCE_SELF_REPORT,
    )
    evaluate_badges(user)
    return snapshot


def register_mood(user, value: int, note: str = "") -> MoodEntry:
    entry = MoodEntry.objects.create(user=user, value=value, note=note)
    return entry


def evaluate_badges(user) -> Iterable[UserBadge]:
    catalog = ensure_badge_catalog()
    earned = []
    snapshots = list(
        UserMetricSnapshot.objects.filter(user=user)
        .order_by("-captured_at")
        .values("captured_at", "hydration_liters", "sleep_hours")
    )
    if not snapshots:
        return earned

    today = timezone.localdate()
    by_date = {item["captured_at"]: item for item in snapshots}

    for rule in BADGE_RULES:
        badge = catalog.get(rule["slug"])
        if not badge or not badge.is_active:
            continue
        if UserBadge.objects.filter(user=user, badge=badge).exists():
            continue

        criteria = rule["criteria"]
        kind = criteria.get("kind")
        days_required = int(criteria.get("days", 0))
        threshold = Decimal(str(criteria.get("threshold", "0")))

        if kind == "hydration_streak" and _has_streak(by_date, today, days_required, "hydration_liters", threshold):
            earned.append(_award_badge(user, badge, "Hidratación constante"))
        elif kind == "sleep_consistency" and _meets_consistency(by_date, days_required, "sleep_hours", threshold):
            earned.append(_award_badge(user, badge, "Sueño equilibrado"))

    return earned


def _has_streak(by_date: Dict[date, Dict], today: date, days_required: int, field: str, threshold: Decimal) -> bool:
    for offset in range(days_required):
        day = today - timedelta(days=offset)
        entry = by_date.get(day)
        if not entry:
            return False
        value = entry.get(field)
        if value is None or Decimal(str(value)) < threshold:
            return False
    return True


def _meets_consistency(by_date: Dict[date, Dict], days_required: int, field: str, threshold: Decimal) -> bool:
    count = 0
    for record in by_date.values():
        value = record.get(field)
        if value is None:
            continue
        if Decimal(str(value)) >= threshold:
            count += 1
        if count >= days_required:
            return True
    return False


def _award_badge(user, badge: BadgeType, notes: str) -> UserBadge:
    awarded, _ = UserBadge.objects.get_or_create(user=user, badge=badge, defaults={"notes": notes})
    return awarded


def latest_mood(user) -> Optional[MoodEntry]:
    return MoodEntry.objects.filter(user=user).order_by("-created_at").first()


def mood_tone_context(user) -> str:
    entry = latest_mood(user)
    if not entry:
        return "neutral"
    if entry.value <= 2:
        return "cuidado"
    if entry.value >= 4:
        return "positivo"
    return "neutral"


def record_lab_upload(form, *, user) -> LabReport:
    instance: LabReport = form.save(commit=False)
    instance.user = user
    instance.save()
    notify_lab_upload(instance)
    return instance


def notify_lab_upload(report: LabReport) -> None:
    recipients = [email for email in getattr(settings, "LAB_ALERT_RECIPIENTS", []) if email]
    if not recipients:
        return

    subject = f"Nuevo estudio cargado por {report.user.get_full_name() or report.user.username}"
    message_lines = [
        "Se registró un nuevo archivo en el panel de salud.",
        f"Usuario: {report.user.get_full_name() or report.user.username}",
        f"Archivo: {report.file.name}",
        f"Descripción: {report.description or 'Sin descripción'}",
        "",
        "Este mensaje es informativo. Revisa el panel clínico antes de emitir recomendaciones." ,
    ]
    send_mail(
        subject,
        "\n".join(message_lines),
        getattr(settings, "DEFAULT_FROM_EMAIL", "no-reply@salud-ia.local"),
        recipients,
        fail_silently=True,
    )
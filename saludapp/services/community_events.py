from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, List, Sequence

from django.utils import timezone

from ..models import HealthCampaign, HealthCampaignOccurrence

MONTH_SHORT = [
    "ene",
    "feb",
    "mar",
    "abr",
    "may",
    "jun",
    "jul",
    "ago",
    "sep",
    "oct",
    "nov",
    "dic",
]


@dataclass
class CampaignCard:
    title: str
    summary: str
    start_date: str
    end_date: str
    status: str
    municipality: str
    department: str
    location: str
    registration_url: str
    reference_url: str
    cover_image: str
    sponsor: str
    campaign_type: str
    slug: str
    occurrences: Sequence[dict]


def _today():
    return timezone.localdate()


def _serialize_datetime(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def _format_date(value) -> str:
    return value.strftime("%d/%m/%Y") if value else ""


def _format_spanish_month(value) -> str:
    if not value:
        return ""
    return MONTH_SHORT[value.month - 1]


def serialize_occurrence(occurrence: HealthCampaignOccurrence) -> dict:
    return {
        "date": occurrence.date,
        "date_label": _format_date(occurrence.date),
        "day": f"{occurrence.date.day:02d}",
        "month": _format_spanish_month(occurrence.date),
        "start_time": occurrence.start_time.strftime("%H:%M") if occurrence.start_time else None,
        "end_time": occurrence.end_time.strftime("%H:%M") if occurrence.end_time else None,
        "municipality": occurrence.municipality or occurrence.campaign.municipality,
        "location_name": occurrence.location_name or occurrence.campaign.location_name,
        "venue": occurrence.venue,
        "address": occurrence.address or occurrence.campaign.address,
        "reference_point": occurrence.reference_point,
        "notes": occurrence.notes,
        "has_mobile_clinic": occurrence.has_mobile_clinic,
        "is_virtual": occurrence.is_virtual,
    }


def serialize_campaign(campaign: HealthCampaign, limit_occurrences: int | None = 3) -> CampaignCard:
    occurrences_qs = campaign.occurrences.filter(is_active=True).order_by("date", "start_time")
    if limit_occurrences is not None:
        occurrences_qs = occurrences_qs[:limit_occurrences]
    occurrences = [serialize_occurrence(occ) for occ in occurrences_qs]

    return CampaignCard(
        title=campaign.title,
        summary=campaign.summary,
        start_date=_format_date(campaign.start_date),
        end_date=_format_date(campaign.end_date),
        status=campaign.status_label,
        municipality=campaign.municipality or "",
        department=campaign.department or "",
        location=campaign.location_name or "",
        registration_url=campaign.registration_url,
        reference_url=campaign.reference_url,
        cover_image=campaign.cover_image,
        sponsor=campaign.sponsor,
        campaign_type=campaign.campaign_type,
        slug=campaign.slug,
        occurrences=occurrences,
    )


def get_campaign_page_context(limit_recent: int = 6) -> dict:
    today = _today()
    base_qs = (
        HealthCampaign.objects.filter(is_published=True)
        .order_by("start_date", "title")
        .prefetch_related("occurrences")
    )

    active_cards: List[CampaignCard] = []
    upcoming_cards: List[CampaignCard] = []

    for campaign in base_qs:
        card = serialize_campaign(campaign)
        if campaign.start_date <= today <= campaign.end_date:
            active_cards.append(card)
        elif campaign.start_date > today:
            upcoming_cards.append(card)

    recent_qs = (
        HealthCampaign.objects.filter(is_published=True, end_date__lt=today)
        .order_by("-end_date")
        .prefetch_related("occurrences")[:limit_recent]
    )
    recent_cards = [serialize_campaign(c) for c in recent_qs]

    return {
        "active_campaigns": active_cards,
        "upcoming_campaigns": upcoming_cards,
        "recent_campaigns": recent_cards,
    }


def _group_occurrences_by_date(occurrences: Iterable[HealthCampaignOccurrence]) -> List[dict]:
    grouped: dict = defaultdict(list)
    for occurrence in occurrences:
        grouped[occurrence.date].append(occurrence)

    timeline = []
    for date_key in sorted(grouped.keys()):
        items = grouped[date_key]
        serialized = [serialize_occurrence(item) for item in items]
        timeline.append(
            {
                "date": date_key,
                "day": f"{date_key.day:02d}",
                "month": _format_spanish_month(date_key),
                "has_mobile_services": any(item.has_mobile_clinic for item in items),
                "occurrences": serialized,
            }
        )
    return timeline


def get_fair_page_context() -> dict:
    today = _today()
    base_filters = {
        "campaign__is_published": True,
        "campaign__campaign_type": HealthCampaign.TYPE_FAIR,
        "is_active": True,
    }

    upcoming_qs = (
        HealthCampaignOccurrence.objects.filter(**base_filters, date__gte=today)
        .select_related("campaign")
        .order_by("date", "start_time")
    )
    occurrences: List[HealthCampaignOccurrence] = list(upcoming_qs)

    if not occurrences:
        fallback_start = today - timedelta(days=60)
        fallback_qs = (
            HealthCampaignOccurrence.objects.filter(
                **base_filters, date__range=(fallback_start, today)
            )
            .select_related("campaign")
            .order_by("date", "start_time")
        )
        occurrences = list(fallback_qs)

    timeline = _group_occurrences_by_date(occurrences)
    featured_campaigns = (
        HealthCampaign.objects.filter(
            campaign_type=HealthCampaign.TYPE_FAIR,
            is_published=True,
            end_date__gte=today,
        )
        .order_by("start_date")
        .prefetch_related("occurrences")
    )
    featured_fairs = [serialize_campaign(c) for c in featured_campaigns[:3]]

    if not featured_fairs and occurrences:
        fallback_campaigns = (
            HealthCampaign.objects.filter(
                campaign_type=HealthCampaign.TYPE_FAIR,
                is_published=True,
                end_date__lt=today,
                end_date__gte=today - timedelta(days=60),
            )
            .order_by("-end_date")
            .prefetch_related("occurrences")
        )
        featured_fairs = [serialize_campaign(c) for c in fallback_campaigns[:3]]

    return {
        "timeline": timeline,
        "featured_fairs": featured_fairs,
    }


def get_highlighted_campaigns(limit: int = 3) -> List[CampaignCard]:
    today = _today()
    campaigns = (
        HealthCampaign.objects.filter(
            is_published=True,
            highlight_in_header=True,
            end_date__gte=today,
        )
        .order_by("start_date")
        .prefetch_related("occurrences")[:limit]
    )
    return [serialize_campaign(c) for c in campaigns]


def get_campaigns_for_chat(limit: int = 3) -> List[dict]:
    today = _today()
    campaigns = (
        HealthCampaign.objects.filter(
            is_published=True,
            surface_in_chatbot=True,
            end_date__gte=today,
        )
        .order_by("start_date")
        .prefetch_related("occurrences")[:limit]
    )
    cards = []
    for campaign in campaigns:
        card = serialize_campaign(campaign, limit_occurrences=2)
        safe_occurrences = []
        for occ in card.occurrences:
            safe_occurrences.append({key: _serialize_datetime(value) for key, value in occ.items()})
        cards.append(
            {
                "title": card.title,
                "summary": card.summary,
                "status": card.status,
                "start_date": card.start_date,
                "end_date": card.end_date,
                "municipality": card.municipality,
                "department": card.department,
                "location": card.location,
                "registration_url": card.registration_url,
                "reference_url": card.reference_url,
                "cover_image": card.cover_image,
                "occurrences": safe_occurrences,
            }
        )
    return cards
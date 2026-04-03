from __future__ import annotations

from typing import List, Optional

from ..models import HealthCenter


def _serialize_center(center: HealthCenter) -> dict:
    return {
        "name": center.name,
        "center_type": center.center_type,
        "department": center.department,
        "municipality": center.municipality,
        "address": center.address,
        "scope": center.scope,
        "slug": center.slug,
    }


def get_health_centers(
    *,
    department: Optional[str] = None,
    municipality: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[dict]:
    qs = HealthCenter.objects.filter(is_active=True)
    if department:
        qs = qs.filter(department__iexact=department)
    if municipality:
        qs = qs.filter(municipality__iexact=municipality)
    qs = qs.order_by("department", "municipality", "name")
    if limit:
        qs = qs[:limit]
    return [_serialize_center(center) for center in qs]


def get_health_centers_for_chat(
    *,
    department: Optional[str] = None,
    municipality: Optional[str] = None,
    limit: int = 5,
) -> List[dict]:
    centers = get_health_centers(department=department, municipality=municipality, limit=limit)
    if centers:
        return centers
    if municipality:
        centers = get_health_centers(department=department, limit=limit)
    if centers:
        return centers
    return get_health_centers(limit=limit)

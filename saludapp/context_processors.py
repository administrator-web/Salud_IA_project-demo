from __future__ import annotations

from .services.community_events import get_highlighted_campaigns


def campaign_alerts(request):
    """Incluye campañas destacadas para mostrar avisos globales."""
    alerts = get_highlighted_campaigns(limit=3)
    return {"campaign_alerts": alerts}

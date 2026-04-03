# Generated manually to seed a sample yellow fever vaccination campaign

from __future__ import annotations

from datetime import date

from django.db import migrations


def seed_sample_campaign(apps, schema_editor):
    HealthCampaign = apps.get_model("saludapp", "HealthCampaign")
    HealthCampaignOccurrence = apps.get_model("saludapp", "HealthCampaignOccurrence")

    campaign_defaults = {
        "title": "Campaña Nacional de Vacunación contra la Fiebre Amarilla",
        "summary": (
            "El MINSA avanza con la jornada nacional de inmunización contra la fiebre amarilla, "
            "registrando más de 100 mil dosis aplicadas y cubriendo territorios estratégicos."
        ),
        "description": (
            "La campaña iniciada el 18 de agosto de 2025 garantiza la protección del personal que opera "
            "en fronteras, turismo, transporte internacional y organismos de seguridad, además de fortalecer "
            "la vigilancia epidemiológica en todo el territorio nacional."
        ),
        "campaign_type": "vaccination",
        "sponsor": "Ministerio de Salud (MINSA)",
        "department": "Cobertura nacional",
        "municipality": "Managua",
        "location_name": "Centros de salud y puestos estratégicos",
        "address": "Red Primaria del MINSA",
        "registration_url": "https://www.minsa.gob.ni",
        "reference_url": "https://www.prensa-latina.cu/2025/10/09/nicaragua-avanza-campana-contra-la-fiebre-amarilla",
        "cover_image": "img/slide11.jpg",
        "contact_phone": "+505-2250-6090",
        "start_date": date(2025, 8, 18),
        "end_date": date(2025, 11, 30),
        "is_featured": True,
        "is_published": True,
        "highlight_in_header": True,
        "surface_in_chatbot": True,
    }

    campaign, _created = HealthCampaign.objects.update_or_create(
        slug="vacunacion-fiebre-amarilla-2025",
        defaults=campaign_defaults,
    )

    occurrences = [
        {
            "date": date(2025, 10, 12),
            "municipality": "Managua",
            "location_name": "Centro de Salud Silvia Ferrufino",
            "venue": "Jornada móvil",
            "notes": "Prioridad para personal fronterizo y turístico.",
            "has_mobile_clinic": True,
        },
        {
            "date": date(2025, 10, 15),
            "municipality": "Rivas",
            "location_name": "Puesto de Salud Peñas Blancas",
            "venue": "Puesto fronterizo",
            "notes": "Cobertura a transportistas internacionales.",
            "has_mobile_clinic": True,
        },
        {
            "date": date(2025, 10, 20),
            "municipality": "San Juan del Sur",
            "location_name": "Malecón Turístico",
            "venue": "Puesto temporal",
            "notes": "Atención a guías turísticos y guardabosques del MARENA.",
            "has_mobile_clinic": True,
        },
    ]

    for occ in occurrences:
        HealthCampaignOccurrence.objects.update_or_create(
            campaign=campaign,
            date=occ["date"],
            defaults={
                "start_time": None,
                "end_time": None,
                "municipality": occ["municipality"],
                "location_name": occ["location_name"],
                "venue": occ.get("venue", ""),
                "address": campaign.address,
                "reference_point": "",
                "notes": occ.get("notes", ""),
                "has_mobile_clinic": occ.get("has_mobile_clinic", False),
                "is_virtual": False,
                "is_active": True,
            },
        )


def unseed_sample_campaign(apps, schema_editor):
    HealthCampaign = apps.get_model("saludapp", "HealthCampaign")
    campaign = HealthCampaign.objects.filter(slug="vacunacion-fiebre-amarilla-2025").first()
    if campaign:
        campaign.occurrences.all().delete()
        campaign.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("saludapp", "0004_healthcampaign_healthcampaignoccurrence"),
    ]

    operations = [
        migrations.RunPython(seed_sample_campaign, unseed_sample_campaign),
    ]

from __future__ import annotations

from datetime import date

from django.db import migrations

FAIR_SLUG = "ferias-salud-masatepe-2025"

FAIR_DEFAULTS = {
    "title": "Agenda Territorial Masatepe",
    "summary": "Brigadas comunitarias recorren barrios de Masatepe con promoción y control preventivo.",
    "description": (
        "Programa intensivo coordinado por el SILAIS Masaya para acercar consultas generales, vacunación y"
        " seguimiento a pacientes crónicos en los barrios y comarcas de Masatepe durante septiembre y octubre 2025."
    ),
    "campaign_type": "fair",
    "sponsor": "SILAIS Masaya",
    "department": "Masaya",
    "municipality": "Masatepe",
    "location_name": "Barrios y comarcas de Masatepe",
    "address": "Masatepe, Masaya",
    "registration_url": "https://www.minsa.gob.ni/agenda/ferias",
    "reference_url": "https://www.minsa.gob.ni/category/ferias-de-salud",
    "cover_image": "img/feria-masatepe.jpg",
    "contact_phone": "+505-2521-4010",
    "start_date": date(2025, 9, 1),
    "end_date": date(2025, 10, 3),
    "is_featured": True,
    "is_published": True,
    "highlight_in_header": False,
    "surface_in_chatbot": True,
}

OCCURRENCES = [
    (date(2025, 9, 1), "El Paraíso", "Sin clínicas móviles"),
    (date(2025, 9, 1), "San Isidro", "Sin clínicas móviles"),
    (date(2025, 9, 2), "Villa Hábitat", "Sin clínicas móviles"),
    (date(2025, 9, 2), "La Granjita", "Sin clínicas móviles"),
    (date(2025, 9, 3), "Cmca. San José", "Código territorial 054"),
    (date(2025, 9, 4), "El Crucero", "Sin clínicas móviles"),
    (date(2025, 9, 4), "Los Velásquez – Los Guidos", "Sin clínicas móviles"),
    (date(2025, 9, 8), "Los Velásquez – El Pochote", "Sin clínicas móviles"),
    (date(2025, 9, 8), "Reparto Harold Rosales", "Sin clínicas móviles"),
    (date(2025, 9, 9), "Cristo Rey – El Pochote", "Sin clínicas móviles"),
    (date(2025, 9, 10), "El Guarumo", "Sin clínicas móviles"),
    (date(2025, 9, 11), "Reparto Masatepe", "Sin clínicas móviles"),
    (date(2025, 9, 13), "Las Marías", "Código territorial 041"),
    (date(2025, 9, 16), "El Georgino Andrade", "Sin clínicas móviles"),
    (date(2025, 9, 16), "Los Ampié", "Sin clínicas móviles"),
    (date(2025, 9, 17), "El Pochote", "Sin clínicas móviles"),
    (date(2025, 9, 18), "Los Ángeles", "Sin clínicas móviles"),
    (date(2025, 9, 18), "Villa Progreso", "Sin clínicas móviles"),
    (date(2025, 9, 20), "Plaza Manuel Sánchez", "Feria de crónicos 054"),
    (date(2025, 9, 22), "Los Mangos", "Sin clínicas móviles"),
    (date(2025, 9, 23), "El Higuerón", "Sin clínicas móviles"),
    (date(2025, 9, 24), "Nuevo Amanecer 1", "Código territorial 054"),
    (date(2025, 9, 25), "José Benito Escobar", "Código territorial 085"),
    (date(2025, 9, 26), "Nimboja", "Sin clínicas móviles"),
    (date(2025, 9, 29), "Cmca. Macario Brenes", "Código territorial 041"),
    (date(2025, 9, 30), "Los Chirinos", "Sin clínicas móviles"),
    (date(2025, 10, 1), "El Recreo", "Sin clínicas móviles"),
    (date(2025, 10, 1), "Mirazul del Llano", "Sin clínicas móviles"),
    (date(2025, 10, 2), "Benjamín Mercado", "Sin clínicas móviles"),
    (date(2025, 10, 3), "Mercado Municipal", "Sin clínicas móviles"),
]


def seed_masatepe_fairs(apps, schema_editor):
    HealthCampaign = apps.get_model("saludapp", "HealthCampaign")
    HealthCampaignOccurrence = apps.get_model("saludapp", "HealthCampaignOccurrence")

    campaign, _created = HealthCampaign.objects.update_or_create(
        slug=FAIR_SLUG,
        defaults=FAIR_DEFAULTS,
    )

    campaign.occurrences.filter(is_active=True).delete()

    for item_date, location_name, notes in OCCURRENCES:
        HealthCampaignOccurrence.objects.create(
            campaign=campaign,
            date=item_date,
            municipality="Masatepe",
            location_name=location_name,
            venue="",
            address=campaign.address,
            notes=notes,
            has_mobile_clinic="Sin clínicas" not in notes and "Feria" in notes,
            is_active=True,
        )


def unseed_masatepe_fairs(apps, schema_editor):
    HealthCampaign = apps.get_model("saludapp", "HealthCampaign")
    campaign = HealthCampaign.objects.filter(slug=FAIR_SLUG).first()
    if campaign:
        campaign.occurrences.all().delete()
        campaign.delete()


class Migration(migrations.Migration):

    dependencies = [
        ("saludapp", "0008_seed_managua_health_centers"),
    ]

    operations = [
        migrations.RunPython(seed_masatepe_fairs, unseed_masatepe_fairs),
    ]

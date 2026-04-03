from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("saludapp", "0009_seed_masatepe_health_fairs"),
    ]

    operations = [
        migrations.CreateModel(
            name="PublicFairCard",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("month", models.CharField(max_length=40)),
                ("date_label", models.CharField(max_length=40)),
                ("title", models.CharField(max_length=120)),
                ("detail", models.CharField(max_length=255)),
                ("location", models.CharField(max_length=120)),
                (
                    "badge",
                    models.CharField(
                        choices=[("Specialized Attention", "Specialized Attention"), ("No Clinics", "No Clinics")],
                        max_length=30,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="published_fair_cards",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
            },
        ),
    ]

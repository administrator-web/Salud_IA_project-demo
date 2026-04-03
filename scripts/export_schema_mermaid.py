#!/usr/bin/env python3
"""Export the Django model schema as a Mermaid class diagram.

Run:
    python scripts/export_schema_mermaid.py > schema.mmd

Then you can feed ``schema.mmd`` to any Mermaid-enabled renderer (or an
LLM) to generate a visual diagram of the whole database.
"""

from __future__ import annotations

import os
import sys
from collections import defaultdict

import django
from django.apps import apps
from django.db import models

# Ensure Django knows which settings module to load.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "saludia.settings")

django.setup()

MERMAID_HEADER = "classDiagram"


def field_signature(field: models.Field) -> str:
    """Return a compact signature ``name: Type`` for a model field."""
    field_type = field.__class__.__name__
    if isinstance(field, models.ForeignKey):
        field_type = f"FK -> {field.related_model.__name__}"
    elif isinstance(field, models.OneToOneField):
        field_type = f"O2O -> {field.related_model.__name__}"
    elif isinstance(field, models.ManyToManyField):
        field_type = f"M2M -> {field.related_model.__name__}"
    return f"{field.name}: {field_type}"


def get_model_name(model: type[models.Model]) -> str:
    return f"{model._meta.app_label}.{model.__name__}"


def main() -> int:
    classes: list[str] = [MERMAID_HEADER]
    relations: set[tuple[str, str, str]] = set()

    for model in apps.get_models():
        model_name = get_model_name(model)
        class_lines = [f"    class {model_name.replace('.', '_')} {{"]

        for field in model._meta.get_fields():
            # Skip reverse relations; Mermaid will show them via FK/O2O entries.
            if field.auto_created and not field.concrete:
                continue

            class_lines.append(f"        +{field_signature(field)}")

            if isinstance(field, models.ForeignKey):
                relations.add(
                    (
                        model_name.replace('.', '_'),
                        field.related_model._meta.app_label + '_' + field.related_model.__name__,
                        "-->",
                    )
                )
            elif isinstance(field, models.OneToOneField):
                relations.add(
                    (
                        model_name.replace('.', '_'),
                        field.related_model._meta.app_label + '_' + field.related_model.__name__,
                        "<-->",
                    )
                )
            elif isinstance(field, models.ManyToManyField):
                relations.add(
                    (
                        model_name.replace('.', '_'),
                        field.related_model._meta.app_label + '_' + field.related_model.__name__,
                        "--",  # Mermaid uses double dash for association
                    )
                )

        class_lines.append("    }")
        classes.extend(class_lines)

    for left, right, arrow in sorted(relations):
        classes.append(f"    {left} {arrow} {right}")

    sys.stdout.write("\n".join(classes) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

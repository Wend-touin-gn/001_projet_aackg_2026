import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.db import transaction
from graphe.models import VersionGraphe, Fait, Entite, TypeEntite


with transaction.atomic():

    versions = list(VersionGraphe.objects.all())

    for version in versions:

        faits = list(Fait.objects.filter(version=version))

        entites_ids = set()

        for fait in faits:
            entites_ids.add(fait.sujet_id)

            if fait.objet_id is not None:
                entites_ids.add(fait.objet_id)

        anciennes_entites = Entite.objects.filter(
            id__in=entites_ids
        ).select_related("type")

        mapping_entites = {}

        for ancienne_entite in anciennes_entites:

            ancien_type = ancienne_entite.type

            nouveau_type, _ = TypeEntite.objects.get_or_create(
                code=ancien_type.code,
                version=version,
                defaults={
                    "libelle": ancien_type.libelle
                }
            )

            nouvelle_entite, _ = Entite.objects.get_or_create(
                nom=ancienne_entite.nom,
                type=nouveau_type,
                version=version,
                defaults={
                    "fictive": ancienne_entite.fictive,
                    "uri": ancienne_entite.uri
                }
            )

            mapping_entites[ancienne_entite.id] = nouvelle_entite

        for fait in faits:

            fait.sujet = mapping_entites[fait.sujet_id]

            if fait.objet_id is not None:
                fait.objet = mapping_entites[fait.objet_id]

        Fait.objects.bulk_update(
            faits,
            ["sujet", "objet"]
        )

        print(
            f"Version {version.code} isolée : "
            f"{len(faits)} faits, "
            f"{len(mapping_entites)} entités."
        )

    print("Isolation terminée.")

import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from graphe.models import VersionGraphe, Fait, Entite, TypeEntite

versions = VersionGraphe.objects.all()

for version in versions:
    faits = Fait.objects.filter(version=version)
    entites = Entite.objects.filter(version=version)
    types = TypeEntite.objects.filter(version=version)

    print(
        version.code,
        "| Faits :", faits.count(),
        "| Entités :", entites.count(),
        "| Types :", types.count()
    )


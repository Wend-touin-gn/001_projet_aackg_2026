
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from graphe.services import obtenir_graphe_actif, obtenir_faits_graphe_actif

version = obtenir_graphe_actif()
faits = obtenir_faits_graphe_actif()

print("Graphe actif :", version.code)
print("Nombre de faits :", faits.count())

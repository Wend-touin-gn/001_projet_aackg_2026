import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()
from django.db import transaction

from graphe.models import (
    VersionGraphe,
    TypeEntite,
    Relation,
    Entite,
    Fait,
    Regle,
)

from graphe.services import obtenir_graphe_actif


with transaction.atomic():

    # Vérifier que les versions de démonstration
    # n'existent pas déjà.
    if VersionGraphe.objects.filter(
        code__in=["v0.2-test", "v1.0"]
    ).exists():
        raise ValueError(
            "Les versions de démonstration existent déjà. "
            "Ne relance pas ce script."
        )

    # Récupérer les types du graphe actif.
    actif = obtenir_graphe_actif()

    type_ville_actif = TypeEntite.objects.get(
        version=actif,
        code="ville"
    )

    type_region_actif = TypeEntite.objects.get(
        version=actif,
        code="region"
    )

    # Créer les versions de test.
    v02 = VersionGraphe.objects.create(
        code="v0.2-test",
        gelee=False
    )

    v10 = VersionGraphe.objects.create(
        code="v1.0",
        gelee=False
    )

    # Créer les types propres à chaque version.
    def creer_types(version):

        ville = TypeEntite.objects.create(
            code="ville",
            libelle="Ville",
            version=version
        )

        region = TypeEntite.objects.create(
            code="region",
            libelle="Région",
            version=version
        )

        return ville, region

    ville02, region02 = creer_types(v02)
    ville10, region10 = creer_types(v10)

    # Créer une relation réservée au test.
    relation_test = Relation.objects.create(
        code="seance6_test",
        libelle="relation de test"
    )

    # --------------------------------------
    # VERSION v0.2-test : TROIS VIOLATIONS
    # --------------------------------------

    region_a = Entite.objects.create(
        nom="Région test A",
        type=region02,
        version=v02
    )

    region_b = Entite.objects.create(
        nom="Région test B",
        type=region02,
        version=v02
    )

    ville_a = Entite.objects.create(
        nom="Ville test A",
        type=ville02,
        version=v02
    )

    ville_b = Entite.objects.create(
        nom="Ville test B",
        type=ville02,
        version=v02
    )

    # Violation 1 : le sujet devrait être une ville.
    Fait.objects.create(
        version=v02,
        sujet=region_a,
        relation=relation_test,
        objet=region_b
    )

    # Violation 2 : l'objet devrait être une région.
    Fait.objects.create(
        version=v02,
        sujet=ville_a,
        relation=relation_test,
        objet=ville_b
    )

    # Ce troisième fait est correct en termes de types,
    # mais il provoque une violation de cardinalité :
    # Ville A possède deux objets pour la même relation.
    Fait.objects.create(
        version=v02,
        sujet=ville_a,
        relation=relation_test,
        objet=region_b
    )

    # --------------------------------------
    # VERSION v1.0 : AUCUNE VIOLATION
    # --------------------------------------

    ville_ok = Entite.objects.create(
        nom="Ville valide",
        type=ville10,
        version=v10
    )

    region_ok = Entite.objects.create(
        nom="Région valide",
        type=region10,
        version=v10
    )

    Fait.objects.create(
        version=v10,
        sujet=ville_ok,
        relation=relation_test,
        objet=region_ok
    )

    # Créer la règle de démonstration.
    # Les types de référence appartiennent au graphe actif.
    Regle.objects.create(
        relation=relation_test,
        type_sujet=type_ville_actif,
        type_objet=type_region_actif,
        max_objets=1,
        active=True
    )

    # Figer la version correcte après sa création.
    v10.gelee = True
    v10.save(update_fields=["gelee"])


print("Données de démonstration créées.")
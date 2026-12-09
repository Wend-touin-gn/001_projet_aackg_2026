
import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from graphe.models import (
    VersionGraphe,
    TypeEntite,
    Entite,
    Relation,
    Fait,
)


class Command(BaseCommand):
    help = "Importe le graphe du professeur depuis un fichier CSV."

    def handle(self, *args, **options):

        chemin_csv = Path("graphe_v1.csv")

        if not chemin_csv.exists():
            raise CommandError(
                "Le fichier graphe_v1.csv est introuvable à la racine du projet."
            )

        code_version = "prof-v1"

        if VersionGraphe.objects.filter(code=code_version).exists():
            raise CommandError(
                "La version prof-v1 existe déjà. "
                "Importation annulée pour éviter les doublons."
            )

        colonnes_requises = {
            "sujet",
            "type_sujet",
            "relation",
            "objet",
            "type_objet",
            "source",
            "fictif",
        }

        with chemin_csv.open("r", encoding="utf-8-sig", newline="") as fichier:
            lecteur = csv.DictReader(fichier)

            if not colonnes_requises.issubset(set(lecteur.fieldnames or [])):
                raise CommandError(
                    "Les colonnes du CSV ne correspondent pas au format attendu."
                )

            lignes = list(lecteur)

        if not lignes:
            raise CommandError("Le fichier CSV est vide.")

        with transaction.atomic():

            version = VersionGraphe.objects.create(
                code=code_version,
                gelee=False,
            )

            types_cache = {}
            entites_cache = {}
            relations_cache = {}

            faits_crees = 0

            for numero, ligne in enumerate(lignes, start=2):

                sujet_nom = ligne["sujet"].strip()
                sujet_type = ligne["type_sujet"].strip()

                relation_nom = ligne["relation"].strip()

                objet_nom = ligne["objet"].strip()
                objet_type = ligne["type_objet"].strip()

                source = ligne["source"].strip()
                fictif = ligne["fictif"].strip()

                if not all([
                    sujet_nom,
                    sujet_type,
                    relation_nom,
                    objet_nom,
                    objet_type,
                ]):
                    raise CommandError(
                        f"Valeur manquante à la ligne {numero}."
                    )

                if fictif not in {"0", "1"}:
                    raise CommandError(
                        f"Valeur fictif invalide à la ligne {numero}."
                    )

                fictif_bool = fictif == "1"

                # 1. Création ou récupération du type
                def obtenir_type(libelle):

                    code = slugify(libelle)

                    if code not in types_cache:
                        type_obj, _ = TypeEntite.objects.get_or_create(
                            code=code,
                            version=version,
                            defaults={"libelle": libelle},
                        )

                        types_cache[code] = type_obj

                    return types_cache[code]

                type_s = obtenir_type(sujet_type)
                type_o = obtenir_type(objet_type)

                # 2. Création ou récupération de l'entité
                def obtenir_entite(nom, type_obj):

                    cle = (nom, type_obj.pk)

                    if cle not in entites_cache:
                        entite, _ = Entite.objects.get_or_create(
                            nom=nom,
                            type=type_obj,
                            version=version,
                            defaults={
                                "fictive": False,
                                "uri": "",
                            },
                        )

                        entites_cache[cle] = entite

                    return entites_cache[cle]

                sujet = obtenir_entite(sujet_nom, type_s)
                objet = obtenir_entite(objet_nom, type_o)

                # 3. Création ou récupération de la relation
                relation_code = slugify(relation_nom)

                if relation_code not in relations_cache:

                    relation_obj, _ = Relation.objects.get_or_create(
                        code=relation_code,
                        defaults={"libelle": relation_nom},
                    )

                    relations_cache[relation_code] = relation_obj

                relation = relations_cache[relation_code]

                # 4. Création du fait
                Fait.objects.create(
                    version=version,
                    sujet=sujet,
                    relation=relation,
                    objet=objet,
                    valeur="",
                    source=source,
                    fictive=fictif_bool,
                )

                faits_crees += 1

            self.stdout.write(
                self.style.SUCCESS(
                    f"Importation réussie : {faits_crees} faits importés "
                    f"dans la version {version.code}."
                )
            )

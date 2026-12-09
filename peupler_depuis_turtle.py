import os
from pathlib import Path

from django.db import transaction
from django.core.exceptions import ValidationError

from rdflib import Graph, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL

from graphe.models import (
    TypeEntite,
    Entite,
    Relation,
    VersionGraphe,
    Fait
)


# =========================================================
# 1. PARAMETRES
# =========================================================

fichier = os.environ.get("FICHIER", "dschang.ttl")
code_version = os.environ.get("VERSION", "td3-rdf")

BASE_VOC = "https://aackg.issea.cm/vocabulaire/"
VOC = None


# =========================================================
# 2. LECTURE DU FICHIER TURTLE
# =========================================================

graphe_rdf = Graph()
graphe_rdf.parse(fichier, format="turtle")

print("Fichier Turtle chargé.")
print("Nombre de triplets RDF :", len(graphe_rdf))


# =========================================================
# 3. CREATION / RECUPERATION DE LA VERSION
# =========================================================

version, _ = VersionGraphe.objects.get_or_create(
    code=code_version
)

if version.gelee:
    raise ValidationError(
        f"La version {code_version} est gelée. "
        "Impossible d'y importer des données."
    )


# =========================================================
# 4. RECUPERATION DES LABELS
# =========================================================

def obtenir_label(uri):

    labels = list(graphe_rdf.objects(uri, RDFS.label))

    if labels:
        return str(labels[0])

    # Si aucun label n'existe, utiliser le dernier segment de l'URI
    return str(uri).split("/")[-1].split("#")[-1]


# =========================================================
# 5. IDENTIFICATION DES ENTITES RDF TYPOLOGIQUES
# =========================================================

entites_rdf = {}

for sujet, _, type_rdf in graphe_rdf.triples((None, RDF.type, None)):

    if not isinstance(sujet, URIRef):
        continue

    # On ne retient que les types du vocabulaire AACKG
    if not str(type_rdf).startswith(BASE_VOC):
        continue

    code_type = str(type_rdf).replace(BASE_VOC, "")

    type_django, _ = TypeEntite.objects.get_or_create(
        code=code_type,
        defaults={
            "libelle": code_type.replace("_", " ")
        }
    )

    nom_entite = obtenir_label(sujet)

    # Recherche ou création de l'entité
    entite, _ = Entite.objects.get_or_create(
        nom=nom_entite,
        defaults={
            "type": type_django
        }
    )

    # Recherche d'un alignement externe owl:sameAs
    uri_externe = graphe_rdf.value(sujet, OWL.sameAs)

    if uri_externe and not entite.uri:

        entite.uri = str(uri_externe)
        entite.save()

    # Correspondance URI RDF -> objet Django
    entites_rdf[sujet] = entite


print("Entités identifiées :", len(entites_rdf))


# =========================================================
# 6. CREATION / RECUPERATION DES RELATIONS
# =========================================================

relations_rdf = {}

for _, predicat, _ in graphe_rdf:

    if not isinstance(predicat, URIRef):
        continue

    if not str(predicat).startswith(BASE_VOC):
        continue

    code_relation = str(predicat).replace(BASE_VOC, "")

    # Exclusion des propriétés de structure RDF
    if code_relation in ["site", "region", "zone", "culture", "stade"]:
        continue

    relation, _ = Relation.objects.get_or_create(
        code=code_relation,
        defaults={
            "libelle": code_relation.replace("_", " ")
        }
    )

    relations_rdf[predicat] = relation


print("Relations identifiées :", len(relations_rdf))


# =========================================================
# 7. IMPORTATION DES FAITS
# =========================================================

nombre_faits = 0

with transaction.atomic():

    for sujet, predicat, objet_rdf in graphe_rdf:

        # Les sujets doivent être des entités connues
        if sujet not in entites_rdf:
            continue

        # On ignore les prédicats hors vocabulaire AACKG
        if predicat not in relations_rdf:
            continue

        entite_sujet = entites_rdf[sujet]
        relation_django = relations_rdf[predicat]

        # -------------------------------------------------
        # CAS 1 : OBJET RDF = RESSOURCE
        # -------------------------------------------------

        if isinstance(objet_rdf, URIRef):

            if objet_rdf not in entites_rdf:
                continue

            entite_objet = entites_rdf[objet_rdf]

            fait, cree = Fait.objects.get_or_create(
                version=version,
                sujet=entite_sujet,
                relation=relation_django,
                objet=entite_objet,
                valeur=""
            )

            if cree:
                nombre_faits += 1

        # -------------------------------------------------
        # CAS 2 : OBJET RDF = LITTERAL
        # -------------------------------------------------

        elif isinstance(objet_rdf, Literal):

            valeur_litterale = str(objet_rdf)

            fait, cree = Fait.objects.get_or_create(
                version=version,
                sujet=entite_sujet,
                relation=relation_django,
                objet=None,
                valeur=valeur_litterale
            )

            if cree:
                nombre_faits += 1


# =========================================================
# 8. BILAN DE L'IMPORTATION
# =========================================================

print("\n========== BILAN DE L'IMPORTATION ==========")

print("Fichier :", fichier)

print("Version :", version.code)

print("Triplets RDF lus :", len(graphe_rdf))

print("Entités identifiées :", len(entites_rdf))

print("Relations identifiées :", len(relations_rdf))

print("Nouveaux faits importés :", nombre_faits)

print(
    "Total des faits de la version :",
    Fait.objects.filter(version=version).count()
)

print("Importation terminée.")
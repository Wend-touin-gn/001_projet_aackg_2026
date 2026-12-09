from collections import Counter

from graphe.models import (
    ConfigurationGraphe,
    Fait,
    Regle,
)

def obtenir_configuration_graphe():
    """
    Retourne la configuration actuelle de l'application.
    """
    return ConfigurationGraphe.objects.select_related(
        "version_active"
    ).first()


def obtenir_graphe_actif():
    """
    Retourne la version actuellement sélectionnée dans Django Admin.
    """
    configuration = obtenir_configuration_graphe()

    if configuration is None:
        raise ValueError(
            "Aucune configuration du graphe n'a été définie dans Django Admin."
        )

    return configuration.version_active


def obtenir_faits_graphe_actif():
    """
    Retourne uniquement les faits appartenant au graphe actif.
    """
    version = obtenir_graphe_actif()

    return Fait.objects.filter(
        version=version
    ).select_related(
        "sujet",
        "sujet__type",
        "relation",
        "objet",
        "objet__type",
    )


def valider(version):

    # Récupérer les règles actives.
    regles = {
        r.relation_id: r
        for r in Regle.objects.filter(
            active=True
        ).select_related(
            "relation",
            "type_sujet",
            "type_objet",
        )
    }

    violations = []
    compte = Counter()
    sujets = {}
    regles_utilisees = {}

    # Parcourir les faits de la version.
    faits = version.faits.select_related(
        "sujet__type",
        "relation",
        "objet__type",
    )

    for fait in faits:

        # Chercher la règle correspondant à la relation.
        regle = regles.get(fait.relation_id)

        # Aucune règle active : aucun contrôle à effectuer.
        if regle is None:
            continue

        # 1. Vérifier le type du sujet.
        if fait.sujet.type.code != regle.type_sujet.code:

            violations.append((
                fait,
                (
                    "Le sujet devrait être de type "
                    f"{regle.type_sujet.libelle}."
                )
            ))

        # 2. Vérifier le type de l'objet.
        if (
            fait.objet is None
            or fait.objet.type.code != regle.type_objet.code
        ):

            violations.append((
                fait,
                (
                    "L'objet devrait être de type "
                    f"{regle.type_objet.libelle}."
                )
            ))

        # 3. Compter les objets par sujet et par règle.
        cle = (fait.sujet_id, regle.pk)

        compte[cle] += 1
        sujets[fait.sujet_id] = fait.sujet
        regles_utilisees[regle.pk] = regle

    # 4. Vérifier les cardinalités maximales.
    for (sujet_id, regle_id), nombre in compte.items():

        regle = regles_utilisees[regle_id]

        if (
            regle.max_objets is not None
            and nombre > regle.max_objets
        ):

            violations.append((
                sujets[sujet_id],
                (
                    f"{nombre} objet(s) pour la relation "
                    f"« {regle.relation.libelle} », "
                    f"maximum autorisé : {regle.max_objets}."
                )
            ))

    return violations
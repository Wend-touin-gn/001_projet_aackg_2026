import hashlib
import json

from django.db import transaction
from django.utils import timezone

from graphe.models import (
    Fait,
    Entite,
    Regle,
)

from .models import Execution, Experience
from . import moteur


def empreinte_version(version):

    """
    Calcule une empreinte SHA256 à partir des faits
    de la version du graphe.
    """

    faits = list(
        version.faits.values_list(
            "sujet_id",
            "relation_id",
            "objet_id",
            "valeur",
        )
    )

    faits = sorted(
        faits,
        key=lambda x: (
            x[0],
            x[1],
            x[2] or 0,
            x[3]
        )
    )

    contenu = json.dumps(
        faits,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        contenu.encode("utf-8")
    ).hexdigest()


def prendre_suivante():

    """
    Récupère une exécution en attente.

    Cette implémentation reste compatible avec SQLite.
    """

    with transaction.atomic():

        ex = (
            Execution.objects
            .filter(
                statut=Execution.Statut.ATTENTE
            )
            .order_by("id")
            .first()
        )

        if ex is None:

            return None

        ex.statut = Execution.Statut.COURS
        ex.debut = timezone.now()

        ex.save(
            update_fields=[
                "statut",
                "debut"
            ]
        )

        return ex


def lancer(ex):

    """
    Lance une exécution expérimentale.
    """

    xp = ex.experience

    try:

        if not xp.version.gelee:

            raise ValueError(
                "La version du graphe n'est pas gelée."
            )

        regle = Regle.objects.get(
            relation=xp.relation_cible,
            active=True
        )

        if not regle:

            raise ValueError(
                "Aucune règle active pour la relation cible."
            )

        faits = list(
            xp.version.faits.values_list(
                "sujet_id",
                "relation_id",
                "objet_id"
            )
        )

        types = dict(
            Entite.objects.filter(
                version=xp.version
            ).values_list(
                "id",
                "type_id"
            )
        )

        faits = [
            (s, r, o)
            for s, r, o in faits
            if o is not None
        ]

        empreinte = empreinte_version(
            xp.version
        )

        parametres = {

            "strategie": xp.strategie,

            "taux": xp.taux_rarete,

            "graine": xp.graine,

            "k": 10,

            "reserve": 30,

            "budget_s": xp.budget_secondes,

            "relation": xp.relation_cible_id,

            "type_attendu": (
                regle.type_objet_id
            ),

        }

        ex.parametres = parametres

        ex.empreinte_graphe = empreinte

        mesures = moteur.executer(

            faits=faits,

            types=types,

            relation=xp.relation_cible_id,

            type_attendu=regle.type_objet_id,

            strategie=xp.strategie,

            taux=xp.taux_rarete,

            graine=xp.graine,

            k=10,

            budget_s=xp.budget_secondes,

            reserve=30,

        )

        for champ, valeur in mesures.items():

            if hasattr(ex, champ):

                setattr(
                    ex,
                    champ,
                    valeur
                )

        ex.statut = Execution.Statut.TERMINEE

        ex.message = (
            "Exécution terminée avec succès."
        )

    except Exception as e:

        ex.statut = Execution.Statut.ECHEC

        ex.message = str(e)

    finally:

        ex.fin = timezone.now()

        if ex.debut:

            ex.duree_s = (
                ex.duree_s
                if ex.duree_s is not None
                else (
                    ex.fin - ex.debut
                ).total_seconds()
            )

        ex.save()

    return ex


def executer_en_attente(maximum=200):

    """
    Traite les exécutions en attente,
    jusqu'à la limite donnée.
    """

    traite = 0

    while traite < maximum:

        ex = prendre_suivante()

        if ex is None:

            break

        lancer(ex)

        traite += 1

    return traite
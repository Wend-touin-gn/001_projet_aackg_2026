import random
import statistics

from experiences.models import Execution, Strategie
from graphe.services import obtenir_graphe_actif


# ---------------------------------------------------------
# 1. CONSTRUCTION DES PAIRES
# ---------------------------------------------------------

def paires(mesure, strategie, taux, reference="aucune", version=None):
    """
    Construit des différences appariées par graine.

    Les expériences sont exclusivement sélectionnées
    sur une version donnée du graphe.
    """

    if version is None:
        version = obtenir_graphe_actif()

    qs = (
        Execution.objects
        .filter(
            statut=Execution.Statut.TERMINEE,
            experience__version=version,
            experience__taux_rarete=taux,
            experience__strategie__in=[strategie, reference],
        )
        .values_list(
            "experience__graine",
            "experience__strategie",
            mesure,
        )
    )

    par_graine = {}

    for graine, strat, valeur in qs:
        par_graine.setdefault(graine, {})[strat] = valeur

    resultats = []

    for graine, donnees in sorted(par_graine.items()):

        if strategie in donnees and reference in donnees:

            if (
                donnees[strategie] is not None
                and donnees[reference] is not None
            ):

                resultats.append(
                    donnees[strategie] - donnees[reference]
                )

    return resultats


# ---------------------------------------------------------
# 2. BOOTSTRAP
# ---------------------------------------------------------

def bootstrap(diffs, b=2000, graine=0):
    """
    Intervalle bootstrap percentile à 95 %.
    """

    if not diffs:
        return None

    rng = random.Random(graine)

    moyennes = sorted(
        statistics.fmean(
            rng.choices(diffs, k=len(diffs))
        )
        for _ in range(b)
    )

    borne_inf = moyennes[int(0.025 * b)]

    borne_sup = moyennes[
        min(int(0.975 * b), b - 1)
    ]

    return borne_inf, borne_sup


# ---------------------------------------------------------
# 3. TEST DE PERMUTATION APPARIE
# ---------------------------------------------------------

def permutation(diffs, b=5000, graine=0):
    """
    Test de permutation par inversion aléatoire des signes.

    Hypothèse nulle :
    la différence moyenne entre les deux stratégies
    est compatible avec zéro.
    """

    if not diffs:
        return None

    rng = random.Random(graine)

    obs = abs(statistics.fmean(diffs))

    extremes = 0

    for _ in range(b):

        permutes = [
            d if rng.random() < 0.5 else -d
            for d in diffs
        ]

        statistique = abs(
            statistics.fmean(permutes)
        )

        if statistique >= obs - 1e-12:
            extremes += 1

    return (extremes + 1) / (b + 1)


# ---------------------------------------------------------
# 4. CORRECTION DE HOLM
# ---------------------------------------------------------

def holm(pvaleurs):
    """
    Correction de Holm-Bonferroni.

    pvaleurs : dictionnaire {nom: p}
    """

    ordre = sorted(
        pvaleurs.items(),
        key=lambda t: t[1]
    )

    m = len(ordre)

    ajustees = {}

    prec = 0.0

    for i, (nom, p) in enumerate(ordre):

        valeur = min(1.0, (m - i) * p)

        prec = max(prec, valeur)

        ajustees[nom] = prec

    return ajustees


# ---------------------------------------------------------
# 5. COMPARAISON D'UNE STRATEGIE A LA REFERENCE
# ---------------------------------------------------------

def comparer(
    mesure,
    strategie,
    taux,
    reference="aucune",
    version=None,
):

    if version is None:
        version = obtenir_graphe_actif()

    diffs = paires(
        mesure=mesure,
        strategie=strategie,
        taux=taux,
        reference=reference,
        version=version,
    )

    if not diffs:

        return {
            "strategie": strategie,
            "reference": reference,
            "taux": taux,
            "n": 0,
            "ecart": None,
            "ic_inf": None,
            "ic_sup": None,
            "p": None,
        }

    ecart = statistics.fmean(diffs)

    ic = bootstrap(
        diffs,
        b=2000,
        graine=42,
    )

    p = permutation(
        diffs,
        b=5000,
        graine=42,
    )

    return {
        "strategie": strategie,
        "reference": reference,
        "taux": taux,
        "n": len(diffs),
        "ecart": ecart,
        "ic_inf": ic[0] if ic else None,
        "ic_sup": ic[1] if ic else None,
        "p": p,
    }


# ---------------------------------------------------------
# 6. COMPARAISONS MULTIPLES
# ---------------------------------------------------------

def comparer_toutes(mesure="hits10", version=None):
    """
    Compare les stratégies expérimentales sur une version
    précise du graphe.

    Par défaut, utilise la version actuellement active.
    """

    if version is None:
        version = obtenir_graphe_actif()

    taux_disponibles = sorted(
        set(
            Execution.objects.filter(
                statut=Execution.Statut.TERMINEE,
                experience__version=version,
            ).values_list(
                "experience__taux_rarete",
                flat=True,
            )
        )
    )

    strategies = [
        Strategie.ANNOTATION,
        Strategie.FILTRAGE,
        Strategie.PLACEBO,
    ]

    resultats = []

    for taux in taux_disponibles:

        comparaisons = []

        for strategie in strategies:

            resultat = comparer(
                mesure=mesure,
                strategie=strategie,
                taux=taux,
                reference=Strategie.AUCUNE,
                version=version,
            )

            comparaisons.append(resultat)

        pvaleurs = {
            r["strategie"]: r["p"]
            for r in comparaisons
            if r["p"] is not None
        }

        p_holm = holm(pvaleurs)

        for r in comparaisons:

            r["p_holm"] = p_holm.get(
                r["strategie"]
            )

            resultats.append(r)

    return resultats
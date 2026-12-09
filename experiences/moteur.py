import random
import time
import tracemalloc

from collections import defaultdict, Counter


RESERVE = 30


class BudgetDepasse(Exception):
    """Exception lorsque le budget de temps est dépassé."""
    pass


def masquer(faits_cibles, taux, graine):
    """
    Masque une proportion des faits de façon reproductible.
    """

    rng = random.Random(graine)

    n = round(
        len(faits_cibles) * taux / 100
    )

    n = min(n, len(faits_cibles))

    return rng.sample(
        sorted(faits_cibles),
        n
    )


def voisins(faits):

    adj = defaultdict(set)

    for s, _, o in faits:

        if o is None:
            continue

        adj[s].add(o)
        adj[o].add(s)

    return adj


def generer_candidats(
    adj,
    sujet,
    n=RESERVE
):

    score = Counter()

    for v in adj[sujet]:

        score[v] += 0.5

        for w in adj[v]:

            if w != sujet:

                score[w] += 1.0

                for x in adj[w]:

                    if x not in (sujet, v):

                        score[x] += 0.25

    classes = sorted(
        score.items(),
        key=lambda t: (-t[1], t[0])
    )

    return classes[:n]


def appliquer(
    strategie,
    candidats,
    viole,
    rng
):

    if strategie == "aucune":

        return [
            e for e, _ in candidats
        ], 0

    if strategie == "annotation":

        pond = [
            (
                e,
                sc * (0.5 if viole(e) else 1.0)
            )
            for e, sc in candidats
        ]

        classes = sorted(
            pond,
            key=lambda t: (-t[1], t[0])
        )

        return [
            e for e, _ in classes
        ], 0

    a_retirer = [
        e for e, _ in candidats
        if viole(e)
    ]

    if strategie == "filtrage":

        retires = set(a_retirer)

    elif strategie == "placebo":

        liste = [
            e for e, _ in candidats
        ]

        retires = set(
            rng.sample(
                liste,
                len(a_retirer)
            )
        )

    else:

        raise ValueError(
            f"Stratégie inconnue : {strategie}"
        )

    liste_finale = [
        e for e, _ in candidats
        if e not in retires
    ]

    return liste_finale, len(retires)


def executer(
    faits,
    types,
    relation,
    type_attendu,
    strategie,
    taux,
    graine,
    k=10,
    budget_s=60,
    reserve=RESERVE
):

    """
    Moteur expérimental pur.

    faits :
        Liste de tuples (sujet, relation, objet)

    types :
        Dictionnaire {id_entite: id_type}

    relation :
        ID de la relation cible

    type_attendu :
        ID du type d'objet attendu
    """

    if not faits:

        raise ValueError(
            "Le graphe ne contient aucun fait."
        )

    if k < 1:

        raise ValueError(
            "k doit être supérieur ou égal à 1."
        )

    if budget_s <= 0:

        raise ValueError(
            "Le budget doit être positif."
        )

    tests = masquer(
        [
            f for f in faits
            if f[1] == relation
            and f[2] is not None
        ],
        taux,
        graine
    )

    if not tests:

        raise ValueError(
            "Aucun fait cible n'a été masqué."
        )

    faits_restants = set(faits) - set(tests)

    adj = voisins(faits_restants)

    rng = random.Random(
        graine + 1000
    )

    h1 = 0
    h10 = 0
    rr = 0
    faux = 0
    h10_difficile = 0

    n = len(tests)

    tracemalloc.start()

    t0 = time.perf_counter()

    try:

        for s, _, o in tests:

            if (
                time.perf_counter() - t0
                > budget_s
            ):

                raise BudgetDepasse(
                    f"Budget de {budget_s} s dépassé."
                )

            reserve_candidats = (
                generer_candidats(
                    adj,
                    s,
                    n=reserve
                )
            )

            viole = lambda e: (
                types.get(e)
                != type_attendu
            )

            liste, n_ret = appliquer(
                strategie,
                reserve_candidats,
                viole,
                rng
            )

            top = liste[:k]

            rang = (
                top.index(o) + 1
                if o in top
                else None
            )

            h1 += rang == 1

            h10 += rang is not None

            rr += (
                1 / rang
                if rang
                else 0
            )

            candidats_originaux = {
                e for e, _ in reserve_candidats
            }

            faux += (
                o not in liste
                and o in candidats_originaux
            )

            degre = len(adj[s])

            if degre <= 2:

                h10_difficile += (
                    rang is not None
                )

        _, pic = (
            tracemalloc.get_traced_memory()
        )

        duree = (
            time.perf_counter() - t0
        )

        return {

            "hits1": h1 / n,

            "hits10": h10 / n,

            "mrr": rr / n,

            "hits10_difficile": (
                h10_difficile / n
            ),

            "faux_rejets": faux / n,

            "memoire_ko": pic // 1024,

            "duree_s": duree,

            "nb_tests": n,

        }

    finally:

        tracemalloc.stop()
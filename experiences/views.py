
import csv

from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
from django.db.models import Avg, Count
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render

from experiences.models import Execution, Strategie
from experiences.analyse import comparer_toutes
from graphe.services import obtenir_graphe_actif


def resume(version=None):
    if version is None:
        version = obtenir_graphe_actif()

    return (
        Execution.objects
        .filter(
            statut=Execution.Statut.TERMINEE,
            experience__version=version,
        )
        .values(
            "experience__taux_rarete",
            "experience__strategie"
        )
        .annotate(
            n=Count("id"),
            h1=Avg("hits1"),
            h10=Avg("hits10"),
            mrr=Avg("mrr"),
            faux=Avg("faux_rejets"),
            duree=Avg("duree_s"),
            memoire=Avg("memoire_ko"),
        )
        .order_by(
            "experience__taux_rarete",
            "experience__strategie"
        )
    )


COULEURS = {
    "aucune": "#7f8c8d",
    "annotation": "#4a7fb5",
    "filtrage": "#3e8e41",
    "placebo": "#e0a526",
}


@login_required
def tableau_de_bord(request):

    version = obtenir_graphe_actif()
    lignes = list(resume(version))

    taux = sorted({
        ligne["experience__taux_rarete"]
        for ligne in lignes
    })

    barres = []

    for i, t in enumerate(taux):
        for j, st in enumerate(Strategie.values):

            ligne = next(
                (
                    l for l in lignes
                    if l["experience__taux_rarete"] == t
                    and l["experience__strategie"] == st
                ),
                None,
            )

            if ligne and ligne["h10"] is not None:
                valeur = float(ligne["h10"])
                hauteur = round(valeur * 200)

                barres.append({
                    "x": 60 + i * 150 + j * 30,
                    "y": 230 - hauteur,
                    "h": hauteur,
                    "w": 26,
                    "couleur": COULEURS[st],
                    "titre": f"{st}, {t} % : {valeur:.3f}",
                    "valeur": valeur,
                    "strategie": st,
                    "taux": t,
                })

    # Analyse statistique à adapter pour recevoir la version.
    tests = comparer_toutes("hits10")

    return render(
        request,
        "experiences/tableau.html",
        {
            "lignes": lignes,
            "barres": barres,
            "tests": tests,
            "version_active": version,
        },
    )


@login_required
@permission_required(
    "experiences.exporter_resultats",
    raise_exception=True
)
def export_csv(request):

    version = obtenir_graphe_actif()

    reponse = HttpResponse(
        content_type="text/csv; charset=utf-8"
    )

    reponse["Content-Disposition"] = (
        'attachment; filename="aackg_executions.csv"'
    )

    writer = csv.writer(reponse, delimiter=";")

    writer.writerow([
        "graphe",
        "code",
        "strategie",
        "taux_rarete",
        "graine",
        "hits1",
        "hits10",
        "mrr",
        "hits10_difficile",
        "faux_rejets",
        "duree_s",
        "memoire_ko",
        "empreinte_graphe",
    ])

    executions = (
        Execution.objects
        .filter(
            statut=Execution.Statut.TERMINEE,
            experience__version=version,
        )
        .select_related("experience", "experience__version")
        .order_by("experience__code")
    )

    for ex in executions:
        xp = ex.experience

        writer.writerow([
            xp.version.code,
            xp.code,
            xp.strategie,
            xp.taux_rarete,
            xp.graine,
            ex.hits1,
            ex.hits10,
            ex.mrr,
            ex.hits10_difficile,
            ex.faux_rejets,
            ex.duree_s,
            ex.memoire_ko,
            ex.empreinte_graphe,
        ])

    return reponse


@login_required
def api_resume(request):

    version = obtenir_graphe_actif()

    return JsonResponse({
        "graphe": version.code,
        "resultats": list(resume(version)),
    })


@login_required
def conclusions(request):

    version = obtenir_graphe_actif()

    tests = comparer_toutes("hits10")

    return render(
        request,
        "experiences/conclusions.html",
        {
            "tests": tests,
            "version_active": version,
        },
    )

from django.contrib import admin

from .models import Experience, Execution


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):

    list_display = (
        "code",
        "version",
        "relation_cible",
        "strategie",
        "taux_rarete",
        "graine",
    )

    list_filter = (
        "strategie",
        "taux_rarete",
        "version",
    )

    search_fields = (
        "code",
        "version__code",
        "relation_cible__libelle",
    )


@admin.register(Execution)
class ExecutionAdmin(admin.ModelAdmin):

    list_display = (
        "experience",
        "statut",
        "hits1",
        "hits10",
        "mrr",
        "duree_s",
        "memoire_ko",
    )

    list_filter = (
        "statut",
        "experience__strategie",
        "experience__taux_rarete",
    )

    search_fields = (
        "experience__code",
        "message",
    )

    readonly_fields = (
        "debut",
        "fin",
        "duree_s",
        "memoire_ko",
        "hits1",
        "hits10",
        "mrr",
        "hits10_difficile",
        "faux_rejets",
        "parametres",
        "empreinte_graphe",
        "message",
    )
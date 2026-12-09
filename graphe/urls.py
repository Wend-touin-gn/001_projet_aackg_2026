from django.urls import path
from . import views

app_name = "graphe"

urlpatterns = [
    path("", views.acceuil, name="accueil"),

    path(
        "entites/",
        views.EntiteListView.as_view(),
        name="entites"
    ),

    path(
        "entites/<int:pk>/",
        views.EntiteDetailView.as_view(),
        name="entite"
    ),

    path(
        "statistiques/",
        views.statistiques,
        name="statistiques"
    ),
]

from django.urls import path
from . import views

app_name = "graphe"

urlpatterns = [
    # Accueil
    path(
        "",
        views.acceuil,
        name="accueil"
    ),

    # Exploration
    path(
        "entites/",
        views.EntiteListView.as_view(),
        name="entites"
    ),

    path(
        "entites/<int:pk>/",
        views.EntiteDetailView.as_view(),
        name="entite"
    ),

    # Statistiques
    path(
        "statistiques/",
        views.statistiques,
        name="statistiques"
    ),

    # Gestion des règles
    path(
        "regles/",
        views.regles,
        name="regles"
    ),

    path(
        "regles/nouvelle/",
        views.regle_creer,
        name="regle_creer"
    ),

    path(
        "regles/<int:pk>/supprimer/",
        views.regle_supprimer,
        name="regle_supprimer"
    ),

    # Export SHACL
    path(
        "regles/export/shacl/",
        views.exporter_regles_shacl,
        name="exporter_regles_shacl"
    ),

    # Rapports de validation
    path(
        "versions/<str:code>/rapport/",
        views.rapport_validation,
        name="rapport_validation"
    ),
    path(
    "visualisation/",
    views.visualisation_graphe,
    name="visualisation_graphe"
    ),

    path(
        "api/visualisation/",
        views.api_visualisation_graphe,
        name="api_visualisation_graphe"
    ),
]
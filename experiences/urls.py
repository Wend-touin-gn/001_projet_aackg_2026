from django.urls import path

from experiences import views

app_name = "experiences"

urlpatterns = [
    path(
        "tableau/",
        views.tableau_de_bord,
        name="tableau_de_bord"
    ),

    path(
        "export/csv/",
        views.export_csv,
        name="export_csv"
    ),

    path(
        "api/resume/",
        views.api_resume,
        name="api_resume"
    ),

    path(
        "conclusions/",
        views.conclusions,
        name="conclusions"
    ),
]
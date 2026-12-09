
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from graphe.models import Entite, Fait, Regle
from experiences.models import Experience, Execution


ROLES = {
    "lecteur": [
        ("graphe", "view_entite"),
        ("graphe", "view_fait"),
        ("graphe", "view_regle"),
        ("experiences", "view_experience"),
        ("experiences", "view_execution"),
    ],

    "analyste": [
        ("experiences", "exporter_resultats"),
    ],

    "chercheur": [
        ("graphe", "add_regle"),
        ("graphe", "change_regle"),
        ("experiences", "add_experience"),
        ("experiences", "add_execution"),
    ],
}

HERITAGE = {
    "analyste": ["lecteur"],
    "chercheur": ["lecteur", "analyste"],
}


class Command(BaseCommand):
    help = "Crée les groupes et leurs permissions AACKG."

    def handle(self, *args, **options):

        permissions_par_role = {}

        for nom, permissions in ROLES.items():

            codes = list(permissions)

            for parent in HERITAGE.get(nom, []):
                codes.extend(permissions_par_role[parent])

            permissions_par_role[nom] = codes

            groupe, _ = Group.objects.get_or_create(name=nom)

            objets_permissions = []

            for app_label, codename in codes:

                permission = Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename=codename,
                ).first()

                if permission is None:
                    raise RuntimeError(
                        f"Permission introuvable : "
                        f"{app_label}.{codename}. "
                        "Vérifiez les modèles et les migrations."
                    )

                objets_permissions.append(permission)

            groupe.permissions.set(objets_permissions)

            self.stdout.write(
                self.style.SUCCESS(
                    f"Groupe {nom} configuré : "
                    f"{len(objets_permissions)} permissions."
                )
            )

        self.stdout.write(
            self.style.SUCCESS("Configuration des rôles terminée.")
        )
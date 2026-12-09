
from itertools import product

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from graphe.models import Entite, Relation, Regle
from graphe.services import obtenir_graphe_actif

from experiences.models import Experience, Execution, Strategie


class Command(BaseCommand):
    help = "Créer une campagne sur le graphe actif."

    def add_arguments(self, parser):
        parser.add_argument(
            "--relation",
            required=True,
            help="Code de la relation cible."
        )

        parser.add_argument(
            "--taux",
            nargs="+",
            type=int,
            default=[25, 50, 75],
            help="Taux de masquage."
        )

        parser.add_argument(
            "--graines",
            type=int,
            default=10,
            help="Nombre de graines aléatoires."
        )

    def handle(self, *args, **options):

        code_relation = options["relation"]
        taux = sorted(set(options["taux"]))
        graines = options["graines"]

        # 1. Récupérer automatiquement le graphe actif
        try:
            version = obtenir_graphe_actif()
        except ValueError as exc:
            raise CommandError(str(exc))

        if version is None:
            raise CommandError(
                "Aucun graphe actif n'est configuré."
            )

        self.stdout.write(
            f"Graphe actif sélectionné : {version.code}"
        )

        # 2. Vérifier que le graphe est gelé
        if not version.gelee:
            raise CommandError(
                f"Le graphe actif '{version.code}' doit être gelé "
                "avant la création de la campagne."
            )

        # 3. Récupérer la relation cible
        try:
            relation = Relation.objects.get(
                code=code_relation
            )
        except Relation.DoesNotExist:
            raise CommandError(
                f"Relation '{code_relation}' introuvable."
            )

        # 4. Vérifier la règle active
        try:
            regle = Regle.objects.select_related(
                "type_sujet",
                "type_objet"
            ).get(
                relation=relation,
                active=True
            )
        except Regle.DoesNotExist:
            raise CommandError(
                "La relation cible ne possède aucune règle active."
            )

        # 5. Vérifier la présence des types dans le graphe actif
        if not Entite.objects.filter(
            version=version,
            type_id=regle.type_sujet_id
        ).exists():
            raise CommandError(
                "Le type sujet de la règle est absent du graphe actif."
            )

        if not Entite.objects.filter(
            version=version,
            type_id=regle.type_objet_id
        ).exists():
            raise CommandError(
                "Le type objet de la règle est absent du graphe actif."
            )

        # 6. Compter les faits cibles dans le graphe actif
        nb_faits = version.faits.filter(
            relation=relation,
            objet__isnull=False
        ).count()

        if nb_faits == 0:
            raise CommandError(
                "Aucun fait cible exploitable dans le graphe actif."
            )

        if nb_faits != 60:
            self.stdout.write(
                self.style.WARNING(
                    f"Attention : {nb_faits} faits cibles trouvés "
                    "au lieu des 60 prévus dans le protocole."
                )
            )

        # 7. Vérifier les paramètres expérimentaux
        if graines < 1 or graines > 999:
            raise CommandError(
                "Le nombre de graines doit être compris entre 1 et 999."
            )

        if not taux:
            raise CommandError(
                "Au moins un taux de masquage est requis."
            )

        if any(t < 5 or t > 95 for t in taux):
            raise CommandError(
                "Les taux doivent être compris entre 5 et 95."
            )

        # 8. Construire les expériences
        strategies = Strategie.values
        total = 0
        existantes = 0

        with transaction.atomic():

            for strategie, taux_actuel, graine in product(
                strategies,
                taux,
                range(1, graines + 1)
            ):

                # Le code contient l'identifiant de version.
                # Cela évite les collisions entre graphes différents.
                code = (
                    f"V{version.pk}-"
                    f"{strategie[:3].upper()}-"
                    f"T{taux_actuel:02d}-"
                    f"G{graine:03d}"
                )

                if len(code) > 20:
                    raise CommandError(
                        "Le code généré dépasse la longueur autorisée."
                    )

                experience, nouvelle = Experience.objects.get_or_create(
                    version=version,
                    relation_cible=relation,
                    strategie=strategie,
                    taux_rarete=taux_actuel,
                    graine=graine,
                    defaults={
                        "code": code,
                        "nb_candidats": 10,
                        "budget_secondes": 60
                    }
                )

                if nouvelle:
                    Execution.objects.create(
                        experience=experience
                    )
                    total += 1
                else:
                    existantes += 1

        # 9. Résultat
        self.stdout.write(
            self.style.SUCCESS(
                f"Campagne créée sur le graphe '{version.code}'."
            )
        )

        self.stdout.write(
            f"{total} nouvelle(s) expérience(s) créée(s)."
        )

        self.stdout.write(
            f"{existantes} expérience(s) déjà existante(s)."
        )

        self.stdout.write(
            f"{total} nouvelle(s) exécution(s) mise(s) en attente."
        )

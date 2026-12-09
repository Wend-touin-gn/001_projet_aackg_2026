from django.core.management.base import BaseCommand

from experiences.services import executer_en_attente


class Command(BaseCommand):

    help = "Exécuter les expériences en attente."

    def add_arguments(self, parser):

        parser.add_argument(
            "--max",
            type=int,
            default=200
        )

    def handle(self, *args, **options):

        maximum = options["max"]

        if maximum < 1:

            self.stderr.write(
                "Le maximum doit être positif."
            )

            return

        traite = executer_en_attente(
            maximum=maximum
        )

        self.stdout.write(
            self.style.SUCCESS(
                f"{traite} exécution(s) traitée(s)."
            )
        )
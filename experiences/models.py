from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator

from graphe.models import VersionGraphe, Relation


class Strategie(models.TextChoices):

    AUCUNE = "aucune", "Aucune règle"
    ANNOTATION = "annotation", "Annotation"
    FILTRAGE = "filtrage", "Filtrage"
    PLACEBO = "placebo", "Placebo"


class Experience(models.Model):

    code = models.CharField(
        max_length=20,
        unique=True
    )

    version = models.ForeignKey(
        VersionGraphe,
        on_delete=models.PROTECT
    )

    relation_cible = models.ForeignKey(
        Relation,
        on_delete=models.PROTECT,
        related_name="+"
    )

    strategie = models.CharField(
        max_length=12,
        choices=Strategie.choices
    )

    taux_rarete = models.PositiveSmallIntegerField(
        validators=[
            MinValueValidator(5),
            MaxValueValidator(95)
        ]
    )

    graine = models.PositiveIntegerField(
        default=1
    )

    nb_candidats = models.PositiveSmallIntegerField(
        default=10
    )

    budget_secondes = models.PositiveIntegerField(
        default=60
    )

    creee_par = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL
    )

    class Meta:

        constraints = [
            models.UniqueConstraint(
                fields=[
                    "version",
                    "relation_cible",
                    "strategie",
                    "taux_rarete",
                    "graine",
                ],
                name="plan_unique"
            )
        ]

        ordering = ["code"]

    def __str__(self):
        return self.code


class Execution(models.Model):

    class Statut(models.TextChoices):

        ATTENTE = "attente", "En attente"
        COURS = "cours", "En cours"
        TERMINEE = "terminee", "Terminée"
        ECHEC = "echec", "Échec"

    experience = models.ForeignKey(
        Experience,
        on_delete=models.CASCADE,
        related_name="executions"
    )

    statut = models.CharField(
        max_length=10,
        choices=Statut.choices,
        default=Statut.ATTENTE
    )

    debut = models.DateTimeField(
        null=True,
        blank=True
    )

    fin = models.DateTimeField(
        null=True,
        blank=True
    )

    duree_s = models.FloatField(
        null=True,
        blank=True
    )

    memoire_ko = models.PositiveIntegerField(
        null=True,
        blank=True
    )

    hits1 = models.FloatField(
        null=True,
        blank=True
    )

    hits10 = models.FloatField(
        null=True,
        blank=True
    )

    mrr = models.FloatField(
        null=True,
        blank=True
    )

    hits10_difficile = models.FloatField(
        null=True,
        blank=True
    )

    faux_rejets = models.FloatField(
        null=True,
        blank=True
    )

    parametres = models.JSONField(
        default=dict
    )

    empreinte_graphe = models.CharField(
        max_length=64,
        blank=True
    )

    message = models.TextField(
        blank=True
    )

    class Meta:

        ordering = ["id"]
        
        permissions = [
        (
            "exporter_resultats",
            "Peut exporter les résultats des expériences",
        ),
    ]

    def __str__(self):
        return (
            f"{self.experience.code} "
            f"({self.get_statut_display()})"
        )
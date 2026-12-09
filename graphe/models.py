from django.db import models
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from django.utils.text import slugify

class TypeEntite(models.Model):
    code = models.SlugField(max_length=30)
    libelle = models.CharField(max_length=60)
    version = models.ForeignKey(
        "VersionGraphe",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="types_entites"
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["code", "version"],
                name="type_code_version_unique"
            )
        ]

    def __str__(self):
        return self.libelle


class Entite(models.Model):
    nom = models.CharField(max_length=120)
    type = models.ForeignKey(
        TypeEntite,
        on_delete=models.PROTECT,
        related_name="entites"
    )
    version = models.ForeignKey(
        "VersionGraphe",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="entites"
    )
    fictive = models.BooleanField(default=False)
    uri = models.URLField("URI externe", blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["nom", "type", "version"],
                name="entite_nom_type_version_unique"
            )
        ]
    
    def save(self, *args, **kwargs):

        if not self.uri:

            # Première sauvegarde pour obtenir l'identifiant.
            if not self.pk:
                kwargs_initial = kwargs.copy()
                super().save(*args, **kwargs_initial)

            # Construction de l'URI.
            slug = slugify(self.nom)
            self.uri = f"https://aackg.issea.cm/entity/{self.pk}/{slug}"

            # Sauvegarde de l'URI sans nouvel INSERT.
            super().save(update_fields=["uri"])

        else:
            super().save(*args, **kwargs)

    def __str__(self):
        return self.nom


class Relation(models.Model):
    code = models.SlugField(max_length=40, unique=True)
    libelle = models.CharField(max_length=80)

    def __str__(self):
        return self.libelle


class VersionGraphe(models.Model):
    code = models.CharField(max_length=20, unique=True)
    gelee = models.BooleanField(default=False)
    empreinte = models.CharField(max_length=64, blank=True)

    def __str__(self):
        return self.code


class Fait(models.Model):
    version = models.ForeignKey(
        VersionGraphe,
        on_delete=models.PROTECT,
        related_name="faits"
    )
    sujet = models.ForeignKey(
        Entite,
        on_delete=models.PROTECT,
        related_name="faits_sortants"
    )
    relation = models.ForeignKey(
        Relation,
        on_delete=models.PROTECT
    )
    objet = models.ForeignKey(
        Entite,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="faits_entrants"
    )
    valeur = models.CharField(
        "valeur littérale",
        max_length=200,
        blank=True
    )
    source = models.CharField(max_length=120, blank=True)
    fictive = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                name="fait_unique",
                fields=["version", "sujet", "relation", "objet", "valeur"]
            ),
            models.CheckConstraint(
                name="fait_sans_boucle",
                condition=~Q(sujet=F("objet"))
            ),
            models.CheckConstraint(
                name="objet_ou_valeur",
                condition=(
                    (Q(objet__isnull=False) & Q(valeur=""))
                    | (Q(objet__isnull=True) & ~Q(valeur=""))
                )
            ),
        ]

    def save(self, *args, **kwargs):
        if self.version.gelee:
            raise ValidationError(
                "Version gelée : ses faits ne peuvent plus être modifiés."
            )
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.version.gelee:
            raise ValidationError(
                "Version gelée : suppression interdite."
            )
        return super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.sujet} - {self.relation} - {self.objet or self.valeur}"
    

class ConfigurationGraphe(models.Model):
    version_active = models.ForeignKey(
        VersionGraphe,
        on_delete=models.PROTECT,
        related_name="configurations_actives",
        verbose_name="Version du graphe actif"
    )

    class Meta:
        verbose_name = "Configuration du graphe"
        verbose_name_plural = "Configuration du graphe"

    def __str__(self):
        return f"Graphe actif : {self.version_active.code}"
    

class Regle(models.Model):
    relation = models.ForeignKey(
        Relation,
        on_delete=models.CASCADE,
        related_name="regles"
    )

    type_sujet = models.ForeignKey(
        TypeEntite,
        on_delete=models.PROTECT,
        related_name="+"
    )

    type_objet = models.ForeignKey(
        TypeEntite,
        on_delete=models.PROTECT,
        related_name="+"
    )

    max_objets = models.PositiveSmallIntegerField(
        null=True,
        blank=True
    )

    active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["relation"],
                name="une_regle_par_relation"
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(max_objets__isnull=True)
                    | models.Q(max_objets__gte=1)
                ),
                name="regle_max_objets_positif"
            ),
        ]

        verbose_name = "règle de contrôle"
        verbose_name_plural = "règles de contrôle"

    def __str__(self):
        return (
            f"{self.relation} : "
            f"{self.type_sujet} vers {self.type_objet}"
        )
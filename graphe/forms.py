from django import forms
from django.db.models import Count, Q

from .models import (
    Regle,
    Relation,
    TypeEntite,
    Fait,
)

from .services import obtenir_graphe_actif


class RegleForm(forms.ModelForm):

    max_objets = forms.IntegerField(
        required=False,
        min_value=1,
        widget=forms.NumberInput(attrs={
            "min": 1,
            "step": 1,
        }),
        help_text=(
            "Laisser vide si le nombre d'objets "
            "n'est pas limité."
        )
    )

    class Meta:
        model = Regle

        fields = [
            "relation",
            "type_sujet",
            "type_objet",
            "max_objets",
            "active",
        ]

        labels = {
            "relation": "Relation contrôlée",
            "type_sujet": "Type attendu du sujet",
            "type_objet": "Type attendu de l'objet",
            "max_objets": "Nombre maximal d'objets",
            "active": "Règle active",
        }

        help_texts = {
            "type_sujet": "Type que doit avoir le sujet.",
            "type_objet": "Type que doit avoir l'objet.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["relation"].queryset = (
            Relation.objects.order_by("libelle")
        )

        # Les types proposés correspondent au graphe actif.
        version = obtenir_graphe_actif()

        types = TypeEntite.objects.filter(
            version=version
        ).order_by("libelle")

        # Secours si une version utilise des types partagés.
        if not types.exists():
            types = TypeEntite.objects.filter(
                version__isnull=True
            ).order_by("libelle")

        self.fields["type_sujet"].queryset = types
        self.fields["type_objet"].queryset = types

    def clean(self):
        donnees = super().clean()

        relation = donnees.get("relation")
        type_sujet = donnees.get("type_sujet")
        type_objet = donnees.get("type_objet")
        max_objets = donnees.get("max_objets")

        if not all([relation, type_sujet, type_objet]):
            return donnees

        # 1. Contrôle des faits appartenant aux versions gelées.
        #
        # Les codes sont comparés plutôt que les identifiants,
        # car AACKG peut avoir plusieurs lignes TypeEntite
        # représentant le même type dans différentes versions.

        faits_incompatibles = Fait.objects.filter(
            relation=relation,
            version__gelee=True,
        ).filter(
            ~Q(sujet__type__code=type_sujet.code)
            | Q(objet__isnull=True)
            | ~Q(objet__type__code=type_objet.code)
        )

        nombre_incompatible = faits_incompatibles.count()

        if nombre_incompatible:
            self.add_error(
                None,
                (
                    f"{nombre_incompatible} fait(s) d'une version "
                    "gelée seraient incompatibles avec cette règle. "
                    "Vérifiez les types."
                )
            )

        # 2. Contrôle de la cardinalité sur les versions gelées.

        if max_objets is not None:
            groupes_incompatibles = (
                Fait.objects
                .filter(
                    relation=relation,
                    version__gelee=True,
                )
                .values("version_id", "sujet_id")
                .annotate(nombre=Count("pk"))
                .filter(nombre__gt=max_objets)
            )

            nombre_groupes = groupes_incompatibles.count()

            if nombre_groupes:
                self.add_error(
                    None,
                    (
                        f"{nombre_groupes} groupe(s) de faits "
                        "d'une version gelée dépassent la "
                        "cardinalité maximale indiquée."
                    )
                )

        return donnees
    

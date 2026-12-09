from django import template

register = template.Library()

RELATIONS = {
    "vend": "vend",
    "situee_dans": "est située dans",
    "voisine_de": "est voisine de",
    "se_tient_a": "se tient à",
    "produit_principal": "a pour production principale",
    "appartient_a": "appartient à",
    "region_de": "est une région de",
    "membre_de": "est membre de",
    "capitale_de": "est la capitale de",
    "siege_a": "a son siège à",
    "realisee_par": "est réalisée par",
    "couvre": "couvre",
}


@register.filter
def relation_label(relation):
    if relation is None:
        return ""

    code = getattr(relation, "code", None)

    if code is None:
        code = str(relation)

    return RELATIONS.get(code, str(relation))

RELATIONS.update({
    "Située dans": "est située dans",
    "Situee dans": "est située dans",
    "Voisine de": "est voisine de",
    "Se tient à": "se tient à",
    "Produit principal": "a pour production principale",
    "Appartient à": "appartient à",
    "Région de": "est une région de",
    "Region de": "est une région de",
    "Membre de": "est membre de",
    "Capitale de": "est la capitale de",
    "Siège à": "a son siège à",
    "Siege a": "a son siège à",
    "Réalisée par": "est réalisée par",
    "Realisee par": "est réalisée par",
})
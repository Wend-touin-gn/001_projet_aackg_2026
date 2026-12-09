
from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.views.decorators.http import require_POST, require_GET
from django.utils.text import slugify

from django.db.models import Count, F, Q

from django.views.generic import ListView, DetailView

from .models import (
    ConfigurationGraphe,
    Entite,
    TypeEntite,
    Relation,
    Fait,
    VersionGraphe,
    Regle,
)

from .forms import RegleForm

from .services import (
    obtenir_graphe_actif,
    obtenir_faits_graphe_actif,
    valider,
)

from django.contrib.auth.decorators import (
    login_required,
    permission_required,
)
def acceuil(request):

    # 1. Récupération du graphe actif
    version = obtenir_graphe_actif()
    faits = obtenir_faits_graphe_actif()

    # 2. Récupération des entités de la version active
    entites = (
        Entite.objects
        .filter(version=version)
        .select_related("type")
        .order_by("nom")
    )

    # 3. Statistiques générales
    statistiques = {
        "nb_entites": entites.count(),
        "nb_relations": faits.values("relation").distinct().count(),
        "nb_faits": faits.count(),
        "nb_versions": VersionGraphe.objects.count(),
    }

    # 4. Répartition des entités par type
    entites_par_type = list(
        entites
        .values(type_name=F("type__libelle"))
        .annotate(nombre=Count("id"))
        .order_by("-nombre")
    )

    # 5. Répartition des faits par relation
    faits_par_relation = list(
        faits
        .values(relation_name=F("relation__libelle"))
        .annotate(nombre=Count("id"))
        .order_by("-nombre")
    )

    # 6. Données à transmettre au HTML
    contexte = {
        "statistiques": statistiques,
        "entites_par_type": entites_par_type,
        "faits_par_relation": faits_par_relation,
        "version": version,
        "entites": entites,
    }

    # 7. Affichage de la page
    return render(request, "graphe/accueil.html", contexte)


class EntiteListView(ListView):
    model = Entite
    template_name = "graphe/entites.html"
    context_object_name = "entites"
    paginate_by = 25

    def get_queryset(self):
        version = obtenir_graphe_actif()

        queryset = Entite.objects.filter(
            version=version
        ).select_related("type").order_by("nom")

        q = self.request.GET.get("q", "").strip()
        type_code = self.request.GET.get("type", "")

        if q:
            queryset = queryset.filter(nom__icontains=q)

        if type_code:
            queryset = queryset.filter(type__code=type_code)

        return queryset

    def get_context_data(self, **kwargs):
        contexte = super().get_context_data(**kwargs)

        version = obtenir_graphe_actif()

        contexte["page"] = contexte["page_obj"]
        contexte["q"] = self.request.GET.get("q", "").strip()
        contexte["type_code"] = self.request.GET.get("type", "")
        contexte["types"] = TypeEntite.objects.filter(
            version=version
        ).order_by("libelle")
        contexte["version"] = version

        return contexte
    
class EntiteDetailView(DetailView):
    model = Entite
    template_name = "graphe/entite_detail.html"
    context_object_name = "e"

    def get_queryset(self):
        version = obtenir_graphe_actif()

        return Entite.objects.filter(
            version=version
        ).select_related("type")

    def get_context_data(self, **kwargs):
        contexte = super().get_context_data(**kwargs)

        e = self.object
        version = obtenir_graphe_actif()

        contexte["sortants"] = e.faits_sortants.filter(
            version=version
        ).select_related("relation", "objet__type")

        contexte["entrants"] = e.faits_entrants.filter(
            version=version
        ).select_related("relation", "sujet__type")

        contexte["version"] = version

        return contexte
    
def statistiques(request):
    version = obtenir_graphe_actif()
    faits = obtenir_faits_graphe_actif()

    entites = (
        Entite.objects.filter(version=version)
        .select_related("type")
        .order_by("nom")
    )

    # ==============================
    # INDICATEURS GENERAUX
    # ==============================

    nb_entites = entites.count()
    nb_faits = faits.count()

    nb_relations = faits.values("relation").distinct().count()

    nb_sources = (
        faits.exclude(source="")
        .values("source")
        .distinct()
        .count()
    )

    nb_faits_fictifs = faits.filter(fictive=True).count()
    nb_faits_non_fictifs = faits.filter(fictive=False).count()

    # ==============================
    # ENTITES PAR TYPE
    # ==============================

    entites_par_type = list(
        entites.values(type_name=F("type__libelle"))
        .annotate(nombre=Count("id"))
        .order_by("-nombre")
    )

    # ==============================
    # FAITS PAR RELATION
    # ==============================

    faits_par_relation = list(
        faits.values(relation_name=F("relation__libelle"))
        .annotate(nombre=Count("id"))
        .order_by("-nombre")
    )

    # ==============================
    # FAITS PAR SOURCE
    # ==============================

    faits_par_source = list(
        faits.exclude(source="")
        .values(source_name=F("source"))
        .annotate(nombre=Count("id"))
        .order_by("-nombre")
    )

    # ==============================
    # DEGRE DE CONNECTIVITE
    # ==============================

    degres = {}

    for entite in entites:
        degres[entite.pk] = {
            "entite": entite,
            "sortants": 0,
            "entrants": 0,
            "total": 0,
        }

    for fait in faits:
        if fait.sujet_id in degres:
            degres[fait.sujet_id]["sortants"] += 1

        if fait.objet_id and fait.objet_id in degres:
            degres[fait.objet_id]["entrants"] += 1

    for item in degres.values():
        item["total"] = item["sortants"] + item["entrants"]

    entites_connectees = sorted(
        degres.values(),
        key=lambda x: x["total"],
        reverse=True,
    )

    top_10 = entites_connectees[:10]
    top_20 = entites_connectees[:20]

    # ==============================
    # DONNEES POUR LES GRAPHIQUES
    # ==============================

    graphique_entites = {
        "labels": [
            item["type_name"]
            for item in entites_par_type
        ],
        "data": [
            item["nombre"]
            for item in entites_par_type
        ],
    }

    graphique_relations = {
        "labels": [
            item["relation_name"]
            for item in faits_par_relation
        ],
        "data": [
            item["nombre"]
            for item in faits_par_relation
        ],
    }

    graphique_sources = {
        "labels": [
            item["source_name"]
            for item in faits_par_source
        ],
        "data": [
            item["nombre"]
            for item in faits_par_source
        ],
    }

    graphique_fictifs = {
        "labels": [
            "Faits fictifs",
            "Faits non fictifs",
        ],
        "data": [
            nb_faits_fictifs,
            nb_faits_non_fictifs,
        ],
    }

    graphique_connectivite = {
    "labels": [
        item["entite"].nom
        for item in top_10
    ],
    "data": [
        item["total"]
        for item in top_10
    ],
}
    contexte = {
        "version": version,

        # Indicateurs
        "nb_entites": nb_entites,
        "nb_faits": nb_faits,
        "nb_relations": nb_relations,
        "nb_sources": nb_sources,
        "nb_faits_fictifs": nb_faits_fictifs,
        "nb_faits_non_fictifs": nb_faits_non_fictifs,

        # Tableaux
        "entites_par_type": entites_par_type,
        "faits_par_relation": faits_par_relation,
        "faits_par_source": faits_par_source,
        "entites_connectees": top_20,

        # Graphiques
        "graphique_entites": graphique_entites,
        "graphique_relations": graphique_relations,
        "graphique_sources": graphique_sources,
        "graphique_fictifs": graphique_fictifs,
        "graphique_connectivite": graphique_connectivite,
    }

    return render(
        request,
        "graphe/statistiques.html",
        contexte,
    )
    
@login_required
def regles(request):

    liste_regles = (
        Regle.objects
        .select_related(
            "relation",
            "type_sujet",
            "type_objet",
        )
        .order_by("relation__libelle")
    )

    version = obtenir_graphe_actif()

    contexte = {
        "regles": liste_regles,
        "version": version,
    }

    return render(
        request,
        "graphe/regles.html",
        contexte,
    )

@permission_required(
    "graphe.add_regle",
    raise_exception=True
)
def regle_creer(request):

    if request.method == "POST":
        form = RegleForm(request.POST)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "La règle de contrôle a été enregistrée."
            )

            return redirect("graphe:regles")

    else:
        form = RegleForm()

    return render(
        request,
        "graphe/formulaire.html",
        {
            "form": form,
            "titre": "Nouvelle règle de contrôle",
        }
    )
    
#@require_POST
def regle_supprimer(request, pk):

    regle = get_object_or_404(
        Regle,
        pk=pk
    )

    regle.delete()

    messages.success(
        request,
        "La règle a été supprimée."
    )

    return redirect("graphe:regles")

def rapport_validation(request, code):

    version = get_object_or_404(
        VersionGraphe,
        code=code
    )

    violations = valider(version)

    contexte = {
        "version": version,
        "violations": violations,
        "nb_violations": len(violations),
    }

    return render(
        request,
        "graphe/rapport_validation.html",
        contexte,
    )
    
def exporter_regles_shacl(request):

    regles = (
        Regle.objects
        .filter(active=True)
        .select_related(
            "relation",
            "type_sujet",
            "type_objet",
        )
        .order_by("relation__libelle")
    )

    lignes = [
        "@prefix sh: <http://www.w3.org/ns/shacl#> .",
        "@prefix aackg: <https://aackg.issea.cm/vocab/> .",
        "",
    ]

    for regle in regles:

        code_sujet = slugify(
            regle.type_sujet.code
        ).replace("-", "_")

        code_objet = slugify(
            regle.type_objet.code
        ).replace("-", "_")

        code_relation = slugify(
            regle.relation.code
        ).replace("-", "_")

        lignes.extend([
            f"aackg:Regle_{regle.pk}",
            "    a sh:NodeShape ;",
            (
                "    sh:targetClass "
                f"aackg:Type_{code_sujet} ;"
            ),
            "    sh:property [",
            (
                "        sh:path "
                f"aackg:Relation_{code_relation} ;"
            ),
            (
                "        sh:class "
                f"aackg:Type_{code_objet}"
                + (" ;" if regle.max_objets is not None else "")
            ),
        ])

        if regle.max_objets is not None:
            lignes.append(
                f"        sh:maxCount {regle.max_objets}"
            )

        lignes.extend([
            "    ] .",
            "",
        ])

    contenu = "\n".join(lignes)

    reponse = HttpResponse(
        contenu,
        content_type="text/turtle; charset=utf-8",
    )

    reponse["Content-Disposition"] = (
        'attachment; filename="regles_shacl.ttl"'
    )

    return reponse

def obtenir_version_active_visualisation():
    """
    Récupère la version active configurée dans AACKG.
    """

    configuration = (
        ConfigurationGraphe.objects
        .select_related("version_active")
        .first()
    )

    if configuration is None:
        return None

    return configuration.version_active

def visualisation_graphe(request):
    """
    Affiche la page de visualisation du graphe.
    """

    version = obtenir_version_active_visualisation()

    return render(
        request,
        "graphe/visualisation_graphe.html",
        {
            "version": version,
        }
    )
    
@require_GET
def api_visualisation_graphe(request):
    """
    Fournit les entités et les relations du graphe actif
    au format JSON pour Vis Network.
    """

    version = obtenir_version_active_visualisation()

    # Vérifier qu'une version est active.
    if version is None:
        return JsonResponse(
            {
                "erreur": "Aucune version active n'est configurée."
            },
            status=404
        )

    # -------------------------------------------------
    # 1. RÉCUPÉRER LES ENTITÉS
    # -------------------------------------------------

    entites = (
        Entite.objects
        .filter(
            Q(version=version) |
            Q(version__isnull=True)
        )
        .select_related("type")
        .order_by("nom")
    )

    # Construire la liste des nœuds.
    noeuds = []

    identifiants_entites = set()

    for entite in entites:

        identifiants_entites.add(entite.pk)

        noeuds.append({
            "id": entite.pk,
            "label": entite.nom,

            "type": entite.type.code,
            "type_libelle": entite.type.libelle,

            "uri": entite.uri or "",
            "fictive": entite.fictive,

            "faits_litteraux": []
        })

    # -------------------------------------------------
    # 2. RÉCUPÉRER LES FAITS RELATIONNELS
    # -------------------------------------------------

    faits_relationnels = (
        Fait.objects
        .filter(
            version=version,
            objet__isnull=False,
            sujet_id__in=identifiants_entites,
            objet_id__in=identifiants_entites,
        )
        .select_related(
            "sujet",
            "objet",
            "relation"
        )
        .order_by("id")
    )

    aretes = []

    for fait in faits_relationnels:

        aretes.append({

            "id": fait.pk,

            # Entité de départ
            "from": fait.sujet_id,

            # Entité d'arrivée
            "to": fait.objet_id,

            "relation": fait.relation.code,
            "relation_libelle": fait.relation.libelle,

            "source": fait.source or "",

            "fictive": fait.fictive,

        })

    # -------------------------------------------------
    # 3. RÉCUPÉRER LES FAITS LITTÉRAUX
    # -------------------------------------------------

    faits_litteraux = (
        Fait.objects
        .filter(
            version=version,
            objet__isnull=True,
            sujet_id__in=identifiants_entites
        )
        .select_related("relation")
        .order_by("id")
    )

    # Associer chaque fait littéral à son sujet.
    litteraux_par_entite = {
        identifiant: []
        for identifiant in identifiants_entites
    }

    for fait in faits_litteraux:

        litteraux_par_entite[fait.sujet_id].append({

            "relation": fait.relation.code,

            "relation_libelle": fait.relation.libelle,

            "valeur": fait.valeur,

            "source": fait.source or "",

            "fictive": fait.fictive,

        })

    # Ajouter les faits littéraux aux nœuds correspondants.
    for noeud in noeuds:

        noeud["faits_litteraux"] = litteraux_par_entite[
            noeud["id"]
        ]

    # -------------------------------------------------
    # 4. RETOURNER LES DONNÉES AU NAVIGATEUR
    # -------------------------------------------------

    return JsonResponse({

        "version": version.code,

        "empreinte": version.empreinte,

        "gelee": version.gelee,

        "nombre_entites": len(noeuds),

        "nombre_relations": len(aretes),

        "noeuds": noeuds,

        "aretes": aretes,

    })
from django.contrib import admin
from .models import (
    Entite,
    Fait,
    TypeEntite,
    Relation,
    VersionGraphe,
    ConfigurationGraphe,
    Regle,
)


@admin.register(ConfigurationGraphe)
class ConfigurationGrapheAdmin(admin.ModelAdmin):
    list_display = ("version_active",)

    def has_add_permission(self, request):
        return not ConfigurationGraphe.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

@admin.register(TypeEntite)
class TypeEntiteAdmin(admin.ModelAdmin):
    list_display = ("code", "libelle")
    search_fields = ("code", "libelle")


@admin.register(Entite)
class EntiteAdmin(admin.ModelAdmin):
    list_display = ("nom", "type", "fictive", "uri")
    list_filter = ("type", "fictive")
    search_fields = ("nom",)


@admin.register(Relation)
class RelationAdmin(admin.ModelAdmin):
    list_display = ("code", "libelle")
    search_fields = ("code", "libelle")


@admin.register(VersionGraphe)
class VersionGrapheAdmin(admin.ModelAdmin):
    list_display = ("code", "gelee", "empreinte")
    list_filter = ("gelee",)
    search_fields = ("code",)


@admin.register(Fait)
class FaitAdmin(admin.ModelAdmin):
    list_display = ("sujet", "relation", "objet", "valeur", "version", "source")
    list_filter = ("version", "relation")
    search_fields = ("sujet__nom", "objet__nom")
    autocomplete_fields = ("sujet", "objet")
    list_select_related = ("sujet", "relation", "objet", "version")

    def has_change_permission(self, request, obj=None):
        return (
            not (obj and obj.version.gelee)
            and super().has_change_permission(request, obj)
        )
        
@admin.register(Regle)
class RegleAdmin(admin.ModelAdmin):

    list_display = (
        "relation",
        "type_sujet",
        "type_objet",
        "max_objets",
        "active",
    )

    list_filter = (
        "active",
        "relation",
    )

    search_fields = (
        "relation__libelle",
        "type_sujet__libelle",
        "type_objet__libelle",
    )
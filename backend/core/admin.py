"""Configuración del admin de Django.

El catálogo se administra desde aquí. Los pares de compatibilidad se pueden
borrar para forzar que Lain los vuelva a calcular.
"""
from django.contrib import admin

from .models import (
    AquariumSetup,
    Biotope,
    Color,
    CompatibilityPair,
    SetupSpecies,
    Species,
    SpeciesColor,
    SpeciesRelation,
    SpeciesTheme,
    Theme,
)


class SpeciesColorInline(admin.TabularInline):
    model = SpeciesColor
    extra = 1
    autocomplete_fields = ("color",)


class SpeciesThemeInline(admin.TabularInline):
    model = SpeciesTheme
    extra = 1
    autocomplete_fields = ("theme",)


@admin.register(Biotope)
class BiotopeAdmin(admin.ModelAdmin):
    list_display = ("name", "region")
    search_fields = ("name", "region")


@admin.register(Species)
class SpeciesAdmin(admin.ModelAdmin):
    list_display = (
        "common_name",
        "scientific_name",
        "kind",
        "biotope",
        "min_tank_liters",
        "min_group_size",
        "temperament",
        "swim_zone",
        "colores",
        "tematicas",
    )
    list_filter = (
        "kind",
        "biotope",
        "diet",
        "temperament",
        "swim_zone",
        "eats_plants",
        "fin_nipper",
        "territorial",
    )
    search_fields = ("common_name", "scientific_name")
    inlines = [SpeciesColorInline, SpeciesThemeInline]

    @admin.display(description="colores")
    def colores(self, obj):
        return ", ".join(sc.color.name for sc in obj.species_colors.all())

    @admin.display(description="temáticas")
    def tematicas(self, obj):
        return ", ".join(st.theme.name for st in obj.species_themes.all())


@admin.register(Color)
class ColorAdmin(admin.ModelAdmin):
    list_display = ("name",)
    search_fields = ("name",)


@admin.register(SpeciesColor)
class SpeciesColorAdmin(admin.ModelAdmin):
    list_display = ("species", "color", "is_dominant")
    list_filter = ("color", "is_dominant")
    search_fields = ("species__common_name", "color__name")
    autocomplete_fields = ("species", "color")


@admin.register(Theme)
class ThemeAdmin(admin.ModelAdmin):
    list_display = ("name", "description")
    search_fields = ("name", "description")


@admin.register(SpeciesTheme)
class SpeciesThemeAdmin(admin.ModelAdmin):
    list_display = ("species", "theme")
    list_filter = ("theme",)
    search_fields = ("species__common_name", "theme__name")
    autocomplete_fields = ("species", "theme")


@admin.register(SpeciesRelation)
class SpeciesRelationAdmin(admin.ModelAdmin):
    list_display = ("species_a", "species_b", "type")
    list_filter = ("type",)
    search_fields = ("species_a__common_name", "species_b__common_name", "reason")
    autocomplete_fields = ("species_a", "species_b")


@admin.register(CompatibilityPair)
class CompatibilityPairAdmin(admin.ModelAdmin):
    list_display = ("species_a", "species_b", "status", "score")
    list_filter = ("status",)
    search_fields = ("species_a__common_name", "species_b__common_name")
    autocomplete_fields = ("species_a", "species_b")
    actions = ["borrar_cache"]

    @admin.action(description="Borrar pares seleccionados (forzar recálculo)")
    def borrar_cache(self, request, queryset):
        cantidad = queryset.count()
        queryset.delete()
        self.message_user(request, f"Se borraron {cantidad} pares de compatibilidad.")


class SetupSpeciesInline(admin.TabularInline):
    model = SetupSpecies
    extra = 1
    autocomplete_fields = ("species",)


@admin.register(AquariumSetup)
class AquariumSetupAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "volume_liters",
        "status",
        "score",
        "target_ph_min",
        "target_ph_max",
        "target_temp_min",
        "target_temp_max",
    )
    list_filter = ("status",)
    search_fields = ("name",)
    inlines = [SetupSpeciesInline]
    readonly_fields = ("score", "reasons", "warnings")


@admin.register(SetupSpecies)
class SetupSpeciesAdmin(admin.ModelAdmin):
    list_display = ("setup", "species", "quantity", "role")
    list_filter = ("role", "setup")
    search_fields = ("setup__name", "species__common_name")
    autocomplete_fields = ("setup", "species")


# ===========================================================================
# EJEMPLO COMENTADO: REGISTRAR UNA TABLA NUEVA EN EL ADMIN DE DJANGO
# ===========================================================================
# Acompaña a SetupTotals de models.py. Descomentar después de crear y aplicar
# la migración del modelo.
#
# from .models import SetupTotals   # se puede agregar al import de arriba
#
# @admin.register(SetupTotals)
# class SetupTotalsAdmin(admin.ModelAdmin):
#     list_display = (
#         "setup",
#         "total_animales",
#         "total_plantas",
#         "total_litros",
#         "actualizado",
#     )
#     search_fields = ("setup__name",)
#     readonly_fields = ("actualizado",)
#     autocomplete_fields = ("setup",)
#
# Nota: autocomplete_fields = ("setup",) exige que AquariumSetupAdmin tenga
# search_fields, y ya los tiene ("name").

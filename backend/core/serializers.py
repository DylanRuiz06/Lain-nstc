"""Serializers básicos de la API de Lain."""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import (
    AquariumSetup,
    Biotope,
    Color,
    SetupSpecies,
    Species,
    SpeciesColor,
    SpeciesTheme,
    Theme,
)
from .validators import validar_rangos_especie


def _nombre_limpio(valor):
    """Quita espacios y rechaza nombres vacíos."""
    valor = (valor or "").strip()
    if not valor:
        raise serializers.ValidationError("El nombre no puede estar vacío.")
    return valor


class BiotopeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Biotope
        fields = ("id", "name", "region")


class ColorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Color
        fields = ("id", "name")


class ThemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Theme
        fields = ("id", "name", "description")


class SpeciesSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Species
        fields = (
            "id",
            "common_name",
            "scientific_name",
            "kind",
            "swim_zone",
            "adult_size_cm",
            "min_tank_liters",
            "min_group_size",
        )


class SpeciesSerializer(serializers.ModelSerializer):
    biotope = serializers.StringRelatedField()
    biotope_id = serializers.IntegerField(read_only=True)
    colors = serializers.SerializerMethodField()
    themes = serializers.SerializerMethodField()

    class Meta:
        model = Species
        fields = (
            "id",
            "common_name",
            "scientific_name",
            "kind",
            "temp_min",
            "temp_max",
            "ph_min",
            "ph_max",
            "gh_min",
            "gh_max",
            "adult_size_cm",
            "min_tank_liters",
            "min_group_size",
            "diet",
            "temperament",
            "swim_zone",
            "eats_plants",
            "fin_nipper",
            "territorial",
            "biotope",
            "biotope_id",
            "colors",
            "themes",
        )

    def get_colors(self, obj):
        return [
            {
                "id": sc.color.id,
                "name": sc.color.name,
                "is_dominant": sc.is_dominant,
            }
            for sc in obj.species_colors.all()
        ]

    def get_themes(self, obj):
        return [st.theme.name for st in obj.species_themes.all()]


class SetupSpeciesSerializer(serializers.ModelSerializer):
    species = SpeciesSummarySerializer(read_only=True)

    class Meta:
        model = SetupSpecies
        fields = ("id", "species", "quantity", "role")


class AquariumSetupSerializer(serializers.ModelSerializer):
    items = SetupSpeciesSerializer(many=True, read_only=True)
    tag = serializers.SerializerMethodField()
    capacity_percentage = serializers.SerializerMethodField()

    class Meta:
        model = AquariumSetup
        fields = (
            "id",
            "name",
            "volume_liters",
            "length_cm",
            "width_cm",
            "height_cm",
            "target_ph_min",
            "target_ph_max",
            "target_temp_min",
            "target_temp_max",
            "status",
            "tag",
            "score",
            "capacity_percentage",
            "reasons",
            "warnings",
            "items",
        )

    def get_tag(self, obj):
        if obj.status == "mejor_opcion":
            return "MEJOR OPCIÓN"
        if obj.status == "recomendada":
            return "RECOMENDADA"
        return "GUARDADO"

    def get_capacity_percentage(self, obj):
        # Importación local para mantener simple la separación de archivos.
        from .services import evaluar_capacidad

        items = [(item.species, item.quantity) for item in obj.items.all()]
        return evaluar_capacidad(obj.volume_liters, items)["percentage"]


class SpeciesAdminSerializer(serializers.ModelSerializer):
    """Especie editable desde el admin de la web, con validaciones de rangos."""

    color_ids = serializers.PrimaryKeyRelatedField(
        queryset=Color.objects.all(), many=True, required=False, write_only=True
    )
    theme_ids = serializers.PrimaryKeyRelatedField(
        queryset=Theme.objects.all(), many=True, required=False, write_only=True
    )
    colors = serializers.SerializerMethodField()
    themes = serializers.SerializerMethodField()

    class Meta:
        model = Species
        fields = (
            "id",
            "common_name",
            "scientific_name",
            "kind",
            "temp_min",
            "temp_max",
            "ph_min",
            "ph_max",
            "gh_min",
            "gh_max",
            "adult_size_cm",
            "min_tank_liters",
            "min_group_size",
            "diet",
            "temperament",
            "swim_zone",
            "eats_plants",
            "fin_nipper",
            "territorial",
            "biotope",
            "color_ids",
            "theme_ids",
            "colors",
            "themes",
        )

    def get_colors(self, obj):
        return [
            {"id": sc.color.id, "name": sc.color.name}
            for sc in obj.species_colors.all()
        ]

    def get_themes(self, obj):
        return [
            {"id": st.theme.id, "name": st.theme.name}
            for st in obj.species_themes.all()
        ]

    def validate_common_name(self, valor):
        return _nombre_limpio(valor)

    def validate_scientific_name(self, valor):
        return _nombre_limpio(valor)

    def validate(self, attrs):
        def actual(campo):
            if campo in attrs:
                return attrs[campo]
            return getattr(self.instance, campo, None)

        try:
            validar_rangos_especie(
                actual("temp_min"),
                actual("temp_max"),
                actual("ph_min"),
                actual("ph_max"),
                actual("gh_min"),
                actual("gh_max"),
                actual("adult_size_cm"),
                actual("min_tank_liters"),
                actual("min_group_size"),
            )
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.message_dict)
        return attrs

    def _guardar_relaciones(self, especie, color_ids, theme_ids):
        if color_ids is not None:
            especie.species_colors.all().delete()
            for color in dict.fromkeys(color_ids):
                SpeciesColor.objects.create(species=especie, color=color)
        if theme_ids is not None:
            especie.species_themes.all().delete()
            for theme in dict.fromkeys(theme_ids):
                SpeciesTheme.objects.create(species=especie, theme=theme)

    def create(self, validated_data):
        color_ids = validated_data.pop("color_ids", None)
        theme_ids = validated_data.pop("theme_ids", None)
        especie = Species.objects.create(**validated_data)
        self._guardar_relaciones(especie, color_ids, theme_ids)
        return especie

    def update(self, instance, validated_data):
        color_ids = validated_data.pop("color_ids", None)
        theme_ids = validated_data.pop("theme_ids", None)
        for campo, valor in validated_data.items():
            setattr(instance, campo, valor)
        instance.save()
        self._guardar_relaciones(instance, color_ids, theme_ids)
        return instance


class ThemeAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Theme
        fields = ("id", "name", "description")

    def validate_name(self, valor):
        return _nombre_limpio(valor)


class ColorAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Color
        fields = ("id", "name")

    def validate_name(self, valor):
        return _nombre_limpio(valor)


class BiotopeAdminSerializer(serializers.ModelSerializer):
    class Meta:
        model = Biotope
        fields = ("id", "name", "region")

    def validate_name(self, valor):
        return _nombre_limpio(valor)

    def validate_region(self, valor):
        return _nombre_limpio(valor)


# ===========================================================================
# EJEMPLO COMENTADO: SERIALIZER DE UNA TABLA NUEVA
# ===========================================================================
# Acompaña a SetupTotals de models.py. Convierte la fila de totales a JSON:
#   { "setup": 3, "setup_name": "...", "total_animales": 12, ... }
#
# from .models import SetupTotals  # agregar al import de arriba
#
# class SetupTotalsSerializer(serializers.ModelSerializer):
#     setup_name = serializers.CharField(source="setup.name", read_only=True)
#
#     class Meta:
#         model = SetupTotals
#         fields = (
#             "id",
#             "setup",
#             "setup_name",
#             "total_animales",
#             "total_plantas",
#             "total_litros",
#             "actualizado",
#         )
#         read_only_fields = (
#             "total_animales",
#             "total_plantas",
#             "total_litros",
#             "actualizado",
#         )
#
# Como los totales se calculan con SetupTotals.recalcular(), se marcan como
# read_only: el cliente no los inventa, solo los consulta.

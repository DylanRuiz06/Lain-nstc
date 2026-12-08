"""Modelos de Lain.

El catálogo es curado y se puede ampliar desde el admin.
Como referencia externa se pueden consultar FishBase o Seriously Fish,
pero el proyecto no hace integraciones automáticas.
"""
from django.db import models

KIND_CHOICES = [
    ("pez", "Pez"),
    ("invertebrado", "Invertebrado"),
    ("planta", "Planta"),
]

DIET_CHOICES = [
    ("carnivoro", "Carnívoro"),
    ("omnivoro", "Omnívoro"),
    ("herbivoro", "Herbívoro"),
    ("no_aplica", "No aplica"),
]

TEMPERAMENT_CHOICES = [
    ("pacifico", "Pacífico"),
    ("semiagresivo", "Semiagresivo"),
    ("agresivo", "Agresivo"),
    ("no_aplica", "No aplica"),
]

ZONE_CHOICES = [
    ("superior", "Superior"),
    ("media", "Media"),
    ("fondo", "Fondo"),
]

STATUS_CHOICES = [
    ("compatible", "Compatible"),
    ("precaucion", "Precaución"),
    ("incompatible", "Incompatible"),
]

RELATION_CHOICES = [
    ("depredacion", "Depredación"),
    ("agresion", "Agresión"),
    ("territorialidad", "Territorialidad"),
    ("compatible", "Compatible"),
    ("incompatible", "Incompatible"),
]

SETUP_STATUS_CHOICES = [
    ("mejor_opcion", "Mejor opción"),
    ("recomendada", "Recomendada"),
]

ROLE_CHOICES = [
    ("ancla", "Ancla"),
    ("grupo", "Grupo"),
    ("limpieza", "Limpieza"),
    ("planta", "Planta"),
]


class Biotope(models.Model):
    name = models.CharField("nombre", max_length=80, unique=True)
    region = models.CharField("región", max_length=120)

    class Meta:
        ordering = ["name"]
        verbose_name = "biotopo"
        verbose_name_plural = "biotopos"

    def __str__(self):
        return self.name


class Species(models.Model):
    common_name = models.CharField("nombre común", max_length=120)
    scientific_name = models.CharField("nombre científico", max_length=150)
    kind = models.CharField("tipo", max_length=20, choices=KIND_CHOICES)
    temp_min = models.FloatField("temperatura mínima (°C)")
    temp_max = models.FloatField("temperatura máxima (°C)")
    ph_min = models.FloatField("pH mínimo")
    ph_max = models.FloatField("pH máximo")
    gh_min = models.PositiveIntegerField("GH mínimo")
    gh_max = models.PositiveIntegerField("GH máximo")
    adult_size_cm = models.FloatField("tamaño adulto (cm)")
    min_tank_liters = models.PositiveIntegerField("litros mínimos")
    min_group_size = models.PositiveIntegerField("grupo mínimo", default=1)
    diet = models.CharField("dieta", max_length=20, choices=DIET_CHOICES)
    temperament = models.CharField(
        "temperamento", max_length=20, choices=TEMPERAMENT_CHOICES
    )
    swim_zone = models.CharField(
        "zona de natación", max_length=20, choices=ZONE_CHOICES
    )
    eats_plants = models.BooleanField("come plantas", default=False)
    fin_nipper = models.BooleanField("muerde aletas", default=False)
    territorial = models.BooleanField("territorial", default=False)
    biotope = models.ForeignKey(
        Biotope,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="species",
        verbose_name="biotopo",
    )
    colors = models.ManyToManyField(
        "Color", through="SpeciesColor", related_name="species", blank=True
    )
    themes = models.ManyToManyField(
        "Theme", through="SpeciesTheme", related_name="species", blank=True
    )

    class Meta:
        ordering = ["common_name"]
        verbose_name = "especie"
        verbose_name_plural = "especies"

    def __str__(self):
        return f"{self.common_name} ({self.scientific_name})"

    def clean(self):
        """Validaciones también aplicables desde el admin de Django."""
        from .validators import validar_rangos_especie

        validar_rangos_especie(
            self.temp_min,
            self.temp_max,
            self.ph_min,
            self.ph_max,
            self.gh_min,
            self.gh_max,
            self.adult_size_cm,
            self.min_tank_liters,
            self.min_group_size,
        )


class Color(models.Model):
    name = models.CharField("nombre", max_length=60, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "color"
        verbose_name_plural = "colores"

    def __str__(self):
        return self.name


class SpeciesColor(models.Model):
    species = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="species_colors"
    )
    color = models.ForeignKey(
        Color, on_delete=models.CASCADE, related_name="species_colors"
    )
    is_dominant = models.BooleanField("color dominante", default=False)

    class Meta:
        unique_together = ("species", "color")
        verbose_name = "color de especie"
        verbose_name_plural = "colores de especies"

    def __str__(self):
        return f"{self.species.common_name} - {self.color.name}"


class Theme(models.Model):
    name = models.CharField("nombre", max_length=80, unique=True)
    description = models.TextField("descripción", blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "temática"
        verbose_name_plural = "temáticas"

    def __str__(self):
        return self.name


class SpeciesTheme(models.Model):
    species = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="species_themes"
    )
    theme = models.ForeignKey(
        Theme, on_delete=models.CASCADE, related_name="species_themes"
    )

    class Meta:
        unique_together = ("species", "theme")
        verbose_name = "temática de especie"
        verbose_name_plural = "temáticas de especies"

    def __str__(self):
        return f"{self.species.common_name} - {self.theme.name}"


class SpeciesRelation(models.Model):
    """Relaciones curadas que tienen prioridad sobre la evaluación automática."""

    species_a = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="relations_a"
    )
    species_b = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="relations_b"
    )
    type = models.CharField("tipo", max_length=30, choices=RELATION_CHOICES)
    reason = models.TextField("razón")
    evidence = models.TextField("evidencia", blank=True)

    class Meta:
        unique_together = ("species_a", "species_b", "type")
        verbose_name = "relación entre especies"
        verbose_name_plural = "relaciones entre especies"

    def __str__(self):
        return f"{self.species_a.common_name} / {self.species_b.common_name}: {self.type}"


class CompatibilityPair(models.Model):
    """Matriz de compatibilidad guardada para reutilizar evaluaciones."""

    species_a = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="compat_a"
    )
    species_b = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="compat_b"
    )
    status = models.CharField("estado", max_length=20, choices=STATUS_CHOICES)
    score = models.DecimalField("puntuación", max_digits=5, decimal_places=2)
    reason = models.TextField("razones", blank=True)

    class Meta:
        unique_together = ("species_a", "species_b")
        ordering = ["species_a", "species_b"]
        verbose_name = "par de compatibilidad"
        verbose_name_plural = "matriz de compatibilidad"

    def __str__(self):
        return f"{self.species_a.common_name} / {self.species_b.common_name}: {self.status}"


class AquariumSetup(models.Model):
    name = models.CharField("nombre", max_length=150)
    volume_liters = models.PositiveIntegerField("volumen (L)")
    length_cm = models.PositiveIntegerField("largo (cm)", default=0)
    width_cm = models.PositiveIntegerField("ancho (cm)", default=0)
    height_cm = models.PositiveIntegerField("alto (cm)", default=0)
    target_ph_min = models.FloatField("pH objetivo mínimo")
    target_ph_max = models.FloatField("pH objetivo máximo")
    target_temp_min = models.FloatField("temperatura objetivo mínima (°C)")
    target_temp_max = models.FloatField("temperatura objetivo máxima (°C)")
    status = models.CharField(
        "estado", max_length=20, choices=SETUP_STATUS_CHOICES, default="recomendada"
    )

    # Campos extra para guardar la explicación sin recalcularla.
    score = models.FloatField("puntuación", default=0)
    reasons = models.JSONField("razones", default=list, blank=True)
    warnings = models.JSONField("advertencias", default=list, blank=True)

    class Meta:
        ordering = ["-id"]
        verbose_name = "acuario planificado"
        verbose_name_plural = "acuarios planificados"

    def __str__(self):
        return f"{self.name} ({self.volume_liters} L)"

    def clean(self):
        """Evita guardar rangos de agua incoherentes desde el admin."""
        from .validators import validar_rangos_agua

        validar_rangos_agua(
            self.target_temp_min,
            self.target_temp_max,
            self.target_ph_min,
            self.target_ph_max,
            self.volume_liters,
        )


class SetupSpecies(models.Model):
    setup = models.ForeignKey(
        AquariumSetup, on_delete=models.CASCADE, related_name="items"
    )
    species = models.ForeignKey(
        Species, on_delete=models.CASCADE, related_name="setup_items"
    )
    quantity = models.PositiveIntegerField("cantidad", default=1)
    role = models.CharField("rol", max_length=20, choices=ROLE_CHOICES, default="grupo")

    class Meta:
        unique_together = ("setup", "species")
        verbose_name = "especie del acuario"
        verbose_name_plural = "especies del acuario"

    def __str__(self):
        return f"{self.setup.name}: {self.species.common_name} x {self.quantity}"


# ===========================================================================
# EJEMPLO COMENTADO: CÓMO AGREGAR UNA TABLA NUEVA
# ===========================================================================
# Todo este bloque está comentado a propósito: no se ejecuta ni crea migraciones.
# Sirve como plantilla para agregar más tablas al proyecto.
#
# Regla general:
#   1. Define el modelo en este archivo.
#   2. Ejecuta makemigrations + migrate.
#   3. Regístralo en admin.py si quieres verlo en el admin de Django.
#   4. Crea un serializer en serializers.py si tendrá API.
#   5. Crea una vista en views.py y una ruta en urls.py.
#   6. Agrega la llamada en frontend/src/api.js y la tabla/página en Vue.
#
# Tipos de relación que ya usa el proyecto:
#   - ForeignKey:        varias filas hijas por padre (SetupSpecies → AquariumSetup).
#   - OneToOneField:     una fila hija por padre (el ejemplo de abajo).
#   - ManyToManyField:   relación N-N (Species → Theme).
#   - through:           N-N con datos extra (SpeciesColor, SpeciesTheme).
#
# Caso de ejemplo: queremos una tabla que guarde una suma calculada a partir de
# tablas que ya existen. La llamaremos SetupTotals y tendrá una fila por setup.
#
# class SetupTotals(models.Model):
#     setup = models.OneToOneField(
#         AquariumSetup,
#         on_delete=models.CASCADE,
#         related_name="totals",
#         verbose_name="acuario",
#     )
#     total_animales = models.PositiveIntegerField("animales", default=0)
#     total_plantas = models.PositiveIntegerField("plantas", default=0)
#     total_litros = models.FloatField("litros estimados", default=0)
#     actualizado = models.DateTimeField("actualizado", auto_now=True)
#
#     class Meta:
#         verbose_name = "totales del acuario"
#         verbose_name_plural = "totales de acuarios"
#
#     def __str__(self):
#         return f"Totales de {self.setup.name}"
#
#     @classmethod
#     def recalcular(cls, setup):
#         """Suma cantidades y litros desde SetupSpecies y Species."""
#         items = setup.items.select_related("species")
#         animales = 0
#         plantas = 0
#         litros = 0.0
#
#         for item in items:
#             especie = item.species
#             if especie.kind == "planta":
#                 plantas += item.quantity
#                 litros += 0.5 * item.quantity
#             else:
#                 animales += item.quantity
#                 if especie.kind == "invertebrado":
#                     litros += 1.0 * item.quantity
#                 else:
#                     litros += max(2.0, especie.adult_size_cm) * item.quantity
#
#         totales, _ = cls.objects.update_or_create(
#             setup=setup,
#             defaults={
#                 "total_animales": animales,
#                 "total_plantas": plantas,
#                 "total_litros": round(litros, 1),
#             },
#         )
#         return totales
#
# Si la suma fuera solo de una columna, se puede usar el ORM directamente:
#
#     from django.db.models import Sum  # se puede importar arriba
#     total = setup.items.aggregate(total=Sum("quantity"))["total"] or 0
#
# Pero aquí la carga depende de la especie (pez, invertebrado o planta), por eso
# el ejemplo recorre las filas y suma en Python.
#
# ¿Cuándo recalcular?
#   - Al crear o modificar un SetupSpecies.
#   - Al borrar un SetupSpecies.
#   - Al generar un setup nuevo.
# Lo más simple es llamar a SetupTotals.recalcular(setup) desde la vista o desde
# el servicio que modifica las especies del setup. No conviene ponerlo en save()
# de SetupSpecies sin cuidado, porque puede provocar llamadas repetidas.
#
# Para activar el ejemplo:
#   1. Descomenta la clase.
#   2. cd backend
#      python manage.py makemigrations core
#      python manage.py migrate
#   3. Descomenta los ejemplos de admin.py, serializers.py, views.py y urls.py.
#   4. Descomenta la llamada y la tabla de frontend/src/views/ResultsView.vue.
#
# Nota: esta tabla guarda una copia de la suma (datos denormalizados). Si cambias
# una cantidad o una especie, hay que recalcularla. La alternativa es calcular
# la suma al vuelo en el serializer o en la vista y no guardar nada.

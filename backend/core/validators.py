"""Validaciones simples compartidas por modelos, serializers y vistas."""
from django.core.exceptions import ValidationError


def validar_rangos_especie(
    temp_min,
    temp_max,
    ph_min,
    ph_max,
    gh_min,
    gh_max,
    adult_size_cm,
    min_tank_liters,
    min_group_size,
):
    """Revisa que los rangos y medidas de una especie tengan sentido."""
    errores = {}

    if temp_min is None or temp_max is None:
        errores["temp_min"] = "Debes indicar la temperatura mínima y máxima."
    elif temp_min > temp_max:
        errores["temp_min"] = "La temperatura mínima no puede ser mayor que la máxima."
    elif temp_min < -5 or temp_max > 45:
        errores["temp_min"] = "La temperatura debe estar entre -5 y 45 °C."

    if ph_min is None or ph_max is None:
        errores["ph_min"] = "Debes indicar el pH mínimo y máximo."
    elif ph_min > ph_max:
        errores["ph_min"] = "El pH mínimo no puede ser mayor que el máximo."
    elif ph_min < 0 or ph_max > 14:
        errores["ph_min"] = "El pH debe estar entre 0 y 14."

    if gh_min is None or gh_max is None:
        errores["gh_min"] = "Debes indicar el GH mínimo y máximo."
    elif gh_min > gh_max:
        errores["gh_min"] = "El GH mínimo no puede ser mayor que el máximo."
    elif gh_min < 0 or gh_max > 50:
        errores["gh_min"] = "El GH debe estar entre 0 y 50."

    if adult_size_cm is None or adult_size_cm <= 0:
        errores["adult_size_cm"] = "El tamaño adulto debe ser mayor que cero."
    if min_tank_liters is None or min_tank_liters <= 0:
        errores["min_tank_liters"] = "El tanque mínimo debe ser mayor que cero."
    if min_group_size is None or min_group_size < 1:
        errores["min_group_size"] = "El grupo mínimo debe ser al menos 1."

    if errores:
        raise ValidationError(errores)


def validar_rangos_agua(temp_min, temp_max, ph_min, ph_max, volumen):
    """Valida los objetivos de agua de un setup."""
    errores = {}

    if volumen is None or volumen <= 0:
        errores["volume_liters"] = "El volumen debe ser mayor que cero."
    if temp_min is None or temp_max is None or temp_min > temp_max:
        errores["target_temp_min"] = (
            "La temperatura mínima no puede ser mayor que la máxima."
        )
    elif temp_min < -5 or temp_max > 45:
        errores["target_temp_min"] = "La temperatura debe estar entre -5 y 45 °C."
    if ph_min is None or ph_max is None or ph_min > ph_max:
        errores["target_ph_min"] = "El pH mínimo no puede ser mayor que el máximo."
    elif ph_min < 0 or ph_max > 14:
        errores["target_ph_min"] = "El pH debe estar entre 0 y 14."

    if errores:
        raise ValidationError(errores)

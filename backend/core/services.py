"""Lógica principal de Lain.

Aquí viven las cuatro funciones del core, escritas de forma simple:
- evaluar_par / evaluar_grupo: compatibilidad.
- evaluar_capacidad: carga biológica, grupos y zonas.
- generar_setups: algoritmo voraz de planificación.
- recomendar_expansion: especies que se pueden añadir.

No hay capa de repositorios ni patrones complejos: las funciones consultan
los modelos directamente.
"""
from django.db.models import Q

from .models import (
    AquariumSetup,
    Color,
    CompatibilityPair,
    SetupSpecies,
    Species,
    SpeciesRelation,
    Theme,
)

# Pesos de la puntuación de una candidata durante la generación.
PESO_COMPATIBILIDAD = 40
PESO_COLORES = 20
PESO_TEMATICA = 15
PESO_ZONA = 15
PESO_PRINCIPIANTE = 10

MAX_ESPECIES = 6
MAX_PLANTAS = 2
UMBRAL_GENERACION = 70
RESERVA_PLANTAS = 2.0

PREFIJO_OK = "OK: "
PREFIJO_AVISO = "AVISO: "
PREFIJO_CONFLICTO = "CONFLICTO: "


# ---------------------------------------------------------------------------
# Utilidades pequeñas
# ---------------------------------------------------------------------------

def _rango_solapado(min_a, max_a, min_b, max_b):
    """Devuelve (mínimo, máximo) común o None si no hay solapamiento."""
    if None in (min_a, max_a, min_b, max_b):
        return None
    inferior = max(min_a, min_b)
    superior = min(max_a, max_b)
    if inferior > superior:
        return None
    return (inferior, superior)


def _ventana_solapa(especie, ventana):
    """Revisa si una especie entra en la ventana de pH y temperatura."""
    temp = _rango_solapado(
        especie.temp_min, especie.temp_max, ventana["temp_min"], ventana["temp_max"]
    )
    ph = _rango_solapado(
        especie.ph_min, especie.ph_max, ventana["ph_min"], ventana["ph_max"]
    )
    return temp is not None and ph is not None


def _resumen_especie(especie):
    """Datos cortos para las respuestas de compatibilidad."""
    return {
        "id": especie.id,
        "common_name": especie.common_name,
        "scientific_name": especie.scientific_name,
        "kind": especie.kind,
        "adult_size_cm": especie.adult_size_cm,
        "swim_zone": especie.swim_zone,
        "min_tank_liters": especie.min_tank_liters,
        "temp_min": especie.temp_min,
        "temp_max": especie.temp_max,
        "ph_min": especie.ph_min,
        "ph_max": especie.ph_max,
        "gh_min": especie.gh_min,
        "gh_max": especie.gh_max,
        "colors": [sc.color.name for sc in especie.species_colors.all()],
    }


def _detalles_par(a, b):
    """Datos estructurados para las tarjetas del comparador."""
    temp = _rango_solapado(a.temp_min, a.temp_max, b.temp_min, b.temp_max)
    ph = _rango_solapado(a.ph_min, a.ph_max, b.ph_min, b.ph_max)
    gh = _rango_solapado(a.gh_min, a.gh_max, b.gh_min, b.gh_max)
    menor = min(a.adult_size_cm, b.adult_size_cm)
    mayor = max(a.adult_size_cm, b.adult_size_cm)
    return {
        "temperature": {
            "a": [a.temp_min, a.temp_max],
            "b": [b.temp_min, b.temp_max],
            "overlap": list(temp) if temp else None,
        },
        "ph": {
            "a": [a.ph_min, a.ph_max],
            "b": [b.ph_min, b.ph_max],
            "overlap": list(ph) if ph else None,
        },
        "gh": {
            "a": [a.gh_min, a.gh_max],
            "b": [b.gh_min, b.gh_max],
            "overlap": list(gh) if gh else None,
        },
        "zones": {
            "a": a.swim_zone,
            "b": b.swim_zone,
            "same": a.swim_zone == b.swim_zone and a.kind != "planta" and b.kind != "planta",
        },
        "size": {
            "a": a.adult_size_cm,
            "b": b.adult_size_cm,
            "ratio": round(mayor / menor, 2) if menor > 0 else None,
        },
        "temperament": {
            "a": a.temperament,
            "b": b.temperament,
        },
        "diet": {
            "a": a.diet,
            "b": b.diet,
        },
    }


def _leer_razones(texto):
    """Separa una evaluación guardada en razones y advertencias."""
    razones = []
    advertencias = []
    for linea in texto.split("\n"):
        linea = linea.strip()
        if not linea:
            continue
        mensaje = linea
        for prefijo in (PREFIJO_OK, PREFIJO_AVISO, PREFIJO_CONFLICTO):
            if linea.startswith(prefijo):
                mensaje = linea[len(prefijo):]
                break
        razones.append(mensaje)
        if linea.startswith(PREFIJO_AVISO) or linea.startswith(PREFIJO_CONFLICTO):
            advertencias.append(mensaje)
    return razones, advertencias


def _carga_especie(especie, cantidad):
    """Carga biológica simple en litros.

    Peces: un litro por centímetro de tamaño adulto (mínimo 2 L).
    Invertebrados: 1 L por unidad. Plantas: 0,5 L por unidad.
    """
    if especie.kind == "planta":
        return 0.5 * cantidad
    if especie.kind == "invertebrado":
        return 1.0 * cantidad
    return max(2.0, especie.adult_size_cm) * cantidad


def _normalizar_items(items):
    """Convierte [(especie, cantidad)] o [{species, quantity}] a una lista limpia."""
    acumulado = {}
    for item in items or []:
        if isinstance(item, dict):
            especie = item.get("species")
            cantidad = item.get("quantity", 1)
        else:
            especie, cantidad = item
        if especie is None:
            continue
        try:
            cantidad = int(cantidad)
        except (TypeError, ValueError):
            continue
        if cantidad <= 0:
            continue
        if especie.id in acumulado:
            acumulado[especie.id]["quantity"] += cantidad
        else:
            acumulado[especie.id] = {"species": especie, "quantity": cantidad}
    return list(acumulado.values())


def _entero(valor, por_defecto=None):
    try:
        return int(valor)
    except (TypeError, ValueError):
        return por_defecto


def _numero(valor, por_defecto=None):
    try:
        return float(valor)
    except (TypeError, ValueError):
        return por_defecto


# ---------------------------------------------------------------------------
# 1. Compatibilidad entre especies
# ---------------------------------------------------------------------------

def evaluar_par(especie_a, especie_b, usar_cache=True):
    """Evalúa dos especies y guarda/reutiliza el resultado.

    Reglas principales:
    - Sin solapamiento de pH, temperatura o GH: incompatible.
    - Depredación: el mayor mide 2,5 veces o más que el menor y es carnívoro/omnívoro.
    - Agresivo con pacífico, consumo de plantas, aletas y territorio.
    - Las relaciones curadas en SpeciesRelation tienen prioridad.
    """
    if especie_a.id == especie_b.id:
        return {
            "species_a": _resumen_especie(especie_a),
            "species_b": _resumen_especie(especie_b),
            "status": "incompatible",
            "score": 0,
            "reasons": ["Es la misma especie."],
            "warnings": ["Elige dos especies distintas."],
            "details": _detalles_par(especie_a, especie_b),
        }

    # El par se ordena por ID para no duplicar filas en la matriz.
    a, b = sorted([especie_a, especie_b], key=lambda s: s.id)

    guardado = None
    if usar_cache:
        guardado = CompatibilityPair.objects.filter(
            Q(species_a=a, species_b=b) | Q(species_a=b, species_b=a)
        ).first()

    if guardado is not None:
        razones, advertencias = _leer_razones(guardado.reason)
        return {
            "species_a": _resumen_especie(especie_a),
            "species_b": _resumen_especie(especie_b),
            "status": guardado.status,
            "score": float(guardado.score),
            "reasons": razones,
            "warnings": advertencias,
            "details": _detalles_par(especie_a, especie_b),
        }

    puntuacion = 100.0
    hay_conflicto = False
    lineas = []

    def marcar_ok(mensaje):
        lineas.append(PREFIJO_OK + mensaje)

    def marcar_aviso(mensaje, puntos):
        nonlocal puntuacion
        puntuacion -= puntos
        lineas.append(PREFIJO_AVISO + mensaje)

    def marcar_conflicto(mensaje, puntos):
        nonlocal puntuacion, hay_conflicto
        puntuacion -= puntos
        hay_conflicto = True
        lineas.append(PREFIJO_CONFLICTO + mensaje)

    # --- Condiciones del agua ---
    temp = _rango_solapado(a.temp_min, a.temp_max, b.temp_min, b.temp_max)
    if temp is None:
        marcar_conflicto(
            f"Temperatura incompatible: {a.temp_min}-{a.temp_max} °C frente a "
            f"{b.temp_min}-{b.temp_max} °C.",
            40,
        )
    else:
        marcar_ok(f"Temperatura en común: {temp[0]}-{temp[1]} °C.")
        if (temp[1] - temp[0]) < 2:
            marcar_aviso("El margen de temperatura en común es muy estrecho.", 8)

    ph = _rango_solapado(a.ph_min, a.ph_max, b.ph_min, b.ph_max)
    if ph is None:
        marcar_conflicto(
            f"pH incompatible: {a.ph_min}-{a.ph_max} frente a {b.ph_min}-{b.ph_max}.",
            40,
        )
    else:
        marcar_ok(f"pH en común: {ph[0]}-{ph[1]}.")
        if (ph[1] - ph[0]) < 0.5:
            marcar_aviso("El margen de pH en común es muy estrecho.", 8)

    gh = _rango_solapado(a.gh_min, a.gh_max, b.gh_min, b.gh_max)
    if gh is None:
        marcar_conflicto(
            f"Dureza incompatible: GH {a.gh_min}-{a.gh_max} frente a "
            f"GH {b.gh_min}-{b.gh_max}.",
            25,
        )
    else:
        marcar_ok(f"Dureza en común: GH {gh[0]}-{gh[1]}.")
        if (gh[1] - gh[0]) < 3:
            marcar_aviso("El margen de dureza en común es muy estrecho.", 5)

    # --- Plantas ---
    if a.kind == "planta" and b.kind == "planta":
        marcar_ok("Ambas son plantas y no compiten por zonas de natación.")
    elif a.kind == "planta" or b.kind == "planta":
        planta = a if a.kind == "planta" else b
        animal = b if a.kind == "planta" else a
        if animal.eats_plants:
            marcar_conflicto(
                f"{animal.common_name} está marcada como consumidora de plantas "
                f"y podría dañar a {planta.common_name}.",
                50,
            )
        else:
            marcar_ok(f"{animal.common_name} no está marcada como consumidora de plantas.")
    else:
        # --- Biología y comportamiento ---
        mayor = a if a.adult_size_cm >= b.adult_size_cm else b
        menor = b if mayor is a else a
        if (
            menor.adult_size_cm > 0
            and mayor.adult_size_cm >= 2.5 * menor.adult_size_cm
            and mayor.diet in ("carnivoro", "omnivoro")
        ):
            marcar_conflicto(
                f"Riesgo de depredación: {mayor.common_name} ({mayor.adult_size_cm} cm) "
                f"podría comerse a {menor.common_name} ({menor.adult_size_cm} cm).",
                50,
            )
        else:
            marcar_ok("El tamaño adulto no sugiere riesgo de depredación.")

        if a.diet != b.diet:
            if {a.diet, b.diet} == {"carnivoro", "herbivoro"}:
                marcar_aviso("Dietas opuestas: una es carnívora y la otra herbívora.", 8)
            else:
                marcar_aviso("Tienen dietas diferentes; revisa la alimentación.", 4)
        else:
            marcar_ok("Comparten el mismo tipo de dieta.")

        if "agresivo" in (a.temperament, b.temperament) and "pacifico" in (
            a.temperament,
            b.temperament,
        ):
            marcar_conflicto(
                f"Temperamento incompatible: {a.common_name} es {a.temperament} y "
                f"{b.common_name} es {b.temperament}.",
                30,
            )
        elif "semiagresivo" in (a.temperament, b.temperament) and "pacifico" in (
            a.temperament,
            b.temperament,
        ):
            marcar_aviso("Una especie es semiagresiva y la otra pacífica.", 10)
        elif a.temperament == b.temperament == "agresivo":
            marcar_aviso("Ambas son agresivas; requiere un acuario amplio y escondites.", 10)
        elif a.temperament == b.temperament == "semiagresivo":
            marcar_aviso("Ambas son semiagresivas; vigila la convivencia.", 5)
        else:
            marcar_ok("Temperamentos compatibles.")

        if a.territorial and b.territorial:
            marcar_aviso("Las dos son territoriales; competirán por escondites.", 10)

        if (a.fin_nipper or b.fin_nipper) and a.kind == "pez" and b.kind == "pez":
            marcar_aviso("Una de las especies tiende a morder aletas.", 20)

        if a.swim_zone == b.swim_zone:
            marcar_aviso(
                f"Comparten la zona {a.swim_zone}; habrá más competencia por espacio.",
                5,
            )
        else:
            marcar_ok("Ocupan zonas de natación distintas.")

    # --- Relaciones curadas ---
    relacion = SpeciesRelation.objects.filter(
        Q(species_a=a, species_b=b) | Q(species_a=b, species_b=a)
    ).first()
    if relacion is not None:
        evidencia = f" Evidencia: {relacion.evidence}" if relacion.evidence else ""
        if relacion.type in ("depredacion", "agresion", "territorialidad", "incompatible"):
            marcar_conflicto(
                f"Relación curada ({relacion.type}): {relacion.reason}{evidencia}",
                30,
            )
        elif relacion.type == "compatible":
            puntuacion += 5
            marcar_ok(f"Relación curada compatible: {relacion.reason}{evidencia}")

    puntuacion = max(0.0, min(100.0, round(puntuacion, 1)))
    if hay_conflicto:
        estado = "incompatible"
    elif puntuacion >= 85:
        estado = "compatible"
    elif puntuacion >= 60:
        estado = "precaucion"
    else:
        estado = "incompatible"

    texto = "\n".join(lineas)
    if guardado is not None:
        guardado.status = estado
        guardado.score = puntuacion
        guardado.reason = texto
        guardado.save()
    else:
        CompatibilityPair.objects.create(
            species_a=a,
            species_b=b,
            status=estado,
            score=puntuacion,
            reason=texto,
        )

    razones, advertencias = _leer_razones(texto)
    return {
        "species_a": _resumen_especie(especie_a),
        "species_b": _resumen_especie(especie_b),
        "status": estado,
        "score": puntuacion,
        "reasons": razones,
        "warnings": advertencias,
        "details": _detalles_par(especie_a, especie_b),
    }


def evaluar_grupo(lista_especies):
    """Evalúa todos los pares de un grupo."""
    unicas = []
    vistos = set()
    for especie in lista_especies:
        if especie.id not in vistos:
            unicas.append(especie)
            vistos.add(especie.id)

    pares = []
    for i in range(len(unicas)):
        for j in range(i + 1, len(unicas)):
            pares.append(evaluar_par(unicas[i], unicas[j]))

    if any(par["status"] == "incompatible" for par in pares):
        estado = "incompatible"
    elif any(par["status"] == "precaucion" for par in pares):
        estado = "precaucion"
    else:
        estado = "compatible"

    return {"status": estado, "pairs": pares}


# ---------------------------------------------------------------------------
# 2. Capacidad y distribución
# ---------------------------------------------------------------------------

def evaluar_capacidad(volumen_litros, items):
    """Calcula carga biológica, grupos mínimos y distribución por zonas."""
    volumen = _entero(volumen_litros, 0)
    zonas = {"superior": 0, "media": 0, "fondo": 0}
    advertencias = []
    detalle = []
    total_litros = 0.0
    valido = True

    if volumen <= 0:
        return {
            "percentage": 0,
            "total_liters": 0,
            "valid": False,
            "warnings": ["El volumen debe ser mayor que cero."],
            "zones": zonas,
            "items": [],
        }

    items_normalizados = _normalizar_items(items)
    if not items_normalizados:
        advertencias.append("El acuario todavía no tiene especies.")

    for item in items_normalizados:
        especie = item["species"]
        cantidad = item["quantity"]
        litros = round(_carga_especie(especie, cantidad), 1)
        total_litros += litros

        if especie.min_tank_liters > volumen:
            valido = False
            advertencias.append(
                f"{especie.common_name} necesita al menos "
                f"{especie.min_tank_liters} L y el acuario tiene {volumen} L."
            )

        if cantidad < especie.min_group_size:
            valido = False
            advertencias.append(
                f"{especie.common_name} debería mantenerse en grupos de al menos "
                f"{especie.min_group_size}; hay {cantidad}."
            )

        if especie.kind != "planta":
            zonas[especie.swim_zone] = zonas.get(especie.swim_zone, 0) + cantidad

        detalle.append(
            {
                "species_id": especie.id,
                "name": especie.common_name,
                "quantity": cantidad,
                "liters": litros,
                "zone": especie.swim_zone,
            }
        )

    porcentaje = round((total_litros / volumen) * 100, 1)
    if porcentaje > 100:
        valido = False
        advertencias.append(
            f"La carga estimada es {porcentaje}% del volumen: el acuario está sobrecargado."
        )
    elif porcentaje > 85:
        advertencias.append(
            f"La carga estimada es {porcentaje}%: queda poco margen de crecimiento."
        )

    total_animales = sum(zonas.values())
    if total_animales >= 6:
        for zona, cantidad in zonas.items():
            if cantidad / total_animales > 0.70:
                advertencias.append(
                    f"Hay {cantidad} individuos en la zona {zona} "
                    f"({round(cantidad / total_animales * 100)}% del total)."
                )

    return {
        "percentage": porcentaje,
        "total_liters": round(total_litros, 1),
        "valid": valido,
        "warnings": advertencias,
        "zones": zonas,
        "items": detalle,
    }


def calcular_rangos_compatibles(lista_especies):
    """Calcula el rango de agua que comparten todas las especies."""
    if not lista_especies:
        return {
            "temp_min": None,
            "temp_max": None,
            "ph_min": None,
            "ph_max": None,
            "gh_min": None,
            "gh_max": None,
            "valid": False,
            "conflicts": ["No hay especies."],
        }

    resultado = {
        "temp_min": max(s.temp_min for s in lista_especies),
        "temp_max": min(s.temp_max for s in lista_especies),
        "ph_min": max(s.ph_min for s in lista_especies),
        "ph_max": min(s.ph_max for s in lista_especies),
        "gh_min": max(s.gh_min for s in lista_especies),
        "gh_max": min(s.gh_max for s in lista_especies),
    }
    conflictos = []
    if resultado["temp_min"] > resultado["temp_max"]:
        conflictos.append("No hay temperatura en común para todo el grupo.")
    if resultado["ph_min"] > resultado["ph_max"]:
        conflictos.append("No hay pH en común para todo el grupo.")
    if resultado["gh_min"] > resultado["gh_max"]:
        conflictos.append("No hay dureza en común para todo el grupo.")
    resultado["valid"] = not conflictos
    resultado["conflicts"] = conflictos
    return resultado


# ---------------------------------------------------------------------------
# 3. Generador de setups
# ---------------------------------------------------------------------------

def _puntuar_candidata(especie, elegidas, pares, color_ids, tema, zonas, principiantes):
    """Puntúa una candidata de 0 a 100 con los pesos del proyecto."""
    # Compatibilidad: 40 puntos.
    if elegidas and pares:
        promedio = sum(par["score"] for par in pares) / len(pares)
        puntos_compatibilidad = promedio / 100 * PESO_COMPATIBILIDAD
    else:
        puntos_compatibilidad = PESO_COMPATIBILIDAD

    # Colores: 20 puntos. Sin preferencia se dan 10 puntos neutrales.
    if color_ids:
        colores_especie = {sc.color_id for sc in especie.species_colors.all()}
        coincidencias = len(set(color_ids) & colores_especie)
        puntos_color = PESO_COLORES * coincidencias / len(set(color_ids))
    else:
        puntos_color = PESO_COLORES / 2

    # Temática: 15 puntos.
    if tema is not None:
        puntos_tema = (
            PESO_TEMATICA
            if any(st.theme_id == tema.id for st in especie.species_themes.all())
            else 0
        )
    else:
        puntos_tema = PESO_TEMATICA / 2

    # Zona preferida: 15 puntos.
    if zonas:
        puntos_zona = PESO_ZONA if especie.swim_zone in zonas else 0
    else:
        puntos_zona = PESO_ZONA / 2

    # Bonus para principiantes: especie pacífica, no muy grande y de tanque medio.
    if (
        principiantes
        and especie.temperament == "pacifico"
        and especie.kind != "planta"
        and especie.adult_size_cm <= 10
        and especie.min_tank_liters <= 100
    ):
        puntos_principiante = PESO_PRINCIPIANTE
    else:
        puntos_principiante = 0

    return round(
        puntos_compatibilidad
        + puntos_color
        + puntos_tema
        + puntos_zona
        + puntos_principiante,
        1,
    )


def _rol_especie(especie, ancla):
    if especie.kind == "planta":
        return "planta"
    if especie.kind == "invertebrado":
        return "limpieza"
    if especie.id == ancla.id:
        return "ancla"
    return "grupo"


def _construir_variante(
    ancla,
    candidatas,
    volumen,
    tema,
    color_ids,
    zonas,
    principiantes,
    plantas,
):
    """Construye un setup voraz a partir de una especie ancla."""
    elegidas = [ancla]
    cantidades = {ancla.id: max(1, ancla.min_group_size)}
    puntajes = [
        _puntuar_candidata(ancla, [], [], color_ids, tema, zonas, principiantes)
    ]
    ventana = {
        "temp_min": ancla.temp_min,
        "temp_max": ancla.temp_max,
        "ph_min": ancla.ph_min,
        "ph_max": ancla.ph_max,
    }
    carga = _carga_especie(ancla, cantidades[ancla.id])
    if carga > volumen:
        return None

    advertencias = []
    pares_con_precaucion = []
    limite_animales = volumen - (RESERVA_PLANTAS if plantas else 0)

    while len(elegidas) < MAX_ESPECIES:
        mejor = None
        mejor_puntaje = -1
        mejores_pares = []

        for candidata in candidatas:
            if any(actual.id == candidata.id for actual in elegidas):
                continue
            if not _ventana_solapa(candidata, ventana):
                continue

            pares = []
            valida = True
            for actual in elegidas:
                par = evaluar_par(candidata, actual)
                if par["status"] == "incompatible" or par["score"] < UMBRAL_GENERACION:
                    valida = False
                    break
                pares.append(par)
            if not valida:
                continue

            cantidad = max(1, candidata.min_group_size)
            if carga + _carga_especie(candidata, cantidad) > limite_animales:
                continue

            puntaje = _puntuar_candidata(
                candidata,
                elegidas,
                pares,
                color_ids,
                tema,
                zonas,
                principiantes,
            )
            if puntaje > mejor_puntaje:
                mejor = candidata
                mejor_puntaje = puntaje
                mejores_pares = pares

        if mejor is None:
            break

        cantidad = max(1, mejor.min_group_size)
        elegidas.append(mejor)
        cantidades[mejor.id] = cantidad
        carga += _carga_especie(mejor, cantidad)
        puntajes.append(mejor_puntaje)

        for par in mejores_pares:
            if par["status"] == "precaucion":
                pares_con_precaucion.append(par)

        # La ventana se angosta con cada nueva especie.
        ventana["temp_min"] = max(ventana["temp_min"], mejor.temp_min)
        ventana["temp_max"] = min(ventana["temp_max"], mejor.temp_max)
        ventana["ph_min"] = max(ventana["ph_min"], mejor.ph_min)
        ventana["ph_max"] = min(ventana["ph_max"], mejor.ph_max)

    # Plantas al final, solo si el usuario las pidió.
    plantas_elegidas = []
    if plantas:
        consulta = Species.objects.filter(
            kind="planta", min_tank_liters__lte=volumen
        )
        if tema is not None:
            consulta = consulta.filter(species_themes__theme=tema)
        for planta in consulta.distinct().order_by("id"):
            if len(plantas_elegidas) >= MAX_PLANTAS:
                break
            if any(actual.id == planta.id for actual in elegidas):
                continue
            if carga + _carga_especie(planta, 1) > volumen:
                continue
            compatible = True
            for actual in elegidas:
                par = evaluar_par(planta, actual)
                if par["status"] == "incompatible" or par["score"] < UMBRAL_GENERACION:
                    compatible = False
                    break
            if not compatible:
                continue
            plantas_elegidas.append(planta)
            cantidades[planta.id] = 1
            carga += _carga_especie(planta, 1)

        if not plantas_elegidas:
            advertencias.append(
                "Pediste plantas, pero no se encontró una planta compatible para este setup."
            )

    todas = elegidas + plantas_elegidas
    items = [
        {
            "species": especie,
            "quantity": cantidades[especie.id],
            "role": _rol_especie(especie, ancla),
        }
        for especie in todas
    ]

    capacidad = evaluar_capacidad(
        volumen, [(item["species"], item["quantity"]) for item in items]
    )
    advertencias.extend(capacidad["warnings"])

    for par in pares_con_precaucion:
        advertencias.append(
            f"Revisa la convivencia entre {par['species_a']['common_name']} y "
            f"{par['species_b']['common_name']}: conviene vigilarlos."
        )

    # Razones legibles para guardar y mostrar.
    razones = [
        f"Especie ancla: {ancla.common_name}, con un grupo mínimo de "
        f"{cantidades[ancla.id]}."
    ]
    for especie in elegidas[1:]:
        razones.append(
            f"Se añadió {especie.common_name} (x{cantidades[especie.id]}) por su "
            f"compatibilidad y su aporte a la zona {especie.swim_zone}."
        )
    for planta in plantas_elegidas:
        razones.append(
            f"Se añadió la planta {planta.common_name} para completar el ecosistema."
        )

    if color_ids:
        nombres_colores = []
        for especie in todas:
            for sc in especie.species_colors.all():
                if sc.color_id in color_ids and sc.color.name not in nombres_colores:
                    nombres_colores.append(sc.color.name)
        if nombres_colores:
            razones.append(
                "Coincide con tus colores preferidos: "
                + ", ".join(nombres_colores)
                + "."
            )
    if tema is not None:
        razones.append(f"Pertenece a la temática {tema.name}.")
    if principiantes:
        razones.append("Se priorizaron especies pacíficas y adecuadas para principiantes.")
    razones.append(
        f"Ventana final de agua: pH {ventana['ph_min']}-{ventana['ph_max']} y "
        f"temperatura {ventana['temp_min']}-{ventana['temp_max']} °C."
    )

    return {
        "items": items,
        "score": round(sum(puntajes) / len(puntajes), 1),
        "reasons": razones,
        "warnings": list(dict.fromkeys(advertencias)),
        "capacity_percentage": capacidad["percentage"],
        "target_ph_min": ventana["ph_min"],
        "target_ph_max": ventana["ph_max"],
        "target_temp_min": ventana["temp_min"],
        "target_temp_max": ventana["temp_max"],
    }


def _agregar_advertencias_agua(variante, temp_min, temp_max, ph_min, ph_max, gh):
    """Avisa si el agua declarada por el usuario no calza con el setup."""
    avisos = []

    if temp_min is not None and temp_max is not None:
        if _rango_solapado(
            temp_min,
            temp_max,
            variante["target_temp_min"],
            variante["target_temp_max"],
        ) is None:
            avisos.append(
                f"Tu temperatura objetivo ({temp_min}-{temp_max} °C) no coincide "
                f"con la ventana del setup ({variante['target_temp_min']}-"
                f"{variante['target_temp_max']} °C)."
            )

    if ph_min is not None and ph_max is not None:
        if _rango_solapado(
            ph_min, ph_max, variante["target_ph_min"], variante["target_ph_max"]
        ) is None:
            avisos.append(
                f"Tu pH objetivo ({ph_min}-{ph_max}) no coincide con la ventana "
                f"del setup ({variante['target_ph_min']}-{variante['target_ph_max']})."
            )

    if gh is not None:
        fuera = [
            item["species"].common_name
            for item in variante["items"]
            if item["species"].kind != "planta"
            and not (item["species"].gh_min <= gh <= item["species"].gh_max)
        ]
        if fuera:
            avisos.append(
                f"Tu GH ({gh}) queda fuera del rango recomendado para: "
                + ", ".join(fuera)
                + "."
            )

    variante["warnings"] = list(dict.fromkeys(variante["warnings"] + avisos))


def generar_setups(
    volume_liters,
    theme_id=None,
    color_ids=None,
    plants=False,
    invertebrates=False,
    zones=None,
    beginner=False,
    length_cm=0,
    width_cm=0,
    height_cm=0,
    target_temp_min=None,
    target_temp_max=None,
    target_ph_min=None,
    target_ph_max=None,
    gh=None,
):
    """Genera hasta tres setups con un algoritmo voraz.

    Devuelve {"results": [AquariumSetup], "message": "..."} o {"error": "..."}.
    """
    volumen = _entero(volume_liters, 0)
    if volumen <= 0:
        return {"error": "El volumen debe ser un número entero mayor que cero."}

    tema = None
    if theme_id not in (None, ""):
        tema = Theme.objects.filter(pk=_entero(theme_id, 0)).first()
        if tema is None:
            return {"error": "La temática seleccionada no existe."}

    color_ids = color_ids or []
    colores = list(Color.objects.filter(id__in=color_ids))
    if len(colores) != len(set(color_ids)):
        return {"error": "Uno o más colores seleccionados no existen."}
    ids_color = [color.id for color in colores]

    zonas = zones or []
    zonas_validas = {"superior", "media", "fondo"}
    if any(zona not in zonas_validas for zona in zonas):
        return {"error": "Hay una zona de natación inválida."}

    temp_min = _numero(target_temp_min) if target_temp_min not in (None, "") else None
    temp_max = _numero(target_temp_max) if target_temp_max not in (None, "") else None
    ph_min = _numero(target_ph_min) if target_ph_min not in (None, "") else None
    ph_max = _numero(target_ph_max) if target_ph_max not in (None, "") else None
    gh_valor = _entero(gh) if gh not in (None, "") else None

    if temp_min is not None and temp_max is not None and temp_min > temp_max:
        return {"error": "La temperatura mínima no puede ser mayor que la máxima."}
    if ph_min is not None and ph_max is not None and ph_min > ph_max:
        return {"error": "El pH mínimo no puede ser mayor que el máximo."}

    # Paso 2: preselección por litros y temática, tal como indica el flujo.
    # El agua del formulario se usa para avisar, no para descartar especies.
    consulta = Species.objects.filter(
        min_tank_liters__lte=volumen, kind__in=["pez", "invertebrado"]
    )
    if tema is not None:
        consulta = consulta.filter(species_themes__theme=tema)
    if not invertebrates:
        consulta = consulta.exclude(kind="invertebrado")

    candidatas = sorted(consulta.distinct(), key=lambda s: s.id)
    if not candidatas:
        return {
            "results": [],
            "message": "Sin resultados: no hay especies que cumplan esas preferencias.",
        }

    # Paso 3 y 4: hasta tres anclas distintas.
    peces = [s for s in candidatas if s.kind == "pez"]
    base_anclas = peces if peces else candidatas
    anclas = sorted(
        base_anclas,
        key=lambda s: (
            -_puntuar_candidata(s, [], [], ids_color, tema, zonas, beginner),
            s.id,
        ),
    )[:3]

    variantes = []
    vistos = set()
    for ancla in anclas:
        variante = _construir_variante(
            ancla,
            candidatas,
            volumen,
            tema,
            ids_color,
            zonas,
            beginner,
            plants,
        )
        if variante is None:
            continue
        _agregar_advertencias_agua(
            variante, temp_min, temp_max, ph_min, ph_max, gh_valor
        )
        clave = tuple(sorted(item["species"].id for item in variante["items"]))
        if clave in vistos:
            continue
        vistos.add(clave)
        variantes.append(variante)

    if not variantes:
        return {
            "results": [],
            "message": "Sin resultados: no se pudo construir un setup válido.",
        }

    # Paso 6: ordenar y marcar la mejor opción.
    variantes.sort(key=lambda v: (-v["score"], v["items"][0]["species"].id))
    resultados = []
    for indice, variante in enumerate(variantes[:3]):
        setup = AquariumSetup.objects.create(
            name=f"{tema.name if tema else 'Acuario'} {volumen} L - Opción {indice + 1}",
            volume_liters=volumen,
            length_cm=_entero(length_cm, 0) or 0,
            width_cm=_entero(width_cm, 0) or 0,
            height_cm=_entero(height_cm, 0) or 0,
            target_ph_min=variante["target_ph_min"],
            target_ph_max=variante["target_ph_max"],
            target_temp_min=variante["target_temp_min"],
            target_temp_max=variante["target_temp_max"],
            status="mejor_opcion" if indice == 0 else "recomendada",
            score=variante["score"],
            reasons=variante["reasons"],
            warnings=variante["warnings"],
        )
        for item in variante["items"]:
            SetupSpecies.objects.create(
                setup=setup,
                species=item["species"],
                quantity=item["quantity"],
                role=item["role"],
            )
        resultados.append(setup)

    return {"results": resultados, "message": ""}


# ---------------------------------------------------------------------------
# 4. Recomendaciones de expansión
# ---------------------------------------------------------------------------

def recomendar_expansion(volume_liters, items):
    """Sugiere especies que se pueden añadir sin romper el ecosistema."""
    volumen = _entero(volume_liters, 0)
    if volumen <= 0:
        return {
            "error": "El volumen debe ser mayor que cero.",
            "suggestions": [],
        }

    items_normalizados = _normalizar_items(items)
    actuales = [item["species"] for item in items_normalizados]
    ids_actuales = {especie.id for especie in actuales}

    capacidad = evaluar_capacidad(volumen, items_normalizados)
    rangos = calcular_rangos_compatibles(actuales) if actuales else None
    restante = max(0.0, 100.0 - capacidad["percentage"])

    sugerencias = []
    consulta = Species.objects.exclude(id__in=ids_actuales).filter(
        min_tank_liters__lte=volumen
    )
    for especie in consulta.order_by("common_name"):
        cantidad = max(1, especie.min_group_size)
        if capacidad["total_liters"] + _carga_especie(especie, cantidad) > volumen:
            continue

        # Debe compartir agua con el rango común de las especies actuales.
        if rangos is not None and rangos["valid"]:
            if _rango_solapado(
                especie.temp_min,
                especie.temp_max,
                rangos["temp_min"],
                rangos["temp_max"],
            ) is None:
                continue
            if _rango_solapado(
                especie.ph_min, especie.ph_max, rangos["ph_min"], rangos["ph_max"]
            ) is None:
                continue
            if _rango_solapado(
                especie.gh_min, especie.gh_max, rangos["gh_min"], rangos["gh_max"]
            ) is None:
                continue

        pares = [evaluar_par(especie, actual) for actual in actuales]
        if any(par["status"] == "incompatible" for par in pares):
            continue
        if any(par["score"] < UMBRAL_GENERACION for par in pares):
            continue

        if pares:
            puntuacion = round(sum(par["score"] for par in pares) / len(pares), 1)
            razon = "Compatible con todas las especies actuales."
            if any(par["status"] == "precaucion" for par in pares):
                razon = "Compatible con precauciones; conviene vigilar la convivencia."
        else:
            puntuacion = 100.0
            razon = "Cabe en el acuario y no compite con otras especies."

        razon += f" Se sugiere un grupo de {cantidad} y queda un {restante:.0f}% libre."
        if especie.kind == "planta":
            razon += " Es una planta y no compite por zonas de natación."

        sugerencias.append(
            {
                "species": especie,
                "quantity": cantidad,
                "reason": razon,
                "score": puntuacion,
            }
        )

    sugerencias.sort(key=lambda s: (-s["score"], s["species"].common_name))

    return {
        "suggestions": sugerencias[:10],
        "capacity": capacidad,
        "ranges": rangos,
        "warnings": capacidad["warnings"],
    }

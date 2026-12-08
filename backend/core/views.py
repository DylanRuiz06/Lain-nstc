"""Vistas de la API de Lain.

Son vistas DRF simples con @api_view. Toda la lógica pesada vive en services.py.
"""
from django.contrib.auth import authenticate
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.authtoken.models import Token
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response

from . import services
from .models import AquariumSetup, Biotope, Color, Species, Theme
from .serializers import (
    AquariumSetupSerializer,
    BiotopeAdminSerializer,
    ColorAdminSerializer,
    ColorSerializer,
    SpeciesAdminSerializer,
    SpeciesSerializer,
    ThemeAdminSerializer,
    ThemeSerializer,
)


def _leer_items(datos):
    """Convierte el JSON [{species_id, quantity}] en [(Species, cantidad)]."""
    filas = datos.get("items") or []
    if not isinstance(filas, list):
        return None, "El campo items debe ser una lista."

    items = []
    for fila in filas:
        if not isinstance(fila, dict):
            return None, "Cada item debe tener species_id y quantity."
        species_id = fila.get("species_id", fila.get("species"))
        try:
            species_id = int(species_id)
            cantidad = int(fila.get("quantity", 1))
        except (TypeError, ValueError):
            return None, "species_id y quantity deben ser números."
        if cantidad <= 0:
            return None, "La cantidad debe ser mayor que cero."

        especie = Species.objects.filter(pk=species_id).first()
        if especie is None:
            return None, f"La especie {species_id} no existe."
        items.append((especie, cantidad))

    return items, None


def _serializar_expansion(resultado):
    """Convierte las sugerencias del servicio a JSON."""
    return {
        "suggestions": [
            {
                "species": SpeciesSerializer(sugerencia["species"]).data,
                "quantity": sugerencia["quantity"],
                "reason": sugerencia["reason"],
                "score": sugerencia["score"],
            }
            for sugerencia in resultado.get("suggestions", [])
        ],
        "capacity": resultado.get("capacity"),
        "ranges": resultado.get("ranges"),
        "warnings": resultado.get("warnings", []),
    }


@api_view(["GET"])
def species_list(request):
    """Catálogo con filtros simples por tipo, temática y texto."""
    consulta = Species.objects.select_related("biotope").prefetch_related(
        "species_colors__color", "species_themes__theme"
    )

    kind = request.GET.get("kind")
    if kind:
        consulta = consulta.filter(kind=kind)

    theme = request.GET.get("theme")
    if theme:
        if str(theme).isdigit():
            consulta = consulta.filter(species_themes__theme_id=int(theme))
        else:
            consulta = consulta.filter(species_themes__theme__name__iexact=theme)

    search = request.GET.get("search")
    if search:
        consulta = consulta.filter(
            Q(common_name__icontains=search)
            | Q(scientific_name__icontains=search)
        )

    consulta = consulta.distinct().order_by("common_name")
    return Response(SpeciesSerializer(consulta, many=True).data)


@api_view(["GET"])
def species_detail(request, pk):
    especie = get_object_or_404(
        Species.objects.select_related("biotope").prefetch_related(
            "species_colors__color", "species_themes__theme"
        ),
        pk=pk,
    )
    return Response(SpeciesSerializer(especie).data)


@api_view(["GET"])
def theme_list(request):
    return Response(ThemeSerializer(Theme.objects.all(), many=True).data)


@api_view(["GET"])
def color_list(request):
    return Response(ColorSerializer(Color.objects.all(), many=True).data)


@api_view(["POST"])
def compatibility(request):
    """Evalúa dos especies concretas."""
    datos = request.data
    try:
        id_a = int(datos.get("species_a"))
        id_b = int(datos.get("species_b"))
    except (TypeError, ValueError):
        return Response(
            {"error": "Debes enviar species_a y species_b como números."},
            status=400,
        )

    if id_a == id_b:
        return Response({"error": "Elige dos especies distintas."}, status=400)

    especie_a = Species.objects.filter(pk=id_a).first()
    especie_b = Species.objects.filter(pk=id_b).first()
    if especie_a is None or especie_b is None:
        return Response({"error": "Alguna de las especies no existe."}, status=400)

    return Response(services.evaluar_par(especie_a, especie_b))


@api_view(["POST"])
def setups_generate(request):
    """Genera hasta tres setups según las preferencias."""
    datos = request.data
    resultado = services.generar_setups(
        volume_liters=datos.get("volume_liters"),
        theme_id=datos.get("theme", datos.get("theme_id")),
        color_ids=datos.get("colors") or datos.get("color_ids") or [],
        plants=bool(datos.get("plants")),
        invertebrates=bool(datos.get("invertebrates")),
        zones=datos.get("zones") or [],
        beginner=bool(datos.get("beginner")),
        length_cm=datos.get("length_cm", 0),
        width_cm=datos.get("width_cm", 0),
        height_cm=datos.get("height_cm", 0),
        target_temp_min=datos.get("target_temp_min"),
        target_temp_max=datos.get("target_temp_max"),
        target_ph_min=datos.get("target_ph_min"),
        target_ph_max=datos.get("target_ph_max"),
        gh=datos.get("gh"),
    )

    if "error" in resultado:
        return Response({"error": resultado["error"]}, status=400)

    serializados = AquariumSetupSerializer(resultado["results"], many=True).data
    return Response({"results": serializados, "message": resultado.get("message", "")})


@api_view(["GET"])
def setup_list(request):
    setups = AquariumSetup.objects.prefetch_related(
        "items__species"
    ).order_by("-id")
    return Response(AquariumSetupSerializer(setups, many=True).data)


@api_view(["GET"])
def setup_detail(request, pk):
    setup = get_object_or_404(
        AquariumSetup.objects.prefetch_related("items__species"), pk=pk
    )
    return Response(AquariumSetupSerializer(setup).data)


@api_view(["GET"])
def setup_expansion(request, pk):
    setup = get_object_or_404(
        AquariumSetup.objects.prefetch_related("items__species"), pk=pk
    )
    items = [(item.species, item.quantity) for item in setup.items.all()]
    resultado = services.recomendar_expansion(setup.volume_liters, items)
    if "error" in resultado:
        return Response({"error": resultado["error"]}, status=400)
    return Response(_serializar_expansion(resultado))


@api_view(["POST"])
def evaluate(request):
    """Evalúa un acuario existente: compatibilidad, capacidad y rangos."""
    items, error = _leer_items(request.data)
    if error:
        return Response({"error": error}, status=400)

    try:
        volumen = int(request.data.get("volume_liters"))
    except (TypeError, ValueError):
        return Response({"error": "El volumen debe ser un número."}, status=400)

    if volumen <= 0:
        return Response({"error": "El volumen debe ser mayor que cero."}, status=400)

    especies = [especie for especie, _ in items]
    capacidad = services.evaluar_capacidad(volumen, items)
    compatibilidad = services.evaluar_grupo(especies)
    rangos = services.calcular_rangos_compatibles(especies)

    advertencias = list(capacidad["warnings"])
    for par in compatibilidad["pairs"]:
        if par["status"] != "compatible":
            advertencias.append(
                f"{par['species_a']['common_name']} / "
                f"{par['species_b']['common_name']}: {par['status']} "
                f"({par['score']} puntos)."
            )

    return Response(
        {
            "valid": capacidad["valid"]
            and compatibilidad["status"] != "incompatible",
            "capacity": capacidad,
            "compatibility": compatibilidad,
            "ranges": rangos,
            "warnings": list(dict.fromkeys(advertencias)),
        }
    )


@api_view(["POST"])
def expansion(request):
    """Sugiere especies para un acuario existente."""
    items, error = _leer_items(request.data)
    if error:
        return Response({"error": error}, status=400)

    try:
        volumen = int(request.data.get("volume_liters"))
    except (TypeError, ValueError):
        return Response({"error": "El volumen debe ser un número."}, status=400)

    resultado = services.recomendar_expansion(volumen, items)
    if "error" in resultado:
        return Response({"error": resultado["error"]}, status=400)
    return Response(_serializar_expansion(resultado))


# ---------------------------------------------------------------------------
# Autenticación del admin de la web.
# ---------------------------------------------------------------------------


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def auth_login(request):
    """Devuelve un token solo para cuentas staff."""
    usuario = authenticate(
        request,
        username=str(request.data.get("username", "")).strip(),
        password=str(request.data.get("password", "")),
    )
    if usuario is None or not usuario.is_staff:
        return Response(
            {"error": "Usuario o contraseña incorrectos, o la cuenta no es de administrador."},
            status=401,
        )

    token, _ = Token.objects.get_or_create(user=usuario)
    return Response({"token": token.key, "username": usuario.username})


@api_view(["POST"])
@permission_classes([AllowAny])
def auth_logout(request):
    """Invalida el token actual."""
    if request.user.is_authenticated:
        Token.objects.filter(user=request.user).delete()
    return Response({"ok": True})


@api_view(["GET"])
@permission_classes([IsAdminUser])
def auth_me(request):
    """Comprueba que el token siga siendo válido y sea de una cuenta staff."""
    return Response({"username": request.user.username})


# ---------------------------------------------------------------------------
# Admin dentro de la web: CRUD sencillo del catálogo.
# ---------------------------------------------------------------------------


def _guardar_admin(serializer, creado=False):
    """Valida y guarda, devolviendo los errores campo a campo si hay alguno."""
    if not serializer.is_valid():
        return Response({"errors": serializer.errors}, status=400)
    serializer.save()
    return Response(serializer.data, status=201 if creado else 200)


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def admin_species(request):
    if request.method == "GET":
        especies = Species.objects.select_related("biotope").prefetch_related(
            "species_colors__color", "species_themes__theme"
        )
        return Response(SpeciesAdminSerializer(especies, many=True).data)

    serializer = SpeciesAdminSerializer(data=request.data)
    return _guardar_admin(serializer, creado=True)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def admin_species_detail(request, pk):
    especie = get_object_or_404(Species, pk=pk)
    if request.method == "DELETE":
        especie.delete()
        return Response(status=204)
    if request.method == "GET":
        return Response(SpeciesAdminSerializer(especie).data)

    serializer = SpeciesAdminSerializer(
        especie, data=request.data, partial=request.method == "PATCH"
    )
    return _guardar_admin(serializer)


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def admin_themes(request):
    if request.method == "GET":
        return Response(ThemeAdminSerializer(Theme.objects.all(), many=True).data)

    serializer = ThemeAdminSerializer(data=request.data)
    return _guardar_admin(serializer, creado=True)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def admin_theme_detail(request, pk):
    tema = get_object_or_404(Theme, pk=pk)
    if request.method == "DELETE":
        tema.delete()
        return Response(status=204)
    if request.method == "GET":
        return Response(ThemeAdminSerializer(tema).data)

    serializer = ThemeAdminSerializer(
        tema, data=request.data, partial=request.method == "PATCH"
    )
    return _guardar_admin(serializer)


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def admin_colors(request):
    if request.method == "GET":
        return Response(ColorAdminSerializer(Color.objects.all(), many=True).data)

    serializer = ColorAdminSerializer(data=request.data)
    return _guardar_admin(serializer, creado=True)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def admin_color_detail(request, pk):
    color = get_object_or_404(Color, pk=pk)
    if request.method == "DELETE":
        color.delete()
        return Response(status=204)
    if request.method == "GET":
        return Response(ColorAdminSerializer(color).data)

    serializer = ColorAdminSerializer(
        color, data=request.data, partial=request.method == "PATCH"
    )
    return _guardar_admin(serializer)


@api_view(["GET", "POST"])
@permission_classes([IsAdminUser])
def admin_biotopes(request):
    if request.method == "GET":
        return Response(BiotopeAdminSerializer(Biotope.objects.all(), many=True).data)

    serializer = BiotopeAdminSerializer(data=request.data)
    return _guardar_admin(serializer, creado=True)


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAdminUser])
def admin_biotope_detail(request, pk):
    biotopo = get_object_or_404(Biotope, pk=pk)
    if request.method == "DELETE":
        biotopo.delete()
        return Response(status=204)
    if request.method == "GET":
        return Response(BiotopeAdminSerializer(biotopo).data)

    serializer = BiotopeAdminSerializer(
        biotopo, data=request.data, partial=request.method == "PATCH"
    )
    return _guardar_admin(serializer)


# ===========================================================================
# EJEMPLO COMENTADO: VISTA PARA UNA TABLA NUEVA
# ===========================================================================
# Acompaña a SetupTotals de models.py y SetupTotalsSerializer. Descomentar y
# agregar la ruta en urls.py:
#   path("setups/<int:pk>/totals/", views.setup_totals, name="setup-totals"),
#
# from .models import SetupTotals        # agregar al import de arriba
# from .serializers import SetupTotalsSerializer
#
# @api_view(["GET"])
# @permission_classes([AllowAny])
# def setup_totals(request, pk):
#     """Devuelve (y recalcula) los totales sumados de un setup."""
#     setup = get_object_or_404(AquariumSetup, pk=pk)
#     totales = SetupTotals.recalcular(setup)
#     return Response(SetupTotalsSerializer(totales).data)
#
# Si quieres que los totales se recalculen al generar setups, llama a
# SetupTotals.recalcular(setup) dentro de services.generar_setups(), justo
# después de guardar los SetupSpecies. Eso obliga a que services.py importe el
# modelo nuevo.
#
# Alternativa sin tabla extra: calcular la suma al vuelo en la vista.
#
# @api_view(["GET"])
# @permission_classes([AllowAny])
# def setup_totals_al_vuelo(request, pk):
#     setup = get_object_or_404(AquariumSetup, pk=pk)
#     items = setup.items.select_related("species")
#     animales = sum(i.quantity for i in items if i.species.kind != "planta")
#     plantas = sum(i.quantity for i in items if i.species.kind == "planta")
#     return Response(
#         {
#             "setup": setup.id,
#             "total_animales": animales,
#             "total_plantas": plantas,
#         }
#     )

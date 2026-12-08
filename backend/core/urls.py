"""Rutas de la app core."""
from django.urls import path

from . import views

urlpatterns = [
    path("species/", views.species_list, name="species-list"),
    path("species/<int:pk>/", views.species_detail, name="species-detail"),
    path("themes/", views.theme_list, name="theme-list"),
    path("colors/", views.color_list, name="color-list"),
    path("compatibility/", views.compatibility, name="compatibility"),
    path("setups/generate/", views.setups_generate, name="setups-generate"),
    path("setups/", views.setup_list, name="setup-list"),
    path("setups/<int:pk>/", views.setup_detail, name="setup-detail"),
    path("setups/<int:pk>/expansion/", views.setup_expansion, name="setup-expansion"),
    path("evaluate/", views.evaluate, name="evaluate"),
    path("expansion/", views.expansion, name="expansion"),
    # Autenticación del admin.
    path("auth/login/", views.auth_login, name="auth-login"),
    path("auth/logout/", views.auth_logout, name="auth-logout"),
    path("auth/me/", views.auth_me, name="auth-me"),
    # Admin dentro de la web.
    path("admin/species/", views.admin_species, name="admin-species"),
    path(
        "admin/species/<int:pk>/",
        views.admin_species_detail,
        name="admin-species-detail",
    ),
    path("admin/themes/", views.admin_themes, name="admin-themes"),
    path(
        "admin/themes/<int:pk>/",
        views.admin_theme_detail,
        name="admin-theme-detail",
    ),
    path("admin/colors/", views.admin_colors, name="admin-colors"),
    path(
        "admin/colors/<int:pk>/",
        views.admin_color_detail,
        name="admin-color-detail",
    ),
    path("admin/biotopes/", views.admin_biotopes, name="admin-biotopes"),
    path(
        "admin/biotopes/<int:pk>/",
        views.admin_biotope_detail,
        name="admin-biotope-detail",
    ),
    # EJEMPLO COMENTADO: ruta de totales sumados de un setup.
    # path("setups/<int:pk>/totals/", views.setup_totals, name="setup-totals"),
]

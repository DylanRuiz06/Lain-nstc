# Guía del código de Lain

Esta guía explica cómo está construido Lain y por dónde entrarle al código. La
idea no es documentar cada línea, sino dar un mapa mental: qué hace cada archivo,
cómo se conectan las capas y dónde tocar cuando quieras cambiar algo.

Lain es un planificador de acuarios. El usuario indica volumen, medidas, agua,
temática y preferencias; el backend propone hasta tres setups, explica por qué
los eligió y sugiere cómo ampliarlos.

## 1. La idea de diseño

El proyecto prioriza que se entienda y se pueda modificar:

- Django + DRF en el backend, SQLite como base de datos.
- Vue 3 + Vite en el frontend, sin TypeScript, Pinia ni librerías de UI.
- Una sola app de Django: `core`.
- La lógica de negocio vive en funciones de `core/services.py`.
- Las vistas de la API son delgadas: reciben JSON, llaman a `services.py` y
  serializan la respuesta.
- El frontend no tiene lógica de acuario: solo formularios, llamadas HTTP y
  presentación.

La arquitectura efectiva es esta:

```text
Navegador
  Vue 3 + vue-router
  src/views/*.vue
        │
        │ axios
        ▼
  frontend/src/api.js
        │
        │ HTTP JSON
        ▼
  Django + DRF
  core/urls.py → core/views.py
        │
        │ llamadas directas
        ▼
  core/services.py
  compatibilidad, capacidad, generador, expansión
        │
        │ ORM
        ▼
  core/models.py → SQLite
```

## 2. Mapa del repositorio

```text
lain/
├── README.md                 instalación y uso
├── GUIA.md                   este documento
├── backend/
│   ├── manage.py
│   ├── requirements.txt
│   ├── db.sqlite3            base local (no versionada)
│   ├── lain/
│   │   ├── settings.py       configuración Django, CORS, DRF
│   │   ├── urls.py           /admin/ de Django y /api/
│   │   ├── asgi.py
│   │   └── wsgi.py
│   └── core/
│       ├── models.py         todas las tablas del dominio
│       ├── validators.py     reglas de rangos compartidas
│       ├── serializers.py    modelos → JSON y validación de entrada
│       ├── services.py       corazón del proyecto
│       ├── views.py          endpoints de la API
│       ├── urls.py           rutas de /api/
│       ├── admin.py          admin de Django
│       ├── migrations/
│       └── management/commands/seed_data.py
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.js           arranque de Vue
        ├── App.vue           barra de navegación y layout
        ├── router/index.js   rutas y guard de admin
        ├── store.js          estado compartido mínimo
        ├── api.js            todas las llamadas axios
        ├── style.css         CSS escrito a mano
        └── views/
            ├── HomeView.vue
            ├── PlannerView.vue
            ├── ResultsView.vue
            ├── SetupDetailView.vue
            ├── CompareSpeciesView.vue
            ├── CatalogView.vue
            ├── EvaluateView.vue
            ├── LoginView.vue
            └── AdminView.vue
```

## 3. Arranque rápido

Backend:

```bash
cd /home/dlan/Documents/Projects/lain
python3 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Frontend, en otra terminal:

```bash
cd /home/dlan/Documents/Projects/lain/frontend
npm install
npm run dev
```

Direcciones:

| Qué | URL |
|---|---|
| Aplicación | http://localhost:5173 |
| Admin dentro de la web | http://localhost:5173/admin |
| Login del admin | http://localhost:5173/login |
| API | http://127.0.0.1:8000/api/ |
| Admin de Django | http://127.0.0.1:8000/admin/ |

Credenciales del seed:

```text
admin / admin123
```

La cuenta `admin` es superusuario de Django (`is_staff=True` y
`is_superuser=True`). El admin de la web solo acepta cuentas con `is_staff=True`.

## 4. Backend

### 4.1 Configuración

`backend/lain/settings.py`:

- `INSTALLED_APPS` incluye `rest_framework`, `rest_framework.authtoken`,
  `corsheaders` y `core`.
- `DATABASES` apunta a `backend/db.sqlite3`.
- `CORS_ALLOWED_ORIGINS` permite `localhost:5173` y `127.0.0.1:5173`.
- DRF usa `TokenAuthentication` por defecto y `AllowAny` como permiso global.
  Los endpoints públicos quedan abiertos; los del admin añaden `IsAdminUser`.
- `LANGUAGE_CODE = "es"`, por eso los mensajes automáticos de DRF salen en
  español.
- `DEBUG = True`; es una configuración local, no de producción.

`backend/lain/urls.py` separa dos mundos:

```text
/admin/  → admin de Django (sesión y formularios de Django)
/api/    → API JSON de la app core
```

`backend/core/urls.py` concentra todas las rutas de la API. No hay routers ni
ViewSets: son funciones con `@api_view`.

### 4.2 Modelo de datos

Los nombres de modelos y campos están en inglés; la interfaz y los `verbose_name`
están en español.

#### Entidades simples

| Modelo | Campos | Uso |
|---|---|---|
| `Biotope` | `name`, `region` | Origen geográfico; puede ser nulo en una especie. |
| `Color` | `name` | Colores para las preferencias y el catálogo. |
| `Theme` | `name`, `description` | Temáticas: Amazónico, Malawi, Nano, etc. |

#### `Species`

Es la tabla central del catálogo.

| Grupo | Campos |
|---|---|
| Identidad | `common_name`, `scientific_name`, `kind` |
| Agua | `temp_min`, `temp_max`, `ph_min`, `ph_max`, `gh_min`, `gh_max` |
| Espacio | `adult_size_cm`, `min_tank_liters`, `min_group_size` |
| Comportamiento | `diet`, `temperament`, `swim_zone`, `eats_plants`, `fin_nipper`, `territorial` |
| Relaciones | `biotope`, `colors` (M2M con through), `themes` (M2M con through) |

`kind` solo admite:

```text
pez / invertebrado / planta
```

`swim_zone` solo admite:

```text
superior / media / fondo
```

En el catálogo cargado, las plantas usan `diet = no_aplica` y
`temperament = no_aplica`. Es una convención del seed, no una restricción de la
base de datos.

#### Tablas intermedias

`SpeciesColor` y `SpeciesTheme` existen porque los M2M tienen campos extra o
restricciones:

- `SpeciesColor` guarda `is_dominant`.
- `SpeciesTheme` solo relaciona especie y temática.
- Ambas tienen `unique_together` para no repetir la misma relación.

#### Relaciones curadas

`SpeciesRelation` representa conocimiento manual que tiene prioridad sobre la
evaluación automática:

```text
species_a, species_b, type, reason, evidence
```

`type` puede ser `depredacion`, `agresion`, `territorialidad`, `compatible` o
`incompatible`. El seed carga cuatro relaciones de ejemplo.

#### Caché de compatibilidad

`CompatibilityPair` guarda el resultado de `evaluar_par`:

```text
species_a, species_b, status, score, reason
```

- `unique_together = (species_a, species_b)`.
- `reason` guarda las líneas de explicación con prefijos `OK:`, `AVISO:` y
  `CONFLICTO:`.
- La caché es importante: si cambias una especie o una relación curada, los
  pares ya calculados siguen ahí. Hay que borrarlos para forzar el recálculo.

#### Setups guardados

`AquariumSetup`:

```text
name, volume_liters, length_cm, width_cm, height_cm
target_ph_min, target_ph_max, target_temp_min, target_temp_max
status, score, reasons, warnings
```

`status` solo tiene dos valores internos: `mejor_opcion` y `recomendada`.
`reasons` y `warnings` son `JSONField` para guardar la explicación ya calculada.

`SetupSpecies`:

```text
setup, species, quantity, role
```

`role` puede ser `ancla`, `grupo`, `limpieza` o `planta`. La restricción
`unique_together = (setup, species)` evita repetir la misma especie dentro de un
setup.

#### Diagrama entidad-relación simplificado

```text
Biotope 1 ─── * Species
                  │
                  ├── * SpeciesColor * ─── 1 Color
                  ├── * SpeciesTheme * ─── 1 Theme
                  │
                  ├── * SpeciesRelation (species_a / species_b)
                  ├── * CompatibilityPair (species_a / species_b)
                  └── * SetupSpecies * ─── 1 AquariumSetup
```

### 4.3 Validaciones

Hay tres capas, a propósito, porque cada una protege una entrada distinta:

1. **Vue**, para dar mensajes inmediatos al usuario.
2. **Serializers de DRF**, para la API del admin.
3. **`clean()` de los modelos**, para el admin de Django.

`core/validators.py` centraliza las reglas:

| Dato | Regla |
|---|---|
| Temperatura | `min <= max`, entre -5 y 45 °C |
| pH | `min <= max`, entre 0 y 14 |
| GH | `min <= max`, entre 0 y 50 |
| Tamaño adulto | mayor que 0 |
| Litros mínimos | mayor que 0 |
| Grupo mínimo | al menos 1 |
| Volumen del setup | mayor que 0 |
| Nombres | no vacíos; únicos donde corresponde |

Funciones:

- `validar_rangos_especie(...)`: usada por `Species.clean()` y por
  `SpeciesAdminSerializer.validate()`.
- `validar_rangos_agua(...)`: usada por `AquariumSetup.clean()`.

En los serializers, los errores se devuelven así:

```json
{
  "errors": {
    "temp_min": ["La temperatura mínima no puede ser mayor que la máxima."]
  }
}
```

En los servicios, los errores de entrada se devuelven así:

```json
{ "error": "La temperatura mínima no puede ser mayor que la máxima." }
```

En autenticación, DRF devuelve su formato habitual:

```json
{ "detail": "Las credenciales de autenticación no se proveyeron." }
```

### 4.4 Serializers

`core/serializers.py` tiene dos grupos.

#### Serializers públicos

- `BiotopeSerializer`, `ColorSerializer`, `ThemeSerializer`: datos simples.
- `SpeciesSummarySerializer`: versión corta de especie para setups.
- `SpeciesSerializer`: catálogo completo; añade `biotope` como texto,
  `biotope_id`, y listas de colores y temáticas.
- `SetupSpeciesSerializer`: especie + cantidad + rol.
- `AquariumSetupSerializer`: setup completo con dos campos calculados:
  - `tag`: `MEJOR OPCIÓN` o `RECOMENDADA`.
  - `capacity_percentage`: recalcula la carga con `evaluar_capacidad`.

#### Serializers del admin

- `SpeciesAdminSerializer`: permite crear y editar especies.
  - `color_ids` y `theme_ids` son campos de escritura.
  - `colors` y `themes` son de lectura y devuelven objetos `{id, name}`.
  - `create()` y `update()` recrean las relaciones many-to-many.
  - `validate()` mezcla los datos nuevos con la instancia para que un `PATCH`
    también valide los rangos finales.
- `ThemeAdminSerializer`, `ColorAdminSerializer`, `BiotopeAdminSerializer`:
  CRUD simple, con limpieza de nombres.

### 4.5 API

Todas las rutas están en `core/urls.py`. Las vistas son funciones con
`@api_view`.

#### Públicas

| Método | Ruta | Qué hace |
|---|---|---|
| GET | `/api/species/` | Catálogo; filtros `kind`, `theme`, `search` |
| GET | `/api/species/<id>/` | Detalle de especie |
| GET | `/api/themes/` | Temáticas |
| GET | `/api/colors/` | Colores |
| POST | `/api/compatibility/` | Evalúa dos especies |
| POST | `/api/setups/generate/` | Genera setups |
| GET | `/api/setups/` | Setups guardados |
| GET | `/api/setups/<id>/` | Detalle de setup |
| GET | `/api/setups/<id>/expansion/` | Expansión de un setup |
| POST | `/api/evaluate/` | Evalúa un acuario existente |
| POST | `/api/expansion/` | Sugerencias para un acuario existente |

#### Autenticación

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/api/auth/login/` | `{username, password}`; token si es staff |
| POST | `/api/auth/logout/` | Borra el token actual |
| GET | `/api/auth/me/` | Valida token y devuelve usuario |

#### Admin

| Método | Ruta | Qué hace |
|---|---|---|
| GET/POST | `/api/admin/species/` | Lista / crea |
| GET/PUT/PATCH/DELETE | `/api/admin/species/<id>/` | Detalle / edita / borra |
| GET/POST | `/api/admin/themes/` | Lista / crea |
| GET/PUT/PATCH/DELETE | `/api/admin/themes/<id>/` | Detalle / edita / borra |
| GET/POST | `/api/admin/colors/` | Lista / crea |
| GET/PUT/PATCH/DELETE | `/api/admin/colors/<id>/` | Detalle / edita / borra |
| GET/POST | `/api/admin/biotopes/` | Lista / crea |
| GET/PUT/PATCH/DELETE | `/api/admin/biotopes/<id>/` | Detalle / edita / borra |

Los endpoints de admin llevan `@permission_classes([IsAdminUser])`. Sin token
responden `401`; con token de una cuenta no staff responden `403`.

### 4.6 `views.py`: la capa delgada

Responsabilidades:

1. Leer el JSON.
2. Validar lo mínimo para llamar al servicio.
3. Llamar a `services.py`.
4. Convertir modelos a JSON.

Funciones auxiliares:

- `_leer_items(datos)`: convierte `[{species_id, quantity}]` en
  `[(Species, cantidad)]`; valida cantidades y existencia.
- `_serializar_expansion(resultado)`: convierte las sugerencias a JSON.
- `_guardar_admin(serializer, creado=False)`: valida, guarda y devuelve
  `201` o `200`.

Flujo típico de `setups_generate`:

```text
request.data
   │
   ▼
services.generar_setups(...)
   │
   ├── error → 400 {"error": ...}
   └── results → AquariumSetupSerializer(many=True).data
                  → 200 {"results": [...], "message": ""}
```

### 4.7 `services.py`: el corazón

Aquí están las cuatro piezas del proyecto. No hay repositorios ni capas
intermedias: las funciones consultan los modelos directamente.

#### Constantes

```python
PESO_COMPATIBILIDAD = 40
PESO_COLORES = 20
PESO_TEMATICA = 15
PESO_ZONA = 15
PESO_PRINCIPIANTE = 10

MAX_ESPECIES = 6
MAX_PLANTAS = 2
UMBRAL_GENERACION = 70
RESERVA_PLANTAS = 2.0
```

`UMBRAL_GENERACION = 70` significa que un par en estado `precaucion` puede
entrar en un setup si su puntuación es al menos 70. Los pares `incompatible`
nunca entran.

#### Utilidades pequeñas

- `_rango_solapado(min_a, max_a, min_b, max_b)`: intersección de dos rangos o
  `None`.
- `_ventana_solapa(especie, ventana)`: comprueba temperatura y pH contra una
  ventana acumulada.
- `_resumen_especie(especie)`: datos cortos para respuestas.
- `_detalles_par(a, b)`: intersecciones y datos para el comparador.
- `_leer_razones(texto)`: separa las líneas `OK:` / `AVISO:` / `CONFLICTO:` en
  razones y advertencias.
- `_carga_especie(especie, cantidad)`: litros de carga biológica.
- `_normalizar_items(items)`: acepta tuplas o diccionarios, suma duplicados y
  descarta cantidades inválidas.
- `_entero` / `_numero`: conversiones tolerantes a `None` y texto.

#### Carga biológica

```text
Pez:          max(2, tamaño_adulto_cm) litros por individuo
Invertebrado: 1 litro por individuo
Planta:       0.5 litros por unidad
```

Es una heurística deliberadamente simple, no un cálculo real de biofiltración.

#### 4.7.1 Compatibilidad: `evaluar_par`

Pasos:

1. Si son la misma especie, devuelve `incompatible` con puntuación 0.
2. Ordena el par por ID para guardar una sola fila.
3. Busca en `CompatibilityPair` en ambos sentidos. Si existe, reutiliza el
   resultado y solo recalcula los `details` actuales.
4. Si no existe, empieza en 100 puntos y aplica reglas.

Descuentos y avisos principales:

| Regla | Efecto |
|---|---|
| Temperatura sin solapamiento | `-40` y conflicto |
| pH sin solapamiento | `-40` y conflicto |
| GH sin solapamiento | `-25` y conflicto |
| Margen de temperatura < 2 °C | `-8` aviso |
| Margen de pH < 0.5 | `-8` aviso |
| Margen de GH < 3 | `-5` aviso |
| Animal come plantas + planta | `-50` conflicto |
| Pez 2,5 veces más grande y carnívoro/omnívoro | `-50` conflicto por depredación |
| Dietas opuestas carnívoro/herbívoro | `-8` aviso |
| Dietas distintas | `-4` aviso |
| Agresivo + pacífico | `-30` conflicto |
| Semiagresivo + pacífico | `-10` aviso |
| Dos agresivos | `-10` aviso |
| Dos semiagresivos | `-5` aviso |
| Dos territoriales | `-10` aviso |
| Uno muerde aletas y ambos son peces | `-20` aviso |
| Comparten zona de natación | `-5` aviso |
| Relación curada de conflicto | `-30` conflicto |
| Relación curada compatible | `+5` |

La puntuación se limita a `0..100`. El estado final:

```text
hay_conflicto            → incompatible
puntuación >= 85          → compatible
puntuación >= 60          → precaucion
en otro caso              → incompatible
```

El resultado se guarda en `CompatibilityPair` con el texto completo de razones.

**Importante:** la caché no se invalida automáticamente al editar una especie o
una relación curada. Para forzar el recálculo:

```bash
cd backend
python manage.py shell -c "from core.models import CompatibilityPair; CompatibilityPair.objects.all().delete()"
```

También existe la acción “Borrar pares seleccionados” en el admin de Django.

`evaluar_grupo(lista_especies)`:

1. Elimina especies repetidas.
2. Evalúa todos los pares con `evaluar_par`.
3. Devuelve el peor estado del grupo y la lista de pares.

#### 4.7.2 Capacidad: `evaluar_capacidad`

Calcula:

- litros totales de carga;
- porcentaje sobre el volumen;
- validez;
- advertencias;
- distribución por zona;
- detalle por especie.

Reglas:

- Si `min_tank_liters > volumen`, el acuario no es válido.
- Si `cantidad < min_group_size`, no es válido.
- Si la carga supera 100 %, no es válido.
- Si la carga supera 85 %, avisa que queda poco margen.
- Si hay 6 o más animales y una zona concentra más del 70 %, avisa.
- Las plantas suman carga pero no cuentan para las zonas de natación.

Devuelve:

```json
{
  "percentage": 48.5,
  "total_liters": 48.5,
  "valid": true,
  "warnings": [],
  "zones": {"superior": 0, "media": 11, "fondo": 0},
  "items": [...]
}
```

#### 4.7.3 Rangos comunes: `calcular_rangos_compatibles`

Para un grupo, calcula la intersección de todos los rangos:

```text
temp_min = max(temp_min de cada especie)
temp_max = min(temp_max de cada especie)
```

Lo mismo para pH y GH. Si algún mínimo supera su máximo, añade un conflicto y
marca `valid = False`.

#### 4.7.4 Puntuación de candidatas: `_puntuar_candidata`

Una candidata puede sumar hasta 100 puntos:

| Criterio | Puntos |
|---|---|
| Compatibilidad con las ya elegidas | 40 |
| Colores preferidos | 20 |
| Pertenece a la temática | 15 |
| Zona de natación preferida | 15 |
| Especie pacífica, pequeña y de tanque medio | 10 |

Detalles:

- Sin preferencia de colores se dan 10 puntos neutrales.
- Con colores, se reparten proporcionalmente a las coincidencias.
- Sin temática o sin zonas se dan la mitad de los puntos.
- El bonus de principiante exige `pacifico`, no planta, `<= 10 cm` y
  `<= 100 L`.
- El ancla recibe los 40 puntos de compatibilidad porque todavía no hay pares.

#### 4.7.5 Generador: `generar_setups`

Es un algoritmo voraz: elige la mejor opción inmediata en cada paso, no busca
el óptimo global. Es simple y suficiente para el catálogo actual.

Flujo completo:

```text
1. Validar volumen, temática, colores, zonas y rangos de agua.
2. Preseleccionar especies:
   - min_tank_liters <= volumen
   - kind in (pez, invertebrado)
   - si hay temática, que pertenezca a ella
   - excluir invertebrados si el usuario no los quiere
3. Elegir hasta 3 anclas:
   - priorizar peces
   - ordenar por _puntuar_candidata y luego por id
4. Para cada ancla, construir una variante.
5. Añadir advertencias de agua del usuario.
6. Eliminar variantes con el mismo conjunto de especies.
7. Ordenar por puntuación y guardar hasta 3 setups.
```

`_construir_variante(ancla, ...)`:

1. Empieza con el ancla y su grupo mínimo.
2. Fija la ventana de agua inicial en los rangos del ancla.
3. Mientras haya menos de `MAX_ESPECIES` (6):
   - recorre candidatas no elegidas;
   - exige solapamiento de temperatura y pH con la ventana;
   - exige que `evaluar_par` no sea `incompatible` y tenga puntuación
     `>= UMBRAL_GENERACION` contra todas las elegidas;
   - exige que quepa en la capacidad, reservando 2 L si se pidieron plantas;
   - elige la candidata con mayor `_puntuar_candidata`;
   - añade su grupo mínimo;
   - estrecha la ventana de agua con los rangos de la nueva especie.
4. Si se pidieron plantas, añade hasta 2 plantas compatibles y que quepan.
5. Calcula capacidad y advertencias.
6. Genera razones legibles y devuelve la variante.

La puntuación del setup es el promedio de las puntuaciones de los animales
elegidos. Las plantas no suman puntaje: solo completan el ecosistema y la carga.

`generar_setups` guarda al final:

- `AquariumSetup` con nombre `"<Temática> <volumen> L - Opción N"`.
- `status = mejor_opcion` para la primera y `recomendada` para las demás.
- `reasons`, `warnings`, `score`, rangos objetivo.
- `SetupSpecies` por cada especie, con cantidad y rol.

Detalle importante: los objetivos de temperatura, pH y GH del formulario **no
filtran** candidatas. Se usan después en `_agregar_advertencias_agua` para avisar
si no coinciden con la ventana final. El flujo de preselección es por litros y
temática, como se definió en el proyecto.

#### 4.7.6 Expansión: `recomendar_expansion`

Dado un acuario existente:

1. Normaliza las especies actuales.
2. Calcula capacidad y rangos comunes.
3. Recorre especies que no están y que caben por `min_tank_liters`.
4. Descarta si la carga con su grupo mínimo supera el volumen.
5. Exige que su temperatura, pH y GH solapen con el rango común del acuario.
6. Exige que todos los pares con las actuales no sean incompatibles y tengan
   puntuación `>= 70`.
7. Calcula la afinidad como promedio de los pares.
8. Ordena por afinidad y devuelve como máximo 10 sugerencias.

Cada sugerencia incluye especie, cantidad, razón y puntuación. También devuelve
la capacidad y los rangos calculados.

### 4.8 Seed

`core/management/commands/seed_data.py` es idempotente:

- Biotopos, colores y temáticas usan `update_or_create` o `get_or_create`.
- Especies se identifican por `scientific_name`.
- Colores y temáticas de cada especie se borran y recrean para evitar duplicados.
- Relaciones curadas usan `update_or_create`.
- El superusuario `admin` solo se crea si no existe.

Datos actuales:

```text
30 especies
4 biotopos
5 colores
6 temáticas
4 relaciones curadas
```

El catálogo es curado y simplificado. No hay integración con FishBase ni con
Seriously Fish; esas fuentes solo se mencionan como referencia.

### 4.9 Admin de Django

`core/admin.py` registra todos los modelos con:

- `list_display` útil;
- `search_fields`;
- filtros;
- inlines para `SpeciesColor`, `SpeciesTheme` y `SetupSpecies`;
- acción para borrar pares de compatibilidad y forzar recálculo.

El admin de Django usa sesión y formularios de Django. El admin dentro de la web
es otra cosa: una página Vue que consume `/api/admin/` con token.

## 5. Frontend

### 5.1 Arranque y navegación

`src/main.js` monta Vue, el router y el CSS.

`src/App.vue` contiene:

- la barra superior con Planificador, Catálogo, Compatibilidad y Evaluar;
- el enlace **Acceso admin** si no hay sesión;
- **Admin** y **Salir (usuario)** si hay sesión;
- el `RouterView` y el pie.

`src/store.js` es un objeto reactivo mínimo:

```js
{
  results: [],
  prefs: null,
  usuario: ''
}
```

Guarda los setups generados y el usuario del admin. No es Pinia y no persiste
`results` al recargar; solo la sesión del admin queda en `localStorage`.

### 5.2 Rutas y guard

`src/router/index.js` define:

| Ruta | Vista | Nota |
|---|---|---|
| `/` | `HomeView` | Presentación |
| `/planificador` | `PlannerView` | Wizard de 3 pasos |
| `/resultados` | `ResultsView` | Resultados en memoria |
| `/setups/:id` | `SetupDetailView` | Carga desde la API |
| `/compatibilidad` | `CompareSpeciesView` | Dos especies |
| `/catalogo` | `CatalogView` | Tabla filtrable |
| `/evaluar` | `EvaluateView` | Acuario existente |
| `/login` | `LoginView` | Acceso al admin |
| `/admin` | `AdminView` | CRUD del catálogo; requiere admin |

El guard de `/admin`:

1. Busca `lain_token` en `localStorage`.
2. Si no existe, redirige a `/login?redirect=/admin`.
3. Si existe, llama a `GET /api/auth/me/`.
4. Si el token no sirve, limpia la sesión y redirige al login.

### 5.3 `api.js`

Todas las llamadas HTTP pasan por un solo axios con base
`http://127.0.0.1:8000/api`.

Interceptores:

- **Petición:** adjunta `Authorization: Token ...` solo a `/admin/`,
  `/auth/me/` y `/auth/logout/`. La API pública nunca recibe el token.
- **Respuesta:** si un endpoint `/admin/` devuelve `401`, limpia la sesión y
  manda a `/login`.

Funciones públicas:

```text
getSpecies, getSpeciesDetail, getThemes, getColors
checkCompatibility
generateSetups, getSetups, getSetup, getSetupExpansion
evaluateAquarium, expandAquarium
```

Funciones de sesión:

```text
loginAdmin, logoutAdmin, getAdminMe
```

Funciones del admin:

```text
adminEspecies, adminTematicas, adminColores, adminBiotopos
```

Cada objeto de recurso tiene `listar`, `crear`, `actualizar` y `eliminar`.

### 5.4 Páginas

#### `PlannerView.vue`

Wizard de tres pasos:

1. Acuario: volumen, medidas, temperatura, pH y GH.
2. Estilo: temática y colores.
3. Población: zonas, plantas, invertebrados y preferencia para principiantes.

Valida en el navegador antes de avanzar. Al final llama a `generateSetups`,
guarda la respuesta en `store.results` y navega a `/resultados`.

#### `ResultsView.vue`

Muestra las tarjetas de los setups generados:

- etiqueta de mejor opción o recomendada;
- puntuación;
- volumen, temperatura y pH;
- especies y cantidades;
- capacidad;
- botón para ver el detalle.

También tiene preparada una tabla de comparación para dos setups. **Detalle
actual:** el array `comparar` y la tabla existen, pero la plantilla no muestra
los checkboxes para seleccionar los dos setups. Es una mejora pendiente, no un
fallo del backend.

#### `SetupDetailView.vue`

Al montar, pide en paralelo:

```text
GET /api/setups/:id/
GET /api/setups/:id/expansion/
```

Muestra razones, advertencias, especies, capacidad y sugerencias de expansión.

#### `CompareSpeciesView.vue`

Dos selects, botón de comprobación y tres tarjetas:

- parámetros del agua;
- uso del espacio;
- puntos de atención.

Además muestra las razones de la evaluación.

#### `CatalogView.vue`

Carga especies y temáticas. Los colores vienen dentro de cada especie. Filtra por
tipo y temática en el servidor. Muestra una tabla con rangos, tamaño, tanque,
grupo, zona, colores y temáticas.

#### `EvaluateView.vue`

Permite construir un acuario existente con filas dinámicas:

- volumen;
- especie y cantidad por fila;
- agregar o quitar filas.

Llama a `evaluateAquarium` y a `expandAquarium`. Muestra compatibilidad,
capacidad, rangos, pares, advertencias y sugerencias. El botón “Añadir al
acuario” incorpora una sugerencia a las filas.

#### `LoginView.vue`

Formulario de usuario y contraseña. Al entrar:

1. `POST /api/auth/login/`.
2. Guarda `lain_token` y `lain_usuario` en `localStorage`.
3. Actualiza `store.usuario`.
4. Redirige al destino o a `/admin`.

Si ya hay una sesión válida, redirige al admin.

#### `AdminView.vue`

Panel con cuatro pestañas:

- Especies;
- Temáticas;
- Colores;
- Biotopos.

Cada pestaña tiene formulario y tabla. Las especies incluyen todos los campos,
selects de tipo/dieta/temperamento/zona/biotopo, checkboxes de colores y
temáticas, y validación de rangos antes de enviar.

### 5.5 CSS

`src/style.css` está escrito a mano. Las clases principales:

- `.contenedor`, `.pagina`, `.cabecera`, `.pie`;
- `.tarjeta`, `.grid-dos`, `.grid-tres`, `.grid-tarjetas`;
- `.tabla`, `.tabla-contenedor`;
- `.mensaje error/info/exito`;
- `.boton`, `.boton.secundario`, `.boton.peligro`;
- `.progreso`, `.barra`, `.barra-relleno`;
- `.tabs-admin`, `.checks`, `.login-contenedor`.

No hay framework CSS. Para cambiar el aspecto, se toca directamente este archivo.

## 6. Flujos completos

### 6.1 Generar un setup

```text
Usuario
  │ completa PlannerView
  ▼
PlannerView.analizar()
  │ generateSetups(payload)
  ▼
POST /api/setups/generate/
  │
  ▼
views.setups_generate()
  │ services.generar_setups(...)
  ▼
services.generar_setups
  ├── valida entrada
  ├── preselecciona especies
  ├── elige anclas
  ├── construye variantes
  ├── evalúa pares (usa/crea CompatibilityPair)
  ├── calcula capacidad
  ├── guarda AquariumSetup + SetupSpecies
  └── devuelve modelos
  │
  ▼
AquariumSetupSerializer
  │ JSON
  ▼
Vue guarda en store.results
  │ router.push('/resultados')
  ▼
ResultsView muestra tarjetas
```

### 6.2 Evaluar un acuario existente

```text
EvaluateView
  │ {volume_liters, items}
  ├── POST /api/evaluate/
  │     ├── services.evaluar_capacidad
  │     ├── services.evaluar_grupo
  │     └── services.calcular_rangos_compatibles
  │
  └── POST /api/expansion/
        └── services.recomendar_expansion
              ├── capacidad actual
              ├── rangos comunes
              ├── filtra candidatas
              └── evalúa pares
```

### 6.3 Login y CRUD del admin

```text
LoginView
  │ POST /api/auth/login/
  ▼
views.auth_login
  ├── authenticate()
  ├── exige is_staff
  └── Token.objects.get_or_create()
  │ {token, username}
  ▼
localStorage + store.usuario
  │ router → /admin
  ▼
router guard
  │ GET /api/auth/me/
  ▼
AdminView
  │ GET/POST/PUT/DELETE /api/admin/...
  ▼
views.admin_*
  ├── IsAdminUser
  ├── serializer.is_valid()
  └── guardar / borrar
```

### 6.4 Catálogo público

```text
CatalogView
  │ getSpecies({kind, theme})
  ▼
GET /api/species/?kind=...&theme=...
  │
  ▼
SpeciesSerializer
  │ JSON
  ▼
tabla en Vue
```

## 7. Recetas para modificar el proyecto

### Agregar una especie

Lo más simple es usar el admin de la web:

1. Entrar a `/login` con una cuenta staff.
2. Ir a `/admin`.
3. Pestaña Especies → completar el formulario → Crear especie.

También se puede agregar al seed en `ESPECIES` y ejecutar:

```bash
cd backend
python manage.py seed_data
```

### Cambiar los pesos del generador

Editar las constantes al inicio de `services.py`:

```python
PESO_COMPATIBILIDAD = 40
PESO_COLORES = 20
PESO_TEMATICA = 15
PESO_ZONA = 15
PESO_PRINCIPIANTE = 10
```

Si cambias la lógica de compatibilidad, borra la caché para que no se reutilicen
resultados viejos.

### Ajustar el umbral de precaución

En `services.py`:

```python
UMBRAL_GENERACION = 70
```

Súbelo para ser más estricto; bájalo para permitir más combinaciones.

### Cambiar la fórmula de carga

Editar `_carga_especie`. Los valores actuales son heurísticos:

```python
pez          → max(2, adult_size_cm) * cantidad
invertebrado → 1 * cantidad
planta       → 0.5 * cantidad
```

### Agregar una tabla que suma datos de otras tablas

El proyecto ya trae un ejemplo completo comentado, repartido por todas las capas.
No se ejecuta ni crea migraciones hasta que lo descomentes.

| Archivo | Qué encontrarás |
|---|---|
| `backend/core/models.py` | Modelo `SetupTotals`: una fila por setup con `total_animales`, `total_plantas` y `total_litros`, calculados desde `SetupSpecies` y `Species`. Incluye `recalcular(setup)`. |
| `backend/core/admin.py` | Registro del modelo en el admin de Django. |
| `backend/core/serializers.py` | `SetupTotalsSerializer` con los totales como solo lectura. |
| `backend/core/views.py` | Vista `setup_totals` y una alternativa que suma al vuelo sin tabla nueva. |
| `backend/core/urls.py` | Ruta `setups/<id>/totals/`. |
| `frontend/src/api.js` | Función `getSetupTotals`. |
| `frontend/src/views/ResultsView.vue` | Función `cargarTotales`, suma local con `store.results` y tabla de ejemplo. |

Para activarlo:

1. Descomentar el modelo en `models.py` y los ejemplos de las demás capas.
2. Crear y aplicar la migración:

```bash
cd backend
python manage.py makemigrations core
python manage.py migrate
```

3. Recalcular los totales de los setups existentes, si quieres datos de inmediato:

```bash
python manage.py shell -c "
from core.models import AquariumSetup, SetupTotals
for setup in AquariumSetup.objects.all():
    SetupTotals.recalcular(setup)
"
```

La idea general para cualquier tabla derivada es la misma: el modelo guarda la
suma, un método `recalcular()` la actualiza desde las tablas originales, y la API
solo la expone como lectura.

### Agregar un campo a `Species`

1. Agregar el campo en `models.py`.
2. Crear y aplicar migración:

```bash
cd backend
python manage.py makemigrations core
python manage.py migrate
```

3. Agregarlo a `SpeciesSerializer` y/o `SpeciesAdminSerializer`.
4. Agregarlo a `AdminView.vue` si debe editarse desde la web.
5. Agregarlo a `SpeciesAdmin` en `admin.py` si debe verse en Django.
6. Actualizar `seed_data.py` si corresponde.

### Agregar un endpoint

1. Crear la función en `views.py` con `@api_view`.
2. Registrar la ruta en `urls.py`.
3. Agregar la llamada en `api.js`.
4. Consumirla desde una vista Vue.

### Agregar una página

1. Crear `src/views/MiVista.vue`.
2. Importarla en `router/index.js`.
3. Agregar la ruta.
4. Agregar el enlace en `App.vue` si debe ser visible.

### Limpiar y repoblar la base

```bash
cd backend
rm db.sqlite3
python manage.py migrate
python manage.py seed_data
```

### Borrar la caché de compatibilidad

```bash
cd backend
python manage.py shell -c "from core.models import CompatibilityPair; CompatibilityPair.objects.all().delete()"
```

También se puede hacer desde el admin de Django con la acción correspondiente.

## 8. Comandos útiles

```bash
# Backend
cd backend
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate
python manage.py seed_data
python manage.py runserver
python manage.py createsuperuser
python manage.py shell

# Frontend
cd frontend
npm install
npm run dev
npm run build

# Probar login por API
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"admin123"}'

# Consultar el admin con token
curl http://127.0.0.1:8000/api/admin/species/ \
  -H 'Authorization: Token <TOKEN>'

# Generar un setup
curl -X POST http://127.0.0.1:8000/api/setups/generate/ \
  -H 'Content-Type: application/json' \
  -d '{
    "volume_liters": 100,
    "length_cm": 80,
    "width_cm": 35,
    "height_cm": 40,
    "target_temp_min": 24,
    "target_temp_max": 26,
    "target_ph_min": 6.5,
    "target_ph_max": 7.5,
    "gh": 8,
    "theme": 4,
    "colors": [1],
    "zones": ["superior", "media", "fondo"],
    "plants": true,
    "invertebrates": true,
    "beginner": true
  }'
```

## 9. Detalles actuales y posibles mejoras

Son cosas útiles de saber antes de tocar el código:

- **La caché de compatibilidad no se invalida sola.** Si editas una especie o
  una relación curada, borra `CompatibilityPair`.
- **El generador es voraz, no óptimo.** Prueba distintas anclas y se queda con
  la mejor variante local.
- **El formulario de agua no filtra.** Temperatura, pH y GH del planificador
  generan advertencias; la preselección es por litros y temática.
- **La carga biológica es heurística.** No reemplaza un cálculo real de
  filtración y biofiltro.
- **La comparación de setups está a medio conectar.** Existe la tabla en
  `ResultsView.vue`, pero faltan los checkboxes para elegir dos setups.
- **Los resultados viven en memoria.** Al recargar `/resultados` se pierden; el
  detalle sí se puede recargar porque se consulta por ID.
- **No hay paginación.** Es razonable para 30 especies, pero conviene añadirla si
  el catálogo crece mucho.
- **El admin de la web no tiene auditoría.** Es un CRUD simple para uso local.
- **El token se guarda en `localStorage`.** Sirve para este proyecto local; en
  producción convendría revisar cookies, HTTPS y expiración.
- **No hay tests automatizados.** La verificación se hizo con `manage.py check`,
  build de Vite y pruebas funcionales con Selenium.

## 10. Glosario

- **Ancla:** especie principal desde la que se construye una variante.
- **Ventana de agua:** intersección de temperatura y pH que comparten las
  especies elegidas.
- **Carga:** litros estimados que ocupa la población.
- **Setup:** combinación de especies, cantidades y rangos de agua.
- **Compatible:** puntuación `>= 85`, sin conflictos.
- **Precaución:** puntuación entre 60 y 84 sin conflictos.
- **Incompatible:** hay un conflicto o la puntuación es menor que 60.
- **Staff:** cuenta de Django con `is_staff=True`; puede entrar al admin.
- **Token:** credencial que devuelve `/api/auth/login/` y se envía como
  `Authorization: Token ...`.

## 11. Orden recomendado de lectura

Si quieres entender el proyecto de cero:

1. `README.md` para arrancarlo.
2. `core/models.py` para ver las tablas.
3. `core/services.py` de arriba a abajo: es la lógica real.
4. `core/views.py` y `core/urls.py` para ver cómo se expone.
5. `core/serializers.py` para entender el JSON.
6. `frontend/src/api.js` y `frontend/src/router/index.js`.
7. `PlannerView.vue`, `ResultsView.vue` y `EvaluateView.vue`.
8. `LoginView.vue` y `AdminView.vue` para la parte autenticada.

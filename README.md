# Lain

Planificador de acuarios para principiantes. El backend está hecho con Django +
Django REST Framework y el frontend con Vue 3 + Vite. La idea es simple: el
usuario indica el tamaño y el estilo de acuario que quiere, y Lain propone un
setup con especies compatibles, explica por qué y sugiere cómo ampliarlo.

No usa Docker, Celery, Redis, TypeScript, Pinia ni librerías de UI. La base de
datos es SQLite y la lógica principal está en funciones de `core/services.py`.

Para entender el código en detalle, ver [GUIA.md](GUIA.md).

## Estructura

```text
backend/
  manage.py
  requirements.txt
  lain/                 configuración de Django
  core/
    models.py           catálogo, relaciones, matriz y setups
    admin.py            admin configurado
    validators.py       reglas compartidas de rangos y medidas
    serializers.py
    services.py         compatibilidad, capacidad, generador y expansión
    views.py            API con @api_view
    urls.py
    management/commands/seed_data.py
frontend/
  src/
    api.js              todas las llamadas axios
    store.js            estado compartido mínimo
    router/index.js
    views/
      LoginView.vue     acceso al admin con cuenta staff
      AdminView.vue     admin del catálogo dentro de la web
      ...               resto de páginas
```

## Requisitos

- Python 3.10 o superior.
- Node.js 20 o superior y npm.
- En Fedora, si faltan:
  ```bash
  sudo dnf install python3-pip nodejs npm
  ```

## Instalación y arranque

Desde la raíz del proyecto:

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

El seed carga 30 especies, 4 biotopos, 5 colores, 6 temáticas, 4 relaciones
curadas y crea el superusuario de prueba:

- Usuario: `admin`
- Contraseña: `admin123`

Si se prefiere crear otro superusuario:

```bash
python manage.py createsuperuser
```

En otra terminal, para el frontend:

```bash
cd /home/dlan/Documents/Projects/lain/frontend
npm install
npm run dev
```

Direcciones:

- Frontend: http://localhost:5173
- Admin dentro de la web: http://localhost:5173/admin
- API: http://127.0.0.1:8000/api/
- Admin de Django: http://127.0.0.1:8000/admin/

Si se cambian los modelos:

```bash
cd backend
python manage.py makemigrations core
python manage.py migrate
```

## API

| Método | Ruta | Uso |
|---|---|---|
| GET | `/api/species/` | Catálogo; filtros `kind`, `theme`, `search` |
| GET | `/api/species/<id>/` | Detalle de especie |
| GET | `/api/themes/` | Temáticas para el formulario |
| GET | `/api/colors/` | Colores para el formulario |
| POST | `/api/compatibility/` | `{species_a, species_b}` |
| POST | `/api/setups/generate/` | Preferencias del planificador |
| GET | `/api/setups/` | Setups guardados |
| GET | `/api/setups/<id>/` | Detalle con razones y advertencias |
| GET | `/api/setups/<id>/expansion/` | Especies para ampliar ese setup |
| POST | `/api/evaluate/` | Evalúa un acuario existente |
| POST | `/api/expansion/` | Sugerencias para un acuario existente |
| POST | `/api/auth/login/` | `{username, password}`; devuelve token si es staff |
| POST | `/api/auth/logout/` | Invalida el token actual |
| GET | `/api/auth/me/` | Comprueba la sesión del admin |
| GET/POST | `/api/admin/species/` | Lista y crea especies |
| GET/PUT/PATCH/DELETE | `/api/admin/species/<id>/` | Detalle, edición y borrado |
| GET/POST | `/api/admin/themes/` | Lista y crea temáticas |
| GET/PUT/PATCH/DELETE | `/api/admin/themes/<id>/` | Edición y borrado |
| GET/POST | `/api/admin/colors/` | Lista y crea colores |
| GET/PUT/PATCH/DELETE | `/api/admin/colors/<id>/` | Edición y borrado |
| GET/POST | `/api/admin/biotopes/` | Lista y crea biotopos |
| GET/PUT/PATCH/DELETE | `/api/admin/biotopes/<id>/` | Edición y borrado |

Ejemplo de generación:

```json
{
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
}
```

## Admin dentro de la web

La página `/admin` permite gestionar el catálogo sin salir de la aplicación:

- Especies: crear, editar y eliminar, incluyendo rangos de agua, medidas,
  colores, temáticas y biotopo.
- Temáticas, colores y biotopos: alta, edición y borrado.

El acceso está protegido: si no hay sesión, `/admin` redirige a `/login`. Solo
pueden entrar las cuentas con `is_staff=True`; el resto recibe un error aunque
llame directamente a la API.

Credenciales del seed:

- Usuario: `admin`
- Contraseña: `admin123`

Al entrar se guarda un token de DRF en `localStorage`, se adjunta como
`Authorization: Token ...` y se puede cerrar la sesión desde la barra de
navegación. La API pública sigue abierta; solo `/api/admin/` exige el token.

Las relaciones curadas y la matriz de compatibilidad se siguen gestionando desde
el admin de Django.

## Validaciones

Las mismas reglas se aplican en tres capas: formularios de Vue, serializers de
DRF y `clean()` de los modelos (para el admin de Django).

- Temperatura: mínimo no mayor que máximo, entre -5 y 45 °C.
- pH: mínimo no mayor que máximo, entre 0 y 14.
- GH: mínimo no mayor que máximo, entre 0 y 50.
- Tamaño adulto, litros mínimos y grupo mínimo mayores que cero.
- Volumen y medidas del acuario mayores que cero.
- Cantidades de especies enteras y mayores que cero.
- Nombres de especies, temáticas, colores y biotopos no vacíos; los nombres
  únicos se validan contra la base de datos.

En el planificador, el pH, la temperatura y el GH se validan antes de enviar y
el backend vuelve a comprobarlos.

## Cómo fluye una petición

1. El usuario completa el wizard en `PlannerView.vue`.
2. `frontend/src/api.js` envía `POST /api/setups/generate/` con axios.
3. `core/views.py` recibe el JSON y llama a `services.generar_setups`.
4. El servicio consulta SQLite y usa `evaluar_par`; si el par ya fue evaluado,
   lo reutiliza desde `CompatibilityPair`.
5. El algoritmo elige un ancla, filtra candidatas compatibles, puntúa, arma el
   setup, lo guarda en `AquariumSetup` y `SetupSpecies`, y devuelve los modelos.
6. `AquariumSetupSerializer` convierte los modelos a JSON.
7. Vue guarda la respuesta en `store.js` y muestra las tarjetas en Resultados.

## Decisiones de simplicidad

- `AquariumSetup` tiene tres campos extra (`score`, `reasons`, `warnings`) para
  guardar la explicación y no recalcularla.
- Los estados se guardan sin tilde (`precaucion`) y la interfaz muestra
  “Precaución”.
- El formulario pide pH y temperatura como rangos, porque el modelo guarda
  rangos. El GH y los objetivos de agua se usan para avisar si no coinciden con
  la ventana final del setup.
- El generador admite pares en precaución con puntuación mayor o igual a 70,
  además de los compatibles, para que temáticas como Malawi produzcan variantes.
- Se permiten hasta 6 especies animales y 2 plantas por setup, y hasta 3 anclas.
- La comparación de setups se muestra dentro de la página de Resultados.
- La API pública no usa autenticación. El admin de la web usa tokens de DRF y
  exige una cuenta staff. CORS está limitado a las URLs locales de Vite.
- El catálogo es curado y se puede ampliar desde el admin de la web o el de
  Django. FishBase o Seriously Fish pueden servir como referencia, pero no hay
  integraciones externas.
- El admin de la web usa formularios y tablas simples, con login por token y sin
  librerías de UI.

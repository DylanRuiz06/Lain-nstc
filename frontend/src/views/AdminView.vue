<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import {
  adminBiotopos,
  adminColores,
  adminEspecies,
  adminTematicas,
} from '../api'

const seccion = ref('especies')
const cargando = ref(false)
const error = ref('')
const ok = ref('')

const especies = ref([])
const tematicas = ref([])
const colores = ref([])
const biotopos = ref([])

const editandoEspecie = ref(null)
const formEspecie = reactive(nuevaEspecie())

const editandoSimple = ref(null)
const formSimple = reactive({ name: '', region: '', description: '' })

const tipos = [
  { valor: 'pez', texto: 'Pez' },
  { valor: 'invertebrado', texto: 'Invertebrado' },
  { valor: 'planta', texto: 'Planta' },
]

const dietas = [
  { valor: 'carnivoro', texto: 'Carnívoro' },
  { valor: 'omnivoro', texto: 'Omnívoro' },
  { valor: 'herbivoro', texto: 'Herbívoro' },
  { valor: 'no_aplica', texto: 'No aplica' },
]

const temperamentos = [
  { valor: 'pacifico', texto: 'Pacífico' },
  { valor: 'semiagresivo', texto: 'Semiagresivo' },
  { valor: 'agresivo', texto: 'Agresivo' },
  { valor: 'no_aplica', texto: 'No aplica' },
]

const zonas = [
  { valor: 'superior', texto: 'Superior' },
  { valor: 'media', texto: 'Media' },
  { valor: 'fondo', texto: 'Fondo' },
]

function nuevaEspecie() {
  return {
    common_name: '',
    scientific_name: '',
    kind: 'pez',
    temp_min: 24,
    temp_max: 26,
    ph_min: 6.5,
    ph_max: 7.5,
    gh_min: 5,
    gh_max: 12,
    adult_size_cm: 5,
    min_tank_liters: 60,
    min_group_size: 1,
    diet: 'omnivoro',
    temperament: 'pacifico',
    swim_zone: 'media',
    eats_plants: false,
    fin_nipper: false,
    territorial: false,
    biotope: '',
    color_ids: [],
    theme_ids: [],
  }
}

const configSimple = computed(() => {
  if (seccion.value === 'tematicas') {
    return {
      titulo: 'Temáticas',
      nuevo: 'Nueva temática',
      editar: 'Editar temática',
      recurso: adminTematicas,
      items: tematicas.value,
    }
  }
  if (seccion.value === 'colores') {
    return {
      titulo: 'Colores',
      nuevo: 'Nuevo color',
      editar: 'Editar color',
      recurso: adminColores,
      items: colores.value,
    }
  }
  return {
    titulo: 'Biotopos',
    nuevo: 'Nuevo biotopo',
    editar: 'Editar biotopo',
    recurso: adminBiotopos,
    items: biotopos.value,
  }
})

onMounted(cargarTodo)

async function cargarTodo() {
  cargando.value = true
  try {
    const [respuestaEspecies, respuestaTematicas, respuestaColores, respuestaBiotopos] =
      await Promise.all([
        adminEspecies.listar(),
        adminTematicas.listar(),
        adminColores.listar(),
        adminBiotopos.listar(),
      ])
    especies.value = respuestaEspecies.data
    tematicas.value = respuestaTematicas.data
    colores.value = respuestaColores.data
    biotopos.value = respuestaBiotopos.data
  } catch (e) {
    error.value = 'No se pudo cargar el admin. ¿Está corriendo el backend?'
  } finally {
    cargando.value = false
  }
}

function cambiarSeccion(nombre) {
  seccion.value = nombre
  error.value = ''
  ok.value = ''
  limpiarEspecie()
  limpiarSimple()
}

function esNumero(valor) {
  return valor !== '' && valor !== null && valor !== undefined && Number.isFinite(Number(valor))
}

function validarEspecie() {
  const errores = []

  if (!formEspecie.common_name.trim()) errores.push('El nombre común es obligatorio.')
  if (!formEspecie.scientific_name.trim()) {
    errores.push('El nombre científico es obligatorio.')
  }

  const numeros = [
    ['temp_min', 'temperatura mínima'],
    ['temp_max', 'temperatura máxima'],
    ['ph_min', 'pH mínimo'],
    ['ph_max', 'pH máximo'],
    ['gh_min', 'GH mínimo'],
    ['gh_max', 'GH máximo'],
    ['adult_size_cm', 'tamaño adulto'],
    ['min_tank_liters', 'litros mínimos'],
    ['min_group_size', 'grupo mínimo'],
  ]
  numeros.forEach(([campo, texto]) => {
    if (!esNumero(formEspecie[campo])) errores.push(`Indica la ${texto}.`)
  })

  if (errores.length) return errores

  if (formEspecie.temp_min > formEspecie.temp_max) {
    errores.push('La temperatura mínima no puede ser mayor que la máxima.')
  }
  if (formEspecie.temp_min < -5 || formEspecie.temp_max > 45) {
    errores.push('La temperatura debe estar entre -5 y 45 °C.')
  }
  if (formEspecie.ph_min > formEspecie.ph_max) {
    errores.push('El pH mínimo no puede ser mayor que el máximo.')
  }
  if (formEspecie.ph_min < 0 || formEspecie.ph_max > 14) {
    errores.push('El pH debe estar entre 0 y 14.')
  }
  if (formEspecie.gh_min > formEspecie.gh_max) {
    errores.push('El GH mínimo no puede ser mayor que el máximo.')
  }
  if (formEspecie.gh_min < 0 || formEspecie.gh_max > 50) {
    errores.push('El GH debe estar entre 0 y 50.')
  }
  if (formEspecie.adult_size_cm <= 0) {
    errores.push('El tamaño adulto debe ser mayor que cero.')
  }
  if (formEspecie.min_tank_liters < 1) {
    errores.push('Los litros mínimos deben ser al menos 1.')
  }
  if (formEspecie.min_group_size < 1) {
    errores.push('El grupo mínimo debe ser al menos 1.')
  }

  return errores
}

function mensajeErrores(e) {
  const datos = e.response?.data
  if (!datos) return 'No se pudo guardar. Revisa la conexión con el backend.'
  if (datos.error) return datos.error
  if (datos.errors) {
    return Object.entries(datos.errors)
      .map(([campo, mensajes]) => {
        const lista = Array.isArray(mensajes) ? mensajes : [mensajes]
        return `${campo}: ${lista.join(' ')}`
      })
      .join(' · ')
  }
  return 'No se pudo guardar. Revisa los datos.'
}

async function guardarEspecie() {
  error.value = ''
  ok.value = ''
  const errores = validarEspecie()
  if (errores.length) {
    error.value = errores.join(' ')
    return
  }

  const payload = {
    ...formEspecie,
    biotope: formEspecie.biotope || null,
  }

  cargando.value = true
  try {
    if (editandoEspecie.value) {
      await adminEspecies.actualizar(editandoEspecie.value, payload)
      ok.value = 'Especie actualizada.'
    } else {
      await adminEspecies.crear(payload)
      ok.value = 'Especie creada.'
    }
    await cargarTodo()
    limpiarEspecie()
  } catch (e) {
    error.value = mensajeErrores(e)
  } finally {
    cargando.value = false
  }
}

function editarEspecie(especie) {
  error.value = ''
  ok.value = ''
  editandoEspecie.value = especie.id
  Object.assign(formEspecie, {
    common_name: especie.common_name,
    scientific_name: especie.scientific_name,
    kind: especie.kind,
    temp_min: especie.temp_min,
    temp_max: especie.temp_max,
    ph_min: especie.ph_min,
    ph_max: especie.ph_max,
    gh_min: especie.gh_min,
    gh_max: especie.gh_max,
    adult_size_cm: especie.adult_size_cm,
    min_tank_liters: especie.min_tank_liters,
    min_group_size: especie.min_group_size,
    diet: especie.diet,
    temperament: especie.temperament,
    swim_zone: especie.swim_zone,
    eats_plants: especie.eats_plants,
    fin_nipper: especie.fin_nipper,
    territorial: especie.territorial,
    biotope: especie.biotope || '',
    color_ids: especie.colors.map((color) => color.id),
    theme_ids: especie.themes.map((tema) => tema.id),
  })
  window.scrollTo(0, 0)
}

function limpiarEspecie() {
  editandoEspecie.value = null
  Object.assign(formEspecie, nuevaEspecie())
}

async function eliminarEspecie(especie) {
  const aviso = `¿Eliminar "${especie.common_name}"? También se quitará de los setups guardados.`
  if (!window.confirm(aviso)) return
  error.value = ''
  ok.value = ''
  try {
    await adminEspecies.eliminar(especie.id)
    await cargarTodo()
    ok.value = 'Especie eliminada.'
  } catch (e) {
    error.value = mensajeErrores(e)
  }
}

function editarSimple(item) {
  error.value = ''
  ok.value = ''
  editandoSimple.value = item.id
  formSimple.name = item.name
  formSimple.region = item.region || ''
  formSimple.description = item.description || ''
  window.scrollTo(0, 0)
}

function limpiarSimple() {
  editandoSimple.value = null
  formSimple.name = ''
  formSimple.region = ''
  formSimple.description = ''
}

async function guardarSimple() {
  error.value = ''
  ok.value = ''
  const nombre = formSimple.name.trim()
  if (!nombre) {
    error.value = 'El nombre es obligatorio.'
    return
  }
  if (seccion.value === 'biotopos' && !formSimple.region.trim()) {
    error.value = 'La región es obligatoria.'
    return
  }

  const payload = { name: nombre }
  if (seccion.value === 'biotopos') payload.region = formSimple.region.trim()
  if (seccion.value === 'tematicas') payload.description = formSimple.description.trim()

  cargando.value = true
  try {
    if (editandoSimple.value) {
      await configSimple.value.recurso.actualizar(editandoSimple.value, payload)
      ok.value = 'Cambios guardados.'
    } else {
      await configSimple.value.recurso.crear(payload)
      ok.value = 'Registro creado.'
    }
    await cargarTodo()
    limpiarSimple()
  } catch (e) {
    error.value = mensajeErrores(e)
  } finally {
    cargando.value = false
  }
}

async function eliminarSimple(item) {
  if (!window.confirm(`¿Eliminar "${item.name}"?`)) return
  error.value = ''
  ok.value = ''
  try {
    await configSimple.value.recurso.eliminar(item.id)
    await cargarTodo()
    ok.value = 'Registro eliminado.'
  } catch (e) {
    error.value = mensajeErrores(e)
  }
}

function nombreBiotopo(id) {
  return biotopos.value.find((biotopo) => biotopo.id === id)?.name || '—'
}
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Admin del catálogo</h1>
    <p>
      Administra las especies y los datos que usa el planificador. Los cambios se
      guardan directamente en la base de datos.
    </p>
    <p class="ayuda">
      Las relaciones curadas y la matriz de compatibilidad se siguen gestionando
      en el admin de Django: http://127.0.0.1:8000/admin/
    </p>
  </section>

  <div v-if="error" class="mensaje error">{{ error }}</div>
  <div v-if="ok" class="mensaje exito">{{ ok }}</div>
  <div v-if="cargando" class="mensaje info">Cargando datos…</div>

  <div class="tabs-admin">
    <button
      type="button"
      :class="{ activo: seccion === 'especies' }"
      @click="cambiarSeccion('especies')"
    >
      Especies ({{ especies.length }})
    </button>
    <button
      type="button"
      :class="{ activo: seccion === 'tematicas' }"
      @click="cambiarSeccion('tematicas')"
    >
      Temáticas ({{ tematicas.length }})
    </button>
    <button
      type="button"
      :class="{ activo: seccion === 'colores' }"
      @click="cambiarSeccion('colores')"
    >
      Colores ({{ colores.length }})
    </button>
    <button
      type="button"
      :class="{ activo: seccion === 'biotopos' }"
      @click="cambiarSeccion('biotopos')"
    >
      Biotopos ({{ biotopos.length }})
    </button>
  </div>

  <!-- Formulario de especies -->
  <section v-if="seccion === 'especies'" class="tarjeta formulario">
    <div class="fila-entre">
      <h2>{{ editandoEspecie ? 'Editar especie' : 'Nueva especie' }}</h2>
      <button
        v-if="editandoEspecie"
        type="button"
        class="boton secundario"
        @click="limpiarEspecie"
      >
        Cancelar edición
      </button>
    </div>

    <form @submit.prevent="guardarEspecie">
      <div class="grid-campos">
        <label>
          Nombre común
          <input v-model="formEspecie.common_name" type="text" maxlength="120" />
        </label>
        <label>
          Nombre científico
          <input v-model="formEspecie.scientific_name" type="text" maxlength="150" />
        </label>
        <label>
          Tipo
          <select v-model="formEspecie.kind">
            <option v-for="tipo in tipos" :key="tipo.valor" :value="tipo.valor">
              {{ tipo.texto }}
            </option>
          </select>
        </label>
        <label>
          Biotopo
          <select v-model="formEspecie.biotope">
            <option value="">Sin biotopo</option>
            <option v-for="biotopo in biotopos" :key="biotopo.id" :value="biotopo.id">
              {{ biotopo.name }}
            </option>
          </select>
        </label>
        <label>
          Temperatura mínima (°C)
          <input
            v-model.number="formEspecie.temp_min"
            type="number"
            step="0.5"
            min="-5"
            max="45"
          />
        </label>
        <label>
          Temperatura máxima (°C)
          <input
            v-model.number="formEspecie.temp_max"
            type="number"
            step="0.5"
            min="-5"
            max="45"
          />
        </label>
        <label>
          pH mínimo
          <input
            v-model.number="formEspecie.ph_min"
            type="number"
            step="0.1"
            min="0"
            max="14"
          />
        </label>
        <label>
          pH máximo
          <input
            v-model.number="formEspecie.ph_max"
            type="number"
            step="0.1"
            min="0"
            max="14"
          />
        </label>
        <label>
          GH mínimo
          <input v-model.number="formEspecie.gh_min" type="number" min="0" max="50" />
        </label>
        <label>
          GH máximo
          <input v-model.number="formEspecie.gh_max" type="number" min="0" max="50" />
        </label>
        <label>
          Tamaño adulto (cm)
          <input
            v-model.number="formEspecie.adult_size_cm"
            type="number"
            step="0.1"
            min="0.1"
          />
        </label>
        <label>
          Litros mínimos
          <input v-model.number="formEspecie.min_tank_liters" type="number" min="1" />
        </label>
        <label>
          Grupo mínimo
          <input v-model.number="formEspecie.min_group_size" type="number" min="1" />
        </label>
        <label>
          Dieta
          <select v-model="formEspecie.diet">
            <option v-for="dieta in dietas" :key="dieta.valor" :value="dieta.valor">
              {{ dieta.texto }}
            </option>
          </select>
        </label>
        <label>
          Temperamento
          <select v-model="formEspecie.temperament">
            <option
              v-for="temperamento in temperamentos"
              :key="temperamento.valor"
              :value="temperamento.valor"
            >
              {{ temperamento.texto }}
            </option>
          </select>
        </label>
        <label>
          Zona de natación
          <select v-model="formEspecie.swim_zone">
            <option v-for="zona in zonas" :key="zona.valor" :value="zona.valor">
              {{ zona.texto }}
            </option>
          </select>
        </label>
      </div>

      <div class="grid-campos bloque">
        <div>
          <span class="etiqueta-campo">Colores</span>
          <div class="checks">
            <label v-for="color in colores" :key="color.id" class="check">
              <input v-model="formEspecie.color_ids" type="checkbox" :value="color.id" />
              {{ color.name }}
            </label>
            <span v-if="!colores.length" class="ayuda">No hay colores cargados.</span>
          </div>
        </div>
        <div>
          <span class="etiqueta-campo">Temáticas</span>
          <div class="checks">
            <label v-for="tema in tematicas" :key="tema.id" class="check">
              <input v-model="formEspecie.theme_ids" type="checkbox" :value="tema.id" />
              {{ tema.name }}
            </label>
            <span v-if="!tematicas.length" class="ayuda">No hay temáticas cargadas.</span>
          </div>
        </div>
      </div>

      <div class="checks bloque">
        <label class="check">
          <input v-model="formEspecie.eats_plants" type="checkbox" />
          Come plantas
        </label>
        <label class="check">
          <input v-model="formEspecie.fin_nipper" type="checkbox" />
          Muerde aletas
        </label>
        <label class="check">
          <input v-model="formEspecie.territorial" type="checkbox" />
          Territorial
        </label>
      </div>

      <div class="acciones">
        <button type="submit" class="boton" :disabled="cargando">
          {{ editandoEspecie ? 'Guardar cambios' : 'Crear especie' }}
        </button>
      </div>
    </form>
  </section>

  <!-- Formulario de temáticas, colores y biotopos -->
  <section v-else class="tarjeta formulario">
    <div class="fila-entre">
      <h2>{{ editandoSimple ? configSimple.editar : configSimple.nuevo }}</h2>
      <button
        v-if="editandoSimple"
        type="button"
        class="boton secundario"
        @click="limpiarSimple"
      >
        Cancelar edición
      </button>
    </div>

    <form @submit.prevent="guardarSimple">
      <div class="grid-campos">
        <label>
          Nombre
          <input v-model="formSimple.name" type="text" maxlength="120" />
        </label>
        <label v-if="seccion === 'biotopos'">
          Región
          <input v-model="formSimple.region" type="text" maxlength="120" />
        </label>
        <label v-if="seccion === 'tematicas'" class="campo-ancho">
          Descripción
          <textarea v-model="formSimple.description" rows="2"></textarea>
        </label>
      </div>
      <div class="acciones">
        <button type="submit" class="boton" :disabled="cargando">
          {{ editandoSimple ? 'Guardar cambios' : 'Crear registro' }}
        </button>
      </div>
    </form>
  </section>

  <!-- Listado de especies -->
  <section v-if="seccion === 'especies'" class="tarjeta bloque">
    <h2>Especies registradas</h2>
    <div class="tabla-contenedor">
      <table class="tabla">
        <thead>
          <tr>
            <th>Nombre</th>
            <th>Tipo</th>
            <th>Biotopo</th>
            <th>Temperatura</th>
            <th>pH</th>
            <th>GH</th>
            <th>Tanque</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="especie in especies" :key="especie.id">
            <td>
              <strong>{{ especie.common_name }}</strong><br />
              <small class="cientifico">{{ especie.scientific_name }}</small>
            </td>
            <td>{{ especie.kind }}</td>
            <td>{{ nombreBiotopo(especie.biotope) }}</td>
            <td>{{ especie.temp_min }}–{{ especie.temp_max }} °C</td>
            <td>{{ especie.ph_min }}–{{ especie.ph_max }}</td>
            <td>{{ especie.gh_min }}–{{ especie.gh_max }}</td>
            <td>{{ especie.min_tank_liters }} L</td>
            <td class="acciones-tabla">
              <button type="button" class="boton secundario" @click="editarEspecie(especie)">
                Editar
              </button>
              <button type="button" class="boton peligro" @click="eliminarEspecie(especie)">
                Eliminar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- Listado de temáticas, colores o biotopos -->
  <section v-else class="tarjeta bloque">
    <h2>{{ configSimple.titulo }}</h2>
    <div class="tabla-contenedor">
      <table class="tabla">
        <thead>
          <tr>
            <th>Nombre</th>
            <th v-if="seccion === 'biotopos'">Región</th>
            <th v-if="seccion === 'tematicas'">Descripción</th>
            <th>Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in configSimple.items" :key="item.id">
            <td><strong>{{ item.name }}</strong></td>
            <td v-if="seccion === 'biotopos'">{{ item.region }}</td>
            <td v-if="seccion === 'tematicas'">{{ item.description || '—' }}</td>
            <td class="acciones-tabla">
              <button type="button" class="boton secundario" @click="editarSimple(item)">
                Editar
              </button>
              <button type="button" class="boton peligro" @click="eliminarSimple(item)">
                Eliminar
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { generateSetups, getColors, getThemes } from '../api'
import { store } from '../store'

const router = useRouter()
const paso = ref(1)
const temas = ref([])
const colores = ref([])
const error = ref('')
const cargando = ref(false)

const form = reactive({
  volume_liters: 100,
  length_cm: 80,
  width_cm: 35,
  height_cm: 40,
  target_temp_min: 24,
  target_temp_max: 26,
  target_ph_min: 6.5,
  target_ph_max: 7.5,
  gh: 8,
  theme: '',
  colors: [],
  zones: ['superior', 'media', 'fondo'],
  plants: true,
  invertebrates: true,
  beginner: true,
})

onMounted(async () => {
  try {
    const [respuestaTemas, respuestaColores] = await Promise.all([
      getThemes(),
      getColors(),
    ])
    temas.value = respuestaTemas.data
    colores.value = respuestaColores.data
    const comunitario = temas.value.find((tema) => tema.name === 'Comunitario')
    form.theme = comunitario ? comunitario.id : temas.value[0]?.id || ''
  } catch (e) {
    error.value = 'No se pudo cargar el formulario. ¿Está corriendo el backend?'
  }
})

function esNumero(valor) {
  return valor !== '' && valor !== null && valor !== undefined && Number.isFinite(Number(valor))
}

function validarPaso() {
  error.value = ''
  if (paso.value === 1) {
    if (!esNumero(form.volume_liters) || form.volume_liters <= 0) {
      error.value = 'El volumen debe ser un número mayor que cero.'
      return false
    }
    if (!esNumero(form.length_cm) || form.length_cm <= 0) {
      error.value = 'El largo debe ser un número mayor que cero.'
      return false
    }
    if (!esNumero(form.width_cm) || form.width_cm <= 0) {
      error.value = 'El ancho debe ser un número mayor que cero.'
      return false
    }
    if (!esNumero(form.height_cm) || form.height_cm <= 0) {
      error.value = 'El alto debe ser un número mayor que cero.'
      return false
    }
    if (
      !esNumero(form.target_temp_min) ||
      !esNumero(form.target_temp_max) ||
      form.target_temp_min > form.target_temp_max
    ) {
      error.value = 'La temperatura mínima no puede superar la máxima.'
      return false
    }
    if (form.target_temp_min < -5 || form.target_temp_max > 45) {
      error.value = 'La temperatura debe estar entre -5 y 45 °C.'
      return false
    }
    if (
      !esNumero(form.target_ph_min) ||
      !esNumero(form.target_ph_max) ||
      form.target_ph_min > form.target_ph_max
    ) {
      error.value = 'El pH mínimo no puede superar el máximo.'
      return false
    }
    if (form.target_ph_min < 0 || form.target_ph_max > 14) {
      error.value = 'El pH debe estar entre 0 y 14.'
      return false
    }
    if (!esNumero(form.gh) || form.gh < 1 || form.gh > 50) {
      error.value = 'La dureza general debe estar entre 1 y 50.'
      return false
    }
  }
  if (paso.value === 2 && !form.theme) {
    error.value = 'Elige una temática para el acuario.'
    return false
  }
  return true
}

function continuar() {
  if (!validarPaso()) return
  paso.value += 1
  window.scrollTo(0, 0)
}

function anterior() {
  error.value = ''
  if (paso.value > 1) paso.value -= 1
  window.scrollTo(0, 0)
}

async function analizar() {
  if (paso.value < 3) {
    continuar()
    return
  }
  if (!validarPaso()) return
  cargando.value = true
  error.value = ''
  try {
    const { data } = await generateSetups({
      volume_liters: form.volume_liters,
      length_cm: form.length_cm,
      width_cm: form.width_cm,
      height_cm: form.height_cm,
      target_temp_min: form.target_temp_min,
      target_temp_max: form.target_temp_max,
      target_ph_min: form.target_ph_min,
      target_ph_max: form.target_ph_max,
      gh: form.gh,
      theme: form.theme,
      colors: form.colors,
      zones: form.zones,
      plants: form.plants,
      invertebrates: form.invertebrates,
      beginner: form.beginner,
    })

    if (!data.results || data.results.length === 0) {
      error.value = data.message || 'Sin resultados para esas preferencias.'
      return
    }

    store.results = data.results
    store.prefs = { ...form }
    router.push({ name: 'resultados' })
  } catch (e) {
    error.value =
      e.response?.data?.error || 'No se pudo analizar el acuario. Revisa el backend.'
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Planificador de acuario</h1>
    <p>Completa los tres pasos y Lain armará una propuesta compatible.</p>
  </section>

  <div class="progreso">Paso {{ paso }} de 3</div>

  <div v-if="error" class="mensaje error">{{ error }}</div>

  <form class="tarjeta formulario" @submit.prevent="analizar">
    <!-- Paso 1: datos físicos del acuario -->
    <fieldset v-if="paso === 1">
      <legend>Acuario</legend>
      <div class="grid-campos">
        <label>
          Volumen útil (litros)
          <input v-model.number="form.volume_liters" type="number" min="1" />
        </label>
        <label>
          Largo (cm)
          <input v-model.number="form.length_cm" type="number" min="1" />
        </label>
        <label>
          Ancho (cm)
          <input v-model.number="form.width_cm" type="number" min="1" />
        </label>
        <label>
          Alto (cm)
          <input v-model.number="form.height_cm" type="number" min="1" />
        </label>
        <label>
          Temperatura mínima (°C)
          <input
            v-model.number="form.target_temp_min"
            type="number"
            step="0.5"
            min="-5"
            max="45"
          />
        </label>
        <label>
          Temperatura máxima (°C)
          <input
            v-model.number="form.target_temp_max"
            type="number"
            step="0.5"
            min="-5"
            max="45"
          />
        </label>
        <label>
          pH mínimo
          <input
            v-model.number="form.target_ph_min"
            type="number"
            step="0.1"
            min="0"
            max="14"
          />
        </label>
        <label>
          pH máximo
          <input
            v-model.number="form.target_ph_max"
            type="number"
            step="0.1"
            min="0"
            max="14"
          />
        </label>
        <label>
          Dureza general (GH)
          <input v-model.number="form.gh" type="number" min="1" max="50" />
        </label>
      </div>
    </fieldset>

    <!-- Paso 2: temática y colores -->
    <fieldset v-else-if="paso === 2">
      <legend>Estilo y temática</legend>
      <p class="ayuda">Elige una temática principal.</p>
      <div class="opciones">
        <label v-for="tema in temas" :key="tema.id" class="opcion">
          <input v-model="form.theme" type="radio" :value="tema.id" />
          <span>
            <strong>{{ tema.name }}</strong>
            <small>{{ tema.description }}</small>
          </span>
        </label>
      </div>

      <p class="ayuda">Colores que te gustaría ver (opcional).</p>
      <div class="opciones">
        <label v-for="color in colores" :key="color.id" class="opcion">
          <input v-model="form.colors" type="checkbox" :value="color.id" />
          <span>{{ color.name }}</span>
        </label>
      </div>
    </fieldset>

    <!-- Paso 3: preferencias de población -->
    <fieldset v-else>
      <legend>Preferencias de población</legend>
      <p class="ayuda">Zonas de natación que te interesan (opcional).</p>
      <div class="opciones">
        <label class="opcion">
          <input v-model="form.zones" type="checkbox" value="superior" />
          <span>Zona superior</span>
        </label>
        <label class="opcion">
          <input v-model="form.zones" type="checkbox" value="media" />
          <span>Zona media</span>
        </label>
        <label class="opcion">
          <input v-model="form.zones" type="checkbox" value="fondo" />
          <span>Zona del fondo</span>
        </label>
      </div>

      <div class="opciones">
        <label class="opcion">
          <input v-model="form.plants" type="checkbox" />
          <span>Quiero plantas naturales</span>
        </label>
        <label class="opcion">
          <input v-model="form.invertebrates" type="checkbox" />
          <span>Estoy abierto a invertebrados</span>
        </label>
        <label class="opcion">
          <input v-model="form.beginner" type="checkbox" />
          <span>Preferir especies para principiantes</span>
        </label>
      </div>
    </fieldset>

    <div class="navegacion-pasos">
      <button type="button" class="boton secundario" :disabled="paso === 1" @click="anterior">
        Anterior
      </button>
      <button
        v-if="paso < 3"
        type="button"
        class="boton"
        @click="continuar"
      >
        Continuar
      </button>
      <button v-else type="submit" class="boton" :disabled="cargando">
        {{ cargando ? 'Analizando…' : 'Analizar acuario' }}
      </button>
    </div>
  </form>
</template>

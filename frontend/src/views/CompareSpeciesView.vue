<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { checkCompatibility, getSpecies } from '../api'

const especies = ref([])
const especieA = ref('')
const especieB = ref('')
const resultado = ref(null)
const error = ref('')
const cargando = ref(false)

onMounted(async () => {
  try {
    const { data } = await getSpecies()
    especies.value = data
  } catch (e) {
    error.value = 'No se pudo cargar el catálogo.'
  }
})

watch([especieA, especieB], () => {
  resultado.value = null
  error.value = ''
})

const objetoA = computed(() => especies.value.find((e) => e.id === especieA.value))
const objetoB = computed(() => especies.value.find((e) => e.id === especieB.value))

const etiqueta = computed(() => {
  if (!resultado.value) return ''
  return {
    compatible: 'Buena compatibilidad',
    precaucion: 'Compatibilidad con precauciones',
    incompatible: 'No recomendable',
  }[resultado.value.status]
})

function mostrarRango(rango) {
  return rango ? `${rango[0]} – ${rango[1]}` : 'Sin coincidencia'
}

async function comprobar() {
  error.value = ''
  if (!especieA.value || !especieB.value) {
    error.value = 'Elige las dos especies.'
    return
  }
  if (especieA.value === especieB.value) {
    error.value = 'Elige dos especies distintas.'
    return
  }
  cargando.value = true
  try {
    const { data } = await checkCompatibility(especieA.value, especieB.value)
    resultado.value = data
  } catch (e) {
    error.value = e.response?.data?.error || 'No se pudo comprobar la compatibilidad.'
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Comparador de especies</h1>
    <p>Revisa agua, espacio y comportamiento antes de mezclar dos especies.</p>
  </section>

  <div v-if="error" class="mensaje error">{{ error }}</div>

  <section class="tarjeta formulario">
    <div class="grid-campos">
      <label>
        Primera especie
        <select v-model.number="especieA">
          <option value="">Selecciona una especie</option>
          <option v-for="especie in especies" :key="especie.id" :value="especie.id">
            {{ especie.common_name }} ({{ especie.scientific_name }})
          </option>
        </select>
      </label>
      <label>
        Segunda especie
        <select v-model.number="especieB">
          <option value="">Selecciona una especie</option>
          <option v-for="especie in especies" :key="especie.id" :value="especie.id">
            {{ especie.common_name }} ({{ especie.scientific_name }})
          </option>
        </select>
      </label>
    </div>
    <div class="acciones">
      <button class="boton" type="button" :disabled="cargando" @click="comprobar">
        {{ cargando ? 'Comprobando…' : 'Comprobar compatibilidad' }}
      </button>
    </div>
  </section>

  <template v-if="resultado">
    <section class="tarjeta bloque">
      <div class="fila-entre">
        <div>
          <h2>{{ resultado.species_a.common_name }} + {{ resultado.species_b.common_name }}</h2>
          <p :class="['estado', 'estado-' + resultado.status]">{{ etiqueta }}</p>
        </div>
        <strong class="puntuacion">{{ Math.round(resultado.score) }}%</strong>
      </div>
    </section>

    <div class="grid-tres">
      <section class="tarjeta">
        <h3>Parámetros del agua</h3>
        <p><strong>Temperatura:</strong> {{ mostrarRango(resultado.details.temperature.overlap) }} °C</p>
        <p class="ayuda">
          {{ resultado.species_a.common_name }}: {{ resultado.details.temperature.a[0] }}–{{ resultado.details.temperature.a[1] }} °C<br />
          {{ resultado.species_b.common_name }}: {{ resultado.details.temperature.b[0] }}–{{ resultado.details.temperature.b[1] }} °C
        </p>
        <p><strong>pH:</strong> {{ mostrarRango(resultado.details.ph.overlap) }}</p>
        <p><strong>GH:</strong> {{ mostrarRango(resultado.details.gh.overlap) }}</p>
      </section>

      <section class="tarjeta">
        <h3>Uso del espacio</h3>
        <p><strong>Zonas:</strong> {{ resultado.details.zones.a }} y {{ resultado.details.zones.b }}</p>
        <p v-if="resultado.details.zones.same" class="advertencia-texto">
          Comparten la misma zona de natación.
        </p>
        <p><strong>Tamaño adulto:</strong> {{ resultado.details.size.a }} cm y {{ resultado.details.size.b }} cm</p>
        <p><strong>Tanque mínimo:</strong> {{ objetoA?.min_tank_liters }} L y {{ objetoB?.min_tank_liters }} L</p>
        <p class="ayuda">
          Grupos mínimos: {{ objetoA?.min_group_size }} y {{ objetoB?.min_group_size }}
        </p>
      </section>

      <section class="tarjeta">
        <h3>Puntos de atención</h3>
        <ul v-if="resultado.warnings.length" class="lista-texto advertencias">
          <li v-for="(aviso, indice) in resultado.warnings" :key="indice">{{ aviso }}</li>
        </ul>
        <p v-else class="ayuda">No se detectaron puntos de atención.</p>
      </section>
    </div>

    <section class="tarjeta bloque">
      <h3>Razones de la evaluación</h3>
      <ul class="lista-texto">
        <li v-for="(razon, indice) in resultado.reasons" :key="indice">{{ razon }}</li>
      </ul>
    </section>
  </template>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { evaluateAquarium, expandAquarium, getSpecies } from '../api'

const especies = ref([])
const volumen = ref(100)
const filas = ref([{ species_id: '', quantity: 1 }])
const resultado = ref(null)
const sugerencias = ref([])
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

function agregarFila() {
  filas.value.push({ species_id: '', quantity: 1 })
}

function quitarFila(indice) {
  filas.value.splice(indice, 1)
}

function etiquetaEstado(estado) {
  return {
    compatible: 'Compatible',
    precaucion: 'Con precauciones',
    incompatible: 'Incompatible',
  }[estado] || estado
}

async function evaluar() {
  error.value = ''
  const items = filas.value
    .filter((fila) => fila.species_id)
    .map((fila) => ({
      species_id: fila.species_id,
      quantity: Number(fila.quantity) || 1,
    }))

  if (!items.length) {
    error.value = 'Agrega al menos una especie.'
    return
  }
  if (!Number.isFinite(Number(volumen.value)) || volumen.value <= 0) {
    error.value = 'El volumen debe ser un número mayor que cero.'
    return
  }
  const cantidadInvalida = items.some(
    (item) => !Number.isInteger(item.quantity) || item.quantity < 1,
  )
  if (cantidadInvalida) {
    error.value = 'Las cantidades deben ser números enteros mayores que cero.'
    return
  }

  cargando.value = true
  try {
    const payload = { volume_liters: volumen.value, items }
    const { data } = await evaluateAquarium(payload)
    resultado.value = data

    try {
      const respuestaExpansion = await expandAquarium(payload)
      sugerencias.value = respuestaExpansion.data.suggestions || []
    } catch (e) {
      sugerencias.value = []
    }
  } catch (e) {
    error.value = e.response?.data?.error || 'No se pudo evaluar el acuario.'
  } finally {
    cargando.value = false
  }
}

function agregarSugerencia(sugerencia) {
  const existente = filas.value.find(
    (fila) => fila.species_id === sugerencia.species.id,
  )
  if (existente) {
    existente.quantity += sugerencia.quantity
  } else {
    filas.value.push({
      species_id: sugerencia.species.id,
      quantity: sugerencia.quantity,
    })
  }
}
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Evaluar acuario existente</h1>
    <p>Revisa la compatibilidad y la capacidad de lo que ya tienes, y descubre qué añadir.</p>
  </section>

  <div v-if="error" class="mensaje error">{{ error }}</div>

  <section class="tarjeta formulario">
    <label>
      Volumen del acuario (L)
      <input v-model.number="volumen" type="number" min="1" />
    </label>

    <div class="filas-especies">
      <div v-for="(fila, indice) in filas" :key="indice" class="fila-especie">
        <select v-model.number="fila.species_id">
          <option value="">Selecciona una especie</option>
          <option v-for="especie in especies" :key="especie.id" :value="especie.id">
            {{ especie.common_name }} ({{ especie.kind }})
          </option>
        </select>
        <input v-model.number="fila.quantity" type="number" min="1" class="cantidad-input" />
        <button type="button" class="boton peligro" @click="quitarFila(indice)">
          Quitar
        </button>
      </div>
    </div>

    <div class="acciones">
      <button type="button" class="boton secundario" @click="agregarFila">
        Agregar especie
      </button>
      <button type="button" class="boton" :disabled="cargando" @click="evaluar">
        {{ cargando ? 'Evaluando…' : 'Evaluar acuario' }}
      </button>
    </div>
  </section>

  <template v-if="resultado">
    <section class="tarjeta bloque">
      <div class="fila-entre">
        <div>
          <h2>Resultado general</h2>
          <p :class="['estado', 'estado-' + resultado.compatibility.status]">
            {{ etiquetaEstado(resultado.compatibility.status) }}
          </p>
        </div>
        <span :class="['etiqueta', resultado.valid ? 'etiqueta-verde' : 'etiqueta-roja']">
          {{ resultado.valid ? 'VIABLE' : 'REVISAR' }}
        </span>
      </div>

      <p class="ayuda">
        Capacidad estimada: {{ resultado.capacity.percentage }}% ·
        {{ resultado.capacity.total_liters }} L de carga
      </p>
      <div class="barra">
        <div
          class="barra-relleno"
          :style="{ width: Math.min(100, resultado.capacity.percentage) + '%' }"
        ></div>
      </div>

      <p>
        Zonas: superior {{ resultado.capacity.zones.superior }} ·
        media {{ resultado.capacity.zones.media }} ·
        fondo {{ resultado.capacity.zones.fondo }}
      </p>
    </section>

    <div class="grid-dos">
      <section class="tarjeta">
        <h2>Advertencias</h2>
        <ul v-if="resultado.warnings.length" class="lista-texto advertencias">
          <li v-for="(aviso, indice) in resultado.warnings" :key="indice">{{ aviso }}</li>
        </ul>
        <p v-else class="ayuda">Sin advertencias.</p>
      </section>

      <section class="tarjeta">
        <h2>Rangos comunes</h2>
        <p v-if="resultado.ranges.valid">
          Temperatura: {{ resultado.ranges.temp_min }}–{{ resultado.ranges.temp_max }} °C<br />
          pH: {{ resultado.ranges.ph_min }}–{{ resultado.ranges.ph_max }}<br />
          GH: {{ resultado.ranges.gh_min }}–{{ resultado.ranges.gh_max }}
        </p>
        <ul v-else class="lista-texto advertencias">
          <li v-for="(conflicto, indice) in resultado.ranges.conflicts" :key="indice">
            {{ conflicto }}
          </li>
        </ul>
      </section>
    </div>

    <section class="tarjeta bloque">
      <h2>Compatibilidad entre pares</h2>
      <table v-if="resultado.compatibility.pairs.length" class="tabla">
        <thead>
          <tr>
            <th>Especies</th>
            <th>Estado</th>
            <th>Puntuación</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(par, indice) in resultado.compatibility.pairs" :key="indice">
            <td>{{ par.species_a.common_name }} / {{ par.species_b.common_name }}</td>
            <td>{{ etiquetaEstado(par.status) }}</td>
            <td>{{ Math.round(par.score) }}%</td>
          </tr>
        </tbody>
      </table>
      <p v-else class="ayuda">Agrega más de una especie para comparar pares.</p>
    </section>

    <section class="tarjeta bloque">
      <h2>Especies sugeridas para ampliar</h2>
      <p v-if="!sugerencias.length" class="ayuda">
        No hay sugerencias con la capacidad y compatibilidad actuales.
      </p>
      <div v-else class="grid-tarjetas">
        <article v-for="sugerencia in sugerencias" :key="sugerencia.species.id" class="tarjeta">
          <h3>{{ sugerencia.species.common_name }}</h3>
          <p class="cientifico">{{ sugerencia.species.scientific_name }}</p>
          <p>{{ sugerencia.reason }}</p>
          <p class="ayuda">
            Cantidad sugerida: {{ sugerencia.quantity }} · Afinidad: {{ sugerencia.score }}%
          </p>
          <button type="button" class="boton secundario" @click="agregarSugerencia(sugerencia)">
            Añadir al acuario
          </button>
        </article>
      </div>
    </section>
  </template>
</template>

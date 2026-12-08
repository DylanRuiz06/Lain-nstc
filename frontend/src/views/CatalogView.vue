<script setup>
import { onMounted, ref, watch } from 'vue'
import { getSpecies, getThemes } from '../api'

const especies = ref([])
const temas = ref([])
const tipo = ref('')
const tematica = ref('')
const error = ref('')
const cargando = ref(false)

async function cargarEspecies() {
  cargando.value = true
  error.value = ''
  try {
    const params = {}
    if (tipo.value) params.kind = tipo.value
    if (tematica.value) params.theme = tematica.value
    const { data } = await getSpecies(params)
    especies.value = data
  } catch (e) {
    error.value = 'No se pudo cargar el catálogo.'
  } finally {
    cargando.value = false
  }
}

onMounted(async () => {
  await cargarEspecies()
  try {
    const { data } = await getThemes()
    temas.value = data
  } catch (e) {
    error.value = 'No se pudieron cargar las temáticas.'
  }
})

watch([tipo, tematica], cargarEspecies)
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Catálogo de especies</h1>
    <p>Peces, invertebrados y plantas disponibles en el catálogo curado.</p>
  </section>

  <div v-if="error" class="mensaje error">{{ error }}</div>

  <section class="tarjeta formulario">
    <div class="grid-campos">
      <label>
        Tipo
        <select v-model="tipo">
          <option value="">Todos</option>
          <option value="pez">Peces</option>
          <option value="invertebrado">Invertebrados</option>
          <option value="planta">Plantas</option>
        </select>
      </label>
      <label>
        Temática
        <select v-model="tematica">
          <option value="">Todas</option>
          <option v-for="tema in temas" :key="tema.id" :value="tema.id">
            {{ tema.name }}
          </option>
        </select>
      </label>
    </div>
  </section>

  <p class="ayuda">{{ especies.length }} especie(s) encontradas.</p>

  <div v-if="cargando" class="mensaje info">Cargando catálogo…</div>

  <div v-else class="tabla-contenedor">
    <table class="tabla">
      <thead>
        <tr>
          <th>Nombre</th>
          <th>Tipo</th>
          <th>Biotopo</th>
          <th>Temperatura</th>
          <th>pH</th>
          <th>GH</th>
          <th>Tamaño</th>
          <th>Tanque</th>
          <th>Grupo</th>
          <th>Zona</th>
          <th>Colores</th>
          <th>Temáticas</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="especie in especies" :key="especie.id">
          <td>
            <strong>{{ especie.common_name }}</strong><br />
            <small class="cientifico">{{ especie.scientific_name }}</small>
          </td>
          <td>{{ especie.kind }}</td>
          <td>{{ especie.biotope || '—' }}</td>
          <td>{{ especie.temp_min }}–{{ especie.temp_max }} °C</td>
          <td>{{ especie.ph_min }}–{{ especie.ph_max }}</td>
          <td>{{ especie.gh_min }}–{{ especie.gh_max }}</td>
          <td>{{ especie.adult_size_cm }} cm</td>
          <td>{{ especie.min_tank_liters }} L</td>
          <td>{{ especie.min_group_size }}</td>
          <td>{{ especie.swim_zone }}</td>
          <td>
            <span v-for="color in especie.colors" :key="color.id" class="chip">
              {{ color.name }}
            </span>
          </td>
          <td>{{ especie.themes.join(', ') }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

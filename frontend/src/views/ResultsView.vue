<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { store } from '../store'

const router = useRouter()
const comparar = ref([])

const seleccionados = computed(() =>
  comparar.value
    .map((id) => store.results.find((setup) => setup.id === id))
    .filter(Boolean),
)

function verDetalle(id) {
  router.push({ name: 'setup-detalle', params: { id } })
}

function nombresEspecies(setup) {
  return setup.items.map((item) => `${item.species.common_name} x${item.quantity}`).join(', ')
}

// ===========================================================================
// EJEMPLO COMENTADO: MOSTRAR UNA TABLA NUEVA EN VUE
// ===========================================================================
// Acompaña a SetupTotals del backend. La tabla nueva guarda una fila por setup
// con la suma de animales, plantas y litros calculada desde SetupSpecies y
// Species. Aquí solo se muestra.
//
// 1. Descomenta la llamada en src/api.js:
//      export const getSetupTotals = (id) => api.get(`/setups/${id}/totals/`)
//
// 2. Agrega onMounted al import de arriba:
//      import { computed, onMounted, ref } from 'vue'
//    y descomenta lo siguiente:
//
// import { getSetupTotals } from '../api'
//
// const totales = ref(null)
//
// async function cargarTotales(id) {
//   try {
//     const { data } = await getSetupTotals(id)
//     totales.value = data
//   } catch (e) {
//     totales.value = null
//   }
// }
//
// 3. Llama a cargarTotales(setup.id) al abrir el detalle de un setup.
// 4. Descomenta el bloque de tabla al final de <template>.
//
// Si no quieres una tabla nueva en la base, esta suma también se puede hacer
// en el navegador con los datos que ya llegan en store.results:
//
// const totalesLocales = computed(() => {
//   const resumen = {}
//   for (const setup of store.results) {
//     let animales = 0
//     let plantas = 0
//     for (const item of setup.items) {
//       if (item.species.kind === 'planta') plantas += item.quantity
//       else animales += item.quantity
//     }
//     resumen[setup.id] = { animales, plantas }
//   }
//   return resumen
// })
//
// Esta versión no guarda nada: solo suma lo que ya está en memoria.
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Resultados</h1>
    <p v-if="store.results.length">
      Lain generó {{ store.results.length }} propuesta(s). La primera es la mejor opción.
    </p>
  </section>

  <div v-if="!store.results.length" class="mensaje info">
    Todavía no hay resultados.
    <RouterLink to="/planificador">Vuelve al planificador</RouterLink> para generar un setup.
  </div>

  <div v-else class="grid-tarjetas">
    <article
      v-for="setup in store.results"
      :key="setup.id"
      class="tarjeta tarjeta-setup"
    >
      <div class="fila-entre">
        <span :class="['etiqueta', setup.status === 'mejor_opcion' ? 'etiqueta-verde' : '']">
          {{ setup.tag }}
        </span>
        <strong class="puntuacion">{{ Math.round(setup.score) }}%</strong>
      </div>

      <h2>{{ setup.name }}</h2>

      <p class="datos">
        {{ setup.volume_liters }} L · {{ setup.target_temp_min }}–{{ setup.target_temp_max }} °C ·
        pH {{ setup.target_ph_min }}–{{ setup.target_ph_max }}
      </p>

      <ul class="lista-especies">
        <li v-for="item in setup.items" :key="item.id">
          {{ item.species.common_name }}
          <span class="cantidad">× {{ item.quantity }}</span>
          <small>{{ item.species.swim_zone }}</small>
        </li>
      </ul>

      <p class="ayuda">Capacidad estimada: {{ setup.capacity_percentage }}%</p>
      <div class="barra">
        <div
          class="barra-relleno"
          :style="{ width: Math.min(100, setup.capacity_percentage) + '%' }"
        ></div>
      </div>

      <div class="acciones">
        <button class="boton" type="button" @click="verDetalle(setup.id)">
          Ver detalle
        </button>
      </div>
    </article>
  </div>

  <section v-if="seleccionados.length === 2" class="tarjeta bloque">
    <h2>Comparación de setups</h2>
    <table class="tabla">
      <thead>
        <tr>
          <th>Dato</th>
          <th v-for="setup in seleccionados" :key="setup.id">{{ setup.name }}</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <th>Puntuación</th>
          <td v-for="setup in seleccionados" :key="setup.id">
            {{ Math.round(setup.score) }}%
          </td>
        </tr>
        <tr>
          <th>Etiqueta</th>
          <td v-for="setup in seleccionados" :key="setup.id">{{ setup.tag }}</td>
        </tr>
        <tr>
          <th>Volumen</th>
          <td v-for="setup in seleccionados" :key="setup.id">
            {{ setup.volume_liters }} L
          </td>
        </tr>
        <tr>
          <th>Temperatura</th>
          <td v-for="setup in seleccionados" :key="setup.id">
            {{ setup.target_temp_min }}–{{ setup.target_temp_max }} °C
          </td>
        </tr>
        <tr>
          <th>pH</th>
          <td v-for="setup in seleccionados" :key="setup.id">
            {{ setup.target_ph_min }}–{{ setup.target_ph_max }}
          </td>
        </tr>
        <tr>
          <th>Capacidad</th>
          <td v-for="setup in seleccionados" :key="setup.id">
            {{ setup.capacity_percentage }}%
          </td>
        </tr>
        <tr>
          <th>Especies</th>
          <td v-for="setup in seleccionados" :key="setup.id">
            {{ nombresEspecies(setup) }}
          </td>
        </tr>
      </tbody>
    </table>
  </section>

  <!-- =====================================================================
  EJEMPLO COMENTADO: TABLA NUEVA EN VUE
  Acompaña a SetupTotals del backend. Descomentar junto con cargarTotales()
  del script. Los datos vienen ya sumados desde SetupSpecies y Species.

  <section v-if="totales" class="tabla-contenedor">
    <h2>Totales del acuario</h2>
    <table class="tabla">
      <thead>
        <tr>
          <th>Animales</th>
          <th>Plantas</th>
          <th>Litros estimados</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>{{ totales.total_animales }}</td>
          <td>{{ totales.total_plantas }}</td>
          <td>{{ totales.total_litros }} L</td>
        </tr>
      </tbody>
    </table>
  </section>

  Versión sin backend, sumando store.results con totalesLocales:

  <section class="tabla-contenedor">
    <h2>Resumen local</h2>
    <table class="tabla">
      <thead>
        <tr>
          <th>Setup</th>
          <th>Animales</th>
          <th>Plantas</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="setup in store.results" :key="setup.id">
          <td>{{ setup.name }}</td>
          <td>{{ totalesLocales[setup.id].animales }}</td>
          <td>{{ totalesLocales[setup.id].plantas }}</td>
        </tr>
      </tbody>
    </table>
  </section>
  ===================================================================== -->
</template>

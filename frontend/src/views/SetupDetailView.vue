<script setup>
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { getSetup, getSetupExpansion } from '../api'

const route = useRoute()
const setup = ref(null)
const sugerencias = ref([])
const error = ref('')
const cargando = ref(true)

onMounted(async () => {
  try {
    const [respuestaSetup, respuestaExpansion] = await Promise.all([
      getSetup(route.params.id),
      getSetupExpansion(route.params.id),
    ])
    setup.value = respuestaSetup.data
    sugerencias.value = respuestaExpansion.data.suggestions || []
  } catch (e) {
    error.value = 'No se pudo cargar el setup.'
  } finally {
    cargando.value = false
  }
})
</script>

<template>
  <p><RouterLink to="/resultados">← Volver a resultados</RouterLink></p>

  <div v-if="cargando" class="mensaje info">Cargando setup…</div>
  <div v-else-if="error" class="mensaje error">{{ error }}</div>

  <template v-else-if="setup">
    <section class="encabezado-pagina">
      <div class="fila-entre">
        <h1>{{ setup.name }}</h1>
        <span class="etiqueta" :class="setup.status === 'mejor_opcion' ? 'etiqueta-verde' : ''">
          {{ setup.tag }}
        </span>
      </div>
      <p>
        {{ setup.volume_liters }} L · {{ setup.length_cm }}×{{ setup.width_cm }}×{{ setup.height_cm }} cm
        · {{ setup.target_temp_min }}–{{ setup.target_temp_max }} °C · pH
        {{ setup.target_ph_min }}–{{ setup.target_ph_max }} · Puntuación
        {{ Math.round(setup.score) }}%
      </p>
    </section>

    <div class="grid-dos">
      <section class="tarjeta">
        <h2>Razones</h2>
        <ul class="lista-texto">
          <li v-for="(razon, indice) in setup.reasons" :key="indice">{{ razon }}</li>
        </ul>
      </section>

      <section class="tarjeta">
        <h2>Advertencias</h2>
        <ul v-if="setup.warnings.length" class="lista-texto advertencias">
          <li v-for="(aviso, indice) in setup.warnings" :key="indice">{{ aviso }}</li>
        </ul>
        <p v-else class="ayuda">Sin advertencias para este setup.</p>
      </section>
    </div>

    <section class="tarjeta bloque">
      <h2>Especies del setup</h2>
      <table class="tabla">
        <thead>
          <tr>
            <th>Especie</th>
            <th>Cantidad</th>
            <th>Rol</th>
            <th>Zona</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in setup.items" :key="item.id">
            <td>{{ item.species.common_name }}</td>
            <td>{{ item.quantity }}</td>
            <td>{{ item.role }}</td>
            <td>{{ item.species.swim_zone }}</td>
          </tr>
        </tbody>
      </table>

      <p class="ayuda">Capacidad estimada: {{ setup.capacity_percentage }}%</p>
      <div class="barra">
        <div
          class="barra-relleno"
          :style="{ width: Math.min(100, setup.capacity_percentage) + '%' }"
        ></div>
      </div>
    </section>

    <section class="tarjeta bloque">
      <h2>¿Cómo puedo ampliar este acuario?</h2>
      <p class="ayuda">
        Estas especies son compatibles con el setup y todavía caben en la capacidad restante.
      </p>

      <p v-if="!sugerencias.length" class="ayuda">
        No hay sugerencias de expansión por ahora.
      </p>

      <div v-else class="grid-tarjetas">
        <article v-for="sugerencia in sugerencias" :key="sugerencia.species.id" class="tarjeta">
          <h3>{{ sugerencia.species.common_name }}</h3>
          <p class="cientifico">{{ sugerencia.species.scientific_name }}</p>
          <p>{{ sugerencia.reason }}</p>
          <p class="ayuda">
            Grupo sugerido: {{ sugerencia.quantity }} · Afinidad: {{ sugerencia.score }}%
          </p>
        </article>
      </div>
    </section>
  </template>
</template>

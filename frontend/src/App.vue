<script setup>
import { useRouter } from 'vue-router'
import { logoutAdmin } from './api'
import { store } from './store'

// Barra de navegación simple para todas las páginas.
const router = useRouter()

async function salir() {
  try {
    await logoutAdmin()
  } catch (e) {
    // Si el token ya no era válido, igualmente se limpia la sesión local.
  }
  localStorage.removeItem('lain_token')
  localStorage.removeItem('lain_usuario')
  store.usuario = ''
  router.push('/')
}
</script>

<template>
  <header class="cabecera">
    <div class="contenedor cabecera-contenido">
      <RouterLink to="/" class="marca">Lain</RouterLink>
      <nav class="navegacion">
        <RouterLink to="/planificador">Planificador</RouterLink>
        <RouterLink to="/catalogo">Catálogo</RouterLink>
        <RouterLink to="/compatibilidad">Compatibilidad</RouterLink>
        <RouterLink to="/evaluar">Evaluar acuario</RouterLink>
        <RouterLink v-if="store.usuario" to="/admin">Admin</RouterLink>
        <RouterLink v-else to="/login">Admin</RouterLink>
        <button
          v-if="store.usuario"
          type="button"
          class="enlace-salir"
          @click="salir"
        >
          Salir ({{ store.usuario }})
        </button>
      </nav>
    </div>
  </header>

  <main class="contenedor pagina">
    <RouterView />
  </main>

</template>

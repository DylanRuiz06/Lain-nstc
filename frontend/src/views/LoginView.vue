<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getAdminMe, loginAdmin } from '../api'
import { store } from '../store'

const router = useRouter()
const route = useRoute()

const username = ref('')
const password = ref('')
const error = ref('')
const cargando = ref(false)

onMounted(async () => {
  // Si ya hay una sesión válida, no tiene sentido mostrar el login.
  if (!localStorage.getItem('lain_token')) {
    store.usuario = ''
    return
  }
  try {
    await getAdminMe()
    router.replace('/admin')
  } catch (e) {
    localStorage.removeItem('lain_token')
    localStorage.removeItem('lain_usuario')
    store.usuario = ''
  }
})

async function entrar() {
  error.value = ''
  if (!username.value.trim() || !password.value) {
    error.value = 'Completa usuario y contraseña.'
    return
  }

  cargando.value = true
  try {
    const { data } = await loginAdmin(username.value.trim(), password.value)
    localStorage.setItem('lain_token', data.token)
    localStorage.setItem('lain_usuario', data.username)
    store.usuario = data.username
    router.replace(route.query.redirect || '/admin')
  } catch (e) {
    error.value =
      e.response?.data?.error || 'No se pudo iniciar sesión. Revisa la conexión.'
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <section class="encabezado-pagina">
    <h1>Acceso al admin</h1>
    <p>Solo las cuentas de administrador pueden gestionar el catálogo.</p>
  </section>

  <div class="login-contenedor">
    <form class="tarjeta formulario" @submit.prevent="entrar">
      <div v-if="error" class="mensaje error">{{ error }}</div>

      <label>
        Usuario
        <input
          v-model="username"
          type="text"
          autocomplete="username"
          maxlength="150"
        />
      </label>
      <label class="bloque">
        Contraseña
        <input
          v-model="password"
          type="password"
          autocomplete="current-password"
        />
      </label>

      <div class="acciones">
        <button type="submit" class="boton" :disabled="cargando">
          {{ cargando ? 'Entrando…' : 'Entrar' }}
        </button>
        <RouterLink to="/" class="boton secundario">Volver al inicio</RouterLink>
      </div>
    </form>
  </div>
</template>

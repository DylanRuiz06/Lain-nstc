import { reactive } from 'vue'

// Estado compartido mínimo, sin Pinia.
export const store = reactive({
  results: [],
  prefs: null,
  usuario: localStorage.getItem('lain_usuario') || '',
})

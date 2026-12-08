import axios from 'axios'

// Todas las llamadas al backend viven en este archivo.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api',
})

// El token solo se envía a las rutas del admin; la API pública queda abierta.
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('lain_token')
  const url = config.url || ''
  const usaToken =
    url.startsWith('/admin/') ||
    url.startsWith('/auth/me/') ||
    url.startsWith('/auth/logout/')
  if (token && usaToken) config.headers.Authorization = `Token ${token}`
  return config
})

// Si el token deja de ser válido dentro del admin, se vuelve al login.
api.interceptors.response.use(
  (respuesta) => respuesta,
  (error) => {
    const url = error.config?.url || ''
    if (error.response?.status === 401 && url.startsWith('/admin/')) {
      localStorage.removeItem('lain_token')
      localStorage.removeItem('lain_usuario')
      window.location.assign('/login')
    }
    return Promise.reject(error)
  },
)

export const getSpecies = (params = {}) => api.get('/species/', { params })
export const getSpeciesDetail = (id) => api.get(`/species/${id}/`)
export const getThemes = () => api.get('/themes/')
export const getColors = () => api.get('/colors/')
export const checkCompatibility = (speciesA, speciesB) =>
  api.post('/compatibility/', { species_a: speciesA, species_b: speciesB })
export const generateSetups = (datos) => api.post('/setups/generate/', datos)
export const getSetups = () => api.get('/setups/')
export const getSetup = (id) => api.get(`/setups/${id}/`)
export const getSetupExpansion = (id) => api.get(`/setups/${id}/expansion/`)
export const evaluateAquarium = (datos) => api.post('/evaluate/', datos)
export const expandAquarium = (datos) => api.post('/expansion/', datos)

// Autenticación del admin.
export const loginAdmin = (username, password) =>
  api.post('/auth/login/', { username, password })
export const logoutAdmin = () => api.post('/auth/logout/')
export const getAdminMe = () => api.get('/auth/me/')

// CRUD del admin dentro de la web. Cada recurso comparte las mismas cuatro
// operaciones para no repetir llamadas.
function crudAdmin(recurso) {
  return {
    listar: () => api.get(`/admin/${recurso}/`),
    crear: (datos) => api.post(`/admin/${recurso}/`, datos),
    actualizar: (id, datos) => api.put(`/admin/${recurso}/${id}/`, datos),
    eliminar: (id) => api.delete(`/admin/${recurso}/${id}/`),
  }
}

export const adminEspecies = crudAdmin('species')
export const adminTematicas = crudAdmin('themes')
export const adminColores = crudAdmin('colors')
export const adminBiotopos = crudAdmin('biotopes')

// ---------------------------------------------------------------------------
// EJEMPLO COMENTADO: LLAMADA PARA UNA TABLA NUEVA
// ---------------------------------------------------------------------------
// Acompaña a SetupTotals del backend (ruta /setups/<id>/totals/).
// Descomentar junto con la vista, la ruta y la tabla de ResultsView.vue.
//
// export const getSetupTotals = (id) => api.get(`/setups/${id}/totals/`)
//
// Si la ruta empezara con /admin/, el interceptor ya le adjuntaría el token.
// Al ser pública, no necesita autenticación.

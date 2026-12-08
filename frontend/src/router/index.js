import { createRouter, createWebHistory } from 'vue-router'

import { getAdminMe } from '../api'
import { store } from '../store'
import HomeView from '../views/HomeView.vue'
import PlannerView from '../views/PlannerView.vue'
import ResultsView from '../views/ResultsView.vue'
import SetupDetailView from '../views/SetupDetailView.vue'
import CompareSpeciesView from '../views/CompareSpeciesView.vue'
import CatalogView from '../views/CatalogView.vue'
import EvaluateView from '../views/EvaluateView.vue'
import AdminView from '../views/AdminView.vue'
import LoginView from '../views/LoginView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'inicio', component: HomeView },
    { path: '/planificador', name: 'planificador', component: PlannerView },
    { path: '/resultados', name: 'resultados', component: ResultsView },
    { path: '/setups/:id', name: 'setup-detalle', component: SetupDetailView },
    { path: '/compatibilidad', name: 'compatibilidad', component: CompareSpeciesView },
    { path: '/catalogo', name: 'catalogo', component: CatalogView },
    { path: '/evaluar', name: 'evaluar', component: EvaluateView },
    { path: '/login', name: 'login', component: LoginView },
    {
      path: '/admin',
      name: 'admin',
      component: AdminView,
      meta: { requiereAdmin: true },
    },
  ],
})

// El admin solo se muestra a quien tenga un token válido de una cuenta staff.
router.beforeEach(async (to) => {
  if (!to.meta.requiereAdmin) return true

  const token = localStorage.getItem('lain_token')
  if (!token) {
    store.usuario = ''
    return { name: 'login', query: { redirect: to.fullPath } }
  }

  try {
    await getAdminMe()
    return true
  } catch (e) {
    localStorage.removeItem('lain_token')
    localStorage.removeItem('lain_usuario')
    store.usuario = ''
    return { name: 'login', query: { redirect: to.fullPath } }
  }
})

export default router

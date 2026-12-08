<script setup>
// Página de inicio: explica el proyecto y enlaza a las herramientas.
</script>

<template>
  <section class="hero">
    <h1>Planifica tu primer acuario sin perder la cabeza</h1>
    <p>
      Lain combina los parámetros del agua, el comportamiento de las especies y el
      espacio disponible para proponerte un acuario compatible. Después puedes
      revisar cómo crecer sin romper el ecosistema.
    </p>
    <div class="acciones">
      <RouterLink class="boton" to="/planificador">Crear un plan</RouterLink>
      <RouterLink class="boton secundario" to="/catalogo">Ver catálogo</RouterLink>
    </div>
  </section>

  <section class="grid-tarjetas">
    <article class="tarjeta">
      <h2>Planificador</h2>
      <p>Responde tres pasos y obtén hasta tres configuraciones ordenadas por afinidad.</p>
      <RouterLink to="/planificador">Empezar →</RouterLink>
    </article>
    <article class="tarjeta">
      <h2>Compatibilidad</h2>
      <p>Compara dos especies y revisa agua, tamaño, dieta y comportamiento.</p>
      <RouterLink to="/compatibilidad">Comparar →</RouterLink>
    </article>
    <article class="tarjeta">
      <h2>Catálogo</h2>
      <p>Explora peces, invertebrados y plantas con sus rangos de mantenimiento.</p>
      <RouterLink to="/catalogo">Explorar →</RouterLink>
    </article>
    <article class="tarjeta">
      <h2>Evaluar acuario</h2>
      <p>Ya tienes un acuario: revisa su capacidad y descubre qué especies pueden sumarse.</p>
      <RouterLink to="/evaluar">Evaluar →</RouterLink>
    </article>
  </section>
</template>

<template>
  <div class="min-h-screen bg-slate-50 flex items-center justify-center p-6 text-center font-sans">
    <div class="max-w-md w-full bg-white rounded-[2.5rem] p-10 md:p-12 shadow-xl border border-slate-100 space-y-6">
      <div class="w-16 h-16 bg-slate-100 text-slate-700 rounded-2xl flex items-center justify-center text-3xl font-black mx-auto">
        404
      </div>
      <div class="space-y-2">
        <h1 class="text-2xl md:text-3xl font-black text-slate-900">Página no encontrada</h1>
        <p class="text-sm text-slate-500 leading-relaxed">
          El enlace que buscas no existe o fue movido. Puedes volver al inicio o explorar nuestro catálogo de invitaciones.
        </p>
      </div>
      <div class="flex flex-col sm:flex-row gap-3 pt-2">
        <router-link to="/" class="btn btn-primary flex-1 rounded-xl font-bold">
          Ir al Inicio
        </router-link>
        <router-link to="/catalog" class="btn btn-outline border-slate-200 text-slate-700 flex-1 rounded-xl font-bold">
          Ver Catálogo
        </router-link>
      </div>
    </div>
  </div>
</template>

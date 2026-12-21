<template>
  <div class="text-center space-y-6">
    <div class="space-y-2">
      <div
        class="w-14 h-14 mx-auto rounded-2xl flex items-center justify-center text-2xl"
        :class="iconWrapperClass"
      >
        <span v-if="success">✓</span>
        <span v-else-if="error">!</span>
        <span v-else-if="loading" class="loading loading-spinner loading-md text-primary"></span>
        <span v-else>✉️</span>
      </div>
      <h3 class="text-2xl font-bold text-slate-800">Verificación de Cuenta</h3>
    </div>

    <div v-if="!loading && !success && !error" class="space-y-5">
      <p class="text-sm text-slate-600 leading-relaxed">
        Estás a un solo paso de activar tu cuenta. Haz clic en el botón para confirmar tu correo electrónico.
      </p>
      <button
        type="button"
        @click="verifyAccount"
        class="btn btn-primary w-full rounded-xl font-bold shadow-lg shadow-primary/20"
      >
        Confirmar mi correo electrónico
      </button>
    </div>

    <div v-if="loading" class="space-y-2 py-2">
      <p class="text-sm font-semibold text-slate-600">
        Verificando tu correo electrónico, por favor espera...
      </p>
    </div>

    <div v-if="success" class="space-y-4">
      <div class="alert alert-success text-sm font-medium rounded-xl">
        <span>¡Tu correo ha sido verificado con éxito! Redirigiendo al inicio de sesión...</span>
      </div>
      <router-link :to="{ name: 'login' }" class="btn btn-primary w-full rounded-xl font-bold">
        Ir a Iniciar Sesión
      </router-link>
    </div>

    <div v-if="error" class="space-y-4">
      <div class="alert alert-error text-sm font-medium rounded-xl">
        <span>Ocurrió un error al verificar tu correo. El enlace puede ser inválido o haber expirado.</span>
      </div>
      <router-link :to="{ name: 'login' }" class="btn btn-outline w-full rounded-xl font-bold">
        Volver a Iniciar Sesión
      </router-link>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { authService } from '@/modules/auth/services/authService';
import { useToast } from 'vue-toastification';

const route = useRoute();
const router = useRouter();
const toast = useToast();

const loading = ref(false);
const success = ref(false);
const error = ref(false);
const key = ref(null);
let redirectTimer = null;

const iconWrapperClass = computed(() => {
  if (success.value) return 'bg-emerald-50 text-emerald-600 font-black';
  if (error.value) return 'bg-rose-50 text-rose-600 font-black';
  return 'bg-primary/10 text-primary';
});

onMounted(() => {
  key.value = route.params.key || route.query.key || null;

  if (!key.value) {
    error.value = true;
    toast.error('Falta la clave de verificación en la URL.');
  }
});

onUnmounted(() => {
  if (redirectTimer) {
    clearTimeout(redirectTimer);
  }
});

// Confirmación explícita para evitar que escáneres/prefetch de correo consuman el token automáticamente
const verifyAccount = async () => {
  if (!key.value) {
    error.value = true;
    toast.error('Falta la clave de verificación en la URL.');
    return;
  }

  loading.value = true;
  error.value = false;

  try {
    await authService.verifyEmail(key.value);
    success.value = true;
    toast.success('Correo verificado exitosamente.');

    redirectTimer = setTimeout(() => {
      router.push({ name: 'login' });
    }, 3000);
  } catch (err) {
    error.value = true;
    toast.error('El enlace es inválido o ya fue utilizado.');
  } finally {
    loading.value = false;
  }
};
</script>

<template>
  <div class="envelope-wrapper-container relative w-full min-h-screen overflow-hidden bg-slate-900">
    <!-- El Sobre Seleccionado Dinámicamente -->
    <component 
      v-if="currentEnvelopeComponent"
      :is="currentEnvelopeComponent"
      @opened="handleEnvelopeOpened"
    >
      <!-- Pasamos el slot hacia el componente de sobre (el contenido real) -->
      <slot></slot>
    </component>
    
    <!-- Flujo si no hay sobre 3D -->
    <div v-else class="w-full h-full relative" @click="handleGlobalFirstTouch">
      <!-- Overlay de Precarga de Video / Primer Toque si no hay sobre 3D -->
      <transition name="fade">
        <div 
          v-if="showDirectMediaPrompt" 
          class="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex flex-col items-center justify-center p-6 text-center text-white"
        >
          <div class="max-w-xs space-y-4 animate-fade-in">
            <!-- Spinner si el video aún se está bufferizando -->
            <div v-if="!lifecycle.isVideoReady.value" class="flex flex-col items-center gap-3">
              <span class="w-10 h-10 border-2 border-amber-400 border-t-transparent rounded-full animate-spin"></span>
              <p class="text-xs font-mono uppercase tracking-widest text-slate-300">Cargando video de portada...</p>
            </div>
            <!-- Botón listo una vez precargado el medio -->
            <div v-else class="flex flex-col items-center gap-3">
              <button 
                type="button" 
                @click.stop="handleDirectStart" 
                class="bg-gradient-to-r from-amber-400 to-amber-600 hover:from-amber-500 hover:to-amber-700 text-slate-950 font-black px-6 py-3 rounded-full text-xs uppercase tracking-widest shadow-xl shadow-amber-500/20 active:scale-95 transition-all flex items-center gap-2"
              >
                <span>✨</span>
                <span>Ingresar a la Invitación</span>
              </button>
              <p class="text-[10px] text-slate-400">Toca para activar música y video</p>
            </div>
          </div>
        </div>
      </transition>

      <slot></slot>
    </div>
  </div>
</template>

<script setup>
import { shallowRef, watch, defineProps, defineAsyncComponent, computed, ref } from 'vue';
import { useInvitationLifecycle } from '../composables/useInvitationLifecycle';

const props = defineProps({
  type: {
    type: [String, Number],
    default: null
  }
});

const lifecycle = useInvitationLifecycle();
const currentEnvelopeComponent = shallowRef(null);
const isOpened = shallowRef(false);
const directPromptDismissed = ref(false);

const showDirectMediaPrompt = computed(() => {
  // Solo se muestra si NO hay sobre 3D, requiere video, y aún no se ha dado el primer toque
  return (
    !currentEnvelopeComponent.value &&
    lifecycle.isVideoCover.value &&
    !lifecycle.hasFirstTouch.value &&
    !directPromptDismissed.value
  );
});

const handleDirectStart = () => {
  directPromptDismissed.value = true;
  lifecycle.triggerFirstTouch();
};

const handleGlobalFirstTouch = () => {
  if (!lifecycle.hasFirstTouch.value && lifecycle.isVideoReady.value) {
    directPromptDismissed.value = true;
    lifecycle.triggerFirstTouch();
  }
};

const loadEnvelope = (typeStr) => {
  if (!typeStr) {
    currentEnvelopeComponent.value = null;
    return;
  }
  
  // Normalizar
  const normalizedType = String(typeStr).toLowerCase();
  
  if (normalizedType === '1' || normalizedType === 'classic') {
    currentEnvelopeComponent.value = defineAsyncComponent(() => import('./envelopes/ClassicEnvelope.vue'));
  } else if (normalizedType === '2' || normalizedType === 'gatefold') {
    currentEnvelopeComponent.value = defineAsyncComponent(() => import('./envelopes/GatefoldEnvelope.vue'));
  } else if (normalizedType === '3' || normalizedType === 'origami') {
    currentEnvelopeComponent.value = defineAsyncComponent(() => import('./envelopes/OrigamiEnvelope.vue'));
  } else if (normalizedType === '4' || normalizedType === 'cyber') {
    currentEnvelopeComponent.value = defineAsyncComponent(() => import('./envelopes/CyberEnvelope.vue'));
  } else if (normalizedType === '5' || normalizedType === 'curtain') {
    currentEnvelopeComponent.value = defineAsyncComponent(() => import('./envelopes/CurtainEnvelope.vue'));
  } else {
    currentEnvelopeComponent.value = null; // fallback
  }
};

watch(() => props.type, (newType) => {
  loadEnvelope(newType);
}, { immediate: true });

const handleEnvelopeOpened = () => {
  isOpened.value = true;
};
</script>

<style scoped>
.envelope-wrapper-container {
  /* Asegura que el sobre ocupe todo antes de abrirse */
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.5s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>

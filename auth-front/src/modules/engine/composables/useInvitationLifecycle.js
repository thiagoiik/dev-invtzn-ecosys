import { ref } from 'vue';

// Estado singleton compartido para sincronizar el ciclo de vida de la invitación
const isVideoCover = ref(false);
const isVideoReady = ref(true);
const videoHasAudio = ref(false);
const isEnvelopeOpened = ref(false);
const hasFirstTouch = ref(false);
const audioTrigger = ref(0);
const videoTrigger = ref(0);

let safetyTimer = null;
const audioTouchHandlers = new Set();

export function useInvitationLifecycle() {
  /**
   * Configura si la invitación requiere precarga de video.
   * Si requiere video, se bloquea la apertura hasta que el video emita loadeddata/canplay.
   * Se añade un timeout de resiliencia (4500ms) por si la red es lenta o falla la carga.
   */
  const setRequiresVideo = (required = true) => {
    if (safetyTimer) {
      clearTimeout(safetyTimer);
      safetyTimer = null;
    }

    isVideoCover.value = !!required;

    if (required) {
      isVideoReady.value = false;
      // Timeout de resiliencia: jamás dejar al usuario congelado si el enlace del video falla
      safetyTimer = setTimeout(() => {
        if (!isVideoReady.value) {
          console.warn('[InvitationLifecycle] Video load timeout (4.5s) reached. Unlocking envelope with poster fallback.');
          isVideoReady.value = true;
        }
      }, 4500);
    } else {
      isVideoReady.value = true;
    }
  };

  /**
   * Define si el video de portada debe reproducir su propio audio original.
   */
  const setVideoHasAudio = (hasAudio = false) => {
    videoHasAudio.value = !!hasAudio;
  };

  /**
   * Notifica que el video ya tiene buffer y puede reproducirse fluidamente.
   */
  const notifyVideoReady = () => {
    if (safetyTimer) {
      clearTimeout(safetyTimer);
      safetyTimer = null;
    }
    isVideoReady.value = true;
  };

  /**
   * Registra un callback que se ejecutará de forma síncrona dentro del gesto de toque del sobre.
   * Crítico en iOS Safari y WebViews (WhatsApp/Instagram) para desbloquear audio sin perder user activation.
   */
  const registerAudioTouchHandler = (handler) => {
    if (typeof handler !== 'function') return () => {};
    audioTouchHandlers.add(handler);
    return () => {
      audioTouchHandlers.delete(handler);
    };
  };

  /**
   * Dispara el primer toque capturado por el usuario (en el sobre o botón de entrada).
   * Desbloquea las políticas de autoplay de audio/video de iOS y Android.
   * Si el video tiene audio propio, prioriza el audio del video para no mezclar dos sonidos a la vez.
   */
  const triggerFirstTouch = () => {
    hasFirstTouch.value = true;
    videoTrigger.value++;
    
    // Si el video tiene audio propio, no encimamos la música de fondo al inicio
    if (!videoHasAudio.value) {
      audioTrigger.value++;
      audioTouchHandlers.forEach((handler) => {
        try {
          handler();
        } catch (err) {
          console.warn('[InvitationLifecycle] Audio touch handler error:', err);
        }
      });
    }
  };

  /**
   * Notifica que la animación del sobre ha concluido su apertura.
   */
  const notifyEnvelopeOpened = () => {
    isEnvelopeOpened.value = true;
  };

  /**
   * Reinicia estados (útil para el editor / StudioView al alternar configuraciones).
   */
  const reset = () => {
    if (safetyTimer) {
      clearTimeout(safetyTimer);
      safetyTimer = null;
    }
    isVideoCover.value = false;
    isVideoReady.value = true;
    videoHasAudio.value = false;
    isEnvelopeOpened.value = false;
    hasFirstTouch.value = false;
    audioTrigger.value = 0;
    videoTrigger.value = 0;
  };

  return {
    isVideoCover,
    isVideoReady,
    videoHasAudio,
    isEnvelopeOpened,
    hasFirstTouch,
    audioTrigger,
    videoTrigger,
    setRequiresVideo,
    setVideoHasAudio,
    notifyVideoReady,
    registerAudioTouchHandler,
    triggerFirstTouch,
    notifyEnvelopeOpened,
    reset
  };
}

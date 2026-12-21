<template>
  <div class="fixed bottom-8 left-8 z-50">
    <!-- Main Player Card -->
    <div 
      class="bg-white/90 backdrop-blur-md rounded-2xl p-3 shadow-2xl shadow-slate-900/10 border border-slate-200/50 flex items-center gap-3 transition-all duration-500 hover:scale-105 active:scale-95"
      :class="{ 'pr-5': isPlaying }"
    >
      <!-- Circular CD / Artwork Disc -->
      <button 
        @click="togglePlay"
        class="w-12 h-12 rounded-full bg-slate-950 flex items-center justify-center text-white relative overflow-hidden shadow-lg group"
      >
        <!-- Rotation animation disk -->
        <div 
          class="absolute inset-1 rounded-full border border-white/20 flex items-center justify-center"
          :class="{ 'animate-spin-slow': isPlaying }"
          style="animation-duration: 6s;"
        >
          <span class="text-sm">🎵</span>
        </div>
        
        <!-- Center play/pause overlay on hover -->
        <div class="absolute inset-0 bg-black/60 opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity duration-300">
          <span class="text-xs font-black">{{ isPlaying ? '⏸' : '▶' }}</span>
        </div>
      </button>

      <!-- Music Waveform / Playing Details -->
      <div class="flex flex-col select-none cursor-pointer" @click="togglePlay">
        <span class="text-[10px] font-black text-slate-800 uppercase tracking-widest leading-none">Música de fondo</span>
        <span class="text-[8px] font-bold text-slate-400 mt-1 uppercase tracking-widest">
          {{ isPlaying ? 'Reproduciendo' : 'Silencio' }}
        </span>
        
        <!-- Live Soundwaves indicator -->
        <div v-if="isPlaying" class="flex gap-0.5 items-end h-3 mt-1">
          <span v-for="i in 5" :key="i" 
            class="w-0.5 bg-primary rounded-full animate-soundwave"
            :style="{ 
              height: `${Math.random() * 100}%`,
              animationDelay: `${i * 0.15}s`
            }">
          </span>
        </div>
      </div>
    </div>

    <!-- Hidden HTML5 Audio Element -->
    <audio 
      ref="audioRef" 
      :src="resolvedAudioUrl"
      preload="auto"
      @loadedmetadata="onLoadedMetadata"
      @canplay="onCanPlay"
      @timeupdate="onTimeUpdate"
      @ended="onEnded"
      @pause="isPlaying = false"
    ></audio>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue';
import { useInvitationLifecycle } from '../composables/useInvitationLifecycle';

const DEFAULT_FALLBACK_AUDIO = 'https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3';

const props = defineProps({
  config: {
    type: Object,
    default: () => ({})
  }
});

const lifecycle = useInvitationLifecycle();
const isPlaying = ref(false);
const isStarting = ref(false);
const hasStartedOnce = ref(false);
const pendingSeek = ref(null);
const audioRef = ref(null);

let unregisterAudioTouchHandler = null;

const resolvedAudioUrl = computed(() => {
  return props.config?.audioUrl || DEFAULT_FALLBACK_AUDIO;
});

const getNormalizedBounds = () => {
  const el = audioRef.value;
  const duration = (el && Number.isFinite(el.duration) && el.duration > 0)
    ? el.duration
    : (Number.isFinite(Number(props.config?.audioDuration)) && Number(props.config.audioDuration) > 0
      ? Number(props.config.audioDuration)
      : null);

  let start = Number(props.config?.audioStartOffset);
  if (!Number.isFinite(start) || start < 0) {
    start = 0;
  }

  const rawEnd = props.config?.audioEndOffset;
  let end = (rawEnd !== null && rawEnd !== undefined && rawEnd !== '') ? Number(rawEnd) : null;
  if (end !== null && (!Number.isFinite(end) || end <= start)) {
    end = null;
  }

  if (duration !== null) {
    if (start >= duration) start = 0;
    if (end !== null && end > duration) end = duration;
    if (end !== null && end <= start) end = null;
  }

  return { start, end };
};

const applyPendingSeekIfReady = () => {
  const el = audioRef.value;
  if (!el || pendingSeek.value === null) return;
  if (el.readyState < 1) return;

  const { start } = getNormalizedBounds();
  const target = Number.isFinite(pendingSeek.value) ? Math.max(0, start) : 0;
  pendingSeek.value = null;

  try {
    if (Math.abs(el.currentTime - target) > 0.25) {
      el.currentTime = target;
    }
  } catch (err) {
    console.warn('[AudioPlayer] Failed applying pending start offset:', err);
  }
};

const startPlayback = ({ forceStart = false } = {}) => {
  const el = audioRef.value;
  if (!el) return;
  if (isPlaying.value || isStarting.value) return;

  const { start, end } = getNormalizedBounds();
  const shouldSeekToStart =
    forceStart ||
    !hasStartedOnce.value ||
    el.currentTime < start ||
    (end !== null && el.currentTime >= end);

  if (shouldSeekToStart) {
    if (el.readyState >= 1) {
      try {
        el.currentTime = start;
      } catch (err) {
        if (start > 0) pendingSeek.value = start;
      }
    } else if (start > 0) {
      // En iOS Safari / red lenta sin metadata aún: guardamos el salto y llamamos play()
      // de inmediato dentro del gesto síncrono para desbloquear el autoplay.
      pendingSeek.value = start;
    }
  }

  isStarting.value = true;
  const playPromise = el.play();
  if (playPromise && typeof playPromise.then === 'function') {
    playPromise
      .then(() => {
        isStarting.value = false;
        isPlaying.value = true;
        hasStartedOnce.value = true;
        applyPendingSeekIfReady();
      })
      .catch(err => {
        isStarting.value = false;
        isPlaying.value = false;
        console.warn('Autoplay audio blocked or pending user interaction:', err);
      });
  } else {
    isStarting.value = false;
    isPlaying.value = true;
    hasStartedOnce.value = true;
    applyPendingSeekIfReady();
  }
};

const onLoadedMetadata = () => {
  applyPendingSeekIfReady();
};

const onCanPlay = () => {
  applyPendingSeekIfReady();
};

const onTimeUpdate = () => {
  const el = audioRef.value;
  if (!el) return;

  if (pendingSeek.value !== null && el.readyState >= 1) {
    applyPendingSeekIfReady();
    return;
  }

  if (!isPlaying.value) return;
  const { start, end } = getNormalizedBounds();
  if (end !== null && el.currentTime >= end) {
    try {
      el.currentTime = start;
    } catch {
      // ignore
    }
  }
};

const onEnded = () => {
  const el = audioRef.value;
  if (!el) return;
  const { start } = getNormalizedBounds();
  try {
    el.currentTime = start;
  } catch {
    // ignore
  }
  const playPromise = el.play();
  if (playPromise && typeof playPromise.then === 'function') {
    playPromise
      .then(() => {
        isPlaying.value = true;
      })
      .catch(() => {
        isPlaying.value = false;
      });
  }
};

// Respaldo reactivo por si audioTrigger se incrementa directamente fuera del handler síncrono
watch(() => lifecycle.audioTrigger.value, (val) => {
  if (val > 0 && !isPlaying.value && !isStarting.value) {
    startPlayback({ forceStart: !hasStartedOnce.value });
  }
});

const togglePlay = () => {
  if (!audioRef.value) return;
  
  if (isPlaying.value) {
    audioRef.value.pause();
    isPlaying.value = false;
  } else {
    startPlayback();
  }
};

// Reiniciar estado interno si cambia la pista de audio en el Studio
watch(resolvedAudioUrl, () => {
  if (audioRef.value) {
    try {
      audioRef.value.pause();
    } catch {
      // ignore
    }
  }
  isPlaying.value = false;
  isStarting.value = false;
  hasStartedOnce.value = false;
  pendingSeek.value = null;
});

// Seek en tiempo real cuando el usuario ajusta el inicio en el builder
watch(() => props.config?.audioStartOffset, (newOffset) => {
  const el = audioRef.value;
  if (!el) return;
  const safeOffset = Number.isFinite(Number(newOffset)) && Number(newOffset) >= 0 ? Number(newOffset) : 0;
  if (el.readyState >= 1) {
    try {
      el.currentTime = safeOffset;
    } catch {
      // ignore
    }
  } else if (safeOffset > 0) {
    pendingSeek.value = safeOffset;
  }
});

onMounted(() => {
  unregisterAudioTouchHandler = lifecycle.registerAudioTouchHandler(() => {
    startPlayback({ forceStart: true });
  });
});

onBeforeUnmount(() => {
  if (unregisterAudioTouchHandler) {
    unregisterAudioTouchHandler();
    unregisterAudioTouchHandler = null;
  }
  if (audioRef.value) {
    audioRef.value.pause();
  }
});
</script>

<style scoped>
.animate-spin-slow {
  animation: spin infinite linear;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.animate-soundwave {
  animation: soundwave 1s ease-in-out infinite alternate;
}

@keyframes soundwave {
  0% { height: 10%; }
  100% { height: 100%; }
}
</style>

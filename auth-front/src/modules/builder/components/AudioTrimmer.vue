<template>
  <div
    class="rounded-2xl border border-slate-700/80 bg-slate-900/90 p-4 space-y-4 select-none"
    :class="{ 'opacity-50 pointer-events-none': disabled }"
  >
    <!-- Encabezado y duración del fragmento -->
    <div class="flex flex-wrap items-center justify-between gap-2">
      <div>
        <h4 class="text-xs font-extrabold uppercase tracking-wider text-slate-200 flex items-center gap-1.5">
          <span>✂️</span>
          <span>Recorte y Punto de Inicio</span>
        </h4>
        <p class="text-[11px] text-slate-400 mt-0.5">
          Elige el segundo exacto en el que arrancará la canción al abrir el sobre.
        </p>
      </div>
      <span
        class="px-2.5 py-1 rounded-full text-[11px] font-mono font-bold bg-amber-400/15 text-amber-300 border border-amber-400/30"
        data-testid="segment-duration-badge"
      >
        {{ isFullTrack ? `Completa (${formatAudioTime(effectiveDuration)})` : `Tramo: ${formatAudioTime(segmentLength)}` }}
      </span>
    </div>

    <!-- Área interactiva de forma de onda / línea de tiempo -->
    <div class="space-y-2">
      <div
        ref="trackRef"
        class="relative h-20 w-full rounded-xl bg-slate-950 border border-slate-800 overflow-hidden touch-none cursor-pointer"
        data-testid="waveform-track"
        @pointerdown="onTrackPointerDown"
      >
        <!-- Barras de forma de onda -->
        <div class="absolute inset-0 flex items-center justify-between gap-[2px] px-2 pointer-events-none">
          <div
            v-for="(bar, idx) in displayPeaks"
            :key="idx"
            class="flex-1 rounded-full transition-colors duration-100"
            :class="isBarSelected(idx) ? 'bg-amber-400' : 'bg-slate-700/60'"
            :style="{ height: `${Math.max(12, Math.round(bar * 82))}%` }"
          ></div>
        </div>

        <!-- Zonas oscurecidas fuera del recorte -->
        <div
          class="absolute inset-y-0 left-0 bg-slate-950/70 pointer-events-none"
          :style="{ width: `${startPercent}%` }"
        ></div>
        <div
          class="absolute inset-y-0 right-0 bg-slate-950/70 pointer-events-none"
          :style="{ width: `${100 - endPercent}%` }"
        ></div>

        <!-- Marco resaltado del tramo activo -->
        <div
          class="absolute inset-y-0 border-y-2 border-amber-400/80 bg-amber-400/10 pointer-events-none"
          :style="{ left: `${startPercent}%`, width: `${Math.max(0, endPercent - startPercent)}%` }"
        ></div>

        <!-- Cabezal de reproducción en vivo -->
        <div
          v-if="isPreviewPlaying && effectiveDuration > 0"
          class="absolute inset-y-0 w-0.5 bg-white shadow-[0_0_8px_rgba(255,255,255,0.9)] pointer-events-none z-20"
          :style="{ left: `${playheadPercent}%` }"
        ></div>

        <!-- Manija izquierda (Inicio) -->
        <button
          type="button"
          class="absolute inset-y-0 z-30 w-6 -ml-3 flex items-center justify-center cursor-ew-resize group focus:outline-none"
          :style="{ left: `${startPercent}%` }"
          aria-label="Mover segundo de inicio"
          data-testid="handle-start"
          @pointerdown.stop="startDrag('start', $event)"
        >
          <span class="w-3 h-12 rounded-full bg-amber-400 border-2 border-slate-950 shadow-lg group-hover:scale-110 transition-transform flex items-center justify-center">
            <span class="w-0.5 h-5 bg-slate-950/70 rounded-full"></span>
          </span>
        </button>

        <!-- Manija derecha (Fin) -->
        <button
          type="button"
          class="absolute inset-y-0 z-30 w-6 -ml-3 flex items-center justify-center cursor-ew-resize group focus:outline-none"
          :style="{ left: `${endPercent}%` }"
          aria-label="Mover segundo final"
          data-testid="handle-end"
          @pointerdown.stop="startDrag('end', $event)"
        >
          <span class="w-3 h-12 rounded-full bg-indigo-400 border-2 border-slate-950 shadow-lg group-hover:scale-110 transition-transform flex items-center justify-center">
            <span class="w-0.5 h-5 bg-slate-950/70 rounded-full"></span>
          </span>
        </button>

        <!-- Indicador de análisis de onda -->
        <div
          v-if="isDecodingWaveform"
          class="absolute inset-0 bg-slate-950/70 flex items-center justify-center gap-2 text-[11px] text-slate-300 z-40"
        >
          <span class="loading loading-spinner loading-xs text-amber-400"></span>
          <span>Analizando forma de onda...</span>
        </div>
      </div>

      <!-- Regla de tiempos inferior -->
      <div class="flex justify-between text-[10px] font-mono text-slate-400 px-1">
        <span>0:00</span>
        <span v-if="waveformFallback" class="text-slate-500">Vista de línea de tiempo</span>
        <span>{{ formatAudioTime(effectiveDuration) }}</span>
      </div>
    </div>

    <!-- Controles finos -1s / +1s para móvil y escritorio -->
    <div class="grid grid-cols-2 gap-3">
      <!-- Inicio -->
      <div class="rounded-xl bg-slate-950/80 border border-slate-800 p-2.5 space-y-1.5">
        <span class="text-[10px] font-bold uppercase tracking-wider text-amber-400 block">Inicio</span>
        <div class="flex items-center justify-between gap-1">
          <button
            type="button"
            class="btn btn-xs bg-slate-800 hover:bg-slate-700 border-slate-700 text-slate-200 px-2"
            data-testid="start-minus-btn"
            :disabled="effectiveStart <= 0"
            @click="nudgeStart(-1)"
          >
            -1s
          </button>
          <span class="font-mono text-sm font-black text-white" data-testid="start-time-label">
            {{ formatAudioTime(effectiveStart) }}
          </span>
          <button
            type="button"
            class="btn btn-xs bg-slate-800 hover:bg-slate-700 border-slate-700 text-slate-200 px-2"
            data-testid="start-plus-btn"
            :disabled="effectiveStart + 1 > maxStartAllowed"
            @click="nudgeStart(1)"
          >
            +1s
          </button>
        </div>
      </div>

      <!-- Fin -->
      <div class="rounded-xl bg-slate-950/80 border border-slate-800 p-2.5 space-y-1.5">
        <span class="text-[10px] font-bold uppercase tracking-wider text-indigo-400 block">Fin</span>
        <div class="flex items-center justify-between gap-1">
          <button
            type="button"
            class="btn btn-xs bg-slate-800 hover:bg-slate-700 border-slate-700 text-slate-200 px-2"
            data-testid="end-minus-btn"
            :disabled="effectiveEnd - 1 < minEndAllowed"
            @click="nudgeEnd(-1)"
          >
            -1s
          </button>
          <span class="font-mono text-sm font-black text-white" data-testid="end-time-label">
            {{ formatAudioTime(effectiveEnd) }}
          </span>
          <button
            type="button"
            class="btn btn-xs bg-slate-800 hover:bg-slate-700 border-slate-700 text-slate-200 px-2"
            data-testid="end-plus-btn"
            :disabled="endOffset === null || effectiveEnd >= effectiveDuration"
            @click="nudgeEnd(1)"
          >
            +1s
          </button>
        </div>
      </div>
    </div>

    <!-- Barra de acciones de pre-escucha -->
    <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
      <button
        type="button"
        class="btn btn-sm bg-amber-400 hover:bg-amber-500 text-slate-950 border-none font-black rounded-xl flex items-center gap-2"
        data-testid="preview-trim-btn"
        :disabled="!audioUrl"
        @click="togglePreview"
      >
        <span>{{ isPreviewPlaying ? '⏸' : '▶' }}</span>
        <span>{{ isPreviewPlaying ? 'Pausar tramo' : 'Pre-escuchar tramo' }}</span>
      </button>

      <button
        type="button"
        class="btn btn-xs btn-ghost text-slate-400 hover:text-white"
        data-testid="reset-trim-btn"
        :disabled="isFullTrack"
        @click="resetTrim"
      >
        ↺ Usar completa
      </button>
    </div>

    <!-- Audio oculto dedicado a la pre-escucha del recorte -->
    <audio
      ref="previewAudioRef"
      :src="audioUrl"
      preload="metadata"
      @loadedmetadata="onLoadedMetadata"
      @timeupdate="onPreviewTimeUpdate"
      @ended="onPreviewEnded"
      @pause="isPreviewPlaying = false"
    ></audio>
  </div>
</template>

<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue';
import { formatAudioTime } from '../utils/mediaUrl';

const BAR_COUNT = 64;

const props = defineProps({
  audioUrl: {
    type: String,
    default: ''
  },
  localFile: {
    type: Object,
    default: null
  },
  startOffset: {
    type: Number,
    default: 0
  },
  endOffset: {
    type: Number,
    default: null
  },
  duration: {
    type: Number,
    default: 0
  },
  minSegmentSeconds: {
    type: Number,
    default: 5
  },
  disabled: {
    type: Boolean,
    default: false
  }
});

const emit = defineEmits(['update:startOffset', 'update:endOffset', 'update:duration', 'change']);

const trackRef = ref(null);
const previewAudioRef = ref(null);
const detectedDuration = ref(props.duration || 0);
const peaks = ref([]);
const isDecodingWaveform = ref(false);
const waveformFallback = ref(false);
const isPreviewPlaying = ref(false);
const currentPreviewTime = ref(0);
const draggingHandle = ref(null);

let activeAudioCtx = null;

// Patrón determinista suave en caso de fallback (sin CORS o entorno sin AudioContext)
const fallbackPeaks = Array.from({ length: BAR_COUNT }, (_, i) => {
  const wave = Math.abs(Math.sin((i + 1) * 0.45) * 0.65 + Math.cos(i * 0.9) * 0.25);
  return Math.max(0.18, Math.min(0.95, wave));
});

const displayPeaks = computed(() => (peaks.value.length === BAR_COUNT ? peaks.value : fallbackPeaks));

const effectiveDuration = computed(() => {
  const d = detectedDuration.value || props.duration || 0;
  if (d > 0 && Number.isFinite(d)) return d;
  // Si aún no llega metadata, dar un rango mínimo razonable basado en los offsets guardados
  return Math.max(180, (props.endOffset || 0) + 10, (props.startOffset || 0) + 30);
});

const effectiveMinGap = computed(() => {
  return Math.min(props.minSegmentSeconds, Math.max(1, effectiveDuration.value * 0.25));
});

const effectiveEnd = computed(() => {
  if (props.endOffset !== null && props.endOffset !== undefined && Number.isFinite(props.endOffset)) {
    return Math.min(effectiveDuration.value, Math.max(effectiveMinGap.value, props.endOffset));
  }
  return effectiveDuration.value;
});

const effectiveStart = computed(() => {
  const raw = Number.isFinite(props.startOffset) ? props.startOffset : 0;
  return Math.max(0, Math.min(raw, Math.max(0, effectiveEnd.value - effectiveMinGap.value)));
});

const maxStartAllowed = computed(() => Math.max(0, effectiveEnd.value - effectiveMinGap.value));
const minEndAllowed = computed(() => Math.min(effectiveDuration.value, effectiveStart.value + effectiveMinGap.value));

const startPercent = computed(() => {
  if (effectiveDuration.value <= 0) return 0;
  return Math.max(0, Math.min(100, (effectiveStart.value / effectiveDuration.value) * 100));
});

const endPercent = computed(() => {
  if (effectiveDuration.value <= 0) return 100;
  return Math.max(startPercent.value, Math.min(100, (effectiveEnd.value / effectiveDuration.value) * 100));
});

const playheadPercent = computed(() => {
  if (effectiveDuration.value <= 0) return startPercent.value;
  return Math.max(0, Math.min(100, (currentPreviewTime.value / effectiveDuration.value) * 100));
});

const segmentLength = computed(() => Math.max(0, effectiveEnd.value - effectiveStart.value));

const isFullTrack = computed(() => {
  const atStart = effectiveStart.value <= 0.1;
  const atEnd = props.endOffset === null || props.endOffset === undefined || Math.abs(effectiveEnd.value - effectiveDuration.value) <= 0.5;
  return atStart && atEnd;
});

const isBarSelected = (index) => {
  const pct = ((index + 0.5) / BAR_COUNT) * 100;
  return pct >= startPercent.value && pct <= endPercent.value;
};

const roundSec = (val) => Math.round(val * 10) / 10;

const emitBounds = (newStart, newEnd) => {
  const cleanStart = roundSec(Math.max(0, Math.min(newStart, Math.max(0, effectiveDuration.value - effectiveMinGap.value))));
  let cleanEnd = newEnd;

  if (cleanEnd !== null && cleanEnd !== undefined) {
    const clampedEnd = Math.min(effectiveDuration.value, Math.max(cleanStart + effectiveMinGap.value, cleanEnd));
    // Si el usuario llegó prácticamente al final natural, guardamos null (= hasta el final)
    cleanEnd = (effectiveDuration.value - clampedEnd <= 0.5) ? null : roundSec(clampedEnd);
  } else {
    cleanEnd = null;
  }

  emit('update:startOffset', cleanStart);
  emit('update:endOffset', cleanEnd);
  emit('change', {
    startOffset: cleanStart,
    endOffset: cleanEnd,
    duration: roundSec(detectedDuration.value || props.duration || 0)
  });

  // Si está en pre-escucha, ajustar el cabezal si quedó fuera del nuevo tramo
  if (isPreviewPlaying.value && previewAudioRef.value) {
    const targetEnd = cleanEnd ?? effectiveDuration.value;
    if (previewAudioRef.value.currentTime < cleanStart || previewAudioRef.value.currentTime >= targetEnd) {
      previewAudioRef.value.currentTime = cleanStart;
      currentPreviewTime.value = cleanStart;
    }
  }
};

const nudgeStart = (delta) => {
  const next = Math.max(0, Math.min(maxStartAllowed.value, effectiveStart.value + delta));
  emitBounds(next, props.endOffset);
};

const nudgeEnd = (delta) => {
  const baseEnd = props.endOffset ?? effectiveDuration.value;
  const next = Math.max(minEndAllowed.value, Math.min(effectiveDuration.value, baseEnd + delta));
  emitBounds(effectiveStart.value, next);
};

const resetTrim = () => {
  emitBounds(0, null);
};

const clientXToSeconds = (clientX) => {
  if (!trackRef.value || effectiveDuration.value <= 0) return 0;
  const rect = trackRef.value.getBoundingClientRect();
  if (!rect.width) return 0;
  const ratio = Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
  return ratio * effectiveDuration.value;
};

const onPointerMove = (event) => {
  if (!draggingHandle.value) return;
  const sec = clientXToSeconds(event.clientX);

  if (draggingHandle.value === 'start') {
    const clamped = Math.max(0, Math.min(maxStartAllowed.value, sec));
    emitBounds(clamped, props.endOffset);
  } else if (draggingHandle.value === 'end') {
    const clamped = Math.max(minEndAllowed.value, Math.min(effectiveDuration.value, sec));
    emitBounds(effectiveStart.value, clamped);
  }
};

const stopDrag = () => {
  draggingHandle.value = null;
  window.removeEventListener('pointermove', onPointerMove);
  window.removeEventListener('pointerup', stopDrag);
  window.removeEventListener('pointercancel', stopDrag);
};

const startDrag = (handle, event) => {
  if (props.disabled) return;
  draggingHandle.value = handle;
  window.addEventListener('pointermove', onPointerMove);
  window.addEventListener('pointerup', stopDrag);
  window.addEventListener('pointercancel', stopDrag);
  if (event?.clientX !== undefined) {
    onPointerMove(event);
  }
};

const onTrackPointerDown = (event) => {
  if (props.disabled) return;
  const sec = clientXToSeconds(event.clientX);
  // Si toca dentro del tramo seleccionado mientras reproduce, salta ahí; si no, mueve la manija más cercana
  if (isPreviewPlaying.value && previewAudioRef.value && sec >= effectiveStart.value && sec <= effectiveEnd.value) {
    previewAudioRef.value.currentTime = sec;
    currentPreviewTime.value = sec;
    return;
  }

  const distToStart = Math.abs(sec - effectiveStart.value);
  const distToEnd = Math.abs(sec - effectiveEnd.value);
  startDrag(distToStart <= distToEnd ? 'start' : 'end', event);
};

const extractPeaks = (audioBuffer) => {
  const channelData = audioBuffer.getChannelData(0);
  const blockSize = Math.max(1, Math.floor(channelData.length / BAR_COUNT));
  const rawPeaks = [];

  for (let i = 0; i < BAR_COUNT; i++) {
    const start = i * blockSize;
    let maxVal = 0;
    const step = Math.max(1, Math.floor(blockSize / 200));
    for (let j = 0; j < blockSize && start + j < channelData.length; j += step) {
      const v = Math.abs(channelData[start + j]);
      if (v > maxVal) maxVal = v;
    }
    rawPeaks.push(maxVal);
  }

  const maxPeak = Math.max(...rawPeaks, 0.01);
  return rawPeaks.map(v => Math.max(0.1, v / maxPeak));
};

const closeAudioContext = () => {
  if (activeAudioCtx) {
    try {
      activeAudioCtx.close();
    } catch {
      // ignore
    }
    activeAudioCtx = null;
  }
};

const loadWaveform = async () => {
  peaks.value = [];
  waveformFallback.value = false;

  if (!props.audioUrl && !props.localFile) return;

  const AudioCtx = typeof window !== 'undefined' ? (window.AudioContext || window.webkitAudioContext) : null;
  if (!AudioCtx) {
    waveformFallback.value = true;
    return;
  }

  isDecodingWaveform.value = true;
  closeAudioContext();

  try {
    let arrayBuffer = null;

    if (props.localFile && typeof props.localFile.arrayBuffer === 'function') {
      arrayBuffer = await props.localFile.arrayBuffer();
    } else if (props.audioUrl && typeof fetch === 'function') {
      const response = await fetch(props.audioUrl, { mode: 'cors' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      arrayBuffer = await response.arrayBuffer();
    }

    if (!arrayBuffer) {
      waveformFallback.value = true;
      return;
    }

    activeAudioCtx = new AudioCtx();
    const audioBuffer = await activeAudioCtx.decodeAudioData(arrayBuffer.slice(0));
    peaks.value = extractPeaks(audioBuffer);

    if (Number.isFinite(audioBuffer.duration) && audioBuffer.duration > 0) {
      detectedDuration.value = roundSec(audioBuffer.duration);
      emit('update:duration', detectedDuration.value);
    }
  } catch {
    // Fallback silencioso a línea de tiempo cuando la URL externa no expone CORS
    waveformFallback.value = true;
  } finally {
    isDecodingWaveform.value = false;
    closeAudioContext();
  }
};

const onLoadedMetadata = () => {
  const el = previewAudioRef.value;
  if (el && Number.isFinite(el.duration) && el.duration > 0) {
    detectedDuration.value = roundSec(el.duration);
    emit('update:duration', detectedDuration.value);
  }
};

const stopPreview = () => {
  const el = previewAudioRef.value;
  if (el) {
    try {
      el.pause();
    } catch {
      // ignore
    }
  }
  isPreviewPlaying.value = false;
};

const togglePreview = () => {
  const el = previewAudioRef.value;
  if (!el) return;

  if (isPreviewPlaying.value) {
    stopPreview();
    return;
  }

  const seekAndPlay = () => {
    try {
      el.currentTime = effectiveStart.value;
      currentPreviewTime.value = effectiveStart.value;
    } catch {
      // ignore
    }
    const playPromise = el.play();
    if (playPromise && typeof playPromise.then === 'function') {
      playPromise
        .then(() => {
          isPreviewPlaying.value = true;
        })
        .catch(() => {
          isPreviewPlaying.value = false;
        });
    } else {
      isPreviewPlaying.value = true;
    }
  };

  if (el.readyState >= 1) {
    seekAndPlay();
  } else {
    el.addEventListener('loadedmetadata', seekAndPlay, { once: true });
    el.load();
  }
};

const onPreviewTimeUpdate = () => {
  const el = previewAudioRef.value;
  if (!el) return;
  currentPreviewTime.value = el.currentTime;

  if (isPreviewPlaying.value && el.currentTime >= effectiveEnd.value) {
    el.currentTime = effectiveStart.value;
    currentPreviewTime.value = effectiveStart.value;
  }
};

const onPreviewEnded = () => {
  const el = previewAudioRef.value;
  if (!el || !isPreviewPlaying.value) return;
  el.currentTime = effectiveStart.value;
  currentPreviewTime.value = effectiveStart.value;
  el.play()?.catch(() => {
    isPreviewPlaying.value = false;
  });
};

watch(
  () => [props.audioUrl, props.localFile],
  () => {
    stopPreview();
    if (props.duration > 0) {
      detectedDuration.value = props.duration;
    }
    loadWaveform();
  },
  { immediate: true }
);

watch(
  () => props.duration,
  (val) => {
    if (val > 0 && detectedDuration.value <= 0) {
      detectedDuration.value = val;
    }
  }
);

onBeforeUnmount(() => {
  stopDrag();
  stopPreview();
  closeAudioContext();
});
</script>

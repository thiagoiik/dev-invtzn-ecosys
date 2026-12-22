<template>
  <div
    class="rounded-2xl border border-slate-700/60 bg-slate-900/70 overflow-hidden shadow-xl"
    data-testid="social-preview-card"
  >
    <!-- Header + Selector de Plataforma -->
    <div class="bg-slate-800/80 px-3 py-2.5 border-b border-slate-700/60 flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
        <span class="text-xs font-bold text-slate-200">Vista Previa en Redes (Open Graph)</span>
      </div>
      <div class="flex items-center gap-1" role="tablist" aria-label="Plataforma de vista previa">
        <button
          v-for="platform in platforms"
          :key="platform.id"
          type="button"
          role="tab"
          :aria-selected="activePlatform === platform.id"
          :data-testid="`og-platform-${platform.id}`"
          @click="activePlatform = platform.id"
          class="px-2 py-1 rounded-lg text-[11px] font-bold transition-colors cursor-pointer"
          :class="
            activePlatform === platform.id
              ? 'bg-sky-500 text-slate-950'
              : 'bg-slate-900/60 text-slate-400 hover:text-slate-200'
          "
        >
          {{ platform.label }}
        </button>
      </div>
    </div>

    <!-- Banner de estado según plan -->
    <div class="px-3 py-2 bg-slate-950/60 border-b border-slate-800/80 flex items-center justify-between gap-2 text-[11px]">
      <span v-if="isBasicBrandOnly" data-testid="og-basic-brand-notice" class="text-amber-300 font-semibold">
        🏷️ Plan Básico: al compartir se muestra el banner oficial de Invitazyon.
      </span>
      <span v-else-if="isDraftWithPlan" class="text-amber-300 font-semibold">
        🧪 En borrador se muestra el banner de Invitazyon; así se verá tu tarjeta al publicar.
      </span>
      <span v-else-if="allowCustomOg" class="text-emerald-300 font-semibold">
        👑 Personalización Premium y encuadre interactivo activos.
      </span>
      <span v-else class="text-sky-300 font-semibold">
        ✨ Plan Standard: usa tu portada con encuadre interactivo 1200×630.
      </span>
    </div>

    <!-- Área de renderizado por plataforma -->
    <div class="p-4 og-chat-backdrop select-none">
      <!-- WHATSAPP -->
      <div v-if="activePlatform === 'whatsapp'" class="max-w-[340px] ml-auto" data-testid="og-card-whatsapp">
        <div class="bg-[#005c4b] rounded-xl rounded-tr-none p-1.5 shadow-lg">
          <div class="bg-[#0b141a] rounded-lg overflow-hidden border border-white/5">
            <!-- Lienzo 1200x630 interactivo -->
            <div
              class="aspect-[1200/630] bg-slate-900 overflow-hidden relative"
              data-testid="og-preview-canvas"
            >
              <!-- Banner de marca para BASIC -->
              <div
                v-if="isBasicBrandOnly"
                data-testid="og-brand-banner-preview"
                class="w-full h-full bg-gradient-to-br from-slate-900 via-slate-800 to-amber-950/70 flex flex-col items-center justify-center px-5 text-center relative"
              >
                <span class="text-[10px] tracking-[0.3em] uppercase text-amber-400 font-black">Invitazyon</span>
                <span class="text-sm font-serif text-white mt-1">Crea tus invitaciones digitales</span>
                <span class="mt-2 px-3 py-0.5 rounded-full bg-amber-400/20 border border-amber-400/40 text-[10px] text-amber-200 font-semibold">
                  Banner oficial de marca (Plan Básico)
                </span>
              </div>

              <!-- Sin imagen válida -> tarjeta editorial automática -->
              <div
                v-else-if="!resolvedImage"
                class="w-full h-full bg-gradient-to-b from-[#0b1730] to-[#142548] flex flex-col items-center justify-center px-5 text-center"
              >
                <span class="text-[9px] tracking-[0.28em] uppercase text-amber-400 font-bold">Invitazyon</span>
                <span class="text-sm font-serif text-slate-100 mt-1 line-clamp-1">{{ resolvedTitle }}</span>
                <span class="text-[10px] text-slate-400 mt-1">Tarjeta automática 1200×630</span>
              </div>

              <!-- MODO 1: EDITORIAL 2 COLUMNAS (card_split) -->
              <div
                v-else-if="effectiveMode === 'card_split'"
                data-testid="og-mode-render-card_split"
                class="w-full h-full flex bg-[#0b1730]"
              >
                <div
                  class="w-[42%] h-full overflow-hidden relative shrink-0"
                  :class="canDragPhoto ? (isDragging ? 'cursor-grabbing' : 'cursor-grab') : ''"
                  @pointerdown="startDrag"
                >
                  <img
                    :src="resolvedImage"
                    :alt="resolvedTitle"
                    draggable="false"
                    @load="onImageLoad"
                    class="w-full h-full object-cover pointer-events-none"
                    :style="interactiveImageStyle"
                  />
                  <div class="absolute inset-y-0 right-0 w-5 bg-gradient-to-r from-transparent to-[#0d1933] pointer-events-none"></div>
                </div>
                <div class="w-[58%] h-full bg-gradient-to-b from-[#0d1933] to-[#142548] p-2.5 flex flex-col justify-between text-left border-l border-amber-400/20">
                  <div>
                    <span class="text-[7px] tracking-[0.25em] uppercase text-amber-400 font-bold block">Invitazyon</span>
                    <div class="w-6 h-[1px] bg-amber-400/70 my-1"></div>
                    <p class="text-[12px] font-serif text-amber-50 leading-tight line-clamp-2">{{ cardEditorialTitle }}</p>
                    <p v-if="cardEditorialSubtitle" class="text-[8px] text-slate-300 mt-1 line-clamp-2 leading-tight">{{ cardEditorialSubtitle }}</p>
                    <p v-if="coverDate" class="text-[8px] font-bold uppercase tracking-wider text-amber-300 mt-1 truncate">{{ coverDate }}</p>
                  </div>
                  <span class="inline-block self-start px-2 py-0.5 rounded-full bg-amber-400 text-slate-950 text-[7px] font-black">
                    Toca para abrir tu invitación
                  </span>
                </div>
              </div>

              <!-- MODO 2: PROPORCIONAL DIFUMINADO (blur_fit) -->
              <div
                v-else-if="effectiveMode === 'blur_fit'"
                data-testid="og-mode-render-blur_fit"
                class="w-full h-full relative flex items-center justify-center overflow-hidden bg-slate-950"
              >
                <img
                  :src="resolvedImage"
                  alt=""
                  aria-hidden="true"
                  draggable="false"
                  class="absolute inset-0 w-full h-full object-cover scale-110 blur-md brightness-50 pointer-events-none"
                />
                <div
                  class="relative z-10 h-[92%] max-w-[92%] rounded-md overflow-hidden shadow-2xl border border-white/25"
                  :style="blurFitBoxStyle"
                  :class="canDragPhoto ? (isDragging ? 'cursor-grabbing' : 'cursor-grab') : ''"
                  @pointerdown="startDrag"
                >
                  <img
                    :src="resolvedImage"
                    :alt="resolvedTitle"
                    draggable="false"
                    @load="onImageLoad"
                    class="w-full h-full object-cover pointer-events-none"
                    :style="interactiveImageStyle"
                  />
                </div>
              </div>

              <!-- MODO 3: RECORTE LIBRE (crop) -->
              <div
                v-else
                data-testid="og-mode-render-crop"
                class="w-full h-full overflow-hidden relative"
                :class="canDragPhoto ? (isDragging ? 'cursor-grabbing' : 'cursor-grab') : ''"
                @pointerdown="startDrag"
              >
                <img
                  :src="resolvedImage"
                  :alt="resolvedTitle"
                  draggable="false"
                  @load="onImageLoad"
                  class="w-full h-full object-cover pointer-events-none"
                  :style="interactiveImageStyle"
                />
              </div>

              <!-- Hint de arrastre -->
              <span
                v-if="canDragPhoto && !isDragging"
                class="absolute top-1.5 left-1.5 z-20 px-2 py-0.5 rounded-full bg-slate-950/75 text-[9px] font-bold text-slate-200 pointer-events-none backdrop-blur-sm border border-white/10"
              >
                ✋ Arrastra para encuadrar
              </span>
            </div>

            <div class="p-2.5 bg-[#111b21]">
              <h4 class="text-slate-100 font-semibold text-sm leading-snug line-clamp-2">{{ resolvedTitle }}</h4>
              <p class="text-slate-400 text-xs line-clamp-2 mt-1 leading-snug">{{ resolvedDescription }}</p>
              <p class="text-slate-500 text-[11px] mt-1.5 truncate">{{ displayHost }}</p>
            </div>
          </div>
          <p class="text-[11px] text-emerald-200/90 px-1.5 pt-1.5 pb-0.5 truncate underline">
            {{ previewShareUrl }}
          </p>
        </div>
      </div>

      <!-- IMESSAGE -->
      <div v-else-if="activePlatform === 'imessage'" class="max-w-[300px] ml-auto" data-testid="og-card-imessage">
        <div class="bg-slate-100 text-slate-900 rounded-2xl overflow-hidden shadow-lg border border-slate-300/60">
          <div class="aspect-[1200/630] bg-slate-900 overflow-hidden relative">
            <div v-if="isBasicBrandOnly" class="w-full h-full bg-slate-900 flex flex-col items-center justify-center text-center px-4">
              <span class="text-[9px] tracking-[0.25em] uppercase text-amber-400 font-black">Invitazyon</span>
              <span class="text-xs font-serif text-white mt-1">Banner oficial de marca</span>
            </div>
            <div v-else-if="resolvedImage && effectiveMode === 'card_split'" class="w-full h-full flex bg-[#0b1730]">
              <div class="w-[42%] h-full overflow-hidden shrink-0">
                <img :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
              </div>
              <div class="w-[58%] h-full p-2.5 flex flex-col justify-center text-left">
                <span class="text-[7px] tracking-[0.2em] uppercase text-amber-400 font-bold">Invitazyon</span>
                <p class="text-[11px] font-serif text-white mt-1 line-clamp-2">{{ cardEditorialTitle }}</p>
              </div>
            </div>
            <div v-else-if="resolvedImage && effectiveMode === 'blur_fit'" class="w-full h-full relative flex items-center justify-center">
              <img :src="resolvedImage" alt="" class="absolute inset-0 w-full h-full object-cover scale-110 blur-md brightness-50" />
              <div class="relative z-10 h-[92%] max-w-[92%] rounded overflow-hidden border border-white/25" :style="blurFitBoxStyle">
                <img :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
              </div>
            </div>
            <img v-else-if="resolvedImage" :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
            <span v-else class="w-full h-full flex items-center justify-center text-xs text-slate-300 font-semibold">Tarjeta automática Invitazyon</span>
          </div>
          <div class="p-3 bg-slate-100">
            <h4 class="text-slate-900 font-bold text-xs leading-snug line-clamp-2">{{ resolvedTitle }}</h4>
            <p class="text-slate-500 text-[11px] mt-1 truncate">{{ displayHost }}</p>
          </div>
        </div>
      </div>

      <!-- FACEBOOK -->
      <div v-else-if="activePlatform === 'facebook'" class="max-w-[350px] mx-auto" data-testid="og-card-facebook">
        <div class="bg-slate-800 rounded-xl overflow-hidden border border-slate-700 shadow-lg">
          <div class="aspect-[1200/630] bg-slate-900 overflow-hidden relative">
            <div v-if="isBasicBrandOnly" class="w-full h-full bg-slate-900 flex flex-col items-center justify-center text-center px-4">
              <span class="text-[9px] tracking-[0.25em] uppercase text-amber-400 font-black">Invitazyon</span>
              <span class="text-xs font-serif text-white mt-1">Banner oficial de marca</span>
            </div>
            <div v-else-if="resolvedImage && effectiveMode === 'card_split'" class="w-full h-full flex bg-[#0b1730]">
              <div class="w-[42%] h-full overflow-hidden shrink-0">
                <img :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
              </div>
              <div class="w-[58%] h-full p-3 flex flex-col justify-center text-left">
                <span class="text-[7px] tracking-[0.2em] uppercase text-amber-400 font-bold">Invitazyon</span>
                <p class="text-xs font-serif text-white mt-1 line-clamp-2">{{ cardEditorialTitle }}</p>
              </div>
            </div>
            <div v-else-if="resolvedImage && effectiveMode === 'blur_fit'" class="w-full h-full relative flex items-center justify-center">
              <img :src="resolvedImage" alt="" class="absolute inset-0 w-full h-full object-cover scale-110 blur-md brightness-50" />
              <div class="relative z-10 h-[92%] max-w-[92%] rounded overflow-hidden border border-white/25" :style="blurFitBoxStyle">
                <img :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
              </div>
            </div>
            <img v-else-if="resolvedImage" :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
            <span v-else class="w-full h-full flex items-center justify-center text-xs text-slate-400">Tarjeta automática Invitazyon</span>
          </div>
          <div class="p-3 bg-slate-800 border-t border-slate-700">
            <p class="text-[10px] uppercase tracking-wider text-slate-400 truncate">{{ displayHost }}</p>
            <h4 class="text-slate-100 font-bold text-sm mt-0.5 line-clamp-1">{{ resolvedTitle }}</h4>
            <p class="text-slate-400 text-xs mt-0.5 line-clamp-1">{{ resolvedDescription }}</p>
          </div>
        </div>
      </div>

      <!-- X / TWITTER -->
      <div v-else class="max-w-[350px] mx-auto" data-testid="og-card-x">
        <div class="rounded-2xl overflow-hidden border border-slate-700 bg-slate-950 shadow-lg relative">
          <div class="aspect-[1200/630] bg-slate-900 overflow-hidden relative">
            <div v-if="isBasicBrandOnly" class="w-full h-full bg-slate-900 flex flex-col items-center justify-center text-center px-4">
              <span class="text-[9px] tracking-[0.25em] uppercase text-amber-400 font-black">Invitazyon</span>
              <span class="text-xs font-serif text-white mt-1">Banner oficial de marca</span>
            </div>
            <div v-else-if="resolvedImage && effectiveMode === 'card_split'" class="w-full h-full flex bg-[#0b1730]">
              <div class="w-[42%] h-full overflow-hidden shrink-0">
                <img :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
              </div>
              <div class="w-[58%] h-full p-3 flex flex-col justify-center text-left">
                <span class="text-[7px] tracking-[0.2em] uppercase text-amber-400 font-bold">Invitazyon</span>
                <p class="text-xs font-serif text-white mt-1 line-clamp-2">{{ cardEditorialTitle }}</p>
              </div>
            </div>
            <div v-else-if="resolvedImage && effectiveMode === 'blur_fit'" class="w-full h-full relative flex items-center justify-center">
              <img :src="resolvedImage" alt="" class="absolute inset-0 w-full h-full object-cover scale-110 blur-md brightness-50" />
              <div class="relative z-10 h-[92%] max-w-[92%] rounded overflow-hidden border border-white/25" :style="blurFitBoxStyle">
                <img :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
              </div>
            </div>
            <img v-else-if="resolvedImage" :src="resolvedImage" :alt="resolvedTitle" class="w-full h-full object-cover" :style="interactiveImageStyle" />
            <span v-else class="w-full h-full flex items-center justify-center text-xs text-slate-400">Tarjeta automática Invitazyon</span>
            <span class="absolute bottom-2.5 left-2.5 right-2.5 bg-slate-950/80 backdrop-blur-sm text-white text-xs font-semibold px-2.5 py-1 rounded-md truncate">
              {{ resolvedTitle }}
            </span>
          </div>
          <div class="px-3 py-1.5 text-[11px] text-slate-400 truncate">
            Desde {{ displayHost }}
          </div>
        </div>
      </div>
    </div>

    <!-- Controles de Encuadre Interactivo (Standard / Premium) o Upsell (Basic) -->
    <div v-if="isBasicBrandOnly" data-testid="og-framing-upgrade-lock" class="px-3.5 py-3 bg-slate-950/80 border-t border-slate-800 space-y-2 text-xs">
      <p class="font-bold text-amber-300">🔒 Tu portada en WhatsApp y encuadre interactivo desde Plan Standard</p>
      <p class="text-slate-400 text-[11px] leading-relaxed">
        El plan Básico comparte el banner oficial de Invitazyon. Actualiza a <strong>Standard</strong> para mostrar la foto de tu portada y ajustar el estilo de tarjeta (Editorial, Proporcional o Recorte).
      </p>
      <button
        v-if="showUpgradeCta"
        type="button"
        @click="$emit('upgrade')"
        class="btn btn-xs bg-amber-400 hover:bg-amber-300 text-slate-950 border-none font-black rounded-lg px-3"
      >
        🔓 Mejorar a Standard o Premium
      </button>
    </div>

    <div v-else-if="allowFraming" data-testid="og-framing-controls" class="px-3.5 py-3 bg-slate-950/80 border-t border-slate-800 space-y-3">
      <!-- Selector de Modo de Tarjeta -->
      <div class="space-y-1.5">
        <div class="flex items-center justify-between">
          <span class="text-[10px] font-black uppercase tracking-wider text-slate-400">Estilo de tarjeta (1200×630)</span>
          <span v-if="currentFraming.mode === 'auto'" class="text-[10px] text-sky-400 font-semibold">
            Auto → {{ effectiveModeLabel }}
          </span>
        </div>
        <div class="grid grid-cols-3 gap-1.5">
          <button
            v-for="m in framingModes"
            :key="m.id"
            type="button"
            :data-testid="`og-framing-mode-${m.id}`"
            @click="setFramingMode(m.id)"
            class="px-2 py-2 rounded-xl border text-[11px] font-bold flex flex-col items-center gap-0.5 transition-all cursor-pointer"
            :class="
              effectiveMode === m.id
                ? 'bg-sky-500/20 border-sky-400 text-sky-200'
                : 'bg-slate-900 border-slate-700/80 text-slate-400 hover:text-slate-200 hover:border-slate-600'
            "
          >
            <span class="text-sm leading-none">{{ m.icon }}</span>
            <span>{{ m.label }}</span>
          </button>
        </div>
      </div>

      <!-- Sliders finos X / Y / Zoom -->
      <div v-if="resolvedImage" class="space-y-2 pt-1 border-t border-slate-800/80">
        <div class="flex items-center justify-between">
          <span class="text-[10px] font-bold uppercase tracking-wider text-slate-400">
            Ajuste fino (no altera la portada móvil)
          </span>
          <button
            type="button"
            data-testid="og-framing-reset"
            @click="resetFramingPosition"
            class="text-[10px] font-bold text-sky-400 hover:text-sky-300 cursor-pointer"
          >
            ↺ Centrar
          </button>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-3 gap-2.5 text-[10px]">
          <label class="flex flex-col gap-1 text-slate-400 font-semibold">
            <span class="flex justify-between">
              <span>Horizontal (X)</span>
              <span class="font-mono text-slate-200">{{ Math.round(currentFraming.x) }}%</span>
            </span>
            <input
              type="range"
              min="0"
              max="100"
              data-testid="og-framing-x"
              :value="currentFraming.x"
              @input="updateFramingField('x', Number($event.target.value))"
              class="range range-xs range-info"
            />
          </label>

          <label class="flex flex-col gap-1 text-slate-400 font-semibold">
            <span class="flex justify-between">
              <span>Vertical (Y)</span>
              <span class="font-mono text-slate-200">{{ Math.round(currentFraming.y) }}%</span>
            </span>
            <input
              type="range"
              min="0"
              max="100"
              data-testid="og-framing-y"
              :value="currentFraming.y"
              @input="updateFramingField('y', Number($event.target.value))"
              class="range range-xs range-info"
            />
          </label>

          <label class="flex flex-col gap-1 text-slate-400 font-semibold">
            <span class="flex justify-between">
              <span>Zoom</span>
              <span class="font-mono text-slate-200">{{ Math.round(currentFraming.zoom) }}%</span>
            </span>
            <input
              type="range"
              min="100"
              max="200"
              data-testid="og-framing-zoom"
              :value="currentFraming.zoom"
              @input="updateFramingField('zoom', Number($event.target.value))"
              class="range range-xs range-info"
            />
          </label>
        </div>
      </div>
    </div>

    <!-- Indicadores de calidad OG -->
    <div class="px-3 py-2.5 bg-slate-950/70 border-t border-slate-800">
      <div class="flex flex-wrap gap-1.5 text-[10px]">
        <span
          class="px-2 py-0.5 rounded-full font-semibold"
          :class="titleTooLong ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/15 text-emerald-300'"
        >
          Título: {{ resolvedTitle.length }}/65
        </span>
        <span
          class="px-2 py-0.5 rounded-full font-semibold"
          :class="descTooLong ? 'bg-amber-500/20 text-amber-300' : 'bg-emerald-500/15 text-emerald-300'"
        >
          Desc: {{ resolvedDescription.length }}/140
        </span>
        <span
          v-if="!isBasicBrandOnly && hasUnsupportedImage"
          data-testid="og-image-warning"
          class="px-2 py-0.5 rounded-full font-semibold bg-rose-500/20 text-rose-300"
        >
          ⚠ Formato no compatible (.svg/.video): se usará respaldo JPEG
        </span>
        <span
          v-else
          class="px-2 py-0.5 rounded-full font-semibold bg-sky-500/15 text-sky-300"
        >
          ✓ 1200×630 JPEG optimizado (&lt;220 KB)
        </span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref } from 'vue';

const UNSUPPORTED_EXT_RE = /\.(mp4|webm|mov|ogg|ogv|svg|heic|heif|avif)(\?|#|$)/i;

const props = defineProps({
  ogTitle: { type: String, default: '' },
  ogDescription: { type: String, default: '' },
  ogImage: { type: String, default: '' },
  coverTitle: { type: String, default: '' },
  coverSubtitle: { type: String, default: '' },
  coverDate: { type: String, default: '' },
  coverImage: { type: String, default: '' },
  slug: { type: String, default: '' },
  status: { type: String, default: 'DRAFT' },
  isPaid: { type: Boolean, default: false },
  allowFraming: { type: Boolean, default: false },
  allowCustomOg: { type: Boolean, default: false },
  showUpgradeCta: { type: Boolean, default: false },
  framing: {
    type: Object,
    default: () => ({ mode: 'auto', x: 50, y: 50, zoom: 100 })
  }
});

const emit = defineEmits(['update:framing', 'upgrade']);

const platforms = [
  { id: 'whatsapp', label: 'WhatsApp' },
  { id: 'imessage', label: 'iMessage' },
  { id: 'facebook', label: 'Facebook' },
  { id: 'x', label: 'X' }
];

const framingModes = [
  { id: 'card_split', label: 'Editorial', icon: '📐' },
  { id: 'blur_fit', label: 'Proporcional', icon: '🖼️' },
  { id: 'crop', label: 'Recorte', icon: '✂️' }
];

const activePlatform = ref('whatsapp');
const naturalWidth = ref(0);
const naturalHeight = ref(0);
const isDragging = ref(false);
let dragStart = null;

const currentFraming = computed(() => {
  const f = props.framing && typeof props.framing === 'object' ? props.framing : {};
  return {
    mode: ['auto', 'card_split', 'blur_fit', 'crop'].includes(f.mode) ? f.mode : 'auto',
    x: Number.isFinite(Number(f.x)) ? Math.max(0, Math.min(100, Number(f.x))) : 50,
    y: Number.isFinite(Number(f.y)) ? Math.max(0, Math.min(100, Number(f.y))) : 50,
    zoom: Number.isFinite(Number(f.zoom)) ? Math.max(100, Math.min(200, Number(f.zoom))) : 100
  };
});

const isBasicBrandOnly = computed(() => {
  return !props.allowFraming && !props.allowCustomOg && props.status !== 'ACTIVE';
});

const isDraftWithPlan = computed(() => {
  return !isBasicBrandOnly.value && !props.isPaid && !['LIVE', 'ACTIVE'].includes(props.status);
});

const isValidImageUrl = (url) => {
  if (!url || typeof url !== 'string') return false;
  const trimmed = url.trim();
  if (!trimmed) return false;
  return !UNSUPPORTED_EXT_RE.test(trimmed);
};

const rawCandidateImage = computed(() => {
  if (props.allowCustomOg && props.ogImage?.trim()) {
    return props.ogImage.trim();
  }
  return props.coverImage?.trim() || '';
});

const hasUnsupportedImage = computed(() => {
  return Boolean(rawCandidateImage.value) && !isValidImageUrl(rawCandidateImage.value);
});

const resolvedImage = computed(() => {
  if (isBasicBrandOnly.value) return '';
  if (props.allowCustomOg && isValidImageUrl(props.ogImage)) {
    return props.ogImage.trim();
  }
  if (isValidImageUrl(props.coverImage)) {
    return props.coverImage.trim();
  }
  return '';
});

const isVerticalPhoto = computed(() => {
  if (naturalWidth.value > 0 && naturalHeight.value > 0) {
    return naturalHeight.value > naturalWidth.value * 1.15;
  }
  // En portadas móviles por defecto asumimos vertical si no conocemos aún dimensiones
  return true;
});

const effectiveMode = computed(() => {
  if (currentFraming.value.mode !== 'auto') {
    return currentFraming.value.mode;
  }
  return isVerticalPhoto.value ? 'card_split' : 'crop';
});

const effectiveModeLabel = computed(() => {
  const found = framingModes.find((m) => m.id === effectiveMode.value);
  return found ? found.label : 'Editorial';
});

const canDragPhoto = computed(() => {
  return props.allowFraming && Boolean(resolvedImage.value) && !isBasicBrandOnly.value;
});

const interactiveImageStyle = computed(() => {
  const { x, y, zoom } = currentFraming.value;
  return {
    objectPosition: `${x}% ${y}%`,
    transform: `scale(${zoom / 100})`,
    transformOrigin: `${x}% ${y}%`
  };
});

const blurFitBoxStyle = computed(() => {
  if (naturalWidth.value > 0 && naturalHeight.value > 0) {
    return { aspectRatio: `${naturalWidth.value} / ${naturalHeight.value}` };
  }
  return { aspectRatio: '9 / 16' };
});

const onImageLoad = (event) => {
  const img = event?.target;
  if (img && img.naturalWidth && img.naturalHeight) {
    naturalWidth.value = img.naturalWidth;
    naturalHeight.value = img.naturalHeight;
  }
};

const emitFraming = (patch) => {
  emit('update:framing', {
    ...currentFraming.value,
    ...patch
  });
};

const setFramingMode = (mode) => {
  emitFraming({ mode });
};

const updateFramingField = (field, val) => {
  emitFraming({ [field]: val });
};

const resetFramingPosition = () => {
  emitFraming({ x: 50, y: 50, zoom: 100 });
};

const onPointerMove = (event) => {
  if (!isDragging.value || !dragStart) return;
  const dx = event.clientX - dragStart.clientX;
  const dy = event.clientY - dragStart.clientY;
  // Arrastrar hacia abajo/derecha mueve la foto en esa dirección (reduce el porcentaje de offset)
  const sensitivity = 0.45;
  const nextX = Math.max(0, Math.min(100, Math.round(dragStart.startX - dx * sensitivity)));
  const nextY = Math.max(0, Math.min(100, Math.round(dragStart.startY - dy * sensitivity)));
  emitFraming({
    mode: effectiveMode.value,
    x: nextX,
    y: nextY
  });
};

const stopDrag = () => {
  isDragging.value = false;
  dragStart = null;
  if (typeof window !== 'undefined') {
    window.removeEventListener('pointermove', onPointerMove);
    window.removeEventListener('pointerup', stopDrag);
    window.removeEventListener('pointercancel', stopDrag);
  }
};

const startDrag = (event) => {
  if (!canDragPhoto.value) return;
  isDragging.value = true;
  dragStart = {
    clientX: event.clientX,
    clientY: event.clientY,
    startX: currentFraming.value.x,
    startY: currentFraming.value.y
  };
  if (typeof window !== 'undefined') {
    window.addEventListener('pointermove', onPointerMove);
    window.addEventListener('pointerup', stopDrag);
    window.addEventListener('pointercancel', stopDrag);
  }
};

onBeforeUnmount(() => {
  stopDrag();
});

const cardEditorialTitle = computed(() => {
  return (props.allowCustomOg ? props.ogTitle?.trim() : '') ||
    props.coverTitle?.trim() ||
    'Invitación Especial';
});

const cardEditorialSubtitle = computed(() => {
  return (props.allowCustomOg ? props.ogDescription?.trim() : '') ||
    props.coverSubtitle?.trim() ||
    '';
});

const resolvedTitle = computed(() => {
  if (isBasicBrandOnly.value) {
    return `Invitación: ${props.coverTitle?.trim() || 'Evento Especial'}`;
  }
  return (props.allowCustomOg ? props.ogTitle?.trim() : '') ||
    props.coverTitle?.trim() ||
    (props.slug ? `Invitación de ${props.slug}` : 'Título de tu invitación');
});

const resolvedDescription = computed(() => {
  if (isBasicBrandOnly.value) {
    return 'Crea tus propias invitaciones digitales interactivas en Invitazyon.';
  }
  if (props.allowCustomOg && props.ogDescription?.trim()) {
    return props.ogDescription.trim();
  }
  const sub = props.coverSubtitle?.trim() || '';
  const dt = props.coverDate?.trim() || '';
  if (sub && dt && !sub.toLowerCase().includes(dt.toLowerCase())) {
    return `${sub} · ${dt}`;
  }
  return sub || dt || '¡Te invitamos a celebrar con nosotros! Toca para ver todos los detalles.';
});

const displayHost = computed(() => {
  if (typeof window !== 'undefined' && window.location?.host) {
    return window.location.host;
  }
  return 'app.invitazyon.online';
});

const previewShareUrl = computed(() => {
  const origin = typeof window !== 'undefined' && window.location?.origin
    ? window.location.origin
    : 'https://app.invitazyon.online';
  const slugPart = props.slug || 'mi-evento';
  return `${origin}/i/${slugPart}`;
});

const titleTooLong = computed(() => resolvedTitle.value.length > 65);
const descTooLong = computed(() => resolvedDescription.value.length > 140);
</script>

<style scoped>
.og-chat-backdrop {
  background-color: #0b141a;
  background-image: radial-gradient(rgba(148, 163, 184, 0.14) 1px, transparent 1px);
  background-size: 16px 16px;
}
</style>

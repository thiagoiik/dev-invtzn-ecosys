<template>
  <div
    class="rounded-2xl border border-slate-700/60 bg-slate-900/70 overflow-hidden shadow-xl"
    data-testid="social-preview-card"
  >
    <!-- Header + Selector de Plataforma -->
    <div class="bg-slate-800/80 px-3 py-2.5 border-b border-slate-700/60 flex flex-wrap items-center justify-between gap-2">
      <div class="flex items-center gap-2">
        <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
        <span class="text-xs font-bold text-slate-200">Simulador Open Graph</span>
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

    <!-- Banner de contexto (Opción A: Borrador vs Automático vs Premium) -->
    <div class="px-3 py-2 bg-slate-950/60 border-b border-slate-800/80 flex items-center justify-between gap-2 text-[11px]">
      <span v-if="isDraftUnpaid" class="text-amber-300 font-semibold">
        🧪 En borrador sin publicar se muestra el banner oficial de Invitazyon.
      </span>
      <span v-else-if="allowCustomOg" class="text-emerald-300 font-semibold">
        👑 Personalización Premium activa (con respaldo automático en portada).
      </span>
      <span v-else class="text-sky-300 font-semibold">
        ✨ Vista automática usando la foto y textos de tu portada al publicar.
      </span>
    </div>

    <!-- Área de renderizado por plataforma -->
    <div class="p-4 og-chat-backdrop">
      <!-- WHATSAPP -->
      <div v-if="activePlatform === 'whatsapp'" class="max-w-[330px] ml-auto" data-testid="og-card-whatsapp">
        <div class="bg-[#005c4b] rounded-xl rounded-tr-none p-1.5 shadow-lg">
          <div class="bg-[#0b141a] rounded-lg overflow-hidden border border-white/5">
            <div class="aspect-[1200/630] bg-slate-800 flex items-center justify-center overflow-hidden relative">
              <img
                v-if="resolvedImage"
                :src="resolvedImage"
                :alt="resolvedTitle"
                class="w-full h-full object-cover"
                :style="imagePositionStyle"
              />
              <div v-else class="w-full h-full bg-slate-900 flex flex-col items-center justify-center px-4 text-center">
                <span class="text-[10px] tracking-[0.25em] uppercase text-amber-400 font-bold">Invitazyon</span>
                <span class="text-sm font-serif text-slate-100 mt-1 line-clamp-1">{{ resolvedTitle }}</span>
                <span class="text-[10px] text-slate-400 mt-1">Tarjeta automática 1200×630</span>
              </div>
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
          <div class="aspect-[1200/630] bg-slate-800 overflow-hidden flex items-center justify-center">
            <img
              v-if="resolvedImage"
              :src="resolvedImage"
              :alt="resolvedTitle"
              class="w-full h-full object-cover"
              :style="imagePositionStyle"
            />
            <span v-else class="text-xs text-slate-300 font-semibold">Tarjeta automática Invitazyon</span>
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
          <div class="aspect-[1200/630] bg-slate-900 overflow-hidden flex items-center justify-center">
            <img
              v-if="resolvedImage"
              :src="resolvedImage"
              :alt="resolvedTitle"
              class="w-full h-full object-cover"
              :style="imagePositionStyle"
            />
            <span v-else class="text-xs text-slate-400">Tarjeta automática Invitazyon</span>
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
          <div class="aspect-[1200/630] bg-slate-900 overflow-hidden flex items-center justify-center relative">
            <img
              v-if="resolvedImage"
              :src="resolvedImage"
              :alt="resolvedTitle"
              class="w-full h-full object-cover"
              :style="imagePositionStyle"
            />
            <span v-else class="text-xs text-slate-400">Tarjeta automática Invitazyon</span>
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
          v-if="hasUnsupportedImage"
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
import { computed, ref } from 'vue';

const UNSUPPORTED_EXT_RE = /\.(mp4|webm|mov|ogg|ogv|svg|heic|heif|avif)(\?|#|$)/i;

const props = defineProps({
  ogTitle: { type: String, default: '' },
  ogDescription: { type: String, default: '' },
  ogImage: { type: String, default: '' },
  coverTitle: { type: String, default: '' },
  coverSubtitle: { type: String, default: '' },
  coverDate: { type: String, default: '' },
  coverImage: { type: String, default: '' },
  backgroundPositionX: { type: Number, default: 50 },
  backgroundPositionY: { type: Number, default: 50 },
  slug: { type: String, default: '' },
  status: { type: String, default: 'DRAFT' },
  isPaid: { type: Boolean, default: false },
  allowCustomOg: { type: Boolean, default: false }
});

const platforms = [
  { id: 'whatsapp', label: 'WhatsApp' },
  { id: 'imessage', label: 'iMessage' },
  { id: 'facebook', label: 'Facebook' },
  { id: 'x', label: 'X' }
];

const activePlatform = ref('whatsapp');

const isDraftUnpaid = computed(() => {
  return !props.isPaid && !['LIVE', 'ACTIVE'].includes(props.status);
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
  if (isDraftUnpaid.value) return '';
  if (props.allowCustomOg && isValidImageUrl(props.ogImage)) {
    return props.ogImage.trim();
  }
  if (isValidImageUrl(props.coverImage)) {
    return props.coverImage.trim();
  }
  return '';
});

const resolvedTitle = computed(() => {
  if (isDraftUnpaid.value) {
    return `Invitación: ${props.coverTitle?.trim() || 'Evento Especial'}`;
  }
  return (props.allowCustomOg ? props.ogTitle?.trim() : '') ||
    props.coverTitle?.trim() ||
    (props.slug ? `Invitación de ${props.slug}` : 'Título de tu invitación');
});

const resolvedDescription = computed(() => {
  if (isDraftUnpaid.value) {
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

const imagePositionStyle = computed(() => {
  const x = props.backgroundPositionX ?? 50;
  const y = props.backgroundPositionY ?? 50;
  return { objectPosition: `${x}% ${y}%` };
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

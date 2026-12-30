<template>
  <div
    class="relative w-full h-full flex items-center justify-center overflow-hidden bg-slate-950 text-white select-none"
    :style="themeStyle"
  >
    <!-- Imagen de portada ligera con carga diferida (sin video ni canvas) -->
    <img
      v-if="backgroundImageUrl && !imageLoadFailed"
      :src="backgroundImageUrl"
      :alt="resolvedTitle"
      loading="lazy"
      decoding="async"
      class="absolute inset-0 w-full h-full object-cover transition-transform duration-700 ease-out group-hover:scale-105"
      :style="imagePositionStyle"
      @error="imageLoadFailed = true"
    />

    <!-- Gradiente elegante de respaldo cuando no hay foto -->
    <div
      v-else
      class="absolute inset-0 bg-gradient-to-br from-slate-900 via-slate-800 to-slate-950"
      :style="fallbackAccentStyle"
    ></div>

    <!-- Overlay oscuro para legibilidad -->
    <div
      class="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-900/45 to-slate-950/60"
      :style="{ opacity: overlayOpacityDecimal }"
    ></div>

    <!-- Marco decorativo opcional -->
    <div
      v-if="frameOverlayUrl"
      class="absolute inset-0 pointer-events-none bg-[100%_100%] bg-no-repeat z-[2]"
      :style="{ backgroundImage: `url(${frameOverlayUrl})` }"
    ></div>

    <!-- Contenido textual de la portada -->
    <div
      class="relative z-10 text-center w-full flex flex-col items-center justify-center"
      :class="compact ? 'px-4 py-3 space-y-1.5' : 'px-5 py-6 space-y-3'"
    >
      <span
        v-if="resolvedHeaderLabel"
        class="font-black uppercase tracking-[0.25em] drop-shadow-md line-clamp-1"
        :class="[
          compact ? 'text-[9px]' : 'text-[10px]',
          !resolvedCover.headerLabelColor && 'text-amber-400/90'
        ]"
        :style="headerLabelStyle"
      >
        {{ resolvedHeaderLabel }}
      </span>

      <h4
        class="font-light leading-tight drop-shadow-xl font-serif tracking-wide break-words line-clamp-2 max-w-full"
        :class="[
          compact ? 'text-xl sm:text-2xl' : 'text-2xl sm:text-3xl',
          !resolvedCover.titleColor && 'text-white'
        ]"
        :style="titleStyle"
      >
        {{ resolvedTitle }}
      </h4>

      <div
        v-if="!compact"
        class="w-12 h-[1px] bg-gradient-to-r from-transparent via-amber-400 to-transparent mx-auto"
      ></div>

      <p
        v-if="resolvedSubtitle && !compact"
        class="text-xs font-light tracking-wide drop-shadow-md font-sans line-clamp-2 max-w-[90%]"
        :class="[!resolvedCover.subtitleColor && 'text-slate-200/90']"
        :style="subtitleStyle"
      >
        {{ resolvedSubtitle }}
      </p>

      <div
        v-if="resolvedDate"
        class="inline-block rounded-xl bg-white/10 border backdrop-blur-sm shadow-md"
        :class="compact ? 'px-3 py-1' : 'px-4 py-1.5 mt-1'"
        :style="dateBoxStyle"
      >
        <p
          class="font-black uppercase tracking-[0.16em] line-clamp-1"
          :class="[
            compact ? 'text-[9px]' : 'text-[11px]',
            !(resolvedCover.subtitleColor || resolvedCover.headerLabelColor) && 'text-white'
          ]"
          :style="dateTextStyle"
        >
          {{ resolvedDate }}
        </p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue';

const props = defineProps({
  templateConfig: {
    type: Object,
    default: null
  },
  cover: {
    type: Object,
    default: null
  },
  theme: {
    type: Object,
    default: null
  },
  thumbnailUrl: {
    type: String,
    default: ''
  },
  fallbackTitle: {
    type: String,
    default: ''
  },
  compact: {
    type: Boolean,
    default: false
  }
});

const imageLoadFailed = ref(false);

const resolvedCover = computed(() => {
  if (props.cover && Object.keys(props.cover).length > 0) {
    return props.cover;
  }
  const cfg = props.templateConfig;
  if (!cfg) return {};
  if (cfg.cover && Object.keys(cfg.cover).length > 0) {
    return cfg.cover;
  }
  if (Array.isArray(cfg.blocks)) {
    const coverBlock = cfg.blocks.find((b) => b.type === 'CoverBlock');
    if (coverBlock?.config) {
      return coverBlock.config;
    }
  }
  return {};
});

const resolvedTheme = computed(() => {
  return props.theme || props.templateConfig?.theme || {};
});

const themeStyle = computed(() => {
  const theme = resolvedTheme.value;
  const h = theme.hue ?? 38;
  const s = theme.saturation || '80%';
  const l = theme.lightness || '50%';
  return {
    '--p': `${h} ${s} ${l}`
  };
});

const fallbackAccentStyle = computed(() => ({
  backgroundImage:
    'radial-gradient(circle at 50% 25%, hsl(var(--p) / 0.35), transparent 65%)'
}));

const backgroundImageUrl = computed(() => {
  return (
    resolvedCover.value.posterUrl ||
    resolvedCover.value.coverPhoto ||
    props.thumbnailUrl ||
    ''
  );
});

watch(backgroundImageUrl, () => {
  imageLoadFailed.value = false;
});

const imagePositionStyle = computed(() => {
  const posX =
    resolvedCover.value.backgroundPositionX !== undefined &&
    resolvedCover.value.backgroundPositionX !== null
      ? resolvedCover.value.backgroundPositionX
      : 50;
  const posY =
    resolvedCover.value.backgroundPositionY !== undefined &&
    resolvedCover.value.backgroundPositionY !== null
      ? resolvedCover.value.backgroundPositionY
      : 50;
  return {
    objectPosition: `${posX}% ${posY}%`
  };
});

const overlayOpacityDecimal = computed(() => {
  const raw =
    resolvedCover.value.overlayOpacity !== undefined &&
    resolvedCover.value.overlayOpacity !== null
      ? Number(resolvedCover.value.overlayOpacity)
      : 65;
  const clamped = Number.isFinite(raw) ? Math.min(100, Math.max(0, raw)) : 65;
  return clamped / 100;
});

const frameOverlayUrl = computed(() => {
  const frame = resolvedCover.value.frame_overlay;
  if (!frame) return '';
  const separator = frame.includes('?') ? '&' : '?';
  return `${frame}${separator}v=3`;
});

const resolvedHeaderLabel = computed(() => {
  return resolvedCover.value.headerLabel || 'Nuestra Invitación';
});

const resolvedTitle = computed(() => {
  return resolvedCover.value.title || props.fallbackTitle || 'Ana & Luis';
});

const resolvedSubtitle = computed(() => {
  return resolvedCover.value.subtitle || '¡Te invitamos a celebrar con nosotros!';
});

const resolvedDate = computed(() => {
  return resolvedCover.value.date || '';
});

const headerLabelStyle = computed(() => {
  return resolvedCover.value.headerLabelColor
    ? { color: resolvedCover.value.headerLabelColor }
    : {};
});

const titleStyle = computed(() => {
  const styles = {};
  if (resolvedCover.value.titleColor) {
    styles.color = resolvedCover.value.titleColor;
  }
  if (resolvedCover.value.fontFamily) {
    styles.fontFamily = resolvedCover.value.fontFamily;
  }
  return styles;
});

const subtitleStyle = computed(() => {
  return resolvedCover.value.subtitleColor
    ? { color: resolvedCover.value.subtitleColor }
    : {};
});

const dateBoxStyle = computed(() => {
  const color =
    resolvedCover.value.subtitleColor || resolvedCover.value.headerLabelColor;
  return {
    borderColor: color ? `${color}40` : 'rgba(255, 255, 255, 0.2)'
  };
});

const dateTextStyle = computed(() => {
  const color =
    resolvedCover.value.subtitleColor || resolvedCover.value.headerLabelColor;
  return color ? { color } : {};
});
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400..900;1,400..900&family=Great+Vibes&family=Montserrat:ital,wght@0,100..900;1,100..900&display=swap');

.font-serif {
  font-family: 'Playfair Display', serif;
}
</style>

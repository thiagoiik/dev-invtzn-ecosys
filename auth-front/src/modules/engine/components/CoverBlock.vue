<template>
  <div class="relative min-h-screen flex items-center justify-center overflow-hidden bg-slate-950 text-white">
    <!-- Ken Burns Effect Zoom Background & Video Layer -->
    <div 
      class="absolute inset-0 bg-cover transition-transform duration-[20000ms] ease-out scale-110 hover:scale-100"
      :style="{ 
        backgroundImage: `url(${config.coverPhoto || 'https://images.unsplash.com/photo-1519741497674-611481863552?auto=format&fit=crop&w=1200&q=80'})`,
        backgroundPosition: `${(config.backgroundPositionX !== undefined && config.backgroundPositionX !== null) ? config.backgroundPositionX : 50}% ${(config.backgroundPositionY !== undefined && config.backgroundPositionY !== null) ? config.backgroundPositionY : 50}%`,
        backgroundSize: (config.backgroundScale !== undefined && config.backgroundScale !== null) ? `${config.backgroundScale}%` : 'cover'
      }"
    >
      <!-- Cinematic Video Element (Sub-layer inside background div to preserve DOM hierarchy) -->
      <video
        v-if="isVideoMode && config.videoUrl"
        ref="videoRef"
        class="absolute inset-0 w-full h-full object-cover pointer-events-none transition-opacity duration-1000"
        :class="{ 'opacity-100': isVideoVisible, 'opacity-0': !isVideoVisible }"
        autoplay
        :muted="isMuted"
        loop
        playsinline
        disablePictureInPicture
        :poster="config.posterUrl || config.coverPhoto"
        @loadeddata="onVideoLoaded"
        @canplay="onVideoCanPlay"
        @error="onVideoError"
      >
        <source v-if="config.videoWebmUrl" :src="config.videoWebmUrl" type="video/webm" />
        <source :src="config.videoUrl" type="video/mp4" />
      </video>
    </div>
    
    <!-- Sophisticated Overlay Layer (Preserved at div index 2 for spec backward-compatibility) -->
    <div 
      class="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-900/40 to-slate-950/60"
      :style="{ opacity: (config.overlayOpacity !== undefined ? config.overlayOpacity : 70) / 100 }"
    ></div>

    <!-- Decorative Particle / Star Dust Canvas if Animation Mode -->
    <canvas 
      v-if="isAnimationMode" 
      ref="particlesCanvas" 
      class="absolute inset-0 pointer-events-none z-[4] w-full h-full"
    ></canvas>

    <!-- Decorative Frame Overlay -->
    <div 
      v-if="config.frame_overlay" 
      class="absolute inset-0 pointer-events-none bg-[100%_100%] bg-no-repeat z-[5]"
      :style="{ backgroundImage: `url(${frameOverlayUrl})` }"
    ></div>

    <!-- Floating Audio Control Button for Video -->
    <button 
      v-if="isVideoMode && config.videoUrl && isVideoVisible"
      type="button"
      @click.stop="toggleVideoAudio"
      class="absolute top-6 right-6 z-20 flex items-center gap-1.5 bg-slate-950/60 hover:bg-slate-900/90 text-white px-3.5 py-2 rounded-full border border-white/20 backdrop-blur-md shadow-2xl transition-all active:scale-95 text-xs font-bold"
      :title="isMuted ? 'Activar sonido del video' : 'Silenciar video'"
    >
      <span>{{ isMuted ? '🔇' : '🔊' }}</span>
      <span class="text-[10px] uppercase tracking-wider text-slate-200">{{ isMuted ? 'Silenciado' : 'Audio On' }}</span>
    </button>

    <!-- Content Card -->
    <div class="relative z-10 text-center max-w-2xl px-6 space-y-8 animate-fade-in-up">
      <!-- Personalized Guest Welcome Pill (?para=) -->
      <span
        v-if="guestName"
        data-testid="cover-guest-greeting"
        class="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-full bg-white/10 border border-white/20 backdrop-blur-md text-xs font-bold tracking-wider text-amber-200 shadow-lg"
      >
        ✨ Invitación especial para {{ guestName }}
      </span>

      <!-- Header Label -->
      <span 
        class="text-xs font-black uppercase tracking-[0.4em] drop-shadow-md"
        :class="[!config.headerLabelColor && 'text-amber-400/90']"
        :style="{ color: config.headerLabelColor }"
      >
        {{ config.headerLabel || 'Nuestra Invitación' }}
      </span>

      <!-- Main Custom Typography Title -->
      <h1 
        class="text-4xl sm:text-5xl md:text-7xl lg:text-8xl font-light leading-none drop-shadow-2xl font-serif tracking-wide break-words"
        :class="[!config.titleColor && 'text-white']"
        :style="titleStyles"
      >
        {{ config.title || 'Ana & Luis' }}
      </h1>

      <div class="w-16 h-[1px] bg-gradient-to-r from-transparent via-amber-400 to-transparent mx-auto"></div>

      <!-- Subtitle Description -->
      <p 
        class="text-lg md:text-xl font-light tracking-wide drop-shadow-md font-sans"
        :class="[!config.subtitleColor && 'text-slate-200/90']"
        :style="{ color: config.subtitleColor }"
      >
        {{ config.subtitle || '¡Nos casamos y queremos celebrar contigo!' }}
      </p>

      <!-- Date Display Box -->
      <div 
        class="inline-block px-8 py-4 rounded-2xl bg-white/5 border backdrop-blur-md shadow-xl"
        :style="dateBoxStyle"
      >
        <p 
          class="text-xl md:text-2xl font-black uppercase tracking-[0.2em]"
          :class="[!(config.subtitleColor || config.headerLabelColor) && 'text-white']"
          :style="{ color: config.subtitleColor || config.headerLabelColor }"
        >
          {{ config.date || '25 DICIEMBRE 2026' }}
        </p>
      </div>
    </div>

    <!-- Scroll Down Elegant Indicator -->
    <div class="absolute bottom-10 left-1/2 -translate-x-1/2 z-10 flex flex-col items-center gap-2 opacity-60">
      <span class="text-[9px] font-black uppercase tracking-[0.3em] text-white/80">Deslizar</span>
      <div class="w-[20px] h-[34px] border-2 border-white/40 rounded-full flex items-start justify-center p-1">
        <div class="w-1.5 h-1.5 bg-amber-400 rounded-full animate-scroll-dot"></div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onBeforeUnmount, watch } from 'vue';
import { useInvitationLifecycle } from '../composables/useInvitationLifecycle';

const props = defineProps({
  config: {
    type: Object,
    default: () => ({})
  },
  guestName: {
    type: String,
    default: ''
  }
});

const lifecycle = useInvitationLifecycle();
const videoRef = ref(null);
const isVideoVisible = ref(false);
const isMuted = ref(true); // Arranca siempre muteado para que el navegador permita autoplay inicial
const particlesCanvas = ref(null);
let animationFrameId = null;

const isVideoMode = computed(() => {
  return props.config.mediaType === 'video' || !!props.config.videoUrl;
});

const isAnimationMode = computed(() => {
  return props.config.mediaType === 'animation';
});

const syncLifecycle = () => {
  if (isVideoMode.value && props.config.videoUrl) {
    lifecycle.setRequiresVideo(true);
    lifecycle.setVideoHasAudio(!!props.config.videoHasAudio);
  } else {
    lifecycle.setRequiresVideo(false);
    lifecycle.setVideoHasAudio(false);
  }
};

const toggleVideoAudio = () => {
  if (!videoRef.value) return;
  isMuted.value = !isMuted.value;
  videoRef.value.muted = isMuted.value;
};

const onVideoLoaded = () => {
  isVideoVisible.value = true;
  lifecycle.notifyVideoReady();
};

const onVideoCanPlay = () => {
  isVideoVisible.value = true;
  lifecycle.notifyVideoReady();
};

const onVideoError = (err) => {
  console.warn('[CoverBlock] Fallback to poster photo due to video load error:', err);
  isVideoVisible.value = false;
  lifecycle.notifyVideoReady();
};

// Sincronizar reactivamente cuando el usuario cambia configuración en el editor
watch(
  () => [props.config.mediaType, props.config.videoUrl, props.config.videoHasAudio],
  () => {
    syncLifecycle();
  },
  { immediate: true }
);

// Escuchar el primer toque de usuario (apertura del sobre) para arrancar reproducción y desmutear si aplica
watch(
  () => lifecycle.videoTrigger.value,
  () => {
    if (videoRef.value && isVideoMode.value) {
      if (props.config.videoHasAudio) {
        isMuted.value = false;
        videoRef.value.muted = false;
      }
      const playPromise = videoRef.value.play();
      if (playPromise !== undefined) {
        playPromise.catch(err => {
          console.warn('[CoverBlock] Auto-play was prevented:', err);
        });
      }
    }
  }
);

// Motor de partículas flotantes suaves (oro / chispas estelares) para modo Animación
const initParticles = () => {
  const canvas = particlesCanvas.value;
  if (!canvas) return;
  let ctx = null;
  try {
    ctx = canvas.getContext('2d');
  } catch (e) {
    return;
  }
  if (!ctx) return;

  let width = (canvas.width = canvas.offsetWidth || window.innerWidth);
  let height = (canvas.height = canvas.offsetHeight || window.innerHeight);

  const particlesCount = 45;
  const particles = Array.from({ length: particlesCount }, () => ({
    x: Math.random() * width,
    y: Math.random() * height,
    size: Math.random() * 2.5 + 0.5,
    speedY: Math.random() * 0.4 + 0.2,
    speedX: (Math.random() - 0.5) * 0.3,
    alpha: Math.random() * 0.6 + 0.2,
    pulseSpeed: Math.random() * 0.02 + 0.005
  }));

  const render = () => {
    ctx.clearRect(0, 0, width, height);

    particles.forEach(p => {
      p.y -= p.speedY;
      p.x += p.speedX;
      p.alpha += Math.sin(Date.now() * p.pulseSpeed) * 0.01;

      if (p.y < -10) {
        p.y = height + 10;
        p.x = Math.random() * width;
      }
      if (p.x < -10) p.x = width + 10;
      if (p.x > width + 10) p.x = -10;

      ctx.fillStyle = `rgba(251, 191, 36, ${Math.max(0.1, Math.min(0.8, p.alpha))})`;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fill();
    });

    animationFrameId = requestAnimationFrame(render);
  };

  render();
};

onMounted(() => {
  if (isAnimationMode.value) {
    initParticles();
  }
});

onBeforeUnmount(() => {
  if (animationFrameId) {
    cancelAnimationFrame(animationFrameId);
  }
});

const frameOverlayUrl = computed(() => {
  if (!props.config.frame_overlay) return '';
  const separator = props.config.frame_overlay.includes('?') ? '&' : '?';
  return `${props.config.frame_overlay}${separator}v=3`;
});

const titleStyles = computed(() => {
  const styles = {};
  if (props.config.titleColor) styles.color = props.config.titleColor;
  if (props.config.fontFamily) styles.fontFamily = props.config.fontFamily;
  if (props.config.titleSize) styles.fontSize = `${props.config.titleSize}rem`;
  return styles;
});

const dateBoxStyle = computed(() => {
  const color = props.config.subtitleColor || props.config.headerLabelColor;
  return {
    borderColor: color ? `${color}30` : 'rgba(255, 255, 255, 0.1)'
  };
});
</script>

<style scoped>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400..900;1,400..900&family=Great+Vibes&family=Montserrat:ital,wght@0,100..900;1,100..900&display=swap');

.font-serif {
  font-family: 'Playfair Display', serif;
}

.animate-fade-in-up {
  animation: fadeInUp 1.2s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(40px); }
  to { opacity: 1; transform: translateY(0); }
}

@keyframes scrollDot {
  0% { transform: translateY(0); opacity: 0; }
  50% { opacity: 1; }
  100% { transform: translateY(12px); opacity: 0; }
}

.animate-scroll-dot {
  animation: scrollDot 2s infinite ease-in-out;
}
</style>

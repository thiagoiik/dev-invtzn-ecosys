<template>
  <div class="min-h-screen bg-slate-50 py-12 px-6">
    <div class="max-w-7xl mx-auto">
      <!-- Breadcrumbs -->
      <nav class="flex mb-8 text-sm font-bold uppercase tracking-widest text-slate-400">
        <router-link to="/" class="hover:text-primary transition-colors">Inicio</router-link>
        <span class="mx-2">/</span>
        <router-link to="/catalog" class="hover:text-primary transition-colors">Catálogo</router-link>
        <span class="mx-2">/</span>
        <span class="text-slate-600">{{ product?.name || '...' }}</span>
      </nav>

      <div v-if="!product" class="flex flex-col items-center justify-center py-40 space-y-4">
        <span class="loading loading-spinner loading-lg text-primary"></span>
        <p class="text-slate-400 font-bold animate-pulse">Cargando experiencia...</p>
      </div>

      <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
        
        <!-- Left: Product Showcase -->
        <div class="lg:col-span-7 space-y-8 flex flex-col items-center">
          <div class="group relative bg-slate-900 aspect-[9/16] w-full max-w-[420px] rounded-[2.5rem] shadow-2xl border border-slate-100 overflow-hidden">
            <!-- Dynamic CSS Preview -->
            <div 
              v-if="product && product.has_template && product.template_config" 
              class="absolute inset-0 overflow-hidden pointer-events-none"
            >
              <div 
                class="absolute top-0 left-0 w-[200%] h-[200%] origin-top-left scale-50"
              >
                <CoverBlock 
                  :config="getCoverConfig(product.template_config)"
                  :style="{ minHeight: '100%', height: '100%', ...getThemeVariables(product.template_config) }"
                />
              </div>
            </div>

            <!-- Fallback Static Image or Gem -->
            <template v-else-if="product">
              <img 
                v-if="product.thumbnail_url" 
                :src="product.thumbnail_url" 
                alt="Vista previa del diseño" 
                class="absolute inset-0 w-full h-full object-cover group-hover:scale-105 transition-transform duration-700 ease-out"
              />
              <div v-else class="absolute inset-0 bg-gradient-to-br from-indigo-500/10 to-primary/20 flex items-center justify-center">
                <!-- Content fallback -->
                <div class="relative z-10 text-center space-y-6">
                  <div class="w-32 h-32 bg-white rounded-3xl shadow-xl flex items-center justify-center text-6xl mx-auto transform -rotate-6 group-hover:rotate-0 transition-transform duration-500">
                    💎
                  </div>
                  <div>
                    <h3 class="text-3xl font-black text-slate-800">{{ product.name }}</h3>
                    <p class="text-slate-400 font-medium">Diseño interactivo de alta gama</p>
                  </div>
                </div>
              </div>
            </template>

            <!-- Badges -->
            <div v-if="product.tier_level" class="absolute top-6 left-6 flex gap-2">
              <span class="bg-primary text-white px-4 py-1.5 rounded-full text-xs font-black tracking-widest uppercase shadow-lg shadow-primary/20">
                {{ translateTier(product.tier_level) }}
              </span>
            </div>
          </div>

          <!-- Description Section -->
          <div class="bg-white rounded-[2rem] p-10 border border-slate-100 shadow-sm space-y-6 w-full">
            <h4 class="text-xl font-black text-slate-900 border-b border-slate-50 pb-4">Acerca de este diseño</h4>
            <p class="text-slate-500 leading-relaxed text-lg">
              {{ product.description || 'Este diseño ha sido meticulosamente creado para reflejar elegancia y modernidad. Con una interfaz fluida y optimizada para dispositivos móviles, tus invitados quedarán maravillados desde el primer segundo.' }}
            </p>
            <div class="grid grid-cols-2 md:grid-cols-3 gap-6 pt-4">
              <div v-for="feat in dynamicFeatures" :key="feat.name" class="flex flex-col items-center text-center gap-2 p-5 rounded-3xl bg-slate-50 border border-slate-100/50 hover:bg-slate-100/30 transition-colors">
                <span class="text-3xl">{{ feat.icon }}</span>
                <span class="text-[10px] font-black text-slate-900 uppercase tracking-widest mt-1">{{ feat.name }}</span>
                <span class="text-[9px] text-slate-400 font-bold uppercase tracking-tight">{{ feat.desc }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Right: Purchase Sidebar -->
        <div class="lg:col-span-5 space-y-8 sticky top-8">
          <div class="bg-white rounded-[2.5rem] p-10 shadow-2xl shadow-slate-200/50 border border-slate-100 space-y-8">
            <div class="space-y-2">
              <h1 class="text-4xl font-black text-slate-900">{{ product.name }}</h1>
            </div>

            <!-- Addon Selector Integration -->
            <AddonSelector :addons="availableAddons" v-model:selectedIds="selectedAddonIds" />

            <!-- Price Breakdown -->
            <div class="bg-slate-950 rounded-3xl p-8 text-white space-y-4">
              <div class="flex justify-between items-center text-slate-400 text-sm font-bold uppercase tracking-widest">
                <span>Total estimado</span>
                <span class="text-primary">MXN</span>
              </div>
              <div class="flex items-baseline gap-2">
                <span class="text-5xl font-black">${{ totalPrice }}</span>
              </div>
              
              <div class="pt-6 space-y-3">
                <button class="btn btn-primary btn-lg w-full rounded-2xl h-16 text-lg font-black shadow-lg shadow-primary/20" @click="buyNow">
                  Continuar al Pago
                </button>
                <a
                  v-if="product.has_template && product.template_slug"
                  :href="`/i/${product.template_slug}`"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="btn btn-outline border-slate-700 text-white hover:bg-slate-800 hover:border-slate-600 w-full rounded-2xl h-12 font-bold"
                >
                  👁️ Ver Demo en Vivo
                </a>
                <button v-if="product.has_template" type="button" class="btn btn-ghost w-full text-slate-300 hover:text-white rounded-2xl" @click="isModalOpen = true">
                  ✨ Probar Demo Gratis
                </button>
              </div>
            </div>

            <p class="text-center text-[10px] text-slate-400 font-bold uppercase tracking-widest px-4 leading-relaxed">
              Compra 100% segura. Acceso instantáneo al editor tras el pago exitoso.
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- Quick Draft Modal -->
    <QuickDraftModal 
      :isOpen="isModalOpen" 
      :productId="product?.id" 
      @close="isModalOpen = false" 
      @success="handleSandboxSuccess" 
    />
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useToast } from 'vue-toastification';
import { catalogService } from '@/modules/ecommerce/services/catalogService';
import AddonSelector from '../components/AddonSelector.vue';
import QuickDraftModal from '../components/QuickDraftModal.vue';
import CoverBlock from '@/modules/engine/components/CoverBlock.vue';

const getCoverConfig = (templateConfig) => {
  if (!templateConfig) return {};
  // La configuración real de la portada siempre se guarda en la raíz (templateConfig.cover)
  // por la arquitectura reactiva del Studio, sin importar si existe en el array de blocks.
  let config = templateConfig.cover || {};
  
  if (Array.isArray(templateConfig.blocks) && Object.keys(config).length === 0) {
    const coverBlock = templateConfig.blocks.find(b => b.type === 'CoverBlock');
    if (coverBlock && coverBlock.config) {
      config = coverBlock.config;
    }
  }
  return config;
};

const getThemeVariables = (templateConfig) => {
  if (!templateConfig) return {};
  const theme = templateConfig.theme || {};
  const h = theme.hue || 38;      // Golden hue
  const s = theme.saturation || '80%';
  const l = theme.lightness || '50%';

  return {
    '--p': `${h} ${s} ${l}`, // Primary brand color variable
  };
};

const route = useRoute();
const router = useRouter();
const toast = useToast();

const product = ref(null);
const availableAddons = ref([]);
const selectedAddonIds = ref([]);
const isModalOpen = ref(false);

const translateTier = (tier) => {
  const map = {
    BASIC: 'Básico',
    STANDARD: 'Standard',
    PREMIUM: 'Premium'
  };
  return map[String(tier || '').toUpperCase()] || tier;
};

const totalPrice = computed(() => {
  if (!product.value) return 0;
  const base = parseFloat(product.value.base_price) || 0;
  const addonsTotal = selectedAddonIds.value.reduce((acc, id) => {
    const addon = availableAddons.value.find(a => a.id === id);
    return acc + (addon ? parseFloat(addon.base_price) || 0 : 0);
  }, 0);
  return base + addonsTotal;
});

const dynamicFeatures = computed(() => {
  if (!product.value) return [];

  const templateConfig = product.value.template_config || {};
  const blocks = templateConfig.blocks;
  const blockMap = {
    CoverBlock: { name: 'Portada Impactante', icon: '🎨', desc: 'Diseño visual de inicio' },
    CountdownTimer: { name: 'Cuenta Regresiva', icon: '🕰️', desc: 'Para el gran día' },
    LocationBlock: { name: 'Ubicación y Mapas', icon: '📍', desc: 'Rutas e indicaciones' },
    RsvpFormBlock: { name: 'Confirmación RSVP', icon: '✉️', desc: 'Control de asistencia' },
    DressCodeBlock: { name: 'Código de Vestimenta', icon: '👔', desc: 'Sugerencias de estilo' },
    PhotoCarouselBlock: { name: 'Galería de Fotos', icon: '📸', desc: 'Tus mejores momentos' },
    TimelineBlock: { name: 'Itinerario', icon: '📅', desc: 'Cronograma del evento' },
    GiftTableBlock: { name: 'Mesa de Regalos', icon: '🎁', desc: 'Sugerencias y detalles' },
    ProtocolWordsBlock: { name: 'Mensaje Especial', icon: '💌', desc: 'Palabras de bienvenida' },
    InvitationTextBlock: { name: 'Texto de Invitación', icon: '📝', desc: 'Detalles del evento' }
  };

  const features = [];
  const seen = new Set();

  if (Array.isArray(blocks) && blocks.length > 0) {
    blocks.forEach((block) => {
      if (block.visible === false) return;
      const type = block.type;
      if (blockMap[type] && !seen.has(type)) {
        features.push(blockMap[type]);
        seen.add(type);
      }
    });
  }

  if (templateConfig.has_music === true || templateConfig.music?.has_music === true) {
    if (!seen.has('__music__')) {
      features.push({ name: 'Música de Fondo', icon: '🎵', desc: 'Banda sonora personalizada' });
      seen.add('__music__');
    }
  }

  if (templateConfig.envelope_type || templateConfig.envelope) {
    if (!seen.has('__envelope__')) {
      features.push({ name: 'Sobre Interactivo 3D', icon: '💌', desc: 'Apertura animada' });
      seen.add('__envelope__');
    }
  }

  if (features.length > 0) {
    if (product.value.tier_level === 'PREMIUM' && features.length < 6) {
      features.push({ name: 'Compartido Premium', icon: '🔗', desc: 'Vista optimizada en redes' });
    }
    return features.slice(0, 9);
  }

  // Fallback si no hay config de bloques
  const tier = product.value.tier_level;
  if (tier === 'PREMIUM') {
    return [
      { name: 'RSVP Avanzado', icon: '✉️', desc: 'Alergias, menú y pases' },
      { name: 'Música de Fondo', icon: '🎵', desc: 'Sube y recorta tu canción' },
      { name: 'Contador', icon: '🕰️', desc: 'Cuenta regresiva' },
      { name: 'Cronograma', icon: '📅', desc: 'Línea de tiempo' },
      { name: 'Sobre Interactivo 3D', icon: '💌', desc: 'Apertura interactiva' },
      { name: 'Compartido Premium', icon: '🔗', desc: 'Vista en redes optimizada' }
    ];
  } else if (tier === 'STANDARD') {
    return [
      { name: 'RSVP en Panel', icon: '✉️', desc: 'Control en tiempo real' },
      { name: 'Música de Fondo', icon: '🎵', desc: 'Sube tu propia canción' },
      { name: 'Contador', icon: '🕰️', desc: 'Cuenta regresiva' },
      { name: 'Temas', icon: '🎨', desc: 'Colores personalizables' }
    ];
  } else {
    return [
      { name: 'RSVP WhatsApp', icon: '🟢', desc: 'Confirmación directa' },
      { name: 'Diseño Básico', icon: '✨', desc: 'Lienzo moderno' }
    ];
  }
});

onMounted(async () => {
  window.scrollTo(0, 0);
  try {
    const productId = route.params.id;
    const [detailResult, listResult] = await Promise.allSettled([
      catalogService.fetchProductById(productId),
      catalogService.fetchProducts()
    ]);

    const allProducts =
      listResult.status === 'fulfilled' && Array.isArray(listResult.value?.data)
        ? listResult.value.data
        : [];

    if (detailResult.status === 'fulfilled' && detailResult.value?.data) {
      product.value = detailResult.value.data;
    } else if (allProducts.length > 0) {
      product.value = allProducts.find(p => String(p.id) === String(productId)) || null;
    }

    availableAddons.value = allProducts.filter(
      p => p.product_type === 'SERVICE' && p.is_active && String(p.id) !== String(product.value?.id)
    );

    if (!product.value) {
      toast.error('Producto no encontrado');
      router.push('/catalog');
    }
  } catch (error) {
    toast.error('Error al cargar detalles');
  }
});

const handleSandboxSuccess = (deployment) => {
  isModalOpen.value = false;
  // Guardamos en localStorage para persistencia anónima y vinculación del diseño correcto
  localStorage.setItem('pending_sandbox_id', String(deployment.id));
  if (product.value?.id) {
    localStorage.setItem('pending_sandbox_product_id', String(product.value.id));
  }

  // Abrimos en nueva pestaña
  window.open(`/i/${deployment.slug}`, '_blank');
};

const buyNow = () => {
  localStorage.setItem('selected_addon_ids', JSON.stringify(selectedAddonIds.value));
  router.push({ name: 'checkout', params: { id: product.value.id } });
};
</script>

<style scoped>
/* Estilos manuales eliminados. Tailwind se encarga de todo. */
.scrollbar-none::-webkit-scrollbar {
  display: none;
}
.scrollbar-none {
  -ms-overflow-style: none;  /* IE and Edge */
  scrollbar-width: none;  /* Firefox */
}
</style>

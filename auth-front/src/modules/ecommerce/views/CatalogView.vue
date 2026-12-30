<template>
  <div class="min-h-screen bg-slate-50">
    <HeroBanner @explore="scrollToCatalog" />

    <div ref="catalogSection" class="container mx-auto px-4 sm:px-6 py-14 sm:py-20 space-y-10 sm:space-y-12">
      <!-- Breadcrumbs -->
      <nav class="flex text-xs sm:text-sm font-bold uppercase tracking-widest text-slate-400">
        <router-link to="/" class="hover:text-primary transition-colors">Inicio</router-link>
        <span class="mx-2">/</span>
        <span class="text-slate-600">Catálogo</span>
      </nav>

      <!-- Encabezado -->
      <div class="text-center max-w-3xl mx-auto space-y-4">
        <h2 class="text-3xl sm:text-4xl font-black text-slate-900 tracking-tight">Colecciones Exclusivas</h2>
        <p class="text-base sm:text-lg text-slate-500 leading-relaxed">
          Seleccionamos cuidadosamente cada diseño para garantizar que tu evento comience con la elegancia que merece.
        </p>
        <div class="w-20 h-1.5 bg-primary mx-auto rounded-full"></div>
      </div>

      <!-- Barra de herramientas compacta y moderna -->
      <section
        aria-label="Filtros del catálogo"
        class="bg-white rounded-3xl p-4 sm:p-6 shadow-sm border border-slate-200 space-y-4"
      >
        <div class="grid grid-cols-1 md:grid-cols-12 gap-3 sm:gap-4 items-center">
          <!-- Buscador -->
          <div class="md:col-span-5 relative">
            <label for="catalog-search" class="sr-only">Buscar diseños</label>
            <svg
              class="w-5 h-5 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M21 21l-4.35-4.35M17 11a6 6 0 11-12 0 6 6 0 0112 0z"
              />
            </svg>
            <input
              id="catalog-search"
              v-model="searchQuery"
              type="search"
              placeholder="Buscar diseños..."
              class="input input-bordered w-full pl-11 pr-10 h-11 rounded-2xl bg-slate-50 border-slate-200 text-slate-800 text-sm font-medium focus:bg-white focus:border-primary"
            />
            <button
              v-if="searchQuery"
              type="button"
              aria-label="Limpiar búsqueda"
              @click="searchQuery = ''"
              class="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-700 text-xs font-bold px-1.5 py-0.5 rounded-full"
            >
              ✕
            </button>
          </div>

          <!-- Filtro por Plan / Tier -->
          <div class="md:col-span-4">
            <label for="catalog-tier" class="sr-only">Filtrar por plan</label>
            <select
              id="catalog-tier"
              v-model="selectedTier"
              aria-label="Filtrar por plan"
              class="select select-bordered w-full h-11 min-h-0 rounded-2xl bg-slate-50 border-slate-200 text-slate-700 text-sm font-bold focus:bg-white focus:border-primary"
            >
              <option value="ALL">Plan: Todos</option>
              <option value="BASIC">Plan: Básico</option>
              <option value="STANDARD">Plan: Standard</option>
              <option value="PREMIUM">Plan: Premium</option>
            </select>
          </div>

          <!-- Ordenamiento -->
          <div class="md:col-span-3">
            <label for="catalog-sort" class="sr-only">Ordenar por</label>
            <select
              id="catalog-sort"
              v-model="selectedSort"
              aria-label="Ordenar por"
              class="select select-bordered w-full h-11 min-h-0 rounded-2xl bg-slate-50 border-slate-200 text-slate-700 text-sm font-bold focus:bg-white focus:border-primary"
            >
              <option value="featured">Orden: Destacados</option>
              <option value="price_asc">Menor precio</option>
              <option value="price_desc">Mayor precio</option>
            </select>
          </div>
        </div>

        <!-- Fila inferior: Filtro por Tipo + contador y reset -->
        <div class="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-2 border-t border-slate-100">
          <div class="flex flex-wrap items-center gap-2" role="group" aria-label="Filtrar por tipo">
            <button
              v-for="cat in categoryOptions"
              :key="cat.value"
              type="button"
              @click="selectedCategory = cat.value"
              class="btn btn-sm rounded-full px-4 font-bold transition-all duration-200"
              :class="
                selectedCategory === cat.value
                  ? 'btn-primary shadow-md shadow-primary/20'
                  : 'btn-ghost bg-slate-100 text-slate-600 hover:bg-slate-200'
              "
            >
              {{ cat.label }}
            </button>
          </div>

          <div class="flex items-center justify-between md:justify-end gap-3 text-xs font-bold text-slate-500">
            <span v-if="!loading">
              {{ filteredProducts.length }}
              {{ filteredProducts.length === 1 ? 'resultado' : 'resultados' }}
            </span>
            <button
              v-if="hasActiveFilters"
              type="button"
              @click="clearFilters"
              class="text-primary hover:underline font-black uppercase tracking-wider text-[11px]"
            >
              Limpiar filtros
            </button>
          </div>
        </div>
      </section>

      <!-- Estado de carga -->
      <div v-if="loading" class="flex justify-center py-16">
        <span class="loading loading-spinner loading-lg text-primary"></span>
      </div>

      <!-- Catálogo realmente vacío -->
      <div
        v-else-if="products.length === 0"
        class="bg-white p-12 rounded-3xl shadow-sm border border-slate-200 text-center"
      >
        <div class="text-5xl mb-4">🛍️</div>
        <h3 class="text-xl font-bold text-slate-800">Próximamente</h3>
        <p class="text-slate-500 mt-2">Aún no hay productos disponibles en el catálogo.</p>
      </div>

      <!-- Sin resultados con los filtros actuales -->
      <div
        v-else-if="filteredProducts.length === 0"
        class="bg-white p-10 sm:p-14 rounded-3xl shadow-sm border border-slate-200 text-center space-y-4 max-w-xl mx-auto"
      >
        <div class="text-5xl">🔍</div>
        <h3 class="text-xl font-black text-slate-900">No encontramos coincidencias</h3>
        <p class="text-slate-500 text-sm leading-relaxed">
          Prueba con otra búsqueda o restablece los filtros para explorar toda nuestra colección.
        </p>
        <div class="pt-2">
          <button
            type="button"
            @click="clearFilters"
            class="btn btn-primary rounded-full px-6 font-bold shadow-md shadow-primary/20"
          >
            Limpiar filtros
          </button>
        </div>
      </div>

      <!-- Grid de tarjetas mobile-first con información siempre visible -->
      <div
        v-else
        class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6 sm:gap-8"
      >
        <article
          v-for="product in filteredProducts"
          :key="product.id"
          data-testid="catalog-product-card"
          class="group bg-white rounded-3xl border border-slate-200 shadow-sm hover:shadow-xl hover:-translate-y-1 transition-all duration-300 overflow-hidden flex flex-col"
        >
          <!-- Área visual superior (clic abre vista rápida) -->
          <div
            role="button"
            tabindex="0"
            @click="openProductModal(product)"
            @keydown.enter.prevent="openProductModal(product)"
            class="relative bg-slate-900 aspect-[4/5] w-full overflow-hidden cursor-pointer"
          >
            <CatalogCardPreview
              v-if="product.has_template && product.template_config"
              :template-config="product.template_config"
              :thumbnail-url="product.thumbnail_url || ''"
              :fallback-title="product.name"
            />

            <template v-else>
              <img
                v-if="product.thumbnail_url"
                :src="product.thumbnail_url"
                :alt="product.name"
                loading="lazy"
                class="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
              />
              <div
                v-else
                class="w-full h-full bg-gradient-to-br from-slate-900 via-slate-800 to-slate-950 flex items-center justify-center"
              >
                <span class="text-6xl group-hover:scale-105 transition-transform duration-500 ease-out">💎</span>
              </div>
            </template>

            <!-- Badges superiores siempre visibles -->
            <div class="absolute top-3.5 left-3.5 right-3.5 z-20 flex items-center justify-between gap-2 pointer-events-none">
              <span
                v-if="product.tier_level"
                data-testid="product-tier-badge"
                class="px-3 py-1 rounded-full text-[10px] font-black uppercase tracking-wider shadow-sm"
                :class="getTierBadgeClass(product.tier_level)"
              >
                {{ translateTier(product.tier_level) }}
              </span>
              <span
                class="ml-auto bg-slate-950/85 border border-white/20 backdrop-blur-md text-white px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider shadow-sm"
              >
                {{ translateType(product.product_type) }}
              </span>
            </div>

            <!-- Botón sutil de vista rápida -->
            <div class="absolute bottom-3 right-3 z-20">
              <span
                class="inline-flex items-center gap-1 bg-slate-950/75 group-hover:bg-white group-hover:text-slate-950 text-white backdrop-blur-md px-3 py-1.5 rounded-full text-[10px] font-bold uppercase tracking-wider shadow-md transition-colors"
              >
                Vista rápida
              </span>
            </div>
          </div>

          <!-- Información y acciones siempre visibles (mobile-first) -->
          <div class="p-5 flex-1 flex flex-col justify-between gap-4 bg-white">
            <div class="space-y-2">
              <div class="flex items-start justify-between gap-3">
                <h3 class="text-lg font-black text-slate-900 leading-snug line-clamp-2">
                  {{ product.name }}
                </h3>
                <span
                  data-testid="product-price"
                  class="shrink-0 font-black text-base px-2.5 py-1 rounded-xl"
                  :class="
                    isFreeProduct(product.base_price)
                      ? 'bg-emerald-50 text-emerald-700'
                      : 'bg-slate-100 text-slate-900'
                  "
                >
                  {{ formatPrice(product.base_price) }}
                </span>
              </div>

              <p class="text-xs sm:text-sm text-slate-500 line-clamp-2 leading-relaxed">
                {{ product.description || 'Diseño interactivo optimizado para lucir increíble en cualquier dispositivo.' }}
              </p>
            </div>

            <div class="flex items-center gap-2.5 pt-2 border-t border-slate-100">
              <button
                v-if="product.product_type === 'DIGITAL' && product.template_slug"
                type="button"
                @click.stop="handlePreview(product)"
                class="btn btn-sm btn-outline flex-1 rounded-xl h-10 border-slate-300 text-slate-700 hover:bg-slate-100 hover:text-slate-900 hover:border-slate-400 font-bold"
              >
                Ver Demo
              </button>
              <button
                type="button"
                @click.stop="handleBuy(product)"
                class="btn btn-sm btn-primary flex-1 rounded-xl h-10 font-black shadow-sm shadow-primary/20"
              >
                Ver Detalles
              </button>
            </div>
          </div>
        </article>
      </div>

      <!-- Modal de Vista Rápida Mejorado -->
      <div
        v-if="isDetailsModalOpen && selectedProductForModal"
        class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm"
        @click.self="closeProductModal"
      >
        <div
          class="bg-white rounded-[2rem] max-w-lg w-full overflow-hidden shadow-2xl border border-slate-200 animate-fade-in-up"
        >
          <!-- Encabezado visual del modal -->
          <div class="h-52 bg-slate-900 relative overflow-hidden flex items-center justify-center">
            <CatalogCardPreview
              v-if="selectedProductForModal.has_template && selectedProductForModal.template_config"
              :template-config="selectedProductForModal.template_config"
              :thumbnail-url="selectedProductForModal.thumbnail_url || ''"
              :fallback-title="selectedProductForModal.name"
              :compact="true"
            />
            <template v-else>
              <img
                v-if="selectedProductForModal.thumbnail_url"
                :src="selectedProductForModal.thumbnail_url"
                :alt="selectedProductForModal.name"
                loading="lazy"
                class="absolute inset-0 w-full h-full object-cover"
              />
              <div
                v-else
                class="absolute inset-0 bg-gradient-to-br from-slate-900 via-slate-800 to-slate-950 flex items-center justify-center"
              >
                <span class="text-5xl">💎</span>
              </div>
            </template>

            <div class="absolute inset-0 bg-gradient-to-t from-slate-950 via-slate-950/20 to-transparent pointer-events-none"></div>

            <!-- Botón cerrar -->
            <button
              type="button"
              aria-label="Cerrar vista rápida"
              @click="closeProductModal"
              class="absolute top-4 right-4 z-20 w-9 h-9 flex items-center justify-center bg-slate-950/50 hover:bg-slate-950/80 text-white rounded-full backdrop-blur-md transition-colors border-none cursor-pointer"
            >
              ✕
            </button>

            <!-- Badges y título -->
            <div class="absolute bottom-4 left-6 right-6 z-20 text-white">
              <div class="flex flex-wrap items-center gap-2 mb-1.5">
                <span
                  v-if="selectedProductForModal.tier_level"
                  class="px-2.5 py-0.5 rounded-full text-[10px] font-black uppercase tracking-wider"
                  :class="getTierBadgeClass(selectedProductForModal.tier_level)"
                >
                  {{ translateTier(selectedProductForModal.tier_level) }}
                </span>
                <span class="bg-slate-900/80 text-slate-200 text-[10px] font-bold uppercase tracking-wider px-2.5 py-0.5 rounded-full">
                  {{ translateType(selectedProductForModal.product_type) }}
                </span>
              </div>
              <h3 class="text-2xl font-black leading-tight">{{ selectedProductForModal.name }}</h3>
            </div>
          </div>

          <!-- Cuerpo del modal -->
          <div class="p-6 sm:p-8 space-y-6">
            <div class="space-y-2">
              <h4 class="text-xs font-bold uppercase tracking-wider text-slate-400">Descripción</h4>
              <p class="text-slate-600 text-sm leading-relaxed">
                {{
                  selectedProductForModal.description ||
                  'Una pieza maestra diseñada para cautivar a tus invitados desde el primer clic.'
                }}
              </p>
            </div>

            <!-- Resumen de precio y tipo -->
            <div class="flex items-center justify-between p-4 rounded-2xl bg-slate-50 border border-slate-200">
              <div>
                <span class="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Precio</span>
                <p
                  class="text-2xl sm:text-3xl font-black"
                  :class="isFreeProduct(selectedProductForModal.base_price) ? 'text-emerald-600' : 'text-slate-950'"
                >
                  {{ formatPrice(selectedProductForModal.base_price) }}
                </p>
              </div>
              <div v-if="selectedProductForModal.has_template" class="text-right">
                <span class="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Experiencia</span>
                <p class="text-sm font-black text-amber-600">Interactivo Digital</p>
              </div>
            </div>

            <!-- Acciones del modal -->
            <div class="flex flex-col sm:flex-row gap-3 pt-1">
              <button
                v-if="selectedProductForModal.product_type === 'DIGITAL' && selectedProductForModal.template_slug"
                type="button"
                class="btn btn-outline flex-1 rounded-xl h-12 font-bold hover:bg-slate-100 hover:text-slate-900 border-slate-300 text-slate-700"
                @click="handlePreviewFromModal"
              >
                Ver Demo
              </button>
              <button
                type="button"
                class="btn btn-primary flex-1 rounded-xl h-12 font-black shadow-lg shadow-primary/20"
                @click="handleBuyFromModal"
              >
                Ver Detalles
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { useToast } from 'vue-toastification';
import { catalogService } from '@/modules/ecommerce/services/catalogService';
import HeroBanner from '../components/HeroBanner.vue';
import CatalogCardPreview from '../components/CatalogCardPreview.vue';

const VALID_CATEGORIES = ['ALL', 'DIGITAL', 'SERVICE'];
const VALID_TIERS = ['ALL', 'BASIC', 'STANDARD', 'PREMIUM'];
const VALID_SORTS = ['featured', 'price_asc', 'price_desc'];

const categoryOptions = [
  { value: 'ALL', label: 'Todos' },
  { value: 'DIGITAL', label: 'Invitaciones Digitales' },
  { value: 'SERVICE', label: 'Servicios a Medida' }
];

const route = useRoute();
const router = useRouter();
const toast = useToast();

const products = ref([]);
const loading = ref(true);
const catalogSection = ref(null);

const searchQuery = ref('');
const selectedCategory = ref('ALL');
const selectedTier = ref('ALL');
const selectedSort = ref('featured');

const selectedProductForModal = ref(null);
const isDetailsModalOpen = ref(false);

const normalizeQueryValue = (val) => {
  if (Array.isArray(val)) return val[0] || '';
  return typeof val === 'string' ? val : '';
};

const syncFiltersFromRoute = (query = {}) => {
  const q = normalizeQueryValue(query.q);
  const rawCategory = normalizeQueryValue(query.tipo || query.type || 'ALL').toUpperCase();
  const rawTier = normalizeQueryValue(query.plan || query.tier || 'ALL').toUpperCase();
  const rawSort = normalizeQueryValue(query.orden || query.sort || 'featured');

  searchQuery.value = q;
  selectedCategory.value = VALID_CATEGORIES.includes(rawCategory) ? rawCategory : 'ALL';
  selectedTier.value = VALID_TIERS.includes(rawTier) ? rawTier : 'ALL';
  selectedSort.value = VALID_SORTS.includes(rawSort) ? rawSort : 'featured';
};

// Inicializar filtros desde route.query antes de montar
syncFiltersFromRoute(route.query);

watch(
  () => route.query,
  (newQuery) => {
    syncFiltersFromRoute(newQuery);
  }
);

watch([searchQuery, selectedCategory, selectedTier, selectedSort], () => {
  const nextQuery = {};
  const trimmedSearch = searchQuery.value.trim();

  if (trimmedSearch) nextQuery.q = trimmedSearch;
  if (selectedCategory.value !== 'ALL') nextQuery.tipo = selectedCategory.value;
  if (selectedTier.value !== 'ALL') nextQuery.plan = selectedTier.value;
  if (selectedSort.value !== 'featured') nextQuery.orden = selectedSort.value;

  const currentComparable = {};
  const currQ = normalizeQueryValue(route.query?.q).trim();
  const currTipo = normalizeQueryValue(route.query?.tipo || route.query?.type).toUpperCase();
  const currPlan = normalizeQueryValue(route.query?.plan || route.query?.tier).toUpperCase();
  const currOrden = normalizeQueryValue(route.query?.orden || route.query?.sort);

  if (currQ) currentComparable.q = currQ;
  if (currTipo && currTipo !== 'ALL') currentComparable.tipo = currTipo;
  if (currPlan && currPlan !== 'ALL') currentComparable.plan = currPlan;
  if (currOrden && currOrden !== 'featured') currentComparable.orden = currOrden;

  if (JSON.stringify(nextQuery) !== JSON.stringify(currentComparable)) {
    router.replace({ query: nextQuery });
  }
});

const hasActiveFilters = computed(() => {
  return (
    searchQuery.value.trim() !== '' ||
    selectedCategory.value !== 'ALL' ||
    selectedTier.value !== 'ALL' ||
    selectedSort.value !== 'featured'
  );
});

const clearFilters = () => {
  searchQuery.value = '';
  selectedCategory.value = 'ALL';
  selectedTier.value = 'ALL';
  selectedSort.value = 'featured';
};

const openProductModal = (product) => {
  selectedProductForModal.value = product;
  isDetailsModalOpen.value = true;
};

const closeProductModal = () => {
  selectedProductForModal.value = null;
  isDetailsModalOpen.value = false;
};

const handlePreviewFromModal = () => {
  if (selectedProductForModal.value) {
    handlePreview(selectedProductForModal.value);
  }
};

const handleBuyFromModal = () => {
  if (selectedProductForModal.value) {
    handleBuy(selectedProductForModal.value);
    closeProductModal();
  }
};

const scrollToCatalog = () => {
  catalogSection.value?.scrollIntoView({ behavior: 'smooth' });
};

const loadProducts = async () => {
  loading.value = true;
  try {
    const response = await catalogService.fetchProducts();
    const rawList = Array.isArray(response?.data) ? response.data : [];
    // Filtramos solo los productos activos. Si es DIGITAL, debe tener plantilla para mostrarse en el catálogo principal de diseños.
    products.value = rawList.filter(
      (p) =>
        p.is_active &&
        ['DIGITAL', 'PHYSICAL', 'SERVICE'].includes(p.product_type) &&
        (p.product_type !== 'DIGITAL' || p.has_template)
    );
  } catch (error) {
    toast.error('Ocurrió un error al cargar el catálogo de productos.');
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  loadProducts();
});

const filteredProducts = computed(() => {
  const term = searchQuery.value.trim().toLowerCase();

  const matches = products.value.filter((product) => {
    if (selectedCategory.value !== 'ALL' && product.product_type !== selectedCategory.value) {
      return false;
    }

    if (selectedTier.value !== 'ALL') {
      const productTier = String(product.tier_level || '').toUpperCase();
      if (productTier !== selectedTier.value) {
        return false;
      }
    }

    if (term) {
      const name = String(product.name || '').toLowerCase();
      const desc = String(product.description || '').toLowerCase();
      if (!name.includes(term) && !desc.includes(term)) {
        return false;
      }
    }

    return true;
  });

  const sorted = [...matches];
  if (selectedSort.value === 'price_asc') {
    sorted.sort((a, b) => Number(a.base_price || 0) - Number(b.base_price || 0));
  } else if (selectedSort.value === 'price_desc') {
    sorted.sort((a, b) => Number(b.base_price || 0) - Number(a.base_price || 0));
  } else {
    // Destacados: priorizar display_pcard o is_featured_on_landing preservando orden original
    sorted.sort((a, b) => {
      const aFeatured = a.display_pcard || a.is_featured_on_landing ? 1 : 0;
      const bFeatured = b.display_pcard || b.is_featured_on_landing ? 1 : 0;
      return bFeatured - aFeatured;
    });
  }

  return sorted;
});

const isFreeProduct = (price) => {
  const numeric = Number(price);
  return !Number.isFinite(numeric) || numeric <= 0;
};

const formatPrice = (price) => {
  const numeric = Number(price);
  if (!Number.isFinite(numeric) || numeric <= 0) {
    return 'Gratis';
  }
  const hasDecimals = numeric % 1 !== 0;
  const formatted = numeric.toLocaleString('es-MX', {
    minimumFractionDigits: hasDecimals ? 2 : 0,
    maximumFractionDigits: 2
  });
  return `$${formatted} MXN`;
};

const translateTier = (tier) => {
  const tierMap = {
    BASIC: 'Básico',
    STANDARD: 'Standard',
    PREMIUM: 'Premium'
  };
  return tierMap[String(tier || '').toUpperCase()] || tier;
};

const getTierBadgeClass = (tier) => {
  const normalized = String(tier || '').toUpperCase();
  if (normalized === 'PREMIUM') return 'bg-amber-400 text-slate-950';
  if (normalized === 'STANDARD') return 'bg-indigo-600 text-white';
  return 'bg-slate-800 text-white';
};

const translateType = (type) => {
  const typeMap = {
    DIGITAL: 'Digital',
    SERVICE: 'Servicio a Medida',
    PHYSICAL: 'Físico'
  };
  return typeMap[type] || type;
};

const handleBuy = (product) => {
  router.push({ name: 'product-detail', params: { id: product.id } });
};

const handlePreview = (product) => {
  if (product.product_type !== 'DIGITAL') {
    toast.info('Las demos en vivo solo están disponibles para invitaciones digitales.');
    return;
  }

  if (!product.template_slug) {
    toast.info('Este diseño no cuenta con una demo en vivo actualmente.');
    return;
  }

  window.open(`/i/${product.template_slug}`, '_blank');
};
</script>

<style scoped>
.animate-fade-in-up {
  animation: fadeInUp 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}

@keyframes fadeInUp {
  from {
    opacity: 0;
    transform: translateY(20px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
</style>

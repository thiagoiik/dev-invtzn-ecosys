import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { reactive } from 'vue';
import CatalogView from '../CatalogView.vue';
import CatalogCardPreview from '../../components/CatalogCardPreview.vue';
import { catalogService } from '@/modules/ecommerce/services/catalogService';

const mockPush = vi.fn();
const mockReplace = vi.fn();
const mockRoute = reactive({ query: {} });
const mockToastError = vi.fn();
const mockToastInfo = vi.fn();

vi.mock('vue-router', () => ({
  useRoute: () => mockRoute,
  useRouter: () => ({
    push: mockPush,
    replace: mockReplace
  })
}));

vi.mock('vue-toastification', () => ({
  useToast: () => ({
    error: mockToastError,
    info: mockToastInfo
  })
}));

vi.mock('@/modules/ecommerce/services/catalogService', () => ({
  catalogService: {
    fetchProducts: vi.fn()
  }
}));

const sampleProducts = [
  {
    id: 1,
    name: 'Boda Imperial Oro',
    description: 'Elegancia clásica con detalles dorados y sobre 3D.',
    product_type: 'DIGITAL',
    tier_level: 'PREMIUM',
    base_price: '799.00',
    is_active: true,
    has_template: true,
    template_slug: 'boda-imperial-oro',
    display_pcard: true,
    template_config: {
      theme: { hue: 42, saturation: '85%', lightness: '52%' },
      cover: {
        headerLabel: 'Nuestra Boda',
        title: 'Sofía & Mateo',
        subtitle: 'Acompáñanos en este día inolvidable',
        date: '15 NOVIEMBRE 2026',
        posterUrl: 'https://cdn.example.com/poster.jpg',
        videoUrl: 'https://cdn.example.com/video.mp4',
        mediaType: 'video'
      }
    }
  },
  {
    id: 2,
    name: 'XV Años Jardín Botánico',
    description: 'Diseño floral fresco para celebraciones al aire libre.',
    product_type: 'DIGITAL',
    tier_level: 'STANDARD',
    base_price: '399.00',
    is_active: true,
    has_template: true,
    template_slug: 'xv-jardin-botanico',
    template_config: {
      cover: {
        title: 'Valentina XV',
        date: '20 DICIEMBRE 2026'
      }
    }
  },
  {
    id: 3,
    name: 'Invitación Minimal Gratis',
    description: 'Plantilla básica gratuita lista para compartir.',
    product_type: 'DIGITAL',
    tier_level: 'BASIC',
    base_price: '0.00',
    is_active: true,
    has_template: true,
    template_slug: 'minimal-gratis',
    template_config: {
      cover: {
        title: 'Ana & Luis'
      }
    }
  },
  {
    id: 4,
    name: 'Diseño Concierge a Medida',
    description: 'Desarrollo completamente personalizado por nuestro equipo.',
    product_type: 'SERVICE',
    tier_level: 'PREMIUM',
    base_price: '2499.00',
    is_active: true,
    has_template: false,
    template_slug: null
  },
  {
    id: 5,
    name: 'Pase Sin Plantilla',
    description: 'No debe aparecer en el catálogo digital de diseños.',
    product_type: 'DIGITAL',
    tier_level: 'STANDARD',
    base_price: '299.00',
    is_active: true,
    has_template: false,
    template_slug: null
  }
];

const mountCatalog = async (initialQuery = {}) => {
  mockRoute.query = { ...initialQuery };
  catalogService.fetchProducts.mockResolvedValue({ data: sampleProducts });

  const wrapper = mount(CatalogView, {
    global: {
      stubs: {
        RouterLink: {
          template: '<a :href="to"><slot /></a>',
          props: ['to']
        }
      }
    }
  });

  await flushPromises();
  return wrapper;
};

describe('CatalogView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockRoute.query = {};
    mockReplace.mockImplementation(({ query }) => {
      mockRoute.query = { ...(query || {}) };
    });
  });

  it('renderiza tarjetas con título, precio, tier y acciones visibles usando CatalogCardPreview sin CoverBlock vivo', async () => {
    const wrapper = await mountCatalog();

    // Debe excluir el producto DIGITAL sin has_template (quedan 4)
    const cards = wrapper.findAll('[data-testid="catalog-product-card"]');
    expect(cards).toHaveLength(4);

    // Verifica que usa CatalogCardPreview ligero y NO renderiza <video>, <canvas> ni "Deslizar"
    const previews = wrapper.findAllComponents(CatalogCardPreview);
    expect(previews.length).toBe(3);
    expect(wrapper.find('video').exists()).toBe(false);
    expect(wrapper.find('canvas').exists()).toBe(false);
    expect(wrapper.text()).not.toContain('Deslizar');

    // Verifica títulos, badges de plan y precios claros (incluyendo "Gratis")
    expect(wrapper.text()).toContain('Boda Imperial Oro');
    expect(wrapper.text()).toContain('Premium');
    expect(wrapper.text()).toContain('$799 MXN');
    expect(wrapper.text()).toContain('Invitación Minimal Gratis');
    expect(wrapper.text()).toContain('Básico');
    expect(wrapper.text()).toContain('Gratis');
    expect(wrapper.text()).toContain('Standard');
    expect(wrapper.text()).toContain('$399 MXN');

    // Verifica acciones visibles en tarjetas
    const firstCard = cards[0];
    expect(firstCard.text()).toContain('Ver Demo');
    expect(firstCard.text()).toContain('Ver Detalles');

    // El servicio a medida no muestra "Ver Demo"
    const serviceCard = cards.find((c) => c.text().includes('Diseño Concierge a Medida'));
    expect(serviceCard.text()).not.toContain('Ver Demo');
    expect(serviceCard.text()).toContain('Ver Detalles');

    // No expone jerga técnica interna
    expect(wrapper.text()).not.toMatch(/Deployment|Sandbox|Render Engine/i);
  });

  it('filtra por búsqueda, plan/tier y tipo, sincronizando con route.query', async () => {
    const wrapper = await mountCatalog();

    // Filtro por búsqueda en descripción/nombre
    const searchInput = wrapper.find('#catalog-search');
    await searchInput.setValue('botánico');
    await flushPromises();

    expect(wrapper.findAll('[data-testid="catalog-product-card"]')).toHaveLength(1);
    expect(wrapper.text()).toContain('XV Años Jardín Botánico');
    expect(mockReplace).toHaveBeenCalledWith({ query: { q: 'botánico' } });

    // Limpiar búsqueda y filtrar por plan PREMIUM
    await searchInput.setValue('');
    const tierSelect = wrapper.find('#catalog-tier');
    await tierSelect.setValue('PREMIUM');
    await flushPromises();

    const premiumCards = wrapper.findAll('[data-testid="catalog-product-card"]');
    expect(premiumCards).toHaveLength(2);
    expect(mockReplace).toHaveBeenLastCalledWith({ query: { plan: 'PREMIUM' } });

    // Combinar con filtro por tipo SERVICE
    const serviceButton = wrapper
      .findAll('button')
      .find((b) => b.text().trim() === 'Servicios a Medida');
    await serviceButton.trigger('click');
    await flushPromises();

    const filteredCards = wrapper.findAll('[data-testid="catalog-product-card"]');
    expect(filteredCards).toHaveLength(1);
    expect(filteredCards[0].text()).toContain('Diseño Concierge a Medida');
    expect(mockReplace).toHaveBeenLastCalledWith({
      query: { tipo: 'SERVICE', plan: 'PREMIUM' }
    });
  });

  it('ordena por menor y mayor precio y permite limpiar filtros cuando no hay resultados', async () => {
    const wrapper = await mountCatalog();

    const sortSelect = wrapper.find('#catalog-sort');
    await sortSelect.setValue('price_asc');
    await flushPromises();

    const ascTitles = wrapper
      .findAll('[data-testid="catalog-product-card"] h3')
      .map((el) => el.text());
    expect(ascTitles[0]).toBe('Invitación Minimal Gratis');
    expect(ascTitles[ascTitles.length - 1]).toBe('Diseño Concierge a Medida');

    await sortSelect.setValue('price_desc');
    await flushPromises();

    const descTitles = wrapper
      .findAll('[data-testid="catalog-product-card"] h3')
      .map((el) => el.text());
    expect(descTitles[0]).toBe('Diseño Concierge a Medida');
    expect(descTitles[descTitles.length - 1]).toBe('Invitación Minimal Gratis');

    // Búsqueda sin coincidencias -> muestra estado vacío y botón Limpiar filtros
    await wrapper.find('#catalog-search').setValue('inexistente-xyz');
    await flushPromises();

    expect(wrapper.findAll('[data-testid="catalog-product-card"]')).toHaveLength(0);
    expect(wrapper.text()).toContain('No encontramos coincidencias');

    const clearBtn = wrapper
      .findAll('button')
      .find((b) => b.text().includes('Limpiar filtros'));
    await clearBtn.trigger('click');
    await flushPromises();

    expect(wrapper.findAll('[data-testid="catalog-product-card"]')).toHaveLength(4);
  });
});

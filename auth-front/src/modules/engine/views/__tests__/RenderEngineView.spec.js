import { describe, it, expect, vi, beforeEach } from 'vitest';
import { mount, flushPromises } from '@vue/test-utils';
import { reactive } from 'vue';
import RenderEngineView from '../RenderEngineView.vue';
import { engineService } from '@/modules/engine/services/engineService';
import { deploymentService } from '@/modules/ecommerce/services/deploymentService';

const mockPush = vi.fn();
const mockRoute = reactive({
  params: { slug: 'boda-imperial-demo' },
  query: {}
});

const mockAuthStore = reactive({
  role: null,
  isAuthenticated: false,
  user: null
});

const mockToastSuccess = vi.fn();
const mockToastError = vi.fn();

vi.mock('vue-router', () => ({
  useRoute: () => mockRoute,
  useRouter: () => ({
    push: mockPush
  })
}));

vi.mock('vue-toastification', () => ({
  useToast: () => ({
    success: mockToastSuccess,
    error: mockToastError
  })
}));

vi.mock('@/modules/auth/store/auth', () => ({
  useAuthStore: () => mockAuthStore
}));

vi.mock('@/modules/engine/services/engineService', () => ({
  engineService: {
    fetchDeploymentBySlug: vi.fn(),
    submitMetric: vi.fn(() => Promise.resolve())
  }
}));

vi.mock('@/modules/ecommerce/services/deploymentService', () => ({
  deploymentService: {
    createSandbox: vi.fn()
  }
}));

const activeTemplateResponse = {
  data: {
    id: 500,
    status: 'ACTIVE',
    tier_level: 'PREMIUM',
    product_id: 77,
    user_id: 1,
    custom_data: {
      envelope_type: 'classic',
      cover: {
        title: 'Sofía & Alejandro',
        date: '15 NOVIEMBRE 2026'
      }
    }
  }
};

const mountRenderView = async (response = activeTemplateResponse) => {
  engineService.fetchDeploymentBySlug.mockResolvedValue(response);

  const wrapper = mount(RenderEngineView, {
    global: {
      stubs: {
        DataLoaderLoader: { template: '<div data-testid="loader-stub">loading</div>' },
        ExpiredEventScreen: { template: '<div data-testid="expired-stub">expired</div>' },
        EnvelopeWrapper: {
          template: '<div data-testid="envelope-stub"><slot /></div>',
          props: ['type']
        },
        RenderEngineMaster: {
          template: '<div data-testid="master-stub">Live Invitation Demo</div>',
          props: ['status', 'customData', 'slug', 'deploymentId', 'tierLevel', 'ownerId', 'guestName'],
          emits: ['purchase']
        }
      }
    }
  });

  await flushPromises();
  return wrapper;
};

describe('RenderEngineView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorage.clear();
    mockAuthStore.role = null;
    mockAuthStore.isAuthenticated = false;
    mockRoute.params = { slug: 'boda-imperial-demo' };
    mockRoute.query = {};
  });

  it('muestra la invitación demo en vivo sin fricción para una plantilla ACTIVE visitada por no-staff', async () => {
    const wrapper = await mountRenderView();

    // Renderiza la invitación en vivo inmediatamente (sin ocultar tras formulario obligatorio)
    expect(wrapper.find('[data-testid="envelope-stub"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="master-stub"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="demo-personalize-modal"]').exists()).toBe(false);

    // Muestra barra flotante discreta de Vista Demo de Plantilla con ambas acciones
    const demoBar = wrapper.find('[data-testid="template-demo-bar"]');
    expect(demoBar.exists()).toBe(true);
    expect(demoBar.text()).toContain('Vista Demo de Plantilla');
    expect(demoBar.text()).toContain('Personalizar con mis datos');
    expect(demoBar.text()).toContain('Comprar este diseño');

    // Al pulsar "Personalizar con mis datos" se abre el modal con el formulario
    await wrapper.find('[data-testid="open-demo-modal-btn"]').trigger('click');
    await flushPromises();

    const modal = wrapper.find('[data-testid="demo-personalize-modal"]');
    expect(modal.exists()).toBe(true);
    expect(modal.find('form').exists()).toBe(true);
  });

  it('al pulsar "Comprar este diseño" redirige sin guardar el ID de la plantilla maestra en pending_sandbox_id', async () => {
    const wrapper = await mountRenderView();

    await wrapper.find('[data-testid="buy-template-btn"]').trigger('click');
    await flushPromises();

    expect(mockPush).toHaveBeenCalledWith('/catalog/77');
    expect(localStorage.getItem('pending_sandbox_id')).toBeNull();
    expect(localStorage.getItem('pending_sandbox_product_id')).toBeNull();
  });

  it('al personalizar la plantilla desde el modal guarda pending_sandbox_id y pending_sandbox_product_id', async () => {
    deploymentService.createSandbox.mockResolvedValue({
      data: { id: 901, slug: 'demo-ana-carlos' }
    });

    const originalLocation = window.location;
    delete window.location;
    window.location = { href: '' };

    try {
      const wrapper = await mountRenderView();

      await wrapper.find('[data-testid="open-demo-modal-btn"]').trigger('click');
      await flushPromises();

      const modal = wrapper.find('[data-testid="demo-personalize-modal"]');
      await modal.find('input[type="text"]').setValue('Ana & Carlos');
      await modal.find('input[type="date"]').setValue('2026-12-20');
      await modal.find('form').trigger('submit.prevent');
      await flushPromises();

      expect(deploymentService.createSandbox).toHaveBeenCalledWith(
        77,
        expect.objectContaining({
          cover: expect.objectContaining({ title: 'Ana & Carlos' }),
          rsvp: expect.objectContaining({ eventTitle: 'Ana & Carlos' })
        })
      );
      expect(localStorage.getItem('pending_sandbox_id')).toBe('901');
      expect(localStorage.getItem('pending_sandbox_product_id')).toBe('77');
      expect(window.location.href).toBe('/i/demo-ana-carlos');
    } finally {
      window.location = originalLocation;
    }
  });

  it('no muestra la barra flotante de demo para usuarios staff en plantillas ACTIVE', async () => {
    mockAuthStore.role = 'ADMIN';
    mockAuthStore.isAuthenticated = true;

    const wrapper = await mountRenderView();

    expect(wrapper.find('[data-testid="master-stub"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="template-demo-bar"]').exists()).toBe(false);
  });
});

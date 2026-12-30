import { mount } from '@vue/test-utils';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import DesignsManagerView from '../DesignsManagerView.vue';
import { crmService } from '@/modules/workspace/services/crmService';

const mockToastError = vi.fn();
const mockToastSuccess = vi.fn();
const mockToastWarning = vi.fn();
const mockToastInfo = vi.fn();

vi.mock('vue-toastification', () => ({
  useToast: () => ({
    error: mockToastError,
    success: mockToastSuccess,
    warning: mockToastWarning,
    info: mockToastInfo
  })
}));

vi.mock('@/modules/workspace/services/crmService', () => ({
  crmService: {
    fetchAllDeployments: vi.fn(),
    createOrder: vi.fn(),
    createStripeCheckout: vi.fn()
  }
}));

const mountOptions = {
  global: {
    stubs: {
      DeploymentMetricsDrawer: {
        template: '<div class="metrics-drawer-stub"></div>',
        props: ['isOpen', 'deploymentId']
      },
      'router-link': {
        template: '<a><slot /></a>',
        props: ['to']
      }
    }
  }
};

describe('DesignsManagerView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('separa los deployments ACTIVE en la pestaña Plantillas de Catálogo sin botón de eliminar ni activar', async () => {
    crmService.fetchAllDeployments.mockResolvedValueOnce({
      data: [
        {
          id: 101,
          user: 1,
          product: 10,
          creation_mode: 'CATALOG',
          status: 'ACTIVE',
          is_paid: false,
          slug: 'plantilla-boda-imperial',
          custom_data: { cover: { title: 'Boda Imperial' } }
        },
        {
          id: 102,
          user: 2,
          product: 10,
          creation_mode: 'CANVAS',
          status: 'DRAFT',
          is_paid: false,
          slug: 'borrador-cliente-1',
          custom_data: { cover: { title: 'Borrador Ana' } }
        }
      ]
    });

    const wrapper = mount(DesignsManagerView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    // Por defecto abre en "En Diseño": solo debe aparecer el DRAFT (#102), NO el ACTIVE (#101)
    expect(wrapper.find('[data-testid="tab-design"]').text()).toContain('1');
    expect(wrapper.find('[data-testid="tab-templates"]').text()).toContain('🎨 Plantillas de Catálogo');
    expect(wrapper.find('[data-testid="tab-templates"]').text()).toContain('1');

    expect(wrapper.text()).toContain('#102');
    expect(wrapper.text()).not.toContain('#101');
    expect(wrapper.find('[data-testid="btn-activate"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="btn-delete"]').exists()).toBe(true);

    // Cambiar a la pestaña de Plantillas de Catálogo
    await wrapper.find('[data-testid="tab-templates"]').trigger('click');
    await wrapper.vm.$nextTick();

    expect(wrapper.text()).toContain('#101');
    expect(wrapper.text()).not.toContain('#102');
    expect(wrapper.find('[data-testid="status-badge-template"]').text()).toContain('🎨 PLANTILLA');
    expect(wrapper.text()).not.toContain('🧪 PRUEBA');

    // No debe existir botón Activar ni botón Eliminar para plantillas ACTIVE
    expect(wrapper.find('[data-testid="btn-activate"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="btn-delete"]').exists()).toBe(false);

    const actionButtons = wrapper.findAll('tbody button');
    expect(actionButtons.some(btn => btn.text().includes('Activar'))).toBe(false);
    expect(actionButtons.some(btn => btn.text().includes('🗑️'))).toBe(false);

    // Debe mostrar el indicador visual de plantilla protegida con tooltip
    const protectedBadge = wrapper.find('[data-testid="template-protected-badge"]');
    expect(protectedBadge.exists()).toBe(true);
    expect(protectedBadge.attributes('title')).toContain('catálogo');
  });

  it('filtra correctamente las plantillas ACTIVE por búsqueda de slug o título', async () => {
    crmService.fetchAllDeployments.mockResolvedValueOnce({
      data: [
        {
          id: 201,
          user: 1,
          product: 15,
          creation_mode: 'CATALOG',
          status: 'ACTIVE',
          is_paid: false,
          slug: 'boda-dorada',
          custom_data: { cover: { title: 'Boda Dorada' } }
        },
        {
          id: 202,
          user: 1,
          product: 16,
          creation_mode: 'CANVAS',
          status: 'ACTIVE',
          is_paid: false,
          slug: 'xv-primavera',
          custom_data: { cover: { title: 'XV Primavera' } }
        }
      ]
    });

    const wrapper = mount(DesignsManagerView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    await wrapper.find('[data-testid="tab-templates"]').trigger('click');
    await wrapper.find('input[type="text"]').setValue('primavera');
    await wrapper.vm.$nextTick();

    expect(wrapper.text()).toContain('#202');
    expect(wrapper.text()).not.toContain('#201');
  });
});

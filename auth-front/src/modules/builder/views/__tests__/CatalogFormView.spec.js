import { mount } from '@vue/test-utils';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import CatalogFormView from '../CatalogFormView.vue';
import { builderService } from '../../services/builderService';

vi.mock('vue-router', () => ({
  useRoute: () => ({
    params: { id: 'test-deployment-123' },
    query: {}
  }),
  useRouter: () => ({
    push: vi.fn(),
    replace: vi.fn()
  }),
  RouterLink: {
    template: '<a><slot /></a>'
  }
}));

const mockToastError = vi.fn();
const mockToastSuccess = vi.fn();
vi.mock('vue-toastification', () => ({
  useToast: () => ({
    error: mockToastError,
    success: mockToastSuccess
  })
}));

vi.mock('../../services/builderService', () => ({
  builderService: {
    getDeployment: vi.fn(),
    saveCustomData: vi.fn(),
    uploadMedia: vi.fn(),
    deleteMedia: vi.fn()
  }
}));

const mountOptions = {
  global: {
    stubs: {
      BuilderLayout: {
        template: '<div><slot name="actions" /><slot /></div>'
      },
      UpgradeModal: {
        template: '<div class="upgrade-modal-stub">UpgradeModal Mock</div>'
      },
      'router-link': {
        template: '<a><slot /></a>'
      }
    }
  }
};

describe('CatalogFormView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('debería cargar la configuración del backend y mostrar los campos del formulario', async () => {
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'DRAFT',
        allowed_features: {
          background_music: true,
          custom_audio_url: false,
          countdown_timer: true,
          timeline: true,
          custom_theme: true,
          custom_og: true
        },
        custom_data: {
          cover: {
            title: 'Boda Real',
            subtitle: 'Estás invitado',
            date: '2026-11-11'
          },
          is_catalog_complete: false
        }
      }
    });

    const wrapper = mount(CatalogFormView, mountOptions);

    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    expect(builderService.getDeployment).toHaveBeenCalledWith('test-deployment-123');
    expect(wrapper.vm.localConfig.cover.title).toBe('Boda Real');
    expect(wrapper.vm.localConfig.is_catalog_complete).toBe(false);
  });

  it('debería poder agregar y remover items del itinerario', async () => {
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'LIVE',
        allowed_features: { timeline: true },
        custom_data: {
          timeline: {
            title: 'Cronograma',
            schedule: [
              { time: '18:00', title: 'Entrada', description: 'Inicio', icon: '💍' }
            ]
          }
        }
      }
    });

    const wrapper = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    // Agregar un item
    wrapper.vm.addScheduleItem();
    expect(wrapper.vm.localConfig.timeline.schedule.length).toBe(2);
    expect(wrapper.vm.saveStatus).toBe('unsaved');

    // Remover el primer item
    wrapper.vm.removeScheduleItem(0);
    expect(wrapper.vm.localConfig.timeline.schedule.length).toBe(1);
  });

  it('debería guardar la configuración modificada al enviar el formulario', async () => {
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'DRAFT',
        allowed_features: {},
        custom_data: {
          cover: { title: 'Test original' }
        }
      }
    });
    builderService.saveCustomData.mockResolvedValueOnce({ success: true });

    const wrapper = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    wrapper.vm.localConfig.cover.title = 'Test Modificado';
    await wrapper.vm.saveAllData();

    expect(builderService.saveCustomData).toHaveBeenCalledWith('test-deployment-123', wrapper.vm.localConfig);
    expect(wrapper.vm.saveStatus).toBe('saved');
    expect(mockToastSuccess).toHaveBeenCalledWith('¡Cambios guardados con éxito!');
  });

  it('debería cargar el slug y abrir la vista previa al llamar a openLiveDemo', async () => {
    const windowOpenSpy = vi.spyOn(window, 'open').mockImplementation(() => {});

    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'DRAFT',
        slug: 'mi-boda-espectacular',
        custom_data: {}
      }
    });

    const wrapper = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    expect(wrapper.vm.deploymentSlug).toBe('mi-boda-espectacular');

    const previewBtn = wrapper.find('button[type="button"]');
    expect(previewBtn.exists()).toBe(true);
    expect(previewBtn.text()).toContain('Vista Previa');

    wrapper.vm.openLiveDemo();
    expect(windowOpenSpy).toHaveBeenCalledWith('/i/mi-boda-espectacular', '_blank');
    
    windowOpenSpy.mockRestore();
  });

  it('permite subir audio en CatalogFormView para STANDARD y bloquea recorte; lo habilita en PREMIUM', async () => {
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'DRAFT',
        slug: 'cat-std',
        allowed_features: {
          background_music: true,
          custom_audio_url: true,
          audio_trim: false
        },
        custom_data: {
          has_music: true,
          audioUrl: 'https://media.invitazyon.online/deployments/cat-std/song.mp3',
          music: {
            has_music: true,
            audioUrl: 'https://media.invitazyon.online/deployments/cat-std/song.mp3'
          }
        }
      }
    });

    const wrapperStd = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapperStd.vm.$nextTick();

    expect(wrapperStd.find('[data-testid="catalog-audio-file-input"]').exists()).toBe(true);
    expect(wrapperStd.find('[data-testid="catalog-audio-trim-lock"]').exists()).toBe(true);
    expect(wrapperStd.find('[data-testid="waveform-track"]').exists()).toBe(false);

    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'DRAFT',
        slug: 'cat-prem',
        allowed_features: {
          background_music: true,
          custom_audio_url: true,
          audio_trim: true
        },
        custom_data: {
          has_music: true,
          audioUrl: 'https://media.invitazyon.online/deployments/cat-prem/song.mp3',
          music: {
            has_music: true,
            audioUrl: 'https://media.invitazyon.online/deployments/cat-prem/song.mp3',
            audioDuration: 180,
            audioStartOffset: 30,
            audioEndOffset: 90
          }
        }
      }
    });

    const wrapperPrem = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapperPrem.vm.$nextTick();

    expect(wrapperPrem.find('[data-testid="catalog-audio-trim-lock"]').exists()).toBe(false);
    expect(wrapperPrem.find('[data-testid="waveform-track"]').exists()).toBe(true);
  });

  it('respeta los niveles de Open Graph por plan: BASIC banner, STANDARD encuadre y PREMIUM personalización completa', async () => {
    // 1. BASIC: banner de marca, sin encuadre ni campos manuales
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'LIVE',
        is_paid: true,
        slug: 'cat-og-basic',
        allowed_features: {
          og_framing: false,
          custom_og: false
        },
        custom_data: {
          cover: { title: 'Boda Básica' }
        }
      }
    });

    const wrapperBasic = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapperBasic.vm.$nextTick();

    expect(wrapperBasic.find('[data-testid="og-framing-upgrade-lock"]').exists()).toBe(true);
    expect(wrapperBasic.find('[data-testid="og-framing-controls"]').exists()).toBe(false);
    expect(wrapperBasic.find('[data-testid="catalog-og-fields"]').exists()).toBe(false);

    // 2. STANDARD: habilita encuadre interactivo, bloquea campos manuales
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'LIVE',
        is_paid: true,
        slug: 'cat-og-std',
        allowed_features: {
          og_framing: true,
          custom_og: false
        },
        custom_data: {
          cover: { title: 'Boda Estándar' }
        }
      }
    });

    const wrapperStd = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapperStd.vm.$nextTick();

    expect(wrapperStd.find('[data-testid="og-framing-controls"]').exists()).toBe(true);
    expect(wrapperStd.find('[data-testid="catalog-og-lock"]').exists()).toBe(true);
    expect(wrapperStd.find('[data-testid="catalog-og-fields"]').exists()).toBe(false);

    // 3. PREMIUM: encuadre + textos e imagen dedicada
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'LIVE',
        is_paid: true,
        slug: 'cat-og-prem',
        allowed_features: {
          og_framing: true,
          custom_og: true
        },
        custom_data: {
          cover: { title: 'Boda Gala' },
          og_title: 'Nuestra Gala'
        }
      }
    });

    const wrapperPrem = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapperPrem.vm.$nextTick();

    expect(wrapperPrem.find('[data-testid="og-framing-controls"]').exists()).toBe(true);
    expect(wrapperPrem.find('[data-testid="catalog-og-lock"]').exists()).toBe(false);
    expect(wrapperPrem.find('[data-testid="catalog-og-fields"]').exists()).toBe(true);
    expect(wrapperPrem.find('[data-testid="catalog-og-file-input"]').exists()).toBe(true);
  });
});

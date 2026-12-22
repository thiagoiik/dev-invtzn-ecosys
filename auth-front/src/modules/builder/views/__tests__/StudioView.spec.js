import { mount } from '@vue/test-utils';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import StudioView from '../StudioView.vue';
import { builderService } from '../../services/builderService';

vi.mock('vue-router', () => ({
  useRoute: () => ({
    params: { id: 'test-id-123' },
    query: {}
  }),
  useRouter: () => ({
    replace: vi.fn()
  }),
  RouterLink: {
    template: '<a><slot /></a>'
  }
}));

const mockToastError = vi.fn();
const mockToastSuccess = vi.fn();
const mockToastInfo = vi.fn();
vi.mock('vue-toastification', () => ({
  useToast: () => ({
    error: mockToastError,
    success: mockToastSuccess,
    info: mockToastInfo
  })
}));

let mockUserRole = 'CLIENT';
vi.mock('@/modules/auth/store/auth', () => ({
  useAuthStore: () => ({
    role: mockUserRole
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

// Stub RenderEngineMaster and BuilderLayout
const mountOptions = {
  global: {
    stubs: {
      BuilderLayout: {
        template: '<div><slot name="actions" /><slot name="title" /><slot /></div>'
      },
      RenderEngineMaster: {
        template: '<div class="render-engine-master-stub">RenderEngineMaster Mock</div>',
        props: ['status', 'customData', 'slug', 'deploymentId']
      },
      EnvelopeWrapper: {
        template: '<div class="envelope-wrapper-stub"><slot /></div>',
        props: ['type']
      },
      'router-link': {
        template: '<a><slot /></a>'
      }
    }
  }
};

describe('StudioView.vue', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockUserRole = 'CLIENT';
  });

  it('debería renderizar la portada por defecto y cargar la configuración del backend', async () => {
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'mi-boda-test',
        status: 'DRAFT',
        allowed_features: {
          background_music: true,
          custom_audio_url: false,
          countdown_timer: true,
          timeline: false,
          custom_theme: true,
          custom_og: false
        },
        custom_data: {
          cover: {
            title: 'Ana & Juan',
            subtitle: '¡Te invitamos!',
            date: '2026-10-10'
          }
        }
      }
    });

    const wrapper = mount(StudioView, mountOptions);

    // Wait for async hooks to resolve
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    expect(builderService.getDeployment).toHaveBeenCalledWith('test-id-123');
    
    // Check initial cover settings
    expect(wrapper.vm.localConfig.cover.title).toBe('Ana & Juan');
    expect(wrapper.vm.localConfig.cover.subtitle).toBe('¡Te invitamos!');
    expect(wrapper.vm.localConfig.cover.date).toBe('2026-10-10');
    
    // Check features state
    expect(wrapper.vm.allowedFeatures.countdown_timer).toBe(true);
    expect(wrapper.vm.allowedFeatures.timeline).toBe(false);
  });

  it('debería manejar y propagar envelope_type / envelope correctamente', async () => {
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'mi-boda-test',
        status: 'DRAFT',
        allowed_features: {
          background_music: true,
          custom_audio_url: false,
          countdown_timer: true,
          timeline: false,
          custom_theme: true,
          custom_og: false
        },
        custom_data: {
          envelope_type: '1'
        }
      }
    });

    const wrapper = mount(StudioView, mountOptions);

    // Wait for async hooks to resolve
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    expect(builderService.getDeployment).toHaveBeenCalledWith('test-id-123');

    // Check loaded envelope settings
    expect(wrapper.vm.localConfig.envelope_type).toBe('1');
    expect(wrapper.vm.localConfig.envelope).toBe('1');

    // Change envelope_type and check reactive sync to envelope
    wrapper.vm.localConfig.envelope_type = '2';
    await wrapper.vm.$nextTick();
    expect(wrapper.vm.localConfig.envelope).toBe('2');

    // Set to null
    wrapper.vm.localConfig.envelope_type = null;
    await wrapper.vm.$nextTick();
    expect(wrapper.vm.localConfig.envelope).toBeNull();
  });

  it('debería no permitir editar el slug si el usuario tiene rol CLIENT', async () => {
    mockUserRole = 'CLIENT';
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'slug-cliente',
        status: 'DRAFT',
        allowed_features: {}
      }
    });

    const wrapper = mount(StudioView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    // No debe mostrar el botón con lápiz de edición
    const editBtn = wrapper.find('button[title="Editar slug"]');
    expect(editBtn.exists()).toBe(false);

    // No debe permitir cambiar isEditingSlug con dblclick porque no está el elemento interactivo
    const slugSpan = wrapper.find('span[title="Doble clic para cambiar slug"]');
    expect(slugSpan.exists()).toBe(false);
  });

  it('debería permitir editar el slug si el usuario es ADMIN', async () => {
    mockUserRole = 'ADMIN';
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'slug-admin',
        status: 'DRAFT',
        allowed_features: {}
      }
    });

    const wrapper = mount(StudioView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    // Debe mostrar el botón con lápiz de edición
    const editBtn = wrapper.find('button[title="Editar slug"]');
    expect(editBtn.exists()).toBe(true);

    // Debe existir la opción de doble clic
    const slugSpan = wrapper.find('span[title="Doble clic para cambiar slug"]');
    expect(slugSpan.exists()).toBe(true);
  });

  it('permite subir audio en plan STANDARD pero bloquea el recortador para PREMIUM', async () => {
    mockUserRole = 'CLIENT';
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'boda-standard',
        status: 'DRAFT',
        product_tier: 'STANDARD',
        allowed_features: {
          background_music: true,
          custom_audio_url: true,
          audio_trim: false
        },
        custom_data: {
          has_music: true,
          audioUrl: 'https://media.invitazyon.online/deployments/boda-standard/old.mp3',
          music: {
            has_music: true,
            audioUrl: 'https://media.invitazyon.online/deployments/boda-standard/old.mp3',
            audioTitle: 'old.mp3',
            audioStartOffset: 0,
            audioEndOffset: null
          }
        }
      }
    });
    builderService.deleteMedia.mockResolvedValueOnce({ data: { success: true } });
    builderService.uploadMedia.mockResolvedValueOnce({
      data: {
        url: 'https://media.invitazyon.online/deployments/boda-standard/new.mp3',
        filename: 'vals.mp3'
      }
    });

    const wrapper = mount(StudioView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    wrapper.vm.activeTab = 'music';
    await wrapper.vm.$nextTick();

    // En STANDARD se muestra el cargador y el bloqueo upsell de recorte
    expect(wrapper.find('[data-testid="audio-file-input"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="audio-trim-premium-lock"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="premium-audio-trimmer-section"]').exists()).toBe(false);

    // Reemplazar canción: debe borrar el audio anterior en R2 (sin /media/) y subir el nuevo
    const fakeFile = new File(['ID3test'], 'vals.mp3', { type: 'audio/mpeg' });
    await wrapper.vm.uploadBackgroundAudio({ target: { files: [fakeFile], value: '' } });

    expect(builderService.deleteMedia).toHaveBeenCalledWith(
      'test-id-123',
      'https://media.invitazyon.online/deployments/boda-standard/old.mp3'
    );
    expect(builderService.uploadMedia).toHaveBeenCalledTimes(1);
    expect(wrapper.vm.localConfig.audioUrl).toBe('https://media.invitazyon.online/deployments/boda-standard/new.mp3');
    expect(wrapper.vm.localConfig.music.audioTitle).toBe('vals.mp3');
    expect(wrapper.vm.localConfig.music.audioStartOffset).toBe(0);
  });

  it('habilita la herramienta de recorte AudioTrimmer en plan PREMIUM', async () => {
    mockUserRole = 'CLIENT';
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'boda-premium',
        status: 'DRAFT',
        product_tier: 'PREMIUM',
        allowed_features: {
          background_music: true,
          custom_audio_url: true,
          audio_trim: true
        },
        custom_data: {
          has_music: true,
          audioUrl: 'https://media.invitazyon.online/deployments/boda-premium/coro.mp3',
          music: {
            has_music: true,
            audioUrl: 'https://media.invitazyon.online/deployments/boda-premium/coro.mp3',
            audioTitle: 'coro.mp3',
            audioDuration: 180,
            audioStartOffset: 45,
            audioEndOffset: 110
          }
        }
      }
    });

    const wrapper = mount(StudioView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    wrapper.vm.activeTab = 'music';
    await wrapper.vm.$nextTick();

    expect(wrapper.find('[data-testid="premium-audio-trimmer-section"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="audio-trim-premium-lock"]').exists()).toBe(false);
    expect(wrapper.find('[data-testid="test-envelope-audio-btn"]').exists()).toBe(true);
  });

  it('habilita el encuadre interactivo de Open Graph desde plan STANDARD y actualiza localConfig.og_framing', async () => {
    mockUserRole = 'CLIENT';
    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        slug: 'boda-std-og',
        status: 'LIVE',
        is_paid: true,
        product_tier: 'STANDARD',
        allowed_features: {
          og_framing: true,
          custom_og: false
        },
        custom_data: {
          cover: {
            title: 'Valeria & Román',
            coverPhoto: 'https://media.invitazyon.online/deployments/boda-std-og/vertical.jpg'
          },
          og_framing: {
            mode: 'card_split',
            x: 50,
            y: 40,
            zoom: 110
          }
        }
      }
    });

    const wrapper = mount(StudioView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    wrapper.vm.activeTab = 'og';
    await wrapper.vm.$nextTick();

    expect(wrapper.find('[data-testid="og-framing-controls"]').exists()).toBe(true);
    expect(wrapper.vm.localConfig.og_framing).toEqual({ mode: 'card_split', x: 50, y: 40, zoom: 110 });

    await wrapper.find('[data-testid="og-framing-mode-blur_fit"]').trigger('click');
    await wrapper.vm.$nextTick();
    expect(wrapper.vm.localConfig.og_framing.mode).toBe('blur_fit');
  });
});

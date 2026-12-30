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

  it('guardado no-destructivo: conserva blocks, protocol_words_*, invitation_text_*, photo_carousel, gift_table, locationsList, envelope, cover.videoUrl y theme.palette_id, hidratando y sincronizando ubicaciones y regalos', async () => {
    const studioCustomData = {
      blocks: [
        { id: 'cover', type: 'CoverBlock', visible: true },
        { id: 'protocol_words_1', type: 'ProtocolWordsBlock', visible: true },
        { id: 'invitation_text_1', type: 'InvitationTextBlock', visible: true },
        { id: 'photo_carousel', type: 'PhotoCarouselBlock', visible: true },
        { id: 'location', type: 'LocationBlock', visible: true },
        { id: 'gift_table', type: 'GiftTableBlock', visible: true }
      ],
      protocol_words_1: {
        title: 'Con la bendición de nuestros padres',
        lines: ['Ana Martínez', 'Carlos Ruiz']
      },
      invitation_text_1: {
        title: 'Nuestra Historia',
        body: 'Nos encantaría compartir este día tan especial contigo.'
      },
      has_photo_carousel: true,
      photo_carousel: {
        title: 'Galería de Recuerdos',
        images: ['https://cdn.invitazyon.online/photo1.jpg', 'https://cdn.invitazyon.online/photo2.jpg']
      },
      has_gift_table: true,
      gift_table: {
        title: 'Mesa de Regalos Studio',
        description: 'Tu presencia es nuestro mejor regalo.',
        icon: '🎁',
        bank_accounts: [
          { bank: 'BBVA', holder: 'Sofía Ruiz', clabe: '012180001234567890' },
          { bank: 'Santander', holder: 'Diego León', clabe: '014180009876543210' }
        ],
        gift_registries: [
          { store: 'Amazon', event_id: 'AMZ-1', url: 'https://www.amazon.com.mx/wedding/1' },
          { store: 'Liverpool', event_id: 'LIV-2', url: 'https://mesaderegalos.liverpool.com.mx/2' },
          { store: 'El Palacio de Hierro', event_id: 'PH-3', url: 'https://www.elpalaciodehierro.com/mesa/3' }
        ]
      },
      has_location: true,
      location: {
        title: '¿Dónde celebraremos?',
        icon: '📍'
      },
      locationsList: [
        {
          id: 'loc-1',
          isActive: true,
          title: '⛪ Ceremonia',
          venueName: 'Parroquia San José',
          address: 'Av. Reforma 100',
          googleMapsUrl: 'https://maps.google.com/?q=ceremonia',
          zoom: 16
        },
        {
          id: 'loc-2',
          isActive: true,
          title: '🥂 Recepción',
          venueName: 'Hacienda El Sol',
          address: 'Km 12 Carretera Nacional',
          googleMapsUrl: 'https://maps.google.com/?q=recepcion',
          zoom: 15
        },
        {
          id: 'loc-3',
          isActive: true,
          title: '🎉 Tornaboda',
          venueName: 'Terraza Norte',
          address: 'Calle 5 #20',
          googleMapsUrl: 'https://maps.google.com/?q=tornaboda',
          zoom: 14
        }
      ],
      envelope_type: 'wax_gold',
      envelope: {
        style: 'wax_gold',
        waxColor: '#d4af37'
      },
      cover: {
        title: 'Sofía & Diego',
        subtitle: '¡Nos casamos!',
        date: '14 de Febrero 2027',
        coverPhoto: 'https://media.invitazyon.online/poster.jpg',
        mediaType: 'video',
        videoUrl: 'https://media.invitazyon.online/cover-video.mp4',
        posterUrl: 'https://media.invitazyon.online/poster.jpg',
        videoHasAudio: true,
        frame_overlay: '/frames/frame_gold.svg',
        backgroundPositionX: 35,
        backgroundPositionY: 65,
        backgroundScale: 115,
        overlayOpacity: 50,
        titleSize: 5.2,
        subtitleColor: '#fde68a',
        headerLabelColor: '#f8fafc',
        dateColor: '#fbbf24'
      },
      theme: {
        hue: 40,
        saturation: '85%',
        lightness: '48%',
        palette_id: 'champagne_gold',
        block_style: 'glass',
        divider_style: 'botanical',
        content_bg_type: 'texture',
        content_bg_texture: 'linen'
      }
    };

    builderService.getDeployment.mockResolvedValueOnce({
      data: {
        status: 'DRAFT',
        slug: 'boda-sofia-diego',
        allowed_features: {},
        custom_data: studioCustomData
      }
    });
    builderService.saveCustomData.mockResolvedValueOnce({ data: { ok: true } });

    const wrapper = mount(CatalogFormView, mountOptions);
    await new Promise(resolve => setTimeout(resolve, 50));
    await wrapper.vm.$nextTick();

    // 1. Verificar hidratación desde locationsList y gift_table hacia los campos del formulario
    expect(wrapper.vm.localConfig.locations).toEqual({
      ceremonyName: 'Parroquia San José',
      ceremonyMapsUrl: 'https://maps.google.com/?q=ceremonia',
      receptionName: 'Hacienda El Sol',
      receptionMapsUrl: 'https://maps.google.com/?q=recepcion'
    });
    expect(wrapper.vm.localConfig.gifts).toEqual({
      bankName: 'BBVA',
      bankOwner: 'Sofía Ruiz',
      clabe: '012180001234567890',
      registryUrl1: 'https://www.amazon.com.mx/wedding/1',
      registryUrl2: 'https://mesaderegalos.liverpool.com.mx/2'
    });

    // 2. Editar campos básicos desde el formulario guiado y guardar
    wrapper.vm.localConfig.cover.title = 'Boda de Sofía y Diego';
    wrapper.vm.localConfig.locations.ceremonyName = 'Catedral Metropolitana';
    wrapper.vm.localConfig.gifts.bankName = 'Banorte';
    wrapper.vm.localConfig.gifts.registryUrl1 = 'https://www.amazon.com.mx/wedding/updated';

    await wrapper.vm.saveAllData();

    expect(builderService.saveCustomData).toHaveBeenCalledTimes(1);
    const [savedId, savedPayload] = builderService.saveCustomData.mock.calls[0];
    expect(savedId).toBe('test-deployment-123');

    // 3. Verificar conservación intacta de llaves no editadas por CatalogFormView
    expect(savedPayload.blocks).toEqual(studioCustomData.blocks);
    expect(savedPayload.protocol_words_1).toEqual(studioCustomData.protocol_words_1);
    expect(savedPayload.invitation_text_1).toEqual(studioCustomData.invitation_text_1);
    expect(savedPayload.has_photo_carousel).toBe(true);
    expect(savedPayload.photo_carousel).toEqual(studioCustomData.photo_carousel);
    expect(savedPayload.location).toEqual(studioCustomData.location);
    expect(savedPayload.envelope).toEqual(studioCustomData.envelope);
    expect(savedPayload.envelope_type).toBe('wax_gold');

    // 4. Verificar propiedades avanzadas de cover y theme preservadas junto con el título editado
    expect(savedPayload.cover.title).toBe('Boda de Sofía y Diego');
    expect(savedPayload.cover.mediaType).toBe('video');
    expect(savedPayload.cover.videoUrl).toBe('https://media.invitazyon.online/cover-video.mp4');
    expect(savedPayload.cover.posterUrl).toBe('https://media.invitazyon.online/poster.jpg');
    expect(savedPayload.cover.videoHasAudio).toBe(true);
    expect(savedPayload.cover.frame_overlay).toBe('/frames/frame_gold.svg');
    expect(savedPayload.cover.backgroundPositionX).toBe(35);
    expect(savedPayload.cover.backgroundPositionY).toBe(65);
    expect(savedPayload.cover.backgroundScale).toBe(115);
    expect(savedPayload.cover.overlayOpacity).toBe(50);
    expect(savedPayload.cover.titleSize).toBe(5.2);
    expect(savedPayload.cover.subtitleColor).toBe('#fde68a');
    expect(savedPayload.cover.headerLabelColor).toBe('#f8fafc');
    expect(savedPayload.cover.dateColor).toBe('#fbbf24');

    expect(savedPayload.theme.palette_id).toBe('champagne_gold');
    expect(savedPayload.theme.block_style).toBe('glass');
    expect(savedPayload.theme.divider_style).toBe('botanical');
    expect(savedPayload.theme.content_bg_type).toBe('texture');
    expect(savedPayload.theme.content_bg_texture).toBe('linen');

    // 5. Verificar sincronización hacia locationsList (preservando la 3ª ubicación extra y metadatos)
    expect(savedPayload.has_location).toBe(true);
    expect(savedPayload.locationsList).toHaveLength(3);
    expect(savedPayload.locationsList[0]).toMatchObject({
      id: 'loc-1',
      venueName: 'Catedral Metropolitana',
      address: 'Av. Reforma 100',
      zoom: 16
    });
    expect(savedPayload.locationsList[2]).toEqual(studioCustomData.locationsList[2]);

    // 6. Verificar sincronización hacia gift_table (preservando cuentas y mesas adicionales)
    expect(savedPayload.has_gift_table).toBe(true);
    expect(savedPayload.gift_table.title).toBe('Mesa de Regalos Studio');
    expect(savedPayload.gift_table.bank_accounts).toHaveLength(2);
    expect(savedPayload.gift_table.bank_accounts[0]).toEqual({
      bank: 'Banorte',
      holder: 'Sofía Ruiz',
      clabe: '012180001234567890'
    });
    expect(savedPayload.gift_table.bank_accounts[1]).toEqual(studioCustomData.gift_table.bank_accounts[1]);
    expect(savedPayload.gift_table.gift_registries).toHaveLength(3);
    expect(savedPayload.gift_table.gift_registries[0].url).toBe('https://www.amazon.com.mx/wedding/updated');
    expect(savedPayload.gift_table.gift_registries[0].event_id).toBe('AMZ-1');
    expect(savedPayload.gift_table.gift_registries[2]).toEqual(studioCustomData.gift_table.gift_registries[2]);
  });
});

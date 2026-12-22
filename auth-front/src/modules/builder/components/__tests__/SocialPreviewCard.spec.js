import { mount } from '@vue/test-utils';
import { describe, it, expect } from 'vitest';
import SocialPreviewCard from '../SocialPreviewCard.vue';

describe('SocialPreviewCard.vue', () => {
  it('cambia interactivamente entre WhatsApp, iMessage, Facebook y X en plan Standard', async () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'Boda de Sofía y Mateo',
        coverSubtitle: 'Celebramos nuestra unión',
        coverDate: '20 Noviembre 2026',
        coverImage: 'https://media.invitazyon.online/deployments/boda-sm/hero.jpg',
        slug: 'boda-sofia-mateo',
        status: 'LIVE',
        isPaid: true,
        allowFraming: true,
        allowCustomOg: false
      }
    });

    expect(wrapper.find('[data-testid="og-card-whatsapp"]').exists()).toBe(true);
    expect(wrapper.text()).toContain('Boda de Sofía y Mateo');
    expect(wrapper.text()).toContain('Celebramos nuestra unión · 20 Noviembre 2026');

    await wrapper.find('[data-testid="og-platform-imessage"]').trigger('click');
    expect(wrapper.find('[data-testid="og-card-imessage"]').exists()).toBe(true);

    await wrapper.find('[data-testid="og-platform-facebook"]').trigger('click');
    expect(wrapper.find('[data-testid="og-card-facebook"]').exists()).toBe(true);

    await wrapper.find('[data-testid="og-platform-x"]').trigger('click');
    expect(wrapper.find('[data-testid="og-card-x"]').exists()).toBe(true);
  });

  it('muestra banner oficial de Invitazyon y candado de encuadre en plan Básico', () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'XV de Camila',
        coverImage: 'https://media.invitazyon.online/deployments/xv-camila/foto.jpg',
        slug: 'xv-camila',
        status: 'LIVE',
        isPaid: true,
        allowFraming: false,
        allowCustomOg: false
      }
    });

    expect(wrapper.find('[data-testid="og-brand-banner-preview"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="og-framing-upgrade-lock"]').exists()).toBe(true);
    expect(wrapper.find('[data-testid="og-framing-controls"]').exists()).toBe(false);
    expect(wrapper.text()).toContain('Invitación: XV de Camila');
  });

  it('permite cambiar entre modos Editorial, Proporcional y Recorte y emite update:framing con X/Y/Zoom', async () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'Valeria & Román',
        coverImage: 'https://media.invitazyon.online/deployments/vr/vertical.jpg',
        slug: 'valeria-roman',
        status: 'LIVE',
        isPaid: true,
        allowFraming: true,
        allowCustomOg: false,
        framing: { mode: 'auto', x: 50, y: 50, zoom: 100 }
      }
    });

    // En modo auto con portada vertical por defecto renderiza card_split
    expect(wrapper.find('[data-testid="og-mode-render-card_split"]').exists()).toBe(true);

    await wrapper.find('[data-testid="og-framing-mode-blur_fit"]').trigger('click');
    const emittedMode = wrapper.emitted('update:framing');
    expect(emittedMode).toBeTruthy();
    expect(emittedMode[0][0]).toEqual({ mode: 'blur_fit', x: 50, y: 50, zoom: 100 });

    await wrapper.setProps({ framing: { mode: 'blur_fit', x: 50, y: 50, zoom: 100 } });
    expect(wrapper.find('[data-testid="og-mode-render-blur_fit"]').exists()).toBe(true);

    const sliderY = wrapper.find('[data-testid="og-framing-y"]');
    await sliderY.setValue('25');
    const lastEmitted = wrapper.emitted('update:framing').at(-1)[0];
    expect(lastEmitted.y).toBe(25);

    await wrapper.find('[data-testid="og-framing-reset"]').trigger('click');
    expect(wrapper.emitted('update:framing').at(-1)[0]).toEqual({ mode: 'blur_fit', x: 50, y: 50, zoom: 100 });
  });

  it('alerta cuando la imagen candidata es un formato no soportado (.svg)', () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'Boda Minimal',
        coverImage: '/assets/backgrounds/elegant_canvas.svg',
        slug: 'boda-minimal',
        status: 'LIVE',
        isPaid: true,
        allowFraming: true,
        allowCustomOg: false
      }
    });

    expect(wrapper.find('[data-testid="og-image-warning"]').exists()).toBe(true);
    expect(wrapper.find('img').exists()).toBe(false);
  });

  it('usa metadatos personalizados solo cuando allowCustomOg es true (Plan Premium)', () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        ogTitle: 'Título Premium Exclusivo',
        ogDescription: 'Descripción Premium',
        ogImage: 'https://media.invitazyon.online/deployments/gala/custom-og.jpg',
        coverTitle: 'Título de Portada',
        slug: 'gala-2026',
        status: 'LIVE',
        isPaid: true,
        allowFraming: true,
        allowCustomOg: true,
        framing: { mode: 'crop', x: 50, y: 50, zoom: 100 }
      }
    });

    expect(wrapper.text()).toContain('Título Premium Exclusivo');
    expect(wrapper.text()).toContain('Descripción Premium');
    expect(wrapper.find('[data-testid="og-mode-render-crop"] img').attributes('src')).toBe(
      'https://media.invitazyon.online/deployments/gala/custom-og.jpg'
    );
  });
});

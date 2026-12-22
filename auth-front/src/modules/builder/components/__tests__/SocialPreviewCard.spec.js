import { mount } from '@vue/test-utils';
import { describe, it, expect } from 'vitest';
import SocialPreviewCard from '../SocialPreviewCard.vue';

describe('SocialPreviewCard.vue', () => {
  it('cambia interactivamente entre WhatsApp, iMessage, Facebook y X', async () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'Boda de Sofía y Mateo',
        coverSubtitle: 'Celebramos nuestra unión',
        coverDate: '20 Noviembre 2026',
        coverImage: 'https://media.invitazyon.online/deployments/boda-sm/hero.jpg',
        slug: 'boda-sofia-mateo',
        status: 'LIVE',
        isPaid: true,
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

  it('muestra aviso de borrador en DRAFT no pagado y la URL publica limpia', () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'XV de Camila',
        slug: 'xv-camila',
        status: 'DRAFT',
        isPaid: false,
        allowCustomOg: false
      }
    });

    expect(wrapper.text()).toContain('Invitación: XV de Camila');
    expect(wrapper.text()).toContain('banner oficial de Invitazyon');
    expect(wrapper.text()).toContain('/i/xv-camila');
  });

  it('alerta cuando la imagen candidata es un formato no soportado (.svg)', () => {
    const wrapper = mount(SocialPreviewCard, {
      props: {
        coverTitle: 'Boda Minimal',
        coverImage: '/assets/backgrounds/elegant_canvas.svg',
        slug: 'boda-minimal',
        status: 'LIVE',
        isPaid: true,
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
        allowCustomOg: true
      }
    });

    expect(wrapper.text()).toContain('Título Premium Exclusivo');
    expect(wrapper.text()).toContain('Descripción Premium');
    expect(wrapper.find('img').attributes('src')).toBe('https://media.invitazyon.online/deployments/gala/custom-og.jpg');
  });
});

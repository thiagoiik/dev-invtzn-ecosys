import { mount } from '@vue/test-utils';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import AudioTrimmer from '../AudioTrimmer.vue';

describe('AudioTrimmer.vue', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('muestra la duración y permite ajustar inicio y fin con botones -1s / +1s', async () => {
    const wrapper = mount(AudioTrimmer, {
      props: {
        audioUrl: 'https://media.invitazyon.online/deployments/boda/test.mp3',
        startOffset: 30,
        endOffset: 90,
        duration: 180
      }
    });

    expect(wrapper.get('[data-testid="start-time-label"]').text()).toBe('0:30');
    expect(wrapper.get('[data-testid="end-time-label"]').text()).toBe('1:30');
    expect(wrapper.get('[data-testid="segment-duration-badge"]').text()).toContain('1:00');

    await wrapper.get('[data-testid="start-plus-btn"]').trigger('click');
    expect(wrapper.emitted('update:startOffset')[0]).toEqual([31]);
    expect(wrapper.emitted('update:endOffset')[0]).toEqual([90]);

    await wrapper.get('[data-testid="end-minus-btn"]').trigger('click');
    expect(wrapper.emitted('update:endOffset')[1]).toEqual([89]);
  });

  it('respeta la duración mínima entre inicio y fin al presionar +1s', async () => {
    const wrapper = mount(AudioTrimmer, {
      props: {
        audioUrl: 'https://media.invitazyon.online/deployments/boda/test.mp3',
        startOffset: 45,
        endOffset: 50,
        duration: 180,
        minSegmentSeconds: 5
      }
    });

    const startPlusBtn = wrapper.get('[data-testid="start-plus-btn"]');
    expect(startPlusBtn.attributes('disabled')).toBeDefined();
  });

  it('reinicia el recorte a canción completa (0 y null) al pulsar Usar completa', async () => {
    const wrapper = mount(AudioTrimmer, {
      props: {
        audioUrl: 'https://media.invitazyon.online/deployments/boda/test.mp3',
        startOffset: 42,
        endOffset: 100,
        duration: 200
      }
    });

    await wrapper.get('[data-testid="reset-trim-btn"]').trigger('click');
    expect(wrapper.emitted('update:startOffset')[0]).toEqual([0]);
    expect(wrapper.emitted('update:endOffset')[0]).toEqual([null]);
  });

  it('hace fallback a línea de tiempo cuando AudioContext o CORS no están disponibles', async () => {
    const wrapper = mount(AudioTrimmer, {
      props: {
        audioUrl: 'https://external-no-cors.example.com/song.mp3',
        startOffset: 0,
        endOffset: null,
        duration: 120
      }
    });

    await wrapper.vm.$nextTick();
    expect(wrapper.find('[data-testid="waveform-track"]').exists()).toBe(true);
    expect(wrapper.text()).toContain('Vista de línea de tiempo');
  });
});

import { mount } from '@vue/test-utils';
import { describe, it, expect, beforeEach, vi } from 'vitest';
import AudioPlayer from '../AudioPlayer.vue';
import { useInvitationLifecycle } from '../../composables/useInvitationLifecycle';

describe('AudioPlayer.vue', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    const lifecycle = useInvitationLifecycle();
    lifecycle.reset();
  });

  it('arranca síncronamente en audioStartOffset al disparar el primer toque del sobre con metadata lista', async () => {
    const lifecycle = useInvitationLifecycle();
    const wrapper = mount(AudioPlayer, {
      props: {
        config: {
          audioUrl: 'https://media.invitazyon.online/deployments/boda/song.mp3',
          audioStartOffset: 42,
          audioEndOffset: 95,
          audioDuration: 200
        }
      }
    });

    const audioEl = wrapper.find('audio').element;
    Object.defineProperty(audioEl, 'readyState', { value: 2, configurable: true });
    Object.defineProperty(audioEl, 'duration', { value: 200, configurable: true });
    let currentTimeVal = 0;
    Object.defineProperty(audioEl, 'currentTime', {
      get: () => currentTimeVal,
      set: (v) => { currentTimeVal = v; },
      configurable: true
    });
    const playSpy = vi.spyOn(audioEl, 'play').mockResolvedValue(undefined);

    // Simular toque en el sello del sobre
    lifecycle.triggerFirstTouch();

    // Debe haberse ejecutado síncronamente dentro de triggerFirstTouch (antes del microtask de watch)
    expect(playSpy).toHaveBeenCalledTimes(1);
    expect(currentTimeVal).toBe(42);
  });

  it('en iOS/red lenta (readyState = 0) invoca play() síncronamente y salta a audioStartOffset en loadedmetadata', async () => {
    const lifecycle = useInvitationLifecycle();
    const wrapper = mount(AudioPlayer, {
      props: {
        config: {
          audioUrl: 'https://media.invitazyon.online/deployments/boda/song.mp3',
          audioStartOffset: 55,
          audioEndOffset: 110
        }
      }
    });

    const audioEl = wrapper.find('audio').element;
    let readyStateVal = 0;
    let durationVal = NaN;
    let currentTimeVal = 0;
    Object.defineProperty(audioEl, 'readyState', {
      get: () => readyStateVal,
      configurable: true
    });
    Object.defineProperty(audioEl, 'duration', {
      get: () => durationVal,
      configurable: true
    });
    Object.defineProperty(audioEl, 'currentTime', {
      get: () => currentTimeVal,
      set: (v) => { currentTimeVal = v; },
      configurable: true
    });
    const playSpy = vi.spyOn(audioEl, 'play').mockResolvedValue(undefined);

    lifecycle.triggerFirstTouch();
    expect(playSpy).toHaveBeenCalledTimes(1);
    expect(currentTimeVal).toBe(0);

    // Llega metadata del audio -> debe saltar al segundo 55
    readyStateVal = 1;
    durationVal = 210;
    await wrapper.find('audio').trigger('loadedmetadata');
    expect(currentTimeVal).toBe(55);
  });

  it('hace bucle del segmento recortado regresando a audioStartOffset al alcanzar audioEndOffset', async () => {
    const lifecycle = useInvitationLifecycle();
    const wrapper = mount(AudioPlayer, {
      props: {
        config: {
          audioUrl: 'https://media.invitazyon.online/deployments/boda/song.mp3',
          audioStartOffset: 40,
          audioEndOffset: 75,
          audioDuration: 180
        }
      }
    });

    const audioEl = wrapper.find('audio').element;
    Object.defineProperty(audioEl, 'readyState', { value: 4, configurable: true });
    Object.defineProperty(audioEl, 'duration', { value: 180, configurable: true });
    let currentTimeVal = 0;
    Object.defineProperty(audioEl, 'currentTime', {
      get: () => currentTimeVal,
      set: (v) => { currentTimeVal = v; },
      configurable: true
    });
    vi.spyOn(audioEl, 'play').mockResolvedValue(undefined);

    lifecycle.triggerFirstTouch();
    await Promise.resolve();
    expect(currentTimeVal).toBe(40);

    // Avanza hasta llegar al punto final del recorte
    currentTimeVal = 75.2;
    await wrapper.find('audio').trigger('timeupdate');
    expect(currentTimeVal).toBe(40);
  });

  it('no reproduce música de fondo al abrir el sobre si el video de portada tiene audio propio', () => {
    const lifecycle = useInvitationLifecycle();
    lifecycle.setVideoHasAudio(true);

    const wrapper = mount(AudioPlayer, {
      props: {
        config: {
          audioUrl: 'https://media.invitazyon.online/deployments/boda/song.mp3',
          audioStartOffset: 20
        }
      }
    });

    const playSpy = vi.spyOn(wrapper.find('audio').element, 'play').mockResolvedValue(undefined);
    lifecycle.triggerFirstTouch();
    expect(playSpy).not.toHaveBeenCalled();
  });
});

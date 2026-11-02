import { describe, it, expect, beforeEach, vi } from 'vitest';
import { useInvitationLifecycle } from '../useInvitationLifecycle';

describe('useInvitationLifecycle.js', () => {
  beforeEach(() => {
    vi.useRealTimers();
    const lifecycle = useInvitationLifecycle();
    lifecycle.reset();
  });

  it('debería inicializarse con isVideoReady en true cuando no requiere video', () => {
    const { isVideoReady, isVideoCover } = useInvitationLifecycle();
    expect(isVideoCover.value).toBe(false);
    expect(isVideoReady.value).toBe(true);
  });

  it('debería poner isVideoReady en false al indicar que requiere video y en true al notificar listo', () => {
    const lifecycle = useInvitationLifecycle();
    lifecycle.setRequiresVideo(true);
    expect(lifecycle.isVideoCover.value).toBe(true);
    expect(lifecycle.isVideoReady.value).toBe(false);

    lifecycle.notifyVideoReady();
    expect(lifecycle.isVideoReady.value).toBe(true);
  });

  it('debería activar el primer toque e incrementar triggers según videoHasAudio', () => {
    const lifecycle = useInvitationLifecycle();
    expect(lifecycle.hasFirstTouch.value).toBe(false);
    expect(lifecycle.audioTrigger.value).toBe(0);
    expect(lifecycle.videoTrigger.value).toBe(0);

    // Caso 1: Video sin audio propio (suena la música de fondo)
    lifecycle.setVideoHasAudio(false);
    lifecycle.triggerFirstTouch();
    expect(lifecycle.hasFirstTouch.value).toBe(true);
    expect(lifecycle.audioTrigger.value).toBe(1);
    expect(lifecycle.videoTrigger.value).toBe(1);

    // Caso 2: Video con audio propio (prioriza audio de video, no duplica audioTrigger)
    lifecycle.reset();
    lifecycle.setVideoHasAudio(true);
    lifecycle.triggerFirstTouch();
    expect(lifecycle.videoTrigger.value).toBe(1);
    expect(lifecycle.audioTrigger.value).toBe(0);
  });

  it('debería desbloquear con fallback después del timeout de resiliencia', () => {
    vi.useFakeTimers();
    const lifecycle = useInvitationLifecycle();
    lifecycle.setRequiresVideo(true);
    expect(lifecycle.isVideoReady.value).toBe(false);

    vi.advanceTimersByTime(4600);
    expect(lifecycle.isVideoReady.value).toBe(true);
    vi.useRealTimers();
  });
});

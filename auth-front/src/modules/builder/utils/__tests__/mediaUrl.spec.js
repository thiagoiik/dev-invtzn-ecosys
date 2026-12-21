import { describe, it, expect } from 'vitest';
import { isDeploymentMediaUrl, formatAudioTime } from '../mediaUrl';

describe('mediaUrl utils', () => {
  it('detecta URLs alojadas localmente con /media/deployments/<slug>/', () => {
    expect(
      isDeploymentMediaUrl('http://localhost:8000/media/deployments/mi-boda/song.mp3', 'mi-boda')
    ).toBe(true);
  });

  it('detecta URLs alojadas en Cloudflare R2 sin /media/', () => {
    expect(
      isDeploymentMediaUrl('https://media.invitazyon.online/deployments/mi-boda/song.mp3', 'mi-boda')
    ).toBe(true);
  });

  it('detecta URLs de R2 con nombre de bucket en el path', () => {
    expect(
      isDeploymentMediaUrl(
        'https://acct.r2.cloudflarestorage.com/invtzn-media-prod/deployments/mi-boda/song.mp3',
        'mi-boda'
      )
    ).toBe(true);
  });

  it('rechaza URLs externas o pertenecientes a otro slug', () => {
    expect(
      isDeploymentMediaUrl('https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3', 'mi-boda')
    ).toBe(false);
    expect(
      isDeploymentMediaUrl('https://media.invitazyon.online/deployments/otra-boda/song.mp3', 'mi-boda')
    ).toBe(false);
    expect(isDeploymentMediaUrl('', 'mi-boda')).toBe(false);
  });

  it('formatea segundos a mm:ss correctamente', () => {
    expect(formatAudioTime(0)).toBe('0:00');
    expect(formatAudioTime(42.8)).toBe('0:42');
    expect(formatAudioTime(125)).toBe('2:05');
    expect(formatAudioTime(-5)).toBe('0:00');
    expect(formatAudioTime(NaN)).toBe('0:00');
  });
});

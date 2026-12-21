/**
 * Determina si una URL apunta a un archivo multimedia alojado por Invitazyon
 * para el despliegue dado, soportando tanto almacenamiento local (/media/deployments/<slug>/...)
 * como Cloudflare R2 (/deployments/<slug>/... o /<bucket>/deployments/<slug>/...).
 */
export function isDeploymentMediaUrl(url, slug = '') {
  if (!url || typeof url !== 'string') return false;

  try {
    const parsed = new URL(url, 'http://localhost');
    const path = decodeURIComponent(parsed.pathname || '');

    if (slug) {
      return (
        path.includes(`/deployments/${slug}/`) ||
        path.startsWith(`deployments/${slug}/`)
      );
    }

    return path.includes('/deployments/') || path.startsWith('deployments/');
  } catch {
    return slug
      ? url.includes(`/deployments/${slug}/`)
      : url.includes('/deployments/');
  }
}

/**
 * Formatea segundos a mm:ss (ej. 42.5 -> "0:42", 125 -> "2:05").
 */
export function formatAudioTime(seconds) {
  if (typeof seconds !== 'number' || !Number.isFinite(seconds) || seconds < 0) {
    return '0:00';
  }
  const totalSecs = Math.floor(seconds);
  const mins = Math.floor(totalSecs / 60);
  const secs = totalSecs % 60;
  return `${mins}:${secs.toString().padStart(2, '0')}`;
}

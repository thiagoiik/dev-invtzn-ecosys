import hashlib
import io
import ipaddress
import logging
import os
import posixpath
import re
import socket
import sys
import urllib.parse

import requests
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.utils.html import escape

logger = logging.getLogger(__name__)

OG_WIDTH = 1200
OG_HEIGHT = 630
MAX_OG_BYTES = 220 * 1024  # Mantener cómodamente debajo del umbral de ~300 KB de WhatsApp
MAX_REMOTE_FETCH_BYTES = 10 * 1024 * 1024  # 10 MB máximo para descargar imagen externa
MAX_GUEST_NAME_LEN = 60

VALID_OG_FRAMING_MODES = {'auto', 'card_split', 'blur_fit', 'crop'}

UNSUPPORTED_OG_IMAGE_EXTENSIONS = {
    '.mp4', '.webm', '.mov', '.ogg', '.ogv', '.m4v',
    '.svg', '.heic', '.heif', '.avif',
    '.pdf', '.mp3', '.m4a', '.aac', '.wav', '.flac',
}

MIME_BY_EXTENSION = {
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.webp': 'image/webp',
    '.gif': 'image/gif',
}


def sanitize_guest_name(raw_name):
    """Limpia el parámetro ?para= para uso seguro en metadatos OG y UI."""
    if not raw_name:
        return ''
    text = str(raw_name)
    text = re.sub(r'<[^>]*>', '', text)
    text = re.sub(r'[\x00-\x1f\x7f]+', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) > MAX_GUEST_NAME_LEN:
        text = text[:MAX_GUEST_NAME_LEN].rstrip()
    return text


def is_valid_og_image_url(url):
    """Valida que una URL candidata sea usable como og:image raster en bots sociales."""
    if not url or not isinstance(url, str):
        return False
    cleaned = url.strip()
    if not cleaned:
        return False
    lower = cleaned.lower()
    if lower.startswith(('javascript:', 'data:', 'blob:')):
        return False
    parsed = urllib.parse.urlparse(cleaned)
    path = (parsed.path or '').lower()
    _, ext = posixpath.splitext(path)
    if ext in UNSUPPORTED_OG_IMAGE_EXTENSIONS:
        return False
    return True


def guess_image_mime(url):
    if not url:
        return 'image/jpeg'
    path = (urllib.parse.urlparse(str(url)).path or '').lower()
    _, ext = posixpath.splitext(path)
    return MIME_BY_EXTENSION.get(ext, 'image/jpeg')


def extract_cover_config(custom_data):
    """
    Extrae la configuración de portada soportando tanto la estructura moderna
    (custom_data['cover'] aunque exista custom_data['blocks']) como registros legacy
    donde la config vivía dentro de blocks[].config.
    """
    if not isinstance(custom_data, dict):
        return {}

    merged = {}
    blocks = custom_data.get('blocks')
    if isinstance(blocks, list):
        for block in blocks:
            if isinstance(block, dict) and (block.get('type') == 'CoverBlock' or block.get('id') == 'cover'):
                if isinstance(block.get('config'), dict):
                    merged.update(block['config'])
                break

    top_cover = custom_data.get('cover')
    if isinstance(top_cover, dict):
        for k, v in top_cover.items():
            if v not in (None, '') or k not in merged:
                merged[k] = v

    return merged


def extract_og_framing(custom_data):
    """Extrae y normaliza la configuración independiente de encuadre OG (mode, x, y, zoom)."""
    raw = custom_data.get('og_framing') if isinstance(custom_data, dict) else None
    if not isinstance(raw, dict):
        raw = {}

    mode = raw.get('mode') or 'auto'
    if mode not in VALID_OG_FRAMING_MODES:
        mode = 'auto'

    def _clamp(val, low, high, default):
        try:
            num = float(val)
        except (TypeError, ValueError):
            return default
        return max(low, min(high, num))

    return {
        'mode': mode,
        'x': round(_clamp(raw.get('x', 50), 0.0, 100.0, 50.0), 1),
        'y': round(_clamp(raw.get('y', 50), 0.0, 100.0, 50.0), 1),
        'zoom': round(_clamp(raw.get('zoom', 100), 100.0, 200.0, 100.0), 1),
    }


def deployment_uses_brand_og(deployment):
    """
    Regla comercial vigente:
    - Plantillas maestras ACTIVE siempre muestran su diseño real.
    - Borradores no pagados (DRAFT) y plan BASIC (incluso LIVE) muestran el banner oficial de Invitazyon.
    - STANDARD y PREMIUM publicados muestran la tarjeta del evento con encuadre/diseño real.
    """
    if deployment.status == deployment.StatusChoices.ACTIVE:
        return False

    is_live_or_paid = bool(deployment.is_paid) or deployment.status == deployment.StatusChoices.LIVE
    if not is_live_or_paid:
        return True

    features = deployment.allowed_features or {}
    if not features.get('og_framing') and not features.get('custom_og'):
        return True

    return False


def resolve_origins(request):
    """
    Separa el origen público del frontend (para og:url / canonical) del origen del API
    (para archivos /static/ servidos por WhiteNoise).
    """
    forwarded_host = (request.META.get('HTTP_X_FORWARDED_HOST') or '').split(',')[0].strip()
    api_host = request.get_host()
    frontend_host = forwarded_host or api_host

    forwarded_proto = (request.META.get('HTTP_X_FORWARDED_PROTO') or '').split(',')[0].strip().lower()
    is_local_front = any(tok in frontend_host for tok in ('localhost', '127.0.0.1', '.local', 'testserver'))
    is_local_api = any(tok in api_host for tok in ('localhost', '127.0.0.1', '.local', 'testserver'))

    if forwarded_proto in ('http', 'https'):
        front_proto = forwarded_proto
        api_proto = forwarded_proto
    else:
        front_proto = 'http' if is_local_front else 'https'
        api_proto = 'http' if is_local_api else 'https'

    return f"{front_proto}://{frontend_host}", f"{api_proto}://{api_host}"


def absolutize_url(url, *, frontend_base, api_base):
    if not url:
        return ''
    url = str(url).strip()
    if url.startswith(('http://', 'https://')):
        return url
    if url.startswith('/static/') or url.startswith('/media/'):
        return f"{api_base}{url}"
    if url.startswith('/'):
        return f"{frontend_base}{url}"
    return f"{frontend_base}/{url}"


def append_cache_buster(url, version_token):
    if not url or not version_token:
        return url
    parsed = urllib.parse.urlparse(url)
    query = urllib.parse.parse_qs(parsed.query, keep_blank_values=True)
    if 'v' in query:
        return url
    sep = '&' if parsed.query else '?'
    return f"{url}{sep}v={version_token}"


def compute_og_source_signature(deployment):
    """Firma determinista de los datos que determinan la tarjeta OG generada."""
    custom_data = deployment.custom_data if isinstance(deployment.custom_data, dict) else {}
    cover = extract_cover_config(custom_data)
    framing = extract_og_framing(custom_data)
    allow_custom_og = bool(deployment.allowed_features.get('custom_og')) or (
        deployment.status == deployment.StatusChoices.ACTIVE
    )

    candidate_image = ''
    is_custom_og_image = False
    if allow_custom_og and is_valid_og_image_url(custom_data.get('og_image')):
        candidate_image = custom_data['og_image'].strip()
        is_custom_og_image = True
    elif is_valid_og_image_url(cover.get('posterUrl')):
        candidate_image = cover['posterUrl'].strip()
    elif is_valid_og_image_url(cover.get('coverPhoto')):
        candidate_image = cover['coverPhoto'].strip()

    title = (
        (custom_data.get('og_title') if allow_custom_og else '')
        or cover.get('title')
        or custom_data.get('event_title')
        or ''
    )
    subtitle = (
        (custom_data.get('og_description') if allow_custom_og else '')
        or cover.get('subtitle')
        or ''
    )
    date_str = cover.get('date') or ''

    payload = (
        f"v2|{candidate_image}|{framing['mode']}|{framing['x']}|{framing['y']}|{framing['zoom']}|"
        f"{title}|{subtitle}|{date_str}|{int(is_custom_og_image)}"
    )
    sig = hashlib.sha256(payload.encode('utf-8')).hexdigest()[:16]
    return sig, {
        'source_image': candidate_image,
        'mode': framing['mode'],
        'pos_x': framing['x'],
        'pos_y': framing['y'],
        'zoom': framing['zoom'],
        'title': title,
        'subtitle': subtitle,
        'date': date_str,
        'is_custom_og_image': is_custom_og_image,
    }


def resolve_deployment_og_metadata(deployment, request, guest_name=''):
    """
    Resuelve metadatos Open Graph según estado y plan:
    - EXPIRED / INACTIVE: tarjeta neutra de evento finalizado.
    - DRAFT (no pagada) y BASIC (incluso LIVE): banner oficial de Invitazyon (visibilidad de marca).
    - STANDARD (LIVE): portada y textos reales del evento con tarjeta encuadrada (og_framing).
    - PREMIUM (LIVE) o plantilla ACTIVE: override manual og_* + encuadre + respaldo en portada.
    """
    frontend_base, api_base = resolve_origins(request)
    custom_data = deployment.custom_data if isinstance(deployment.custom_data, dict) else {}
    cover = extract_cover_config(custom_data)
    clean_guest = sanitize_guest_name(guest_name)

    canonical_url = f"{frontend_base}/i/{deployment.slug}"
    if clean_guest:
        canonical_url = f"{canonical_url}?para={urllib.parse.quote(clean_guest)}"

    version_ts = int(deployment.updated_at.timestamp()) if getattr(deployment, 'updated_at', None) else None

    # 1. Eventos expirados / inactivos
    if deployment.status in (deployment.StatusChoices.EXPIRED, 'INACTIVE'):
        image_url = append_cache_buster(f"{api_base}/static/deployments/og-free-banner.jpg", version_ts)
        return {
            'title': 'Invitación no disponible · Invitazyon',
            'description': 'Este evento ha finalizado o la invitación ya no se encuentra activa.',
            'image_url': image_url,
            'canonical_url': canonical_url,
            'image_type': 'image/jpeg',
            'image_width': OG_WIDTH,
            'image_height': OG_HEIGHT,
        }

    # 2. Borradores no pagados y Plan Básico (banner oficial de marca Invitazyon)
    if deployment_uses_brand_og(deployment):
        event_title = cover.get('title') or custom_data.get('event_title') or 'Evento Especial'
        title = f"Invitación: {event_title}"
        if clean_guest:
            title = f"{clean_guest} · {title}"
        description = 'Crea tus propias invitaciones digitales interactivas en Invitazyon.'
        image_url = append_cache_buster(f"{api_base}/static/deployments/og-free-banner.jpg", version_ts)
        return {
            'title': title,
            'description': description,
            'image_url': image_url,
            'canonical_url': canonical_url,
            'image_type': 'image/jpeg',
            'image_width': OG_WIDTH,
            'image_height': OG_HEIGHT,
        }

    # 3. Standard / Premium (LIVE) o plantilla ACTIVE
    allow_custom_og = bool(deployment.allowed_features.get('custom_og')) or (
        deployment.status == deployment.StatusChoices.ACTIVE
    )

    title = ''
    description = ''
    image_url = ''

    if allow_custom_og:
        title = (custom_data.get('og_title') or '').strip()
        description = (custom_data.get('og_description') or '').strip()

    if not title:
        title = (
            (cover.get('title') or '').strip()
            or (custom_data.get('event_title') or '').strip()
            or f"Invitación de {deployment.slug}"
        )

    if clean_guest:
        title = f"{clean_guest} · {title}"

    if not description:
        subtitle = (cover.get('subtitle') or '').strip()
        event_date = (cover.get('date') or '').strip()
        if subtitle and event_date and event_date.lower() not in subtitle.lower():
            description = f"{subtitle} · {event_date}"
        else:
            description = (
                subtitle
                or event_date
                or (custom_data.get('event_description') or '').strip()
                or '¡Te invitamos a celebrar con nosotros! Toca para ver todos los detalles.'
            )

    current_sig, _ = compute_og_source_signature(deployment)
    cached_img = custom_data.get('_og_cached_image')
    cached_hash = custom_data.get('_og_cached_hash')
    if cached_img and cached_hash == current_sig and is_valid_og_image_url(cached_img):
        image_url = cached_img
    elif allow_custom_og and is_valid_og_image_url(custom_data.get('og_image')):
        image_url = custom_data['og_image'].strip()
    elif is_valid_og_image_url(cover.get('posterUrl')):
        image_url = cover['posterUrl'].strip()
    elif is_valid_og_image_url(cover.get('coverPhoto')):
        image_url = cover['coverPhoto'].strip()
    else:
        image_url = f"{api_base}/static/deployments/og-premium-card.jpg"

    image_url = absolutize_url(image_url, frontend_base=frontend_base, api_base=api_base)

    r2_domain = getattr(settings, 'R2_CUSTOM_DOMAIN', None) or ''
    if (
        image_url.startswith(api_base)
        or image_url.startswith(frontend_base)
        or (r2_domain and r2_domain in image_url)
    ):
        image_url = append_cache_buster(image_url, version_ts)

    return {
        'title': title,
        'description': description,
        'image_url': image_url,
        'canonical_url': canonical_url,
        'image_type': guess_image_mime(image_url),
        'image_width': OG_WIDTH,
        'image_height': OG_HEIGHT,
    }


def build_og_html(
    *,
    title,
    description,
    image_url,
    canonical_url,
    site_name='Invitazyon',
    og_type='website',
    image_width=OG_WIDTH,
    image_height=OG_HEIGHT,
    image_type='image/jpeg',
    image_alt=None,
    robots='noindex, nofollow',
    cta_label='Abrir invitación',
):
    """Genera HTML Open Graph + Twitter Cards estrictamente escapado contra XSS."""
    e_title = escape(str(title or 'Invitazyon'))
    e_desc = escape(str(description or ''))
    e_img = escape(str(image_url or ''))
    e_url = escape(str(canonical_url or ''))
    e_site = escape(str(site_name))
    e_type = escape(str(og_type))
    e_img_type = escape(str(image_type or 'image/jpeg'))
    e_alt = escape(str(image_alt or title or 'Invitazyon'))
    e_robots = escape(str(robots))
    e_cta = escape(str(cta_label))

    secure_img_tag = ''
    if str(image_url or '').startswith('https://'):
        secure_img_tag = f'\n    <meta property="og:image:secure_url" content="{e_img}">'

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <title>{e_title}</title>
    <meta name="description" content="{e_desc}">
    <link rel="canonical" href="{e_url}">

    <meta property="og:title" content="{e_title}">
    <meta property="og:description" content="{e_desc}">
    <meta property="og:image" content="{e_img}">{secure_img_tag}
    <meta property="og:image:type" content="{e_img_type}">
    <meta property="og:image:width" content="{int(image_width)}">
    <meta property="og:image:height" content="{int(image_height)}">
    <meta property="og:image:alt" content="{e_alt}">
    <meta property="og:url" content="{e_url}">
    <meta property="og:type" content="{e_type}">
    <meta property="og:site_name" content="{e_site}">
    <meta property="og:locale" content="es_MX">

    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{e_title}">
    <meta name="twitter:description" content="{e_desc}">
    <meta name="twitter:image" content="{e_img}">

    <meta name="robots" content="{e_robots}">
</head>
<body>
    <h1>{e_title}</h1>
    <p>{e_desc}</p>
    <img src="{e_img}" alt="{e_alt}">
    <p><a href="{e_url}">{e_cta}</a></p>
</body>
</html>"""


def _extract_storage_path(url):
    """Si la URL corresponde a nuestro almacenamiento (local /media/ o R2), devuelve el path relativo."""
    if not url:
        return None
    parsed = urllib.parse.urlparse(str(url))
    host = (parsed.hostname or '').lower()
    raw_path = urllib.parse.unquote(parsed.path or '')
    media_url = getattr(settings, 'MEDIA_URL', '/media/')
    r2_domain = (getattr(settings, 'R2_CUSTOM_DOMAIN', None) or '').lower()
    bucket_name = getattr(settings, 'AWS_STORAGE_BUCKET_NAME', None) or ''

    is_r2 = bool(r2_domain and host == r2_domain)
    is_local_media = bool(media_url and raw_path.startswith(media_url))

    if not is_r2 and not is_local_media:
        return None

    rel = raw_path[len(media_url):] if is_local_media else raw_path
    rel = rel.lstrip('/')
    if bucket_name and rel.startswith(f"{bucket_name}/"):
        rel = rel[len(bucket_name) + 1:]

    normalized = posixpath.normpath(rel) if rel else ''
    if not normalized or normalized.startswith('/') or '..' in normalized.split('/'):
        return None
    return normalized


def _is_safe_public_url(url):
    """Protección SSRF: solo permite HTTP(S) hacia IPs públicas enrutables."""
    parsed = urllib.parse.urlparse(str(url))
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        return False
    hostname = parsed.hostname.lower()
    if hostname in ('localhost', '127.0.0.1', '::1') or hostname.endswith('.local'):
        return False
    try:
        infos = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == 'https' else 80))
    except socket.gaierror:
        return False
    for _, _, _, _, sockaddr in infos:
        ip = ipaddress.ip_address(sockaddr[0])
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast:
            return False
    return True


def _load_source_image_bytes(source_url):
    """Carga bytes de imagen desde default_storage (preferido) o HTTP público seguro."""
    if not source_url:
        return None

    storage_path = _extract_storage_path(source_url)
    if storage_path and default_storage.exists(storage_path):
        with default_storage.open(storage_path, 'rb') as f:
            return f.read()

    allow_remote = getattr(settings, 'OG_ALLOW_REMOTE_FETCH', 'pytest' not in sys.modules)
    if not allow_remote:
        return None

    if not _is_safe_public_url(source_url):
        logger.warning("URL remota bloqueada para generación OG (SSRF/local): %s", source_url)
        return None

    try:
        resp = requests.get(source_url, timeout=5.0, stream=True, headers={'User-Agent': 'InvitazyonOGBuilder/1.0'})
        resp.raise_for_status()
        ctype = (resp.headers.get('Content-Type') or '').lower()
        if ctype and not ctype.startswith('image/'):
            return None
        chunks = []
        total = 0
        for chunk in resp.iter_content(chunk_size=65536):
            total += len(chunk)
            if total > MAX_REMOTE_FETCH_BYTES:
                logger.warning("Imagen remota excede límite de 10 MB para OG: %s", source_url)
                return None
            chunks.append(chunk)
        return b''.join(chunks)
    except Exception as exc:
        logger.warning("No se pudo descargar imagen remota para OG (%s): %s", source_url, exc)
        return None


def _encode_optimized_jpeg(img):
    """Codifica una imagen RGB a JPEG progresivo respetando MAX_OG_BYTES."""
    for quality in (82, 74, 66, 58):
        buf = io.BytesIO()
        img.save(buf, format='JPEG', quality=quality, optimize=True, progressive=True)
        data = buf.getvalue()
        if len(data) <= MAX_OG_BYTES or quality == 58:
            return data
    return data


def _load_font(size, bold=False, serif=False):
    from PIL import ImageFont

    if serif:
        candidates = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',
            r'C:\Windows\Fonts\georgiab.ttf' if bold else r'C:\Windows\Fonts\georgia.ttf',
        ]
    else:
        candidates = [
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf' if bold else '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
            r'C:\Windows\Fonts\segoeuib.ttf' if bold else r'C:\Windows\Fonts\segoeui.ttf',
        ]

    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size), True
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size), False
    except TypeError:
        return ImageFont.load_default(), False


def _prepare_font_text(text, has_unicode_font):
    """Solo elimina acentos si falta una fuente TTF Unicode (evita cuadros tofu en contenedores sin fuentes)."""
    if has_unicode_font or not text:
        return text
    import unicodedata
    normalized = unicodedata.normalize('NFKD', str(text))
    return ''.join(ch for ch in normalized if not unicodedata.combining(ch)).replace('¡', '').replace('¿', '')


def _wrap_text(draw, text, font, max_width, max_lines=2):
    """Divide texto por palabras sin desbordar max_width."""
    words = (text or '').strip().split()
    if not words:
        return []
    lines = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
            if len(lines) == max_lines - 1:
                break
    remaining_idx = sum(len(line.split()) for line in lines)
    rest = ' '.join(words[remaining_idx:])
    if rest:
        # Recortar última línea con elipsis si aún desborda
        while rest and (draw.textbbox((0, 0), rest, font=font)[2] > max_width):
            rest = rest[:-2].rstrip() + '…'
            if len(rest) <= 2:
                break
        lines.append(rest)
    return lines[:max_lines]


def _crop_with_zoom(img, target_w, target_h, pos_x=50.0, pos_y=50.0, zoom=100.0):
    """Recorte proporcional exacto con pan (pos_x/pos_y en 0..100) y zoom (100..200%)."""
    from PIL import Image

    cx = max(0.0, min(1.0, float(pos_x) / 100.0))
    cy = max(0.0, min(1.0, float(pos_y) / 100.0))
    scale = max(1.0, min(2.0, float(zoom) / 100.0))

    base_ratio = max(target_w / img.width, target_h / img.height)
    scaled_w = max(target_w, int(round(img.width * base_ratio * scale)))
    scaled_h = max(target_h, int(round(img.height * base_ratio * scale)))

    resized = img.resize((scaled_w, scaled_h), Image.Resampling.LANCZOS)
    left = int(round((scaled_w - target_w) * cx))
    top = int(round((scaled_h - target_h) * cy))
    return resized.crop((left, top, left + target_w, top + target_h))


def _render_blur_fit_card(img, *, pos_x=50.0, pos_y=50.0, zoom=100.0):
    """Muestra la imagen completa proporcional centrada sobre fondo difuminado estilo bokeh."""
    from PIL import Image, ImageDraw, ImageFilter, ImageOps

    bg = ImageOps.fit(img, (OG_WIDTH, OG_HEIGHT), method=Image.Resampling.LANCZOS).filter(
        ImageFilter.GaussianBlur(radius=26)
    )
    veil = Image.new('RGBA', (OG_WIDTH, OG_HEIGHT), (10, 15, 28, 110))
    canvas = Image.alpha_composite(bg.convert('RGBA'), veil)

    # Tamaño proporcional del marco central respetando aspecto original
    max_h = OG_HEIGHT - 44
    max_w = OG_WIDTH - 80
    fit_ratio = min(max_w / img.width, max_h / img.height)
    frame_w = max(240, int(round(img.width * fit_ratio)))
    frame_h = max(240, int(round(img.height * fit_ratio)))

    fg = _crop_with_zoom(img, frame_w, frame_h, pos_x=pos_x, pos_y=pos_y, zoom=zoom)

    x0 = (OG_WIDTH - frame_w) // 2
    y0 = (OG_HEIGHT - frame_h) // 2

    # Sombra suave detrás de la foto centrada
    shadow = Image.new('RGBA', (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0))
    s_draw = ImageDraw.Draw(shadow)
    s_draw.rounded_rectangle(
        [x0 - 4, y0 + 6, x0 + frame_w + 4, y0 + frame_h + 14],
        radius=16,
        fill=(0, 0, 0, 130),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=14))
    canvas = Image.alpha_composite(canvas, shadow)

    # Máscara con esquinas suavemente redondeadas
    mask = Image.new('L', (frame_w, frame_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, frame_w - 1, frame_h - 1], radius=14, fill=255)
    canvas.paste(fg.convert('RGBA'), (x0, y0), mask)

    # Marco sutil dorado/blanco traslúcido
    border_layer = Image.new('RGBA', (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0))
    ImageDraw.Draw(border_layer).rounded_rectangle(
        [x0, y0, x0 + frame_w - 1, y0 + frame_h - 1],
        radius=14,
        outline=(255, 255, 255, 85),
        width=2,
    )
    canvas = Image.alpha_composite(canvas, border_layer)
    return canvas.convert('RGB')


def _render_card_split(img, *, pos_x=50.0, pos_y=50.0, zoom=100.0, title='', subtitle='', date_str=''):
    """Tarjeta editorial 2 columnas: foto vertical izquierda (500x630) + panel elegante derecha (700x630)."""
    from PIL import Image, ImageDraw

    left_w = 500
    right_x = left_w

    # Muestrear tono dominante oscuro suave de la foto para armonizar el fondo del panel derecho
    tiny = img.resize((8, 8), Image.Resampling.BILINEAR)
    pixels = list(tiny.get_flattened_data()) if hasattr(tiny, 'get_flattened_data') else list(tiny.getdata())
    avg_r = sum(p[0] for p in pixels) / len(pixels)
    avg_g = sum(p[1] for p in pixels) / len(pixels)
    avg_b = sum(p[2] for p in pixels) / len(pixels)
    base_r = int(11 * 0.78 + (avg_r * 0.22) * 0.22)
    base_g = int(21 * 0.78 + (avg_g * 0.22) * 0.22)
    base_b = int(44 * 0.78 + (avg_b * 0.22) * 0.22)

    canvas = Image.new('RGB', (OG_WIDTH, OG_HEIGHT), (base_r, base_g, base_b))
    draw = ImageDraw.Draw(canvas)

    # Degradado sutil en el panel derecho
    for y in range(OG_HEIGHT):
        t = y / OG_HEIGHT
        r = min(255, int(base_r + 10 * t))
        g = min(255, int(base_g + 14 * t))
        b = min(255, int(base_b + 22 * t))
        draw.line([(right_x - 30, y), (OG_WIDTH, y)], fill=(r, g, b))

    # Columna izquierda con encuadre interactivo X/Y/Zoom
    photo_panel = _crop_with_zoom(img, left_w, OG_HEIGHT, pos_x=pos_x, pos_y=pos_y, zoom=zoom)
    canvas.paste(photo_panel, (0, 0))

    # Transición suave (feather de 48px) en el borde derecho de la foto hacia el panel editorial
    feather_w = 48
    fade = Image.new('RGBA', (feather_w, OG_HEIGHT), (0, 0, 0, 0))
    f_draw = ImageDraw.Draw(fade)
    for x in range(feather_w):
        alpha = int(255 * ((x / (feather_w - 1)) ** 1.6))
        f_draw.line([(x, 0), (x, OG_HEIGHT)], fill=(base_r, base_g, base_b, alpha))
    canvas = Image.alpha_composite(canvas.convert('RGBA'), Image.new('RGBA', (OG_WIDTH, OG_HEIGHT), (0, 0, 0, 0)))
    canvas.paste(fade, (left_w - feather_w, 0), fade)
    canvas = canvas.convert('RGB')
    draw = ImageDraw.Draw(canvas)

    # Marco ornamental dorado sutil en el panel derecho
    gold = (212, 175, 106)
    gold_soft = (158, 129, 76)
    pad_l = right_x + 48
    pad_r = OG_WIDTH - 48
    max_text_w = pad_r - pad_l - 12

    draw.rectangle([right_x + 22, 28, OG_WIDTH - 28, OG_HEIGHT - 28], outline=gold_soft, width=1)
    draw.line([(pad_l, 122), (pad_l + 110, 122)], fill=gold, width=2)

    f_kicker, u_kicker = _load_font(18, bold=True, serif=False)
    f_title, u_title = _load_font(50, bold=False, serif=True)
    f_sub, u_sub = _load_font(23, bold=False, serif=False)
    f_date, u_date = _load_font(21, bold=True, serif=False)
    f_cta, u_cta = _load_font(19, bold=True, serif=False)

    draw.text((pad_l, 86), 'I N V I T A Z Y O N', font=f_kicker, fill=gold)

    display_title = _prepare_font_text((title or 'Invitación Especial').strip(), u_title)
    title_lines = _wrap_text(draw, display_title, f_title, max_text_w, max_lines=2)
    cur_y = 148
    for line in title_lines:
        draw.text((pad_l, cur_y), line, font=f_title, fill=(255, 250, 240))
        cur_y += 60

    cur_y += 14
    clean_sub = _prepare_font_text((subtitle or '').strip(), u_sub)
    if clean_sub:
        sub_lines = _wrap_text(draw, clean_sub, f_sub, max_text_w, max_lines=2)
        for line in sub_lines:
            draw.text((pad_l, cur_y), line, font=f_sub, fill=(214, 223, 238))
            cur_y += 32
        cur_y += 12

    clean_date = _prepare_font_text((date_str or '').strip(), u_date)
    if clean_date:
        date_lines = _wrap_text(draw, clean_date.upper(), f_date, max_text_w, max_lines=1)
        if date_lines:
            draw.text((pad_l, min(cur_y + 4, 425)), date_lines[0], font=f_date, fill=gold)

    # Botón visual CTA inferior
    cta_text = _prepare_font_text('Toca para abrir tu invitación', u_cta)
    cta_bbox = draw.textbbox((0, 0), cta_text, font=f_cta)
    pill_w = min(max_text_w, (cta_bbox[2] - cta_bbox[0]) + 56)
    pill_h = 52
    py0 = OG_HEIGHT - 118
    draw.rounded_rectangle([pad_l, py0, pad_l + pill_w, py0 + pill_h], radius=26, fill=gold)
    tx = pad_l + (pill_w - (cta_bbox[2] - cta_bbox[0])) // 2
    draw.text((tx, py0 + 14), cta_text, font=f_cta, fill=(15, 23, 42))

    return canvas


def _render_branded_fallback_card(title, date_str):
    """Renderiza tarjeta elegante 1200x630 navy & gold con título y fecha reales cuando no hay foto."""
    from PIL import Image, ImageDraw

    card = Image.new('RGB', (OG_WIDTH, OG_HEIGHT), (11, 27, 58))
    draw = ImageDraw.Draw(card)
    for y in range(OG_HEIGHT):
        r = int(10 + 10 * (y / OG_HEIGHT))
        g = int(23 + 16 * (y / OG_HEIGHT))
        b = int(50 + 26 * (y / OG_HEIGHT))
        draw.line([(0, y), (OG_WIDTH, y)], fill=(r, g, b))

    gold = (212, 175, 106)
    gold_soft = (158, 129, 76)
    draw.rectangle([38, 38, OG_WIDTH - 38, OG_HEIGHT - 38], outline=gold, width=3)
    draw.rectangle([50, 50, OG_WIDTH - 50, OG_HEIGHT - 50], outline=gold_soft, width=1)
    for cx, cy in [(50, 50), (OG_WIDTH - 50, 50), (50, OG_HEIGHT - 50), (OG_WIDTH - 50, OG_HEIGHT - 50)]:
        draw.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=gold)

    f_kicker, _ = _load_font(20, bold=True, serif=False)
    f_title, u_title = _load_font(54, bold=False, serif=True)
    f_date, u_date = _load_font(26, bold=False, serif=False)
    f_cta, u_cta = _load_font(20, bold=True, serif=False)

    def _centered(y, text, font, fill):
        bbox = draw.textbbox((0, 0), text, font=font)
        tw = bbox[2] - bbox[0]
        draw.text(((OG_WIDTH - tw) // 2, y), text, font=font, fill=fill)

    display_title = _prepare_font_text((title or 'Tienes una Invitación Especial').strip(), u_title)
    if len(display_title) > 36:
        display_title = display_title[:35].rstrip() + ('…' if u_title else '...')

    _centered(140, 'I N V I T A Z Y O N', f_kicker, gold)
    draw.line([(OG_WIDTH // 2 - 80, 180), (OG_WIDTH // 2 + 80, 180)], fill=gold_soft, width=2)
    _centered(220, display_title, f_title, (255, 250, 240))
    if date_str:
        _centered(315, _prepare_font_text(str(date_str).strip()[:50], u_date), f_date, (214, 223, 238))
    else:
        _centered(315, _prepare_font_text('Acompáñanos a celebrar un momento inolvidable', u_date), f_date, (214, 223, 238))

    pill_w, pill_h = 350, 56
    px0 = (OG_WIDTH - pill_w) // 2
    py0 = 425
    draw.rounded_rectangle([px0, py0, px0 + pill_w, py0 + pill_h], radius=28, fill=gold)
    _centered(py0 + 15, _prepare_font_text('Toca para abrir tu invitación', u_cta), f_cta, (15, 23, 42))
    return card


def resolve_effective_framing_mode(mode, img_width, img_height):
    """Si el modo es auto, usa card_split en fotos verticales (ej. 9:16) y crop en horizontales."""
    if mode in ('card_split', 'blur_fit', 'crop'):
        return mode
    if img_height > (img_width * 1.15):
        return 'card_split'
    return 'crop'


def render_og_jpeg_bytes(
    *,
    source_bytes=None,
    mode='auto',
    pos_x=50,
    pos_y=50,
    zoom=100,
    title='',
    subtitle='',
    date_str='',
):
    """Genera los bytes JPEG 1200x630 (<220 KB) con Pillow según el modo elegido y encuadre X/Y/Zoom."""
    from PIL import Image, ImageOps

    if source_bytes:
        with Image.open(io.BytesIO(source_bytes)) as raw_img:
            img = ImageOps.exif_transpose(raw_img)
            if img.mode in ('RGBA', 'LA', 'P'):
                bg = Image.new('RGB', img.size, (15, 23, 42))
                converted = img.convert('RGBA')
                bg.paste(converted, mask=converted.split()[-1])
                img = bg
            else:
                img = img.convert('RGB')

            effective_mode = resolve_effective_framing_mode(mode, img.width, img.height)

            if effective_mode == 'card_split':
                rendered = _render_card_split(
                    img,
                    pos_x=pos_x,
                    pos_y=pos_y,
                    zoom=zoom,
                    title=title,
                    subtitle=subtitle,
                    date_str=date_str,
                )
            elif effective_mode == 'blur_fit':
                rendered = _render_blur_fit_card(
                    img,
                    pos_x=pos_x,
                    pos_y=pos_y,
                    zoom=zoom,
                )
            else:
                rendered = _crop_with_zoom(
                    img,
                    OG_WIDTH,
                    OG_HEIGHT,
                    pos_x=pos_x,
                    pos_y=pos_y,
                    zoom=zoom,
                )

            return _encode_optimized_jpeg(rendered)

    card = _render_branded_fallback_card(title=title, date_str=date_str)
    return _encode_optimized_jpeg(card)


def generate_og_image_for_deployment(deployment):
    """
    Genera y persiste en default_storage (Cloudflare R2 en sandbox/prod) la tarjeta OG
    optimizada 1200x630 para despliegues Standard/Premium (LIVE) o plantillas ACTIVE.
    """
    if deployment_uses_brand_og(deployment):
        return None

    try:
        import PIL  # noqa: F401
    except ImportError:
        logger.warning("Pillow no instalado; omitiendo generación de tarjeta OG optimizada.")
        return None

    custom_data = dict(deployment.custom_data) if isinstance(deployment.custom_data, dict) else {}
    sig, ctx = compute_og_source_signature(deployment)

    if custom_data.get('_og_cached_hash') == sig and custom_data.get('_og_cached_image'):
        return custom_data['_og_cached_image']

    source_bytes = None
    if ctx['source_image']:
        source_bytes = _load_source_image_bytes(ctx['source_image'])
        if source_bytes is None:
            return None

    jpeg_bytes = render_og_jpeg_bytes(
        source_bytes=source_bytes,
        mode=ctx['mode'],
        pos_x=ctx['pos_x'],
        pos_y=ctx['pos_y'],
        zoom=ctx['zoom'],
        title=ctx['title'],
        subtitle=ctx['subtitle'],
        date_str=ctx['date'],
    )

    old_cached_url = custom_data.get('_og_cached_image')
    save_path = f"deployments/{deployment.slug}/og-card-{sig}.jpg"
    if default_storage.exists(save_path):
        default_storage.delete(save_path)
    stored_path = default_storage.save(save_path, ContentFile(jpeg_bytes))
    stored_url = default_storage.url(stored_path)

    old_rel = _extract_storage_path(old_cached_url) if old_cached_url else None
    if old_rel and old_rel != stored_path and old_rel.startswith(f"deployments/{deployment.slug}/og-card-"):
        try:
            if default_storage.exists(old_rel):
                default_storage.delete(old_rel)
        except Exception:
            pass

    custom_data['_og_cached_image'] = stored_url
    custom_data['_og_cached_hash'] = sig

    from deployments.models import Deployment
    Deployment.objects.filter(pk=deployment.pk).update(custom_data=custom_data)
    deployment.custom_data = custom_data
    return stored_url

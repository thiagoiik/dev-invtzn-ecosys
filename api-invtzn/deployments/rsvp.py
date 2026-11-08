from rest_framework import serializers
from rest_framework.throttling import AnonRateThrottle

MAX_COMPANIONS = 5


class RsvpSubmitThrottle(AnonRateThrottle):
    """Limita los envíos de RSVP por IP para frenar spam sobre el endpoint público."""
    scope = 'rsvp_submit'
    rate = '20/min'

    def get_cache_key(self, request, view):
        # Aplica también a usuarios autenticados: el endpoint es público.
        return self.cache_format % {
            'scope': self.scope,
            'ident': self.get_ident(request),
        }


class RsvpSubmitSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150, trim_whitespace=True)
    attending = serializers.BooleanField(required=False, default=True)
    companions_count = serializers.IntegerField(required=False, default=0, min_value=0, max_value=MAX_COMPANIONS)
    menu_selection = serializers.CharField(required=False, allow_blank=True, default='', max_length=100)
    dietary_notes = serializers.CharField(required=False, allow_blank=True, default='', max_length=500)
    # Honeypot: los humanos no lo ven ni lo llenan; los bots sí.
    website = serializers.CharField(required=False, allow_blank=True, default='')

    def to_internal_value(self, data):
        # Compatibilidad con clientes que envían attending como 'false'/'no'/'0'.
        data = data.copy() if hasattr(data, 'copy') else dict(data)
        attending = data.get('attending')
        if isinstance(attending, str):
            data['attending'] = attending.strip().lower() not in ('false', 'no', '0')
        return super().to_internal_value(data)


def effective_rsvp_tier(deployment):
    """Tier efectivo del RSVP: el configurado en el diseño o, si no, el del producto."""
    rsvp_cfg = (deployment.custom_data or {}).get('rsvp') or {}
    tier = rsvp_cfg.get('tier') or (deployment.product.tier_level if deployment.product else None)
    return tier if tier in ('BASIC', 'STANDARD', 'PREMIUM') else 'BASIC'

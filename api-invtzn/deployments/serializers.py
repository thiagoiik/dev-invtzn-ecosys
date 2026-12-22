from rest_framework import serializers
from django.core.validators import RegexValidator
from .models import Deployment
from telemetry.models import SystemLog

class DeploymentSerializer(serializers.ModelSerializer):
    allowed_features = serializers.ReadOnlyField()
    slug = serializers.CharField(
        max_length=100,
        required=False,
        allow_blank=True,
        allow_null=True,
        validators=[
            RegexValidator(
                regex=r'^[a-z0-9-]+$',
                message="El slug solo puede contener letras minúsculas, números y guiones."
            )
        ]
    )

    product_tier = serializers.CharField(source='product.tier_level', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = Deployment
        fields = '__all__'
        read_only_fields = ('user', 'status', 'is_paid', 'created_at', 'updated_at', 'allowed_features')

    def to_internal_value(self, data):
        from inventory.models import Product
        
        data_copy = data.copy() if hasattr(data, 'copy') else dict(data)
        product_id = data_copy.get('product')
        
        if product_id:
            try:
                if str(product_id) == '1' and not Product.objects.filter(id=1).exists():
                    default_product = Product.objects.filter(display_pcard=True).first()
                    if not default_product:
                        default_product = Product.objects.filter(product_type=Product.ProductType.DIGITAL, tier_level=Product.TierLevel.BASIC).first()
                    if not default_product:
                        default_product = Product.objects.filter(product_type=Product.ProductType.DIGITAL).first()
                    if not default_product:
                        default_product = Product.objects.first()
                    if default_product:
                        data_copy['product'] = default_product.id
            except Exception:
                pass

                
        return super().to_internal_value(data_copy)



    def validate_slug(self, value):
        if value:
            import re
            if not re.match(r'^[a-z0-9-]+$', value):
                raise serializers.ValidationError("El slug solo puede contener letras minúsculas, números y guiones.")
        return value

    def validate_custom_data(self, value):
        deployment = self.instance

        if not isinstance(value, dict):
            return value
            
        if not deployment:
            # En creación, permitimos omitir la validación de tiers ya que empieza vacío
            return value

        # Bypass de validación para administradores y diseñadores (staff)
        request = self.context.get('request')
        if request and request.user:
            if getattr(request.user, 'is_superuser', False):
                return value
            try:
                from profiles.models import UserProfile
                profile = UserProfile.objects.get(remote_auth_id=request.user.id)
                if profile.custom_role in [UserProfile.Role.ADMIN, UserProfile.Role.DESIGNER]:
                    return value
            except Exception:
                pass

        # El tier del RSVP no puede superar al del producto contratado (solo el staff lo simula)
        rsvp_cfg = value.get('rsvp')
        if isinstance(rsvp_cfg, dict) and rsvp_cfg.get('tier'):
            ranks = {'BASIC': 0, 'STANDARD': 1, 'PREMIUM': 2}
            product_tier = deployment.product.tier_level if deployment.product else 'BASIC'
            if ranks.get(rsvp_cfg['tier'], 0) > ranks.get(product_tier, 0):
                value['rsvp'] = {**rsvp_cfg, 'tier': product_tier}

        try:
            allowed = deployment.allowed_features
            blocks = value.get('blocks', [])

            # 1. Validar bloques dinámicos
            for block in blocks:
                b_type = block.get('type')
                b_visible = block.get('visible', True)
                if b_visible:
                    if b_type == 'CountdownTimer' and not allowed.get('countdown_timer'):
                        raise serializers.ValidationError("El bloque de Cuenta Regresiva (CountdownTimer) requiere plan Standard o Premium.")
                    if b_type == 'TimelineBlock' and not allowed.get('timeline'):
                        raise serializers.ValidationError("El bloque de Itinerario (TimelineBlock) requiere plan Premium.")
                    if b_type == 'GiftTableBlock' and not allowed.get('gift_table'):
                        raise serializers.ValidationError("El bloque de Mesa de Regalos (GiftTableBlock) requiere plan Premium.")
                    if b_type == 'PhotoCarouselBlock' and not allowed.get('photo_carousel'):
                        raise serializers.ValidationError("El bloque de Galería de Fotos (PhotoCarouselBlock) requiere plan Premium.")

            # 2. Validar audio/música y recorte (audio_trim exclusivo de Premium)
            music = value.get('music') or {}
            if not isinstance(music, dict):
                music = {}
            has_music_enabled = bool(value.get('has_music', False) or music.get('has_music', False))
            if has_music_enabled and not allowed.get('background_music'):
                raise serializers.ValidationError("La música de fondo no está permitida en este plan.")

            import math

            def _parse_optional_seconds(raw, field_name):
                if raw in (None, ''):
                    return None
                try:
                    val = float(raw)
                except (TypeError, ValueError):
                    raise serializers.ValidationError(f"El campo {field_name} debe ser un número válido.")
                if not math.isfinite(val) or val < 0:
                    raise serializers.ValidationError(f"El campo {field_name} debe ser un número mayor o igual a 0.")
                return val

            parsed_start = _parse_optional_seconds(music.get('audioStartOffset'), 'audioStartOffset')
            parsed_end = _parse_optional_seconds(music.get('audioEndOffset'), 'audioEndOffset')

            has_trim_config = (
                (parsed_start is not None and parsed_start > 0)
                or (parsed_end is not None)
            )
            if has_music_enabled and has_trim_config and not allowed.get('audio_trim'):
                raise serializers.ValidationError(
                    "El recorte de audio y punto de inicio personalizado requiere plan Premium."
                )

            if parsed_end is not None:
                effective_start = parsed_start or 0.0
                if parsed_end <= effective_start:
                    raise serializers.ValidationError(
                        "El segundo final de recorte (audioEndOffset) debe ser mayor al segundo de inicio."
                    )

            # 3. Validar encuadre y estilo de tarjeta Open Graph (Standard y Premium)
            og_framing = value.get('og_framing')
            if og_framing is not None:
                if not isinstance(og_framing, dict):
                    raise serializers.ValidationError("El campo og_framing debe ser un objeto válido.")

                valid_modes = {'auto', 'card_split', 'blur_fit', 'crop'}
                raw_mode = og_framing.get('mode', 'auto')
                if raw_mode not in valid_modes:
                    raise serializers.ValidationError(
                        "El modo de encuadre Open Graph debe ser auto, card_split, blur_fit o crop."
                    )

                def _parse_bounded_num(raw, field_name, low, high, default_val):
                    if raw in (None, ''):
                        return default_val
                    try:
                        num = float(raw)
                    except (TypeError, ValueError):
                        raise serializers.ValidationError(f"El campo og_framing.{field_name} debe ser numérico.")
                    if not math.isfinite(num) or num < low or num > high:
                        raise serializers.ValidationError(
                            f"El campo og_framing.{field_name} debe estar entre {low} y {high}."
                        )
                    return num

                fx = _parse_bounded_num(og_framing.get('x'), 'x', 0, 100, 50.0)
                fy = _parse_bounded_num(og_framing.get('y'), 'y', 0, 100, 50.0)
                fzoom = _parse_bounded_num(og_framing.get('zoom'), 'zoom', 100, 200, 100.0)

                has_custom_framing = (raw_mode != 'auto') or (fx != 50.0) or (fy != 50.0) or (fzoom != 100.0)
                if has_custom_framing and not allowed.get('og_framing'):
                    raise serializers.ValidationError(
                        "El encuadre y estilo de tarjeta Open Graph requiere plan Standard o Premium."
                    )

            # 4. Validar metadatos Open Graph personalizados (exclusivo Premium)
            has_custom_og = any(value.get(key) for key in ['og_title', 'og_description', 'og_image'])
            if has_custom_og and not allowed.get('custom_og'):
                raise serializers.ValidationError("La personalización de metadatos Open Graph requiere plan Premium.")
        except serializers.ValidationError as e:
            print("--- DEBUG VALIDATION ERROR ---")
            print("Deployment ID:", deployment.id)
            print("Allowed features:", allowed)
            print("Received custom_data:", value)
            print("Validation error:", str(e))
            print("------------------------------")
            raise e

        return value


class SystemLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SystemLog
        fields = '__all__'

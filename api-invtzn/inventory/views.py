from django.http import HttpResponse
from django.shortcuts import get_object_or_404, render
from rest_framework import viewsets, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import Product, Store
from .serializers import ProductSerializer, StoreSerializer
from integrations.stripe_provider import StripeProvider

class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductSerializer
    # La tienda es pública (para ver), pero solo el Admin crea productos
    permission_classes = [permissions.AllowAny]

    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny], url_path='og/(?P<product_id>[0-9]+)')
    def open_graph(self, request, product_id=None):
        from deployments.og_renderer import (
            OG_HEIGHT,
            OG_WIDTH,
            absolutize_url,
            build_og_html,
            extract_cover_config,
            guess_image_mime,
            is_valid_og_image_url,
            resolve_origins,
        )
        from deployments.models import Deployment
        from .models import DesignTemplate

        product = get_object_or_404(Product, pk=product_id, is_active=True)
        frontend_base, api_base = resolve_origins(request)
        canonical_url = f"{frontend_base}/catalog/{product.id}"

        tier_labels = {
            Product.TierLevel.BASIC: 'Plan Básico',
            Product.TierLevel.STANDARD: 'Plan Standard',
            Product.TierLevel.PREMIUM: 'Plan Premium',
        }
        tier_label = tier_labels.get(product.tier_level, product.tier_level)
        price_val = float(product.base_price or 0)
        price_label = 'Gratis' if price_val <= 0 else f"${price_val:,.0f} MXN"

        title = f"{product.name} · Invitazyon"
        base_desc = (product.description or '').strip()
        if base_desc:
            description = f"{base_desc[:140]} · {tier_label} ({price_label})"
        else:
            description = f"Personaliza esta invitación digital interactiva ({tier_label} · {price_label}) en Invitazyon."

        image_url = ''
        if product.template_slug:
            template = DesignTemplate.objects.filter(slug=product.template_slug, is_active=True).first()
            if template and is_valid_og_image_url(template.thumbnail_url):
                image_url = template.thumbnail_url.strip()

            if not image_url:
                dep = Deployment.objects.filter(slug=product.template_slug).first()
                if dep and isinstance(dep.custom_data, dict):
                    cover = extract_cover_config(dep.custom_data)
                    for candidate in (
                        dep.custom_data.get('_og_cached_image'),
                        dep.custom_data.get('og_image'),
                        cover.get('posterUrl'),
                        cover.get('coverPhoto'),
                    ):
                        if is_valid_og_image_url(candidate):
                            image_url = candidate.strip()
                            break

        if not image_url:
            image_url = f"{api_base}/static/deployments/og-free-banner.jpg"
        else:
            image_url = absolutize_url(image_url, frontend_base=frontend_base, api_base=api_base)

        html = build_og_html(
            title=title,
            description=description,
            image_url=image_url,
            canonical_url=canonical_url,
            image_width=OG_WIDTH,
            image_height=OG_HEIGHT,
            image_type=guess_image_mime(image_url),
            robots='index, follow',
            cta_label='Ver plantilla en catálogo',
        )
        response = HttpResponse(html, content_type="text/html; charset=utf-8")
        response['Cache-Control'] = 'public, max-age=300, s-maxage=600'
        response['Vary'] = 'User-Agent'
        return response

class StoreViewSet(viewsets.ModelViewSet):
    serializer_class = StoreSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        from profiles.models import UserProfile
        user_id = self.request.user.id
        try:
            profile = UserProfile.objects.get(remote_auth_id=user_id)
            if profile.custom_role == UserProfile.Role.ADMIN:
                return Store.objects.all()
            if profile.custom_role == UserProfile.Role.FRANCHISEE:
                return Store.objects.filter(owner=profile)
            if profile.custom_role == UserProfile.Role.MANAGER:
                # El gerente ve la tienda a la que está asignado
                if profile.assigned_store:
                    return Store.objects.filter(id=profile.assigned_store.id)
        except UserProfile.DoesNotExist:
            pass
        return Store.objects.none()

    def perform_create(self, serializer):
        from profiles.models import UserProfile
        profile = UserProfile.objects.get(remote_auth_id=self.request.user.id)
        # Si un Franquiciatario crea una tienda, él es el dueño automáticamente
        if profile.custom_role == UserProfile.Role.FRANCHISEE:
            serializer.save(owner=profile)
        else:
            serializer.save()

    @action(detail=True, methods=['post'], url_path='stripe-onboarding')
    def onboarding_link(self, request, pk=None):
        store = self.get_object()
        return_url = request.data.get('return_url', 'http://localhost:5173/workspace/stores')
        refresh_url = request.data.get('refresh_url', 'http://localhost:5173/workspace/stores')
        
        try:
            url = StripeProvider.create_onboarding_link(store, return_url, refresh_url)
            return Response({'url': url})
        except Exception as e:
            print(f"DEBUG STRIPE ERROR: {e}")
            return Response({'error': str(e)}, status=400)

    @action(detail=True, methods=['get'], url_path='stripe-verify')
    def verify_onboarding(self, request, pk=None):
        store = self.get_object()
        is_complete = StripeProvider.check_onboarding_status(store)
        return Response({
            'stripe_onboarding_completed': is_complete,
            'stripe_account_id': store.stripe_account_id
        })
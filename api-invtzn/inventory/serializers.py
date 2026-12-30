from rest_framework import serializers
from .models import Product, Store

class ProductSerializer(serializers.ModelSerializer):
    thumbnail_url = serializers.SerializerMethodField()
    template_config = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = '__all__'

    def _get_template_for_slug(self, slug):
        templates_by_slug = self.context.get('templates_by_slug')
        if templates_by_slug is not None:
            return templates_by_slug.get(slug)
        from inventory.models import DesignTemplate
        return DesignTemplate.objects.filter(slug=slug, is_active=True).first()

    def _get_deployment_for_slug(self, slug):
        deployments_by_slug = self.context.get('deployments_by_slug')
        if deployments_by_slug is not None:
            return deployments_by_slug.get(slug)
        from deployments.models import Deployment
        try:
            return Deployment.objects.filter(slug=slug).first()
        except Exception:
            return None

    def get_thumbnail_url(self, obj):
        if obj.template_slug:
            template = self._get_template_for_slug(obj.template_slug)
            if template and template.thumbnail_url:
                return template.thumbnail_url

            dep = self._get_deployment_for_slug(obj.template_slug)
            if dep and isinstance(dep.custom_data, dict):
                cover = dep.custom_data.get('cover')
                cover_photo = cover.get('coverPhoto') if isinstance(cover, dict) else None
                return dep.custom_data.get('og_image') or cover_photo
        return None

    def get_template_config(self, obj):
        if obj.template_slug:
            dep = self._get_deployment_for_slug(obj.template_slug)
            if dep:
                return dep.custom_data
        return None


class StoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Store
        fields = '__all__'
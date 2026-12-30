import pytest
from unittest.mock import patch
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from inventory.models import Store, Product, DesignTemplate
from profiles.models import UserProfile

User = get_user_model()

@pytest.mark.django_db
class TestInventory:
    def setup_method(self):
        self.client = APIClient()

        # 1. Crear usuarios y perfiles
        self.admin_user = User.objects.create_user(username='admin_usr', password='password123')
        self.admin_profile = UserProfile.objects.create(remote_auth_id=self.admin_user.id, custom_role=UserProfile.Role.ADMIN)

        self.franchisee_user = User.objects.create_user(username='fran_usr', password='password123')
        self.franchisee_profile = UserProfile.objects.create(remote_auth_id=self.franchisee_user.id, custom_role=UserProfile.Role.FRANCHISEE)

        self.manager_user = User.objects.create_user(username='mgr_usr', password='password123')
        self.manager_profile = UserProfile.objects.create(remote_auth_id=self.manager_user.id, custom_role=UserProfile.Role.MANAGER)

        self.unauthorized_user = User.objects.create_user(username='unauth_usr', password='password123')
        self.unauthorized_profile = UserProfile.objects.create(remote_auth_id=self.unauthorized_user.id, custom_role=UserProfile.Role.CLIENT)

        # 2. Crear datos de prueba (Tiendas)
        self.store_1 = Store.objects.create(name="Store Uno", city="CDMX", owner=self.franchisee_profile)
        self.store_2 = Store.objects.create(name="Store Dos", city="Monterrey", owner=self.admin_profile)

        # Asignar tienda al manager
        self.manager_profile.assigned_store = self.store_1
        self.manager_profile.save()

        # 3. Crear productos y plantillas
        self.product_digital = Product.objects.create(
            name="Digital Invitation", 
            base_price=150.00, 
            product_type=Product.ProductType.DIGITAL,
            has_template=True
        )
        self.template = DesignTemplate.objects.create(
            name="Classic Boda",
            slug="classic-boda",
            tier_required=DesignTemplate.TierRequired.BASIC,
            vue_component_name="ClassicBoda",
            default_config={"color": "gold", "font": "serif"}
        )

    def test_models_representation(self):
        """Verifica la correcta representación en cadena (__str__) de los modelos."""
        assert str(self.store_1) == "Store Uno (CDMX)"
        assert str(self.product_digital) == "Digital Invitation ($150.0)"
        assert str(self.template) == "Classic Boda (Requiere BASIC)"

    def test_product_viewset_list_public(self):
        """Verifica que cualquier usuario pueda ver el catálogo de productos activos."""
        response = self.client.get('/api/v1/products/')
        assert response.status_code == 200
        # Debe incluir a product_digital
        product_names = [p['name'] for p in response.data]
        assert "Digital Invitation" in product_names

    def test_store_viewset_queryset_admin(self):
        """Un administrador debe poder ver todas las tiendas del ecosistema."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.get('/api/v1/stores/')
        assert response.status_code == 200
        assert len(response.data) == 2

    def test_store_viewset_queryset_franchisee(self):
        """Un franquiciatario solo debe poder ver las tiendas que posee."""
        self.client.force_authenticate(user=self.franchisee_user)
        response = self.client.get('/api/v1/stores/')
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]['name'] == "Store Uno"

    def test_store_viewset_queryset_manager(self):
        """Un gerente solo debe poder ver la tienda a la que está asignado."""
        self.client.force_authenticate(user=self.manager_user)
        response = self.client.get('/api/v1/stores/')
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]['name'] == "Store Uno"

    def test_store_viewset_queryset_client_none(self):
        """Un usuario cliente común (no staff) no ve ninguna tienda (vacío)."""
        self.client.force_authenticate(user=self.unauthorized_user)
        response = self.client.get('/api/v1/stores/')
        assert response.status_code == 200
        assert len(response.data) == 0

    def test_store_creation_franchisee_owner(self):
        """Al crear una tienda, si el usuario es franquiciatario, se le asigna como dueño automáticamente."""
        self.client.force_authenticate(user=self.franchisee_user)
        payload = {
            "name": "Store Tres",
            "city": "Guadalajara"
        }
        response = self.client.post('/api/v1/stores/', payload)
        assert response.status_code == 201
        
        # Consultamos la base de datos para validar el dueño
        store = Store.objects.get(name="Store Tres")
        assert store.owner.remote_auth_id == self.franchisee_profile.remote_auth_id

    @patch('integrations.stripe_provider.StripeProvider.create_onboarding_link')
    def test_store_stripe_onboarding_action(self, mock_create_link):
        """Verifica que la acción stripe-onboarding retorne correctamente el enlace mockeado."""
        mock_create_link.return_value = "https://stripe.mock/onboarding-link"
        self.client.force_authenticate(user=self.franchisee_user)
        
        payload = {
            "return_url": "http://return.url",
            "refresh_url": "http://refresh.url"
        }
        response = self.client.post(f'/api/v1/stores/{self.store_1.id}/stripe-onboarding/', payload)
        assert response.status_code == 200
        assert response.data['url'] == "https://stripe.mock/onboarding-link"
        mock_create_link.assert_called_once_with(self.store_1, "http://return.url", "http://refresh.url")

    @patch('integrations.stripe_provider.StripeProvider.check_onboarding_status')
    def test_store_stripe_verify_action(self, mock_check_status):
        """Verifica que la acción stripe-verify retorne correctamente el estado del onboarding."""
        mock_check_status.return_value = True
        self.store_1.stripe_account_id = "acct_test123"
        self.store_1.save()
        
        self.client.force_authenticate(user=self.franchisee_user)
        response = self.client.get(f'/api/v1/stores/{self.store_1.id}/stripe-verify/')
        assert response.status_code == 200
        assert response.data['stripe_onboarding_completed'] is True
        assert response.data['stripe_account_id'] == "acct_test123"
        mock_check_status.assert_called_once_with(self.store_1)

    def test_product_writes_rejected_for_anonymous_and_non_admin(self):
        """Escrituras y borrado en /api/v1/products/ deben rechazarse (401/403) para anónimos y no-admin."""
        payload = {
            "name": "Producto Ilegal",
            "base_price": "199.00",
            "product_type": Product.ProductType.DIGITAL,
        }

        # 1. Anónimo
        self.client.force_authenticate(user=None)
        assert self.client.post('/api/v1/products/', payload).status_code in (401, 403)
        assert self.client.patch(f'/api/v1/products/{self.product_digital.id}/', {"name": "Hack"}).status_code in (401, 403)
        assert self.client.put(f'/api/v1/products/{self.product_digital.id}/', payload).status_code in (401, 403)
        assert self.client.delete(f'/api/v1/products/{self.product_digital.id}/').status_code in (401, 403)

        # 2. Usuarios autenticados no-admin (CLIENT, FRANCHISEE, MANAGER)
        for non_admin in (self.unauthorized_user, self.franchisee_user, self.manager_user):
            self.client.force_authenticate(user=non_admin)
            assert self.client.post('/api/v1/products/', payload).status_code == 403
            assert self.client.patch(f'/api/v1/products/{self.product_digital.id}/', {"name": "Hack"}).status_code == 403
            assert self.client.put(f'/api/v1/products/{self.product_digital.id}/', payload).status_code == 403
            assert self.client.delete(f'/api/v1/products/{self.product_digital.id}/').status_code == 403

    def test_product_admin_crud_and_inactive_visibility(self):
        """Admin y superuser pueden gestionar productos, ver inactivos con include_inactive=1 y editarlos sin 404."""
        inactive_product = Product.objects.create(
            name="Producto Archivado",
            base_price=299.00,
            product_type=Product.ProductType.DIGITAL,
            is_active=False,
        )

        # Público y no-admin nunca ven inactivos (ni siquiera pasando ?include_inactive=1)
        self.client.force_authenticate(user=None)
        res_pub = self.client.get('/api/v1/products/?include_inactive=1')
        assert res_pub.status_code == 200
        assert "Producto Archivado" not in [p['name'] for p in res_pub.data]
        assert self.client.get(f'/api/v1/products/{inactive_product.id}/').status_code == 404

        self.client.force_authenticate(user=self.unauthorized_user)
        res_client = self.client.get('/api/v1/products/?include_inactive=1')
        assert res_client.status_code == 200
        assert "Producto Archivado" not in [p['name'] for p in res_client.data]
        assert self.client.get(f'/api/v1/products/{inactive_product.id}/').status_code == 404

        # Admin sin include_inactive=1 solo lista activos; con include_inactive=1 lista todos
        self.client.force_authenticate(user=self.admin_user)
        res_admin_active = self.client.get('/api/v1/products/')
        assert res_admin_active.status_code == 200
        assert "Producto Archivado" not in [p['name'] for p in res_admin_active.data]

        res_admin_all = self.client.get('/api/v1/products/?include_inactive=1')
        assert res_admin_all.status_code == 200
        assert "Producto Archivado" in [p['name'] for p in res_admin_all.data]

        # Admin puede consultar, desactivar, reactivar y eliminar sin recibir 404
        res_detail = self.client.get(f'/api/v1/products/{inactive_product.id}/')
        assert res_detail.status_code == 200
        assert res_detail.data['is_active'] is False

        res_create = self.client.post('/api/v1/products/', {
            "name": "Producto Admin Nuevo",
            "base_price": "499.00",
            "product_type": Product.ProductType.DIGITAL,
        })
        assert res_create.status_code == 201
        created_id = res_create.data['id']

        # Desactivar el producto recién creado y volver a acceder a él sin 404
        res_deactivate = self.client.patch(f'/api/v1/products/{created_id}/', {"is_active": False})
        assert res_deactivate.status_code == 200
        assert res_deactivate.data['is_active'] is False

        res_reactivate = self.client.patch(f'/api/v1/products/{created_id}/', {"is_active": True})
        assert res_reactivate.status_code == 200
        assert res_reactivate.data['is_active'] is True

        # Superuser sin UserProfile también tiene permisos de escritura
        superuser = User.objects.create_superuser(username='root_admin', email='root@example.com', password='password123')
        self.client.force_authenticate(user=superuser)
        res_delete = self.client.delete(f'/api/v1/products/{created_id}/')
        assert res_delete.status_code == 204
        assert not Product.objects.filter(id=created_id).exists()

    def test_product_admin_compatible_with_remote_jwt_user(self):
        """IsAdminOrSuperuser debe operar correctamente con el RemoteUser inyectado por MicroserviceJWTAuthentication."""
        remote_admin = type('RemoteUser', (object,), {'id': self.admin_user.id, 'is_authenticated': True})()
        remote_client = type('RemoteUser', (object,), {'id': self.unauthorized_user.id, 'is_authenticated': True})()

        self.client.force_authenticate(user=remote_client)
        res_forbidden = self.client.post('/api/v1/products/', {
            "name": "Remote Client Blocked",
            "base_price": "100.00",
        })
        assert res_forbidden.status_code == 403

        self.client.force_authenticate(user=remote_admin)
        res_ok = self.client.post('/api/v1/products/', {
            "name": "Remote Admin Allowed",
            "base_price": "100.00",
        })
        assert res_ok.status_code == 201

    def test_product_list_avoids_n_plus_one_and_serializer_fallback_works(self):
        """ProductViewSet.list() pre-carga plantillas y deployments en batch sin N+1, y ProductSerializer soporta uso sin contexto."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from deployments.models import Deployment
        from inventory.serializers import ProductSerializer

        created_products = []
        for idx in range(8):
            slug = f"batch-tpl-{idx}"
            prod = Product.objects.create(
                name=f"Plantilla Batch {idx}",
                base_price=350.00,
                product_type=Product.ProductType.DIGITAL,
                has_template=True,
                template_slug=slug,
            )
            Deployment.objects.create(
                user=self.admin_user.id,
                product=prod,
                status=Deployment.StatusChoices.ACTIVE,
                slug=slug,
                custom_data={
                    "cover": {"title": f"Evento {idx}", "coverPhoto": f"https://cdn.example.com/photo-{idx}.jpg"},
                },
            )
            if idx % 2 == 0:
                DesignTemplate.objects.create(
                    name=f"Design {idx}",
                    slug=slug,
                    vue_component_name="ClassicBoda",
                    thumbnail_url=f"https://cdn.example.com/thumb-{idx}.jpg",
                    is_active=True,
                )
            created_products.append(prod)

        self.client.force_authenticate(user=None)
        with CaptureQueriesContext(connection) as ctx:
            response = self.client.get('/api/v1/products/')

        assert response.status_code == 200
        # 1 consulta de Product + 1 batch de DesignTemplate + 1 batch de Deployment = 3 consultas totales
        assert len(ctx.captured_queries) <= 4, f"Demasiadas consultas SQL ({len(ctx.captured_queries)}), posible N+1"

        by_slug = {item['template_slug']: item for item in response.data if item.get('template_slug')}
        assert by_slug['batch-tpl-0']['thumbnail_url'] == 'https://cdn.example.com/thumb-0.jpg'
        assert by_slug['batch-tpl-1']['thumbnail_url'] == 'https://cdn.example.com/photo-1.jpg'
        assert by_slug['batch-tpl-1']['template_config']['cover']['title'] == 'Evento 1'

        # Fallback seguro cuando ProductSerializer se instancia sin contexto
        standalone_data = ProductSerializer(created_products[1]).data
        assert standalone_data['thumbnail_url'] == 'https://cdn.example.com/photo-1.jpg'
        assert standalone_data['template_config']['cover']['title'] == 'Evento 1'

    def test_product_admin_registers_extended_fields(self):
        """ProductAdmin debe exponer template_slug, display_pcard, sku, cost_price, tax_rate y min_stock."""
        from django.contrib import admin
        product_admin = admin.site._registry[Product]
        expected_fields = {'template_slug', 'display_pcard', 'sku', 'cost_price', 'tax_rate', 'min_stock'}
        assert expected_fields.issubset(set(product_admin.list_display))
        fieldset_fields = set()
        for _, opts in product_admin.fieldsets:
            fieldset_fields.update(opts.get('fields', ()))
        assert expected_fields.issubset(fieldset_fields)

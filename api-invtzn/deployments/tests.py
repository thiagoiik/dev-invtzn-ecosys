import pytest
from unittest import mock
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from deployments.models import Deployment
from inventory.models import Product
from profiles.models import UserProfile

User = get_user_model()

@pytest.mark.django_db(databases=['default', 'telemetry_db'])
class TestDeployments:
    def setup_method(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser', password='password123')
        UserProfile.objects.create(remote_auth_id=self.user.id, custom_role=UserProfile.Role.CLIENT)
        self.product = Product.objects.create(name='Test Product', base_price=10.00, product_type='DIGITAL')
        self.client.force_authenticate(user=self.user)

    def test_create_deployment_model(self):
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            slug='test-slug'
        )
        assert deployment.user == self.user.id
        assert deployment.product == self.product
        assert deployment.status == 'DRAFT'
        assert deployment.slug == 'test-slug'
        assert str(deployment) == f"test-slug - User {self.user.id} (DRAFT)"

    def test_deployment_viewset_list(self):
        Deployment.objects.create(user=self.user.id, product=self.product)
        response = self.client.get('/api/v1/deployments/')
        assert response.status_code == 200
        assert len(response.data) == 1

    def test_deployment_viewset_create(self):
        payload = {
            'product': self.product.id,
            'status': 'DRAFT'
        }
        response = self.client.post('/api/v1/deployments/', payload)
        assert response.status_code == 201
        assert response.data['user'] == self.user.id
        assert Deployment.objects.count() == 1

    def test_client_cannot_see_global_deployments(self):
        other_user = User.objects.create_user(username='other', password='password123')
        Deployment.objects.create(user=other_user.id, product=self.product)
        response = self.client.get('/api/v1/deployments/')
        assert response.status_code == 200
        assert len(response.data) == 0

    def test_vendor_cannot_patch_deployment(self):
        vendor_user = User.objects.create_user(username='vendor', password='password123')
        UserProfile.objects.create(remote_auth_id=vendor_user.id, custom_role=UserProfile.Role.VENDOR)
        deployment = Deployment.objects.create(user=self.user.id, vendor_id=vendor_user.id, product=self.product)
        self.client.force_authenticate(user=vendor_user)
        response = self.client.patch(f'/api/v1/deployments/{deployment.id}/', {'slug': 'hacked'})
        assert response.status_code == 403

    def test_designer_can_patch_deployment(self):
        designer_user = User.objects.create_user(username='designer', password='password123')
        UserProfile.objects.create(remote_auth_id=designer_user.id, custom_role=UserProfile.Role.DESIGNER)
        deployment = Deployment.objects.create(user=self.user.id, product=self.product)
        self.client.force_authenticate(user=designer_user)
        response = self.client.patch(f'/api/v1/deployments/{deployment.id}/', {'slug': 'fixed'})
        assert response.status_code == 200
        deployment.refresh_from_db()
        assert deployment.slug == 'fixed'

    def test_open_graph_unpaid_deployment(self):
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            is_paid=False,
            slug='test-unpaid-og',
            custom_data={'event_title': 'Boda de Laura y Carlos'}
        )
        response = self.client.get(f'/api/v1/deployments/og/{deployment.slug}/')
        assert response.status_code == 200
        html = response.content.decode('utf-8')
        assert 'og:title' in html
        assert 'Invitación: Boda de Laura y Carlos' in html
        assert 'og-free-banner.jpg' in html

    def test_open_graph_paid_deployment_custom(self):
        premium_product = Product.objects.create(
            name='Premium OG Product',
            base_price=1399.00,
            product_type='DIGITAL',
            tier_level='PREMIUM'
        )
        custom_data = {
            'og_title': 'Gran Boda Real',
            'og_description': 'Ven a celebrar con nosotros',
            'og_image': 'https://example.com/invitation.jpg'
        }
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=premium_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='test-paid-og',
            custom_data=custom_data
        )
        response = self.client.get(f'/api/v1/deployments/og/{deployment.slug}/')
        assert response.status_code == 200
        html = response.content.decode('utf-8')
        assert 'Gran Boda Real' in html
        assert 'Ven a celebrar con nosotros' in html
        assert 'https://example.com/invitation.jpg' in html

    def test_public_metric_registration(self):
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            slug='test-metrics-slug'
        )
        # Log out user to simulate anonymous public traffic
        self.client.force_authenticate(user=None)
        
        payload = {'metric_type': 'VISIT'}
        # Custom user agent and client IP
        response = self.client.post(
            f'/api/v1/deployments/slug/{deployment.slug}/metric/',
            payload,
            HTTP_USER_AGENT='Mozilla/5.0 (iPhone; CPU iPhone OS 16_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.5 Mobile/15E148 Safari/604.1',
            REMOTE_ADDR='192.168.1.50'
        )
        assert response.status_code == 202
        assert response.data['success'] == 'Métrica registrada'
        
        # Verify db record
        from telemetry.models import DeploymentMetric
        metric = DeploymentMetric.objects.filter(deployment=deployment).first()
        assert metric is not None
        assert metric.metric_type == 'VISIT'
        assert metric.ip_address == '192.168.1.50'
        assert 'iPhone' in metric.user_agent
        # Localhost/private IP defaults to México / Localhost in the mock
        assert metric.country == 'México'
        assert metric.city == 'Localhost'

    def test_record_metric_task_internal_logic(self):
        from deployments.tasks import record_metric_task
        from telemetry.models import DeploymentMetric
        import unittest.mock as mock

        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            slug='test-task-slug'
        )

        # 1. Test local IP bypass (Docker 172.16.x.x)
        record_metric_task(deployment.id, 'VISIT', '172.18.0.2', 'Mozilla/5.0')
        metric = DeploymentMetric.objects.filter(deployment=deployment, ip_address='172.18.0.2').first()
        assert metric is not None
        assert metric.city == 'Localhost'
        assert metric.country == 'México'

        # 2. Test fallback to ip-api.com (when GEOIP_DATABASE_PATH is unset/invalid)
        with mock.patch('requests.get') as mock_get:
            mock_res = mock.Mock()
            mock_res.json.return_value = {
                'status': 'success',
                'city': 'Santiago',
                'country': 'Chile'
            }
            mock_get.return_value = mock_res

            # Ensure env var is empty/non-existent path
            with mock.patch.dict('os.environ', {'GEOIP_DATABASE_PATH': ''}):
                record_metric_task(deployment.id, 'VISIT', '200.1.2.3', 'Mozilla/5.0')

            metric_fallback = DeploymentMetric.objects.filter(deployment=deployment, ip_address='200.1.2.3').first()
            assert metric_fallback is not None
            assert metric_fallback.city == 'Santiago'
            assert metric_fallback.country == 'Chile'
            mock_get.assert_called_once_with('http://ip-api.com/json/200.1.2.3', timeout=2.0)

        # 3. Test MaxMind local DB resolution
        with mock.patch('os.path.exists', return_value=True):
            with mock.patch.dict('os.environ', {'GEOIP_DATABASE_PATH': '/dummy/path/GeoLite2-City.mmdb'}):
                with mock.patch('geoip2.database.Reader') as mock_reader_cls:
                    mock_reader = mock.MagicMock()
                    mock_reader_cls.return_value.__enter__.return_value = mock_reader
                    
                    mock_response = mock.Mock()
                    mock_response.country.names = {'es': 'España'}
                    mock_response.city.names = {'es': 'Madrid'}
                    mock_reader.city.return_value = mock_response

                    record_metric_task(deployment.id, 'VISIT', '8.8.8.8', 'Mozilla/5.0')

                    metric_local = DeploymentMetric.objects.filter(deployment=deployment, ip_address='8.8.8.8').first()
                    assert metric_local is not None
                    assert metric_local.city == 'Madrid'
                    assert metric_local.country == 'España'

    def test_get_metrics_authorization(self):
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            slug='auth-metrics-slug'
        )
        # Test 1: Owner gets access
        response = self.client.get(f'/api/v1/deployments/{deployment.id}/metrics/')
        assert response.status_code == 200

        # Test 2: Unauthenticated user gets 401 or 403
        self.client.force_authenticate(user=None)
        response = self.client.get(f'/api/v1/deployments/{deployment.id}/metrics/')
        assert response.status_code in [401, 403]

        # Test 3: Other authenticated client gets 403 or 404
        other_user = User.objects.create_user(username='other_client', password='password123')
        UserProfile.objects.create(remote_auth_id=other_user.id, custom_role=UserProfile.Role.CLIENT)
        self.client.force_authenticate(user=other_user)
        response = self.client.get(f'/api/v1/deployments/{deployment.id}/metrics/')
        assert response.status_code in [403, 404]

        # Test 4: Admin gets access
        admin_user = User.objects.create_user(username='admin_user', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)
        response = self.client.get(f'/api/v1/deployments/{deployment.id}/metrics/')
        assert response.status_code == 200

    def test_get_metrics_aggregations_and_ip_masking(self):
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            slug='agg-metrics-slug'
        )
        from telemetry.models import DeploymentMetric
        
        # Seed metrics (1 Mobile Safari, 1 Desktop Chrome)
        DeploymentMetric.objects.create(
            deployment=deployment,
            metric_type='VISIT',
            ip_address='189.120.45.67',
            user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 16_5 like Mac OS X) Version/16.5 Mobile/15E148 Safari/604.1',
            country='México',
            city='Guadalajara'
        )
        DeploymentMetric.objects.create(
            deployment=deployment,
            metric_type='VISIT',
            ip_address='8.8.8.8',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/113.0.0.0 Safari/537.36',
            country='United States',
            city='Mountain View'
        )
        # Seed RSVP
        DeploymentMetric.objects.create(
            deployment=deployment,
            metric_type='RSVP_SUBMIT',
            ip_address='8.8.8.8',
            user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/113.0.0.0 Safari/537.36',
            country='United States',
            city='Mountain View'
        )
        
        response = self.client.get(f'/api/v1/deployments/{deployment.id}/metrics/')
        assert response.status_code == 200
        
        data = response.data
        assert data['summary']['total_visits'] == 2
        assert data['summary']['total_rsvps'] == 1
        assert data['summary']['rsvp_rate'] == 50.0
        
        # Verify IP masking
        recent_logs = data['recent']
        assert len(recent_logs) == 3
        # e.g. 189.120.45.67 -> 189.120.*.*
        masked_ips = [r['ip_address'] for r in recent_logs]
        assert '189.120.*.*' in masked_ips
        assert '8.8.*.*' in masked_ips
        assert '8.8.8.8' not in masked_ips
        
        # Verify browser / device aggregation
        devices = {d['device']: d['count'] for d in data['by_device']}
        browsers = {b['browser']: b['count'] for b in data['by_browser']}
        
        assert devices['Móvil'] == 1
        assert devices['Escritorio'] == 2 # 1 VISIT + 1 RSVP_SUBMIT
        assert browsers['Safari'] == 1
        assert browsers['Chrome'] == 2

    def test_creation_mode_default(self):
        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            slug='test-mode-slug'
        )
        assert deployment.creation_mode == Deployment.CreationMode.CANVAS

    def test_slug_regex_validation(self):
        # 1. Valid slug
        payload = {
            'product': self.product.id,
            'slug': 'valid-slug-123'
        }
        response = self.client.post('/api/v1/deployments/', payload)
        assert response.status_code == 201

        # 2. Invalid slug
        payload['slug'] = 'invalid_slug_with_under'
        response = self.client.post('/api/v1/deployments/', payload)
        assert response.status_code == 400
        assert 'slug' in response.data or 'non_field_errors' in response.data

        # 3. Invalid slug with spaces
        payload['slug'] = 'invalid slug space'
        response = self.client.post('/api/v1/deployments/', payload)
        assert response.status_code == 400

        # 4. Invalid slug with capitals
        payload['slug'] = 'Invalid-Slug'
        response = self.client.post('/api/v1/deployments/', payload)
        assert response.status_code == 400

    def test_client_can_modify_catalog_deployment_data(self):
        catalog_deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            slug='catalog-deployment',
            creation_mode=Deployment.CreationMode.CATALOG,
            custom_data={'cover': {'title': 'original'}}
        )
        # Client tries to update custom_data
        response = self.client.patch(f'/api/v1/deployments/{catalog_deployment.id}/', {'custom_data': {'cover': {'title': 'changed'}}}, format='json')
        assert response.status_code == 200
        catalog_deployment.refresh_from_db()
        assert catalog_deployment.custom_data['cover']['title'] == 'changed'

        # Designer tries to update custom_data (should succeed)
        designer_user = User.objects.create_user(username='designer_user_2', password='password123')
        UserProfile.objects.create(remote_auth_id=designer_user.id, custom_role=UserProfile.Role.DESIGNER)
        self.client.force_authenticate(user=designer_user)
        response = self.client.patch(f'/api/v1/deployments/{catalog_deployment.id}/', {'custom_data': {'key': 'changed'}}, format='json')
        assert response.status_code == 200

    def test_system_logs_permissions(self):
        # Unauthenticated
        self.client.force_authenticate(user=None)
        response = self.client.get('/api/v1/system-logs/')
        assert response.status_code in [401, 403]

        # Authenticated Client
        self.client.force_authenticate(user=self.user)
        response = self.client.get('/api/v1/system-logs/')
        assert response.status_code == 403

        # Authenticated Admin
        admin_user = User.objects.create_user(username='admin_user_logs', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)
        response = self.client.get('/api/v1/system-logs/')
        assert response.status_code == 200

    def test_order_completion_triggers_signal_and_logs(self):
        from sales.models import Order, OrderItem
        from telemetry.models import SystemLog

        # Create another product to change to
        new_product = Product.objects.create(name='Premium Product', base_price=50.00, product_type='DIGITAL', tier_level='PREMIUM')

        deployment = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            slug='test-signal-slug',
            creation_mode=Deployment.CreationMode.CANVAS
        )

        order = Order.objects.create(
            user=self.user.id,
            deployment=deployment,
            total_amount=50.00,
            status=Order.StatusChoices.PENDING
        )
        OrderItem.objects.create(order=order, product=new_product, quantity=1, price_at_sale=50.00)

        # Clear existing logs if any
        SystemLog.objects.all().delete()

        # Simulate completion
        order.status = Order.StatusChoices.COMPLETED
        order.save()

        # Check deployment has new product and is active/paid
        deployment.refresh_from_db()
        assert deployment.product == new_product
        assert deployment.status == Deployment.StatusChoices.LIVE
        assert deployment.is_paid is True

        # Check SystemLog entries
        logs = SystemLog.objects.all()
        assert logs.count() == 2

        # One should be DEPLOYMENT_STATE, another PAYMENT_FLOW
        log_types = [log.log_type for log in logs]
        assert 'DEPLOYMENT_STATE' in log_types
        assert 'PAYMENT_FLOW' in log_types

        # Verify details
        state_log = logs.filter(log_type='DEPLOYMENT_STATE').first()
        assert state_log.user_id == self.user.id
        assert state_log.metadata['deployment_id'] == deployment.id
        assert state_log.metadata['product_id'] == new_product.id

    def test_create_deployment_clones_template_data(self):
        # 1. Create a master template deployment
        template_dep = Deployment.objects.create(
            user=None,
            product=self.product,
            status=Deployment.StatusChoices.LIVE,
            slug='master-template-123',
            creation_mode=Deployment.CreationMode.CATALOG,
            custom_data={'cover': {'title': 'Boda Master', 'date': '2026-12-25'}}
        )

        # 2. Update our product to point to this template_slug
        self.product.template_slug = 'master-template-123'
        self.product.save()

        # 3. Create a new deployment for this product (with empty custom_data)
        new_dep = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            custom_data={}
        )

        # 4. Check if the new deployment cloned the custom_data and creation_mode
        assert new_dep.custom_data == template_dep.custom_data
        assert new_dep.creation_mode == template_dep.creation_mode

        # 5. Create another deployment with the default frontend placeholder custom_data
        default_placeholder = {"message": "¡Diseña tu invitación aquí!", "theme": "light"}
        placeholder_dep = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            custom_data=default_placeholder
        )

        # 6. Check if it successfully cloned custom_data and creation_mode as well
        assert placeholder_dep.custom_data == template_dep.custom_data
        assert placeholder_dep.creation_mode == template_dep.creation_mode

        # 7. Create another deployment with customized cover titles (like the QuickDraftModal flow)
        custom_input = {
            "cover": {"title": "Ana & Luis", "date": "25 DE DICIEMBRE DE 2026"},
            "rsvp": {"eventTitle": "Ana & Luis"}
        }
        merged_dep = Deployment.objects.create(
            user=self.user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            custom_data=custom_input
        )

        # 8. Check that it successfully cloned layout fields but merged the customized inputs
        assert merged_dep.custom_data["cover"]["title"] == "Ana & Luis"
        assert merged_dep.custom_data["cover"]["date"] == "25 DE DICIEMBRE DE 2026"
        assert merged_dep.custom_data["rsvp"]["eventTitle"] == "Ana & Luis"
        assert merged_dep.creation_mode == template_dep.creation_mode

    def test_deployment_allowed_features_by_tier(self):
        # 1. Test Premium Tier
        premium_prod = Product.objects.create(name='Premium Product', base_price=30.00, product_type='DIGITAL', tier_level='PREMIUM')
        premium_dep = Deployment.objects.create(user=self.user.id, product=premium_prod)
        assert premium_dep.allowed_features['gift_table'] is True
        assert premium_dep.allowed_features['photo_carousel'] is True

        # 2. Test Standard Tier
        standard_prod = Product.objects.create(name='Standard Product', base_price=20.00, product_type='DIGITAL', tier_level='STANDARD')
        standard_dep = Deployment.objects.create(user=self.user.id, product=standard_prod)
        assert standard_dep.allowed_features['gift_table'] is False
        assert standard_dep.allowed_features['photo_carousel'] is False

        # 3. Test Basic Tier
        basic_prod = Product.objects.create(name='Basic Product', base_price=0.00, product_type='DIGITAL', tier_level='BASIC')
        basic_dep = Deployment.objects.create(user=self.user.id, product=basic_prod)
        assert basic_dep.allowed_features['gift_table'] is False
        assert basic_dep.allowed_features['photo_carousel'] is False

    @mock.patch('requests.get')
    def test_unsplash_search_proxy(self, mock_get):
        from unittest import mock
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "total": 1,
                    "total_pages": 1,
                    "results": [
                        {
                            "id": "img123",
                            "urls": {
                                "regular": "http://regular.url",
                                "small": "http://small.url"
                            },
                            "user": {
                                "name": "Test Photographer",
                                "links": {
                                    "html": "http://unsplash-user.url"
                                }
                            }
                        }
                    ]
                }
        
        mock_get.return_value = MockResponse()

        response = self.client.get('/api/v1/deployments/unsplash-search/?query=wedding')
        assert response.status_code == 200
        assert response.data['total'] == 1
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['id'] == 'img123'
        assert response.data['results'][0]['url'] == 'http://regular.url'
        assert response.data['results'][0]['author'] == 'Test Photographer'
        
        # Probar caso sin query
        response_empty = self.client.get('/api/v1/deployments/unsplash-search/')
        assert response_empty.status_code == 400

    @mock.patch('requests.get')
    def test_jamendo_search_proxy(self, mock_get):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "headers": {
                        "status": "success",
                        "code": 0
                    },
                    "results": [
                        {
                            "id": "track123",
                            "name": "Romantic Acoustic",
                            "duration": 180,
                            "artist_name": "Lovely Artist",
                            "album_image": "http://album.image/cover.jpg",
                            "audio": "http://jamendo.com/track123.mp3"
                        }
                    ]
                }
        
        mock_get.return_value = MockResponse()

        response = self.client.get('/api/v1/deployments/jamendo-search/?q=romantic')
        assert response.status_code == 200
        assert len(response.data['results']) == 1
        assert response.data['results'][0]['id'] == 'track123'
        assert response.data['results'][0]['title'] == 'Romantic Acoustic'
        assert response.data['results'][0]['artist'] == 'Lovely Artist'
        assert response.data['results'][0]['duration'] == 180
        assert response.data['results'][0]['cover'] == 'http://album.image/cover.jpg'
        assert response.data['results'][0]['audio'] == 'http://jamendo.com/track123.mp3'
        
        # Probar caso sin parametro q
        response_empty = self.client.get('/api/v1/deployments/jamendo-search/')
        assert response_empty.status_code == 400

    def test_dynamic_blocks_validation_by_visibility(self):
        from inventory.models import Product
        product_basic = Product.objects.create(
            name="Basic Invitation",
            base_price=0.00,
            product_type=Product.ProductType.DIGITAL,
            tier_level=Product.TierLevel.BASIC
        )
        
        from rest_framework.test import APIClient
        client = APIClient()
        from django.contrib.auth.models import User as DjangoUser
        from profiles.models import UserProfile
        django_user = DjangoUser.objects.create_user(username="client_user_test", password="password")
        UserProfile.objects.create(remote_auth_id=django_user.id, custom_role="CLIENT")
        client.force_authenticate(user=django_user)

        deployment = Deployment.objects.create(
            product=product_basic,
            slug="test-validation-visibility",
            user=django_user.id
        )
        
        url = f'/api/v1/deployments/{deployment.id}/'
        
        # 1. Con visible: False (debería pasar en verde)
        data_inactive = {
            "custom_data": {
                "blocks": [
                    {"id": "timer", "type": "CountdownTimer", "visible": False}
                ]
            }
        }
        response = client.patch(url, data_inactive, format='json')
        assert response.status_code == 200, f"Debería permitir guardar bloques inactivos. Error: {response.data}"
        
        # 2. Con visible: True (debería fallar con 400 Bad Request)
        data_active = {
            "custom_data": {
                "blocks": [
                    {"id": "timer", "type": "CountdownTimer", "visible": True}
                ]
            }
        }
        response_active = client.patch(url, data_active, format='json')
        assert response_active.status_code == 400, "Debería rechazar bloques premium activos en plan básico."
        assert "CountdownTimer" in str(response_active.data['custom_data'][0])

    def test_designer_can_request_review_and_notify_admins(self):
        # 1. Create a designer user and a draft deployment
        designer_user = User.objects.create_user(username='designer_review_test', password='password123')
        UserProfile.objects.create(remote_auth_id=designer_user.id, custom_role=UserProfile.Role.DESIGNER)
        deployment = Deployment.objects.create(user=designer_user.id, product=self.product, status=Deployment.StatusChoices.DRAFT)
        
        # 2. Create some admins
        admin_user1 = User.objects.create_user(username='admin_review_test1', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user1.id, custom_role=UserProfile.Role.ADMIN)
        admin_user2 = User.objects.create_user(username='admin_review_test2', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user2.id, custom_role=UserProfile.Role.ADMIN)

        self.client.force_authenticate(user=designer_user)
        
        # 3. Call request-review action
        response = self.client.post(f'/api/v1/deployments/{deployment.id}/request-review/')
        assert response.status_code == 200
        assert response.data['success'] == 'Solicitud de revisión enviada al administrador exitosamente.'
        
        # 4. Check that system logs and communication logs are created
        from telemetry.models import SystemLog
        assert SystemLog.objects.filter(log_type=SystemLog.LogType.USER_ACTION, user_id=designer_user.id).exists()
        
        from profiles.models import CommunicationLog
        # 2 logs should exist, one for each admin
        admin1_logs = CommunicationLog.objects.filter(user__remote_auth_id=admin_user1.id, channel=CommunicationLog.Channel.SYSTEM)
        admin2_logs = CommunicationLog.objects.filter(user__remote_auth_id=admin_user2.id, channel=CommunicationLog.Channel.SYSTEM)
        assert admin1_logs.count() == 1
        assert admin2_logs.count() == 1
        assert f"(ID: {deployment.id})" in admin1_logs.first().subject

    def test_publish_product_sets_status_to_active(self):
        # 1. Create an admin user and a draft deployment
        admin_user = User.objects.create_user(username='admin_publish_test', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        deployment = Deployment.objects.create(user=self.user.id, product=self.product, status=Deployment.StatusChoices.DRAFT, slug='temp-publish-slug')
        
        self.client.force_authenticate(user=admin_user)
        
        # 2. Call publish-product action
        payload = {
            'name': 'Template Catalog Invitation',
            'slug': 'temp-publish-slug-new',
            'store_id': None
        }
        response = self.client.post(f'/api/v1/deployments/{deployment.id}/publish-product/', payload, format='json')
        assert response.status_code == 200
        
        # 3. Verify status in database is ACTIVE (not LIVE)
        deployment.refresh_from_db()
        assert deployment.status == Deployment.StatusChoices.ACTIVE
        assert deployment.slug == 'temp-publish-slug-new'
        assert deployment.product_id == response.data['product_id']
        assert deployment.creation_mode == Deployment.CreationMode.CATALOG
        assert response.data['slug'] == 'temp-publish-slug-new'
        assert response.data['status'] == Deployment.StatusChoices.ACTIVE
        assert response.data['creation_mode'] == Deployment.CreationMode.CATALOG

    def test_cannot_delete_active_template_or_catalog_linked_deployment(self):
        admin_user = User.objects.create_user(username='admin_del_guard', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)

        # 1. Bloqueo por status == ACTIVE
        active_dep = Deployment.objects.create(
            user=admin_user.id,
            product=self.product,
            status=Deployment.StatusChoices.ACTIVE,
            slug='master-protected-active',
        )
        res_active = self.client.delete(f'/api/v1/deployments/{active_dep.id}/')
        assert res_active.status_code == 400
        assert 'No se puede eliminar una plantilla maestra vinculada al catálogo' in str(res_active.data)
        assert Deployment.objects.filter(id=active_dep.id).exists()

        # 2. Bloqueo por Product.template_slug aunque status sea DRAFT
        linked_product = Product.objects.create(
            name='Catalog Linked Prod',
            base_price=499.00,
            product_type='DIGITAL',
            has_template=True,
            template_slug='linked-draft-slug',
        )
        linked_dep = Deployment.objects.create(
            user=admin_user.id,
            product=linked_product,
            status=Deployment.StatusChoices.DRAFT,
            slug='linked-draft-slug',
        )
        res_linked = self.client.delete(f'/api/v1/deployments/{linked_dep.id}/')
        assert res_linked.status_code == 400
        assert Deployment.objects.filter(id=linked_dep.id).exists()

        # 3. Una vez desvinculado del producto y sin status ACTIVE, sí permite eliminar
        linked_product.template_slug = None
        linked_product.save()
        res_ok = self.client.delete(f'/api/v1/deployments/{linked_dep.id}/')
        assert res_ok.status_code == 204
        assert not Deployment.objects.filter(id=linked_dep.id).exists()

    def test_renaming_active_template_slug_syncs_product_template_slug(self):
        admin_user = User.objects.create_user(username='admin_slug_sync', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)

        catalog_product = Product.objects.create(
            name='Producto Sincronizado',
            base_price=699.00,
            product_type='DIGITAL',
            has_template=True,
            template_slug='old-template-slug',
        )
        active_dep = Deployment.objects.create(
            user=admin_user.id,
            product=catalog_product,
            status=Deployment.StatusChoices.ACTIVE,
            slug='old-template-slug',
        )

        res = self.client.patch(
            f'/api/v1/deployments/{active_dep.id}/',
            {'slug': 'new-template-slug'},
            format='json',
        )
        assert res.status_code == 200
        active_dep.refresh_from_db()
        catalog_product.refresh_from_db()
        assert active_dep.slug == 'new-template-slug'
        assert catalog_product.template_slug == 'new-template-slug'

    def test_publish_product_params_duplicate_protection_and_tier_autodetection(self):
        from decimal import Decimal

        admin_user = User.objects.create_user(username='admin_publish_tiers', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)

        # 1. BASIC: bloques avanzados con visible=False, has_music=False, og_* vacíos, trim=0
        dep_basic = Deployment.objects.create(
            user=admin_user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            slug='draft-basic-detect',
            custom_data={
                'blocks': [
                    {'id': 'cover', 'type': 'CoverBlock', 'visible': True},
                    {'id': 'timer', 'type': 'CountdownTimer', 'visible': False},
                    {'id': 'timeline', 'type': 'TimelineBlock', 'visible': False},
                    {'id': 'gifts', 'type': 'GiftTableBlock', 'visible': False},
                    {'id': 'gallery', 'type': 'PhotoCarouselBlock', 'visible': False},
                ],
                'has_music': False,
                'has_timer': False,
                'has_timeline': False,
                'has_gift_table': False,
                'has_photo_carousel': False,
                'music': {'has_music': False, 'audioStartOffset': 0, 'audioEndOffset': None},
                'og_title': '   ',
                'og_description': '',
                'og_image': '',
            },
        )
        res_basic = self.client.post(
            f'/api/v1/deployments/{dep_basic.id}/publish-product/',
            {
                'name': 'Plantilla Basica Elegante',
                'slug': 'tpl-basic-elegante',
                'base_price': '199.50',
                'description': 'Diseño clásico limpio',
                'creation_mode': 'CANVAS',
                'is_active': False,
            },
            format='json',
        )
        assert res_basic.status_code == 200
        assert res_basic.data['tier_assigned'] == Product.TierLevel.BASIC
        assert res_basic.data['creation_mode'] == Deployment.CreationMode.CANVAS
        assert res_basic.data['status'] == Deployment.StatusChoices.ACTIVE
        dep_basic.refresh_from_db()
        prod_basic = Product.objects.get(id=res_basic.data['product_id'])
        assert dep_basic.product == prod_basic
        assert dep_basic.creation_mode == Deployment.CreationMode.CANVAS
        assert prod_basic.base_price == Decimal('199.50')
        assert prod_basic.description == 'Diseño clásico limpio'
        assert prod_basic.is_active is False

        # 2. STANDARD: CountdownTimer visible=True y música sin recorte, mientras bloques Premium están visible=False
        dep_std = Deployment.objects.create(
            user=admin_user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            slug='draft-std-detect',
            custom_data={
                'blocks': [
                    {'id': 'timer', 'type': 'CountdownTimer', 'visible': True},
                    {'id': 'timeline', 'type': 'TimelineBlock', 'visible': False},
                    {'id': 'gifts', 'type': 'GiftTableBlock', 'visible': False},
                ],
                'has_music': True,
                'music': {'has_music': True, 'audioStartOffset': 0, 'audioEndOffset': None},
            },
        )
        res_std = self.client.post(
            f'/api/v1/deployments/{dep_std.id}/publish-product/',
            {'name': 'Plantilla Standard', 'slug': 'tpl-standard-auto', 'base_price': '799.00'},
            format='json',
        )
        assert res_std.status_code == 200
        assert res_std.data['tier_assigned'] == Product.TierLevel.STANDARD
        assert res_std.data['creation_mode'] == Deployment.CreationMode.CATALOG
        dep_std.refresh_from_db()
        assert dep_std.product_id == res_std.data['product_id']

        # 3. PREMIUM: recorte de audio / og_title / bloque Premium visible=True
        dep_prem = Deployment.objects.create(
            user=admin_user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            slug='draft-prem-detect',
            custom_data={
                'blocks': [
                    {'id': 'gifts', 'type': 'GiftTableBlock', 'visible': True},
                ],
                'music': {'has_music': True, 'audioStartOffset': 25, 'audioEndOffset': 90},
            },
        )
        res_prem = self.client.post(
            f'/api/v1/deployments/{dep_prem.id}/publish-product/',
            {'name': 'Plantilla Premium Gala', 'slug': 'tpl-premium-auto', 'base_price': '1399.00'},
            format='json',
        )
        assert res_prem.status_code == 200
        assert res_prem.data['tier_assigned'] == Product.TierLevel.PREMIUM

        # 4. Override explícito de tier_level y bloqueo de duplicado por template_slug
        dep_override = Deployment.objects.create(
            user=admin_user.id,
            product=self.product,
            status=Deployment.StatusChoices.DRAFT,
            slug='draft-override-tier',
            custom_data={'has_gift_table': True},
        )
        # Intentar usar un template_slug ya ocupado por otro producto -> 400
        res_dup = self.client.post(
            f'/api/v1/deployments/{dep_override.id}/publish-product/',
            {'name': 'Duplicado', 'slug': 'tpl-standard-auto'},
            format='json',
        )
        assert res_dup.status_code == 400

        # Con tier_level explícito debe respetar el valor enviado sin auto-detectar
        res_explicit = self.client.post(
            f'/api/v1/deployments/{dep_override.id}/publish-product/',
            {'name': 'Override Standard', 'slug': 'tpl-override-std', 'tier_level': 'STANDARD'},
            format='json',
        )
        assert res_explicit.status_code == 200
        assert res_explicit.data['tier_assigned'] == Product.TierLevel.STANDARD






@pytest.mark.django_db(databases=['default', 'telemetry_db'])
class TestPublicRsvp:
    def setup_method(self):
        from django.core.cache import cache
        cache.clear()
        self.client = APIClient()
        self.product = Product.objects.create(name='RSVP Product', base_price=10.00, product_type='DIGITAL', tier_level='PREMIUM')

    def _dep(self, slug='rsvp-dep', custom_data=None):
        return Deployment.objects.create(user=1, product=self.product, slug=slug, custom_data=custom_data or {})

    def _post(self, slug, payload):
        return self.client.post(f'/api/v1/deployments/slug/{slug}/rsvp/', payload, format='json')

    def test_rsvp_enabled_by_default_when_key_missing(self):
        dep = self._dep()
        assert dep.rsvp_enabled is True
        r = self._post(dep.slug, {'full_name': 'Ana', 'attending': True})
        assert r.status_code == 200
        assert dep.guests.count() == 1

    def test_rsvp_disabled_returns_403_and_saves_nothing(self):
        dep = self._dep(custom_data={'has_rsvp': False})
        r = self._post(dep.slug, {'full_name': 'Ana', 'attending': True})
        assert r.status_code == 403
        assert r.data['error'] == 'rsvp_disabled'
        assert dep.guests.count() == 0

    def test_legacy_hide_rsvp_also_disables(self):
        dep = self._dep(custom_data={'hide_rsvp': True})
        assert self._post(dep.slug, {'full_name': 'Ana'}).status_code == 403

    def test_existing_guests_preserved_after_disable(self):
        dep = self._dep()
        self._post(dep.slug, {'full_name': 'Ana', 'attending': True})
        dep.custom_data = {'has_rsvp': False}
        dep.save()
        assert dep.guests.count() == 1
        assert self._post(dep.slug, {'full_name': 'Luis'}).status_code == 403
        assert dep.guests.count() == 1

    def test_invalid_companions_and_long_name_return_400(self):
        dep = self._dep()
        assert self._post(dep.slug, {'full_name': 'Ana', 'companions_count': 'abc'}).status_code == 400
        assert self._post(dep.slug, {'full_name': 'Ana', 'companions_count': 99}).status_code == 400
        assert self._post(dep.slug, {'full_name': 'x' * 151}).status_code == 400
        assert self._post(dep.slug, {}).status_code == 400
        assert dep.guests.count() == 0

    def test_basic_tier_ignores_premium_fields(self):
        basic = Product.objects.create(name='Basic', base_price=1, product_type='DIGITAL', tier_level='BASIC')
        dep = Deployment.objects.create(user=1, product=basic, slug='basic-dep')
        r = self._post(dep.slug, {'full_name': 'Ana', 'companions_count': 3, 'menu_selection': 'Menú X', 'dietary_notes': 'n'})
        assert r.status_code == 200
        g = dep.guests.get()
        assert g.companions_count == 0 and g.menu_selection == '' and g.dietary_notes == ''

    def test_premium_tier_stores_all_fields(self):
        dep = self._dep()
        self._post(dep.slug, {'full_name': 'Ana', 'attending': True, 'companions_count': 2, 'menu_selection': 'Vegetariano', 'dietary_notes': 'nueces'})
        g = dep.guests.get()
        assert (g.companions_count, g.menu_selection, g.dietary_notes) == (2, 'Vegetariano', 'nueces')

    def test_honeypot_discards_silently(self):
        dep = self._dep()
        r = self._post(dep.slug, {'full_name': 'Bot', 'website': 'http://spam'})
        assert r.status_code == 200
        assert dep.guests.count() == 0

    def test_not_attending_string_is_parsed(self):
        dep = self._dep()
        self._post(dep.slug, {'full_name': 'Ana', 'attending': 'no', 'companions_count': 2})
        g = dep.guests.get()
        assert g.attending is False and g.companions_count == 0

    def test_throttle_limits_requests(self):
        dep = self._dep()
        codes = [self._post(dep.slug, {'full_name': f'G{i}'}).status_code for i in range(25)]
        assert codes.count(429) >= 1

    def test_draft_deployment_marks_guest_as_test_and_live_does_not(self):
        draft_dep = Deployment.objects.create(
            user=1, product=self.product, slug='draft-rsvp', status=Deployment.StatusChoices.DRAFT
        )
        live_dep = Deployment.objects.create(
            user=1, product=self.product, slug='live-rsvp', status=Deployment.StatusChoices.LIVE
        )
        self._post(draft_dep.slug, {'full_name': 'Tester'})
        self._post(live_dep.slug, {'full_name': 'Invitado Real'})
        assert draft_dep.guests.get().is_test is True
        assert live_dep.guests.get().is_test is False

    def test_client_cannot_escalate_rsvp_tier_above_product(self):
        client_user = User.objects.create_user(username='basic_client', password='password123')
        UserProfile.objects.create(remote_auth_id=client_user.id, custom_role=UserProfile.Role.CLIENT)
        basic_prod = Product.objects.create(name='Basic Plan', base_price=1, product_type='DIGITAL', tier_level='BASIC')
        dep = Deployment.objects.create(user=client_user.id, product=basic_prod, slug='basic-tier-lock')

        self.client.force_authenticate(user=client_user)
        r = self.client.patch(
            f'/api/v1/deployments/{dep.id}/',
            {'custom_data': {'rsvp': {'tier': 'PREMIUM', 'title': 'Mi Evento'}}},
            format='json'
        )
        assert r.status_code == 200
        dep.refresh_from_db()
        assert dep.custom_data['rsvp']['tier'] == 'BASIC'

    def test_whatsapp_click_metric_separated_from_rsvp_rate_and_rsvp_enabled_flag(self):
        from telemetry.models import DeploymentMetric
        owner = User.objects.create_user(username='metrics_owner', password='password123')
        UserProfile.objects.create(remote_auth_id=owner.id, custom_role=UserProfile.Role.CLIENT)
        dep = Deployment.objects.create(
            user=owner.id, product=self.product, slug='metrics-wa-slug', custom_data={'has_rsvp': False}
        )
        DeploymentMetric.objects.create(deployment=dep, metric_type='VISIT')
        DeploymentMetric.objects.create(deployment=dep, metric_type='VISIT')
        DeploymentMetric.objects.create(deployment=dep, metric_type='RSVP_WHATSAPP_CLICK')
        DeploymentMetric.objects.create(deployment=dep, metric_type='RSVP_SUBMIT')

        self.client.force_authenticate(user=owner)
        res = self.client.get(f'/api/v1/deployments/{dep.id}/metrics/')
        assert res.status_code == 200
        assert res.data['rsvp_enabled'] is False
        assert res.data['summary']['total_visits'] == 2
        assert res.data['summary']['total_rsvps'] == 1
        assert res.data['summary']['total_whatsapp_clicks'] == 1
        assert res.data['summary']['rsvp_rate'] == 50.0


@pytest.mark.django_db(databases=['default', 'telemetry_db'])
class TestAudioUploadAndTrimPermissions:
    def setup_method(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='audio_owner', password='password123')
        UserProfile.objects.create(remote_auth_id=self.user.id, custom_role=UserProfile.Role.CLIENT)
        self.client.force_authenticate(user=self.user)

        self.basic_product = Product.objects.create(
            name='Basic Audio Test', base_price=0, product_type='DIGITAL', tier_level='BASIC'
        )
        self.standard_product = Product.objects.create(
            name='Standard Audio Test', base_price=499, product_type='DIGITAL', tier_level='STANDARD'
        )
        self.premium_product = Product.objects.create(
            name='Premium Audio Test', base_price=1399, product_type='DIGITAL', tier_level='PREMIUM'
        )

    def test_allowed_features_by_tier_for_audio_upload_and_trim(self):
        dep_basic = Deployment.objects.create(user=self.user.id, product=self.basic_product, slug='audio-feat-basic')
        dep_std = Deployment.objects.create(user=self.user.id, product=self.standard_product, slug='audio-feat-std')
        dep_prem = Deployment.objects.create(user=self.user.id, product=self.premium_product, slug='audio-feat-prem')

        assert dep_basic.allowed_features['background_music'] is False
        assert dep_basic.allowed_features['custom_audio_url'] is False
        assert dep_basic.allowed_features['audio_trim'] is False

        assert dep_std.allowed_features['background_music'] is True
        assert dep_std.allowed_features['custom_audio_url'] is True
        assert dep_std.allowed_features['audio_trim'] is False

        assert dep_prem.allowed_features['background_music'] is True
        assert dep_prem.allowed_features['custom_audio_url'] is True
        assert dep_prem.allowed_features['audio_trim'] is True

    def test_standard_can_enable_music_without_trim_but_cannot_trim(self):
        dep_std = Deployment.objects.create(user=self.user.id, product=self.standard_product, slug='std-audio-trim')

        # Standard sin recorte -> permitido
        ok_res = self.client.patch(
            f'/api/v1/deployments/{dep_std.id}/',
            {
                'custom_data': {
                    'has_music': True,
                    'audioUrl': 'https://media.invitazyon.online/deployments/std-audio-trim/song.mp3',
                    'music': {
                        'has_music': True,
                        'audioUrl': 'https://media.invitazyon.online/deployments/std-audio-trim/song.mp3',
                        'audioStartOffset': 0,
                        'audioEndOffset': None,
                    }
                }
            },
            format='json'
        )
        assert ok_res.status_code == 200

        # Standard intentando recorte (audioStartOffset > 0) -> 400
        blocked_start = self.client.patch(
            f'/api/v1/deployments/{dep_std.id}/',
            {
                'custom_data': {
                    'has_music': True,
                    'music': {'has_music': True, 'audioStartOffset': 35, 'audioEndOffset': None}
                }
            },
            format='json'
        )
        assert blocked_start.status_code == 400
        assert 'Premium' in str(blocked_start.data)

        # Standard intentando definir audioEndOffset -> 400
        blocked_end = self.client.patch(
            f'/api/v1/deployments/{dep_std.id}/',
            {
                'custom_data': {
                    'has_music': True,
                    'music': {'has_music': True, 'audioStartOffset': 0, 'audioEndOffset': 60}
                }
            },
            format='json'
        )
        assert blocked_end.status_code == 400

    def test_premium_can_trim_and_validates_end_greater_than_start(self):
        dep_prem = Deployment.objects.create(user=self.user.id, product=self.premium_product, slug='prem-audio-trim')

        ok_res = self.client.patch(
            f'/api/v1/deployments/{dep_prem.id}/',
            {
                'custom_data': {
                    'has_music': True,
                    'music': {
                        'has_music': True,
                        'audioUrl': 'https://media.invitazyon.online/deployments/prem-audio-trim/song.mp3',
                        'audioStartOffset': 42.5,
                        'audioEndOffset': 120.0,
                    }
                }
            },
            format='json'
        )
        assert ok_res.status_code == 200

        bad_range = self.client.patch(
            f'/api/v1/deployments/{dep_prem.id}/',
            {
                'custom_data': {
                    'has_music': True,
                    'music': {
                        'has_music': True,
                        'audioStartOffset': 80,
                        'audioEndOffset': 40,
                    }
                }
            },
            format='json'
        )
        assert bad_range.status_code == 400

    def test_upload_media_audio_validations_and_tier_gating(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        dep_basic = Deployment.objects.create(user=self.user.id, product=self.basic_product, slug='upload-audio-basic')
        dep_std = Deployment.objects.create(user=self.user.id, product=self.standard_product, slug='upload-audio-std')

        valid_mp3_bytes = b'ID3\x03\x00\x00\x00\x00\x00\x0f' + b'\x00' * 128
        valid_m4a_bytes = b'\x00\x00\x00\x20ftypM4A \x00\x00\x00\x00' + b'\x00' * 128

        # Plan BASIC bloqueado para subir audio (403)
        res_basic = self.client.post(
            f'/api/v1/deployments/{dep_basic.id}/upload-media/',
            {'file': SimpleUploadedFile('boda.mp3', valid_mp3_bytes, content_type='audio/mpeg'), 'media_type': 'audio'},
            format='multipart'
        )
        assert res_basic.status_code == 403

        # Plan STANDARD sube MP3 válido correctamente
        with mock.patch('django.core.files.storage.default_storage.save', return_value='deployments/upload-audio-std/abc.mp3') as mock_save, \
             mock.patch('django.core.files.storage.default_storage.url', return_value='https://media.invitazyon.online/deployments/upload-audio-std/abc.mp3'):
            res_mp3 = self.client.post(
                f'/api/v1/deployments/{dep_std.id}/upload-media/',
                {'file': SimpleUploadedFile('mi-cancion.mp3', valid_mp3_bytes, content_type='audio/mpeg'), 'media_type': 'audio'},
                format='multipart'
            )
            assert res_mp3.status_code == 200
            assert res_mp3.data['url'] == 'https://media.invitazyon.online/deployments/upload-audio-std/abc.mp3'
            assert res_mp3.data['filename'] == 'mi-cancion.mp3'
            saved_path = mock_save.call_args[0][0]
            assert saved_path.startswith('deployments/upload-audio-std/')
            assert '\\' not in saved_path

        # Plan STANDARD sube M4A válido correctamente
        with mock.patch('django.core.files.storage.default_storage.save', return_value='deployments/upload-audio-std/abc.m4a'), \
             mock.patch('django.core.files.storage.default_storage.url', return_value='https://media.invitazyon.online/deployments/upload-audio-std/abc.m4a'):
            res_m4a = self.client.post(
                f'/api/v1/deployments/{dep_std.id}/upload-media/',
                {'file': SimpleUploadedFile('coro.m4a', valid_m4a_bytes, content_type='audio/mp4'), 'media_type': 'audio'},
                format='multipart'
            )
            assert res_m4a.status_code == 200

        # Formato incompatible (.ogg) -> 400
        res_ogg = self.client.post(
            f'/api/v1/deployments/{dep_std.id}/upload-media/',
            {'file': SimpleUploadedFile('nota.ogg', b'OggS\x00\x02' + b'\x00' * 32, content_type='audio/ogg'), 'media_type': 'audio'},
            format='multipart'
        )
        assert res_ogg.status_code == 400

        # Archivo disfrazado con extensión .mp3 pero contenido HTML -> 400
        res_fake = self.client.post(
            f'/api/v1/deployments/{dep_std.id}/upload-media/',
            {'file': SimpleUploadedFile('fake.mp3', b'<html><script>alert(1)</script></html>', content_type='audio/mpeg'), 'media_type': 'audio'},
            format='multipart'
        )
        assert res_fake.status_code == 400

        # Audio mayor a 15 MB -> 400
        oversized_bytes = valid_mp3_bytes + (b'\x00' * (15 * 1024 * 1024))
        big_mp3 = SimpleUploadedFile('huge.mp3', oversized_bytes, content_type='audio/mpeg')
        with mock.patch('django.core.files.storage.default_storage.save') as mock_save:
            res_big = self.client.post(
                f'/api/v1/deployments/{dep_std.id}/upload-media/',
                {'file': big_mp3, 'media_type': 'audio'},
                format='multipart'
            )
            assert res_big.status_code == 400
            mock_save.assert_not_called()

    def test_delete_media_supports_local_and_cloudflare_r2_urls_and_blocks_traversal(self):
        dep = Deployment.objects.create(user=self.user.id, product=self.standard_product, slug='r2-delete-slug')

        # 1. URL de Cloudflare R2 con custom domain (sin /media/)
        with mock.patch('django.core.files.storage.default_storage.exists', return_value=True) as mock_exists, \
             mock.patch('django.core.files.storage.default_storage.delete') as mock_delete:
            res_r2 = self.client.delete(
                f'/api/v1/deployments/{dep.id}/delete-media/',
                {'url': 'https://media.invitazyon.online/deployments/r2-delete-slug/abc123.mp3'},
                format='json'
            )
            assert res_r2.status_code == 200
            mock_exists.assert_called_once_with('deployments/r2-delete-slug/abc123.mp3')
            mock_delete.assert_called_once_with('deployments/r2-delete-slug/abc123.mp3')

        # 2. URL local con /media/
        with mock.patch('django.core.files.storage.default_storage.exists', return_value=True) as mock_exists, \
             mock.patch('django.core.files.storage.default_storage.delete') as mock_delete:
            res_local = self.client.delete(
                f'/api/v1/deployments/{dep.id}/delete-media/',
                {'url': 'http://localhost:8000/media/deployments/r2-delete-slug/local.mp3'},
                format='json'
            )
            assert res_local.status_code == 200
            mock_exists.assert_called_once_with('deployments/r2-delete-slug/local.mp3')
            mock_delete.assert_called_once_with('deployments/r2-delete-slug/local.mp3')

        # 3. Path traversal hacia otro deployment -> 403
        res_traversal = self.client.delete(
            f'/api/v1/deployments/{dep.id}/delete-media/',
            {'url': 'https://media.invitazyon.online/deployments/r2-delete-slug/../otro-slug/secret.mp3'},
            format='json'
        )
        assert res_traversal.status_code == 403


@pytest.mark.django_db(databases=['default', 'telemetry_db'])
class TestOpenGraphPipelineAndCatalog:
    def setup_method(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='og_owner', password='password123')
        UserProfile.objects.create(remote_auth_id=self.user.id, custom_role=UserProfile.Role.CLIENT)
        self.basic_product = Product.objects.create(
            name='Boda Clasica', base_price=0, product_type='DIGITAL', tier_level='BASIC'
        )
        self.standard_product = Product.objects.create(
            name='Boda Interactiva', base_price=799, product_type='DIGITAL', tier_level='STANDARD'
        )
        self.premium_product = Product.objects.create(
            name='Boda Gala', base_price=1399, product_type='DIGITAL', tier_level='PREMIUM'
        )

    def test_modern_blocks_structure_reads_top_level_cover_and_separates_origins(self):
        dep = Deployment.objects.create(
            user=self.user.id,
            product=self.standard_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='modern-blocks-og',
            custom_data={
                'blocks': [{'id': 'cover', 'type': 'CoverBlock', 'visible': True}],
                'cover': {
                    'title': 'Sofia & Mateo',
                    'subtitle': 'Celebramos nuestra union',
                    'date': '20 de Noviembre 2026',
                    'coverPhoto': 'https://media.invitazyon.online/deployments/modern-blocks-og/foto.jpg',
                },
                # En plan STANDARD (Opcion A), un override manual de og_* no debe aplicarse
                'og_title': 'Override No Permitido',
            },
        )
        res = self.client.get(
            f'/api/v1/deployments/og/{dep.slug}/',
            HTTP_HOST='api.invtzn.local',
            HTTP_X_FORWARDED_HOST='app.invitazyon.online',
            HTTP_X_FORWARDED_PROTO='https',
        )
        assert res.status_code == 200
        assert 'User-Agent' in res['Vary']
        html = res.content.decode('utf-8')
        assert 'content="Sofia &amp; Mateo"' in html
        assert 'Override No Permitido' not in html
        assert 'Celebramos nuestra union · 20 de Noviembre 2026' in html
        assert 'https://media.invitazyon.online/deployments/modern-blocks-og/foto.jpg' in html
        assert 'property="og:url" content="https://app.invitazyon.online/i/modern-blocks-og"' in html
        assert 'property="og:image:width" content="1200"' in html
        assert 'property="og:image:height" content="630"' in html
        assert 'property="og:image:secure_url"' in html
        assert 'property="og:locale" content="es_MX"' in html

    def test_static_fallback_uses_api_origin_and_rejects_svg_and_video(self):
        dep = Deployment.objects.create(
            user=self.user.id,
            product=self.standard_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='svg-fallback-og',
            custom_data={
                'blocks': [{'id': 'cover', 'type': 'CoverBlock', 'visible': True}],
                'cover': {
                    'title': 'XV de Valeria',
                    'coverPhoto': '/assets/backgrounds/elegant_canvas.svg',
                    'posterUrl': 'https://cdn.example.com/intro.mp4',
                },
            },
        )
        res = self.client.get(
            f'/api/v1/deployments/og/{dep.slug}/',
            HTTP_HOST='api.invtzn.local',
            HTTP_X_FORWARDED_HOST='app.invitazyon.online',
            HTTP_X_FORWARDED_PROTO='https',
        )
        assert res.status_code == 200
        html = res.content.decode('utf-8')
        assert 'elegant_canvas.svg' not in html
        assert 'intro.mp4' not in html
        assert 'https://api.invtzn.local/static/deployments/og-premium-card.jpg' in html
        assert 'https://app.invitazyon.online/i/svg-fallback-og' in html

    def test_open_graph_escapes_xss_and_personalizes_guest_query_param(self):
        dep = Deployment.objects.create(
            user=self.user.id,
            product=self.premium_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='xss-para-og',
            custom_data={
                'og_title': 'Boda "Ana & Luis" <script>alert(1)</script>',
                'og_description': 'Traje "etiqueta" > 19:00',
            },
        )
        res = self.client.get(
            f'/api/v1/deployments/og/{dep.slug}/?para=%3Cb%3EFamilia%20Perez%3C/b%3E',
            HTTP_HOST='api.invtzn.local',
            HTTP_X_FORWARDED_HOST='app.invitazyon.online',
            HTTP_X_FORWARDED_PROTO='https',
        )
        assert res.status_code == 200
        html = res.content.decode('utf-8')
        assert '<script>' not in html
        assert '&lt;script&gt;alert(1)&lt;/script&gt;' in html
        assert 'Familia Perez · Boda &quot;Ana &amp; Luis&quot;' in html
        assert 'https://app.invitazyon.online/i/xss-para-og?para=Familia%20Perez' in html

    def test_open_graph_expired_status_returns_neutral_card(self):
        dep = Deployment.objects.create(
            user=self.user.id,
            product=self.premium_product,
            status=Deployment.StatusChoices.EXPIRED,
            is_paid=True,
            slug='expired-event-og',
            custom_data={'og_title': 'Secreto Privado'},
        )
        res = self.client.get(f'/api/v1/deployments/og/{dep.slug}/')
        assert res.status_code == 200
        html = res.content.decode('utf-8')
        assert 'Secreto Privado' not in html
        assert 'Invitación no disponible' in html
        assert 'og-free-banner.jpg' in html

    def test_pillow_og_card_generation_crops_and_optimizes_below_220kb(self):
        import io
        from PIL import Image
        from django.core.files.base import ContentFile
        from django.core.files.storage import default_storage
        from deployments.og_renderer import generate_og_image_for_deployment, MAX_OG_BYTES

        # Crear una imagen vertical grande en storage local para simular foto de celular
        raw_img = Image.new('RGB', (1600, 2400), color=(180, 90, 120))
        buf = io.BytesIO()
        raw_img.save(buf, format='PNG')
        src_path = default_storage.save('deployments/pillow-og-slug/portrait.png', ContentFile(buf.getvalue()))
        src_url = default_storage.url(src_path)

        dep = Deployment.objects.create(
            user=self.user.id,
            product=self.standard_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='pillow-og-slug',
            custom_data={
                'cover': {
                    'title': 'Boda de Prueba',
                    'coverPhoto': src_url,
                    'backgroundPositionX': 50,
                    'backgroundPositionY': 25,
                }
            },
        )
        try:
            cached_url = generate_og_image_for_deployment(dep)
            assert cached_url is not None
            assert 'og-card-' in cached_url
            dep.refresh_from_db()
            assert dep.custom_data['_og_cached_image'] == cached_url
            assert dep.custom_data['_og_cached_hash']

            # Validar dimensiones y peso reales del JPEG generado
            rel_cached = cached_url.replace('/media/', '').lstrip('/')
            with default_storage.open(rel_cached, 'rb') as f:
                generated_bytes = f.read()
            assert len(generated_bytes) <= MAX_OG_BYTES
            with Image.open(io.BytesIO(generated_bytes)) as out_img:
                assert out_img.format == 'JPEG'
                assert out_img.size == (1200, 630)

            # Verificar que open_graph sirve la tarjeta optimizada
            res = self.client.get(f'/api/v1/deployments/og/{dep.slug}/')
            assert res.status_code == 200
            assert 'og-card-' in res.content.decode('utf-8')
        finally:
            if default_storage.exists(src_path):
                default_storage.delete(src_path)
            cached = dep.custom_data.get('_og_cached_image')
            if cached:
                rel = cached.replace('/media/', '').lstrip('/')
                if default_storage.exists(rel):
                    default_storage.delete(rel)

    def test_upload_media_og_image_validation_and_tier_gating(self):
        from django.core.files.uploadedfile import SimpleUploadedFile

        self.client.force_authenticate(user=self.user)
        dep_std = Deployment.objects.create(user=self.user.id, product=self.standard_product, slug='og-up-std')
        dep_prem = Deployment.objects.create(user=self.user.id, product=self.premium_product, slug='og-up-prem')

        # Standard no puede subir media_type=og_image -> 403
        res_403 = self.client.post(
            f'/api/v1/deployments/{dep_std.id}/upload-media/',
            {'file': SimpleUploadedFile('card.jpg', b'\xff\xd8\xff\xe0' + b'\x00' * 32, content_type='image/jpeg'), 'media_type': 'og_image'},
            format='multipart',
        )
        assert res_403.status_code == 403

        # Premium con formato .svg -> 400
        res_svg = self.client.post(
            f'/api/v1/deployments/{dep_prem.id}/upload-media/',
            {'file': SimpleUploadedFile('bad.svg', b'<svg></svg>', content_type='image/svg+xml'), 'media_type': 'og_image'},
            format='multipart',
        )
        assert res_svg.status_code == 400

    def test_catalog_product_open_graph_endpoint(self):
        template_dep = Deployment.objects.create(
            user=self.user.id,
            product=self.premium_product,
            status=Deployment.StatusChoices.ACTIVE,
            slug='tpl-jardin-oro',
            custom_data={
                'cover': {
                    'title': 'Jardin Oro',
                    'coverPhoto': 'https://media.invitazyon.online/deployments/tpl-jardin-oro/hero.jpg',
                }
            },
        )
        product = Product.objects.create(
            name='Plantilla Jardin de Oro',
            description='Invitacion botanica con sobre 3D y musica.',
            base_price=799.00,
            product_type='DIGITAL',
            tier_level='STANDARD',
            has_template=True,
            template_slug=template_dep.slug,
        )
        res = self.client.get(
            f'/api/v1/products/og/{product.id}/',
            HTTP_HOST='api.invtzn.local',
            HTTP_X_FORWARDED_HOST='app.invitazyon.online',
            HTTP_X_FORWARDED_PROTO='https',
        )
        assert res.status_code == 200
        html = res.content.decode('utf-8')
        assert 'Plantilla Jardin de Oro · Invitazyon' in html
        assert '$799 MXN' in html
        assert 'https://media.invitazyon.online/deployments/tpl-jardin-oro/hero.jpg' in html
        assert f'property="og:url" content="https://app.invitazyon.online/catalog/{product.id}"' in html

    def test_basic_live_deployment_keeps_brand_banner_and_gates_og_framing(self):
        from deployments.og_renderer import generate_og_image_for_deployment

        dep_basic = Deployment.objects.create(
            user=self.user.id,
            product=self.basic_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='basic-live-brand-og',
            custom_data={
                'cover': {
                    'title': 'Boda Basica',
                    'coverPhoto': 'https://media.invitazyon.online/deployments/basic/foto.jpg',
                }
            },
        )
        # Incluso LIVE, BASIC mantiene el banner oficial de marca Invitazyon
        res = self.client.get(
            f'/api/v1/deployments/og/{dep_basic.slug}/',
            HTTP_HOST='api.invtzn.local',
            HTTP_X_FORWARDED_HOST='app.invitazyon.online',
            HTTP_X_FORWARDED_PROTO='https',
        )
        assert res.status_code == 200
        html = res.content.decode('utf-8')
        assert 'Invitación: Boda Basica' in html
        assert 'og-free-banner.jpg' in html
        assert generate_og_image_for_deployment(dep_basic) is None

        # Validación de permisos en PATCH: BASIC rechaza og_framing personalizado, permite default auto
        self.client.force_authenticate(user=self.user)
        res_default = self.client.patch(
            f'/api/v1/deployments/{dep_basic.id}/',
            {'custom_data': {'og_framing': {'mode': 'auto', 'x': 50, 'y': 50, 'zoom': 100}}},
            format='json',
        )
        assert res_default.status_code == 200

        res_blocked = self.client.patch(
            f'/api/v1/deployments/{dep_basic.id}/',
            {'custom_data': {'og_framing': {'mode': 'blur_fit', 'x': 50, 'y': 30, 'zoom': 120}}},
            format='json',
        )
        assert res_blocked.status_code == 400

        # STANDARD sí puede guardar encuadre personalizado y elegir los 3 modos
        dep_std = Deployment.objects.create(
            user=self.user.id,
            product=self.standard_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='std-framing-ok',
        )
        res_std = self.client.patch(
            f'/api/v1/deployments/{dep_std.id}/',
            {'custom_data': {'og_framing': {'mode': 'card_split', 'x': 42, 'y': 28, 'zoom': 135}}},
            format='json',
        )
        assert res_std.status_code == 200
        dep_std.refresh_from_db()
        assert dep_std.custom_data['og_framing']['mode'] == 'card_split'
        assert dep_std.custom_data['og_framing']['zoom'] == 135

    def test_pillow_og_framing_modes_and_vertical_auto_card_split(self):
        import io
        from PIL import Image
        from deployments.og_renderer import (
            MAX_OG_BYTES,
            compute_og_source_signature,
            render_og_jpeg_bytes,
            resolve_effective_framing_mode,
        )

        # Vertical 9:16 -> card_split por defecto; Horizontal 16:9 -> crop
        assert resolve_effective_framing_mode('auto', 1080, 1920) == 'card_split'
        assert resolve_effective_framing_mode('auto', 1600, 900) == 'crop'
        assert resolve_effective_framing_mode('blur_fit', 1080, 1920) == 'blur_fit'

        # Foto vertical 9:16 simulada
        raw_img = Image.new('RGB', (1080, 1920), color=(90, 110, 150))
        buf = io.BytesIO()
        raw_img.save(buf, format='JPEG', quality=85)
        src_bytes = buf.getvalue()

        for mode in ('auto', 'card_split', 'blur_fit', 'crop'):
            out = render_og_jpeg_bytes(
                source_bytes=src_bytes,
                mode=mode,
                pos_x=35,
                pos_y=25,
                zoom=130,
                title='Valeria & Roman',
                subtitle='Un Momento Especial',
                date_str='3 de Octubre 2026',
            )
            assert len(out) <= MAX_OG_BYTES
            with Image.open(io.BytesIO(out)) as rendered:
                assert rendered.format == 'JPEG'
                assert rendered.size == (1200, 630)

        # Cambiar og_framing debe cambiar la firma para invalidar caché en R2
        dep = Deployment.objects.create(
            user=self.user.id,
            product=self.standard_product,
            status=Deployment.StatusChoices.LIVE,
            is_paid=True,
            slug='sig-framing-change',
            custom_data={
                'cover': {'title': 'Valeria & Roman', 'coverPhoto': 'https://media.invitazyon.online/a.jpg'},
                'og_framing': {'mode': 'card_split', 'x': 50, 'y': 50, 'zoom': 100},
            },
        )
        sig1, _ = compute_og_source_signature(dep)
        dep.custom_data['og_framing'] = {'mode': 'blur_fit', 'x': 50, 'y': 20, 'zoom': 125}
        sig2, _ = compute_og_source_signature(dep)
        assert sig1 != sig2



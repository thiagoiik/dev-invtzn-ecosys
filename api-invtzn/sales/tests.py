import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from sales.models import Order, PaymentTransaction
from inventory.models import Product
from profiles.models import UserProfile

User = get_user_model()

@pytest.mark.django_db
class TestSales:
    def setup_method(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='testuser2', password='password123')
        UserProfile.objects.create(remote_auth_id=self.user.id, custom_role=UserProfile.Role.CLIENT)
        self.product = Product.objects.create(name='Test Product 2', base_price=50.00, product_type='DIGITAL')
        self.client.force_authenticate(user=self.user)

    def test_create_order_model(self):
        from sales.models import OrderItem
        order = Order.objects.create(
            user=self.user.id,
            total_amount=50.00,
            status=Order.StatusChoices.PENDING
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            quantity=1,
            price_at_sale=50.00
        )
        assert order.user == self.user.id
        assert order.total_amount == 50.00
        assert order.status == 'PENDING'

        payment = PaymentTransaction.objects.create(
            order=order,
            provider='Stripe',
            transaction_id='txn_123',
            success=True
        )
        assert payment.order == order
        assert payment.success is True

    def test_order_viewset_list(self):
        from sales.models import OrderItem
        order = Order.objects.create(user=self.user.id, total_amount=10.00)
        OrderItem.objects.create(order=order, product=self.product, quantity=1, price_at_sale=10.00)
        response = self.client.get('/api/v1/orders/')
        assert response.status_code == 200
        assert len(response.data) == 1

    def test_order_viewset_create(self):
        payload = {
            'product': self.product.id,
            'total_amount': 25.00
        }
        response = self.client.post('/api/v1/orders/', payload)
        assert response.status_code == 201
        assert response.data['user'] == self.user.id
        assert float(response.data['total_amount']) == 25.00
        assert Order.objects.count() == 1

@pytest.mark.django_db
class TestPOSAndCashSessions:
    def setup_method(self):
        from inventory.models import Store, ProductSerialKey
        from decimal import Decimal

        self.client = APIClient()
        self.product = Product.objects.create(name='Test Invitation POS', base_price=100.00, product_type='DIGITAL')
        ProductSerialKey.objects.create(product=self.product, key_value='KEY-POS-1', is_assigned=False)
        ProductSerialKey.objects.create(product=self.product, key_value='KEY-POS-2', is_assigned=False)
        ProductSerialKey.objects.create(product=self.product, key_value='KEY-POS-3', is_assigned=False)

        # Vendedor y Admin
        self.vendor_user = User.objects.create_user(username='vendor1', password='password123')
        self.store = Store.objects.create(name='Sucursal Centro')
        self.vendor_profile = UserProfile.objects.create(
            remote_auth_id=self.vendor_user.id,
            custom_role=UserProfile.Role.VENDOR,
            assigned_store=self.store,
            base_commission_rate=Decimal('10.00')
        )

        self.client_user = User.objects.create_user(username='client1', password='password123')
        self.client_profile = UserProfile.objects.create(
            remote_auth_id=self.client_user.id,
            custom_role=UserProfile.Role.CLIENT
        )

    def test_complete_pos_order_success_cash(self):
        from sales.models import CashSession
        
        # 1. Crear sesión de caja abierta para el vendedor
        CashSession.objects.create(
            user=self.vendor_user.id,
            store=self.store,
            opening_balance=200.00,
            is_open=True
        )

        # 2. Crear orden pendiente vía API
        self.client.force_authenticate(user=self.vendor_user)
        payload = {
            'product': self.product.id,
            'total_amount': 100.00,
            'user': self.client_user.id
        }
        res_create = self.client.post('/api/v1/orders/', payload)
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        response = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CASH'})
        
        assert response.status_code == 200
        order = Order.objects.get(id=order_id)
        assert order.status == Order.StatusChoices.COMPLETED
        assert order.payment.success is True
        assert order.payment.payment_method == 'CASH'
        assert order.commission.amount == 10.00 # 10% commission of 100.00

    def test_complete_pos_order_success_card_no_session_needed(self):
        self.client.force_authenticate(user=self.vendor_user)
        payload = {
            'product': self.product.id,
            'total_amount': 100.00,
            'user': self.client_user.id
        }
        res_create = self.client.post('/api/v1/orders/', payload)
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        response = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CARD'})
        
        assert response.status_code == 200
        order = Order.objects.get(id=order_id)
        assert order.status == Order.StatusChoices.COMPLETED
        assert order.payment.success is True
        assert order.payment.payment_method == 'CARD'

    def test_complete_pos_order_fails_without_session(self):
        self.client.force_authenticate(user=self.vendor_user)
        payload = {
            'product': self.product.id,
            'total_amount': 100.00,
            'user': self.client_user.id
        }
        res_create = self.client.post('/api/v1/orders/', payload)
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        response = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CASH'})
        
        assert response.status_code == 400
        assert 'Debes abrir un turno de caja' in response.data['error']

    def test_complete_pos_order_forbidden_for_client(self):
        # El vendedor crea la orden
        self.client.force_authenticate(user=self.vendor_user)
        payload = {
            'product': self.product.id,
            'total_amount': 100.00,
            'user': self.client_user.id
        }
        res_create = self.client.post('/api/v1/orders/', payload)
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        # El cliente intenta completarla
        self.client.force_authenticate(user=self.client_user)
        response = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CASH'})
        
        assert response.status_code == 403
        assert 'No tienes permisos' in response.data['error']

    def test_cash_session_expected_balance_calculation(self):
        from sales.models import CashSession
        
        # 1. Crear sesión de caja abierta con $200
        session = CashSession.objects.create(
            user=self.vendor_user.id,
            store=self.store,
            opening_balance=200.00,
            is_open=True
        )

        # 2. Crear y completar orden por $100
        self.client.force_authenticate(user=self.vendor_user)
        payload = {
            'product': self.product.id,
            'total_amount': 100.00,
            'user': self.client_user.id
        }
        res_create = self.client.post('/api/v1/orders/', payload)
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        res_comp = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CASH'})
        assert res_comp.status_code == 200

        # 3. Cerrar sesión reportando $300 reales
        res_close = self.client.post(f'/api/v1/cash-sessions/{session.id}/close/', {'closing_balance': 300.00})
        assert res_close.status_code == 200
        
        assert float(res_close.data['total_sales_amount']) == 100.00
        assert float(res_close.data['expected_closing_balance']) == 300.00
        assert float(res_close.data['difference']) == 0.00
        assert res_close.data['is_open'] is False


@pytest.mark.django_db
class TestStage2Features:
    def setup_method(self):
        from inventory.models import Store
        from decimal import Decimal

        self.client = APIClient()
        self.p1 = Product.objects.create(name='Boda Oro', base_price=100.00, product_type='DIGITAL')
        self.p2 = Product.objects.create(name='Boda Plata', base_price=50.00, product_type='DIGITAL')

        # Admin, Franchisee, and Vendor Users
        self.admin_user = User.objects.create_user(username='admin_test', password='password123')
        self.admin_profile = UserProfile.objects.create(
            remote_auth_id=self.admin_user.id,
            custom_role=UserProfile.Role.ADMIN
        )

        self.franchisee_user = User.objects.create_user(username='fran_test', password='password123')
        self.franchisee_profile = UserProfile.objects.create(
            remote_auth_id=self.franchisee_user.id,
            custom_role=UserProfile.Role.FRANCHISEE
        )

        self.vendor_user = User.objects.create_user(username='vendor_test', password='password123')
        self.vendor_profile = UserProfile.objects.create(
            remote_auth_id=self.vendor_user.id,
            custom_role=UserProfile.Role.VENDOR
        )

        self.client_user = User.objects.create_user(username='client_test', password='password123')
        self.client_profile = UserProfile.objects.create(
            remote_auth_id=self.client_user.id,
            custom_role=UserProfile.Role.CLIENT
        )

    def test_create_order_with_items(self):
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'total_amount': 150.00,
            'subtotal_amount': 150.00,
            'user': self.client_user.id,
            'items': [
                {'product': self.p1.id, 'quantity': 1, 'price_at_sale': 100.00},
                {'product': self.p2.id, 'quantity': 1, 'price_at_sale': 50.00}
            ]
        }
        response = self.client.post('/api/v1/orders/', payload, format='json')
        assert response.status_code == 201
        order_id = response.data['id']
        order = Order.objects.get(id=order_id)
        assert order.items.count() == 2
        # Backwards compatibility: the primary product on the order should point to the first item's product
        assert order.product == self.p1

    def test_discount_allowed_for_admin_and_franchisee(self):
        # Admin
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'product': self.p1.id,
            'total_amount': 90.00,
            'subtotal_amount': 100.00,
            'discount_amount': 10.00,
            'user': self.client_user.id
        }
        response = self.client.post('/api/v1/orders/', payload)
        assert response.status_code == 201

        # Franchisee
        self.client.force_authenticate(user=self.franchisee_user)
        payload = {
            'product': self.p1.id,
            'total_amount': 80.00,
            'subtotal_amount': 100.00,
            'discount_amount': 20.00,
            'user': self.client_user.id
        }
        response = self.client.post('/api/v1/orders/', payload)
        assert response.status_code == 201

    def test_discount_forbidden_for_vendor_and_client(self):
        # Vendor
        self.client.force_authenticate(user=self.vendor_test if hasattr(self, 'vendor_test') else self.vendor_user)
        payload = {
            'product': self.p1.id,
            'total_amount': 90.00,
            'subtotal_amount': 100.00,
            'discount_amount': 10.00,
            'user': self.client_user.id
        }
        response = self.client.post('/api/v1/orders/', payload)
        assert response.status_code == 400
        assert 'discount_amount' in response.data
        assert 'No tienes permisos' in response.data['discount_amount'][0]

        # Client
        self.client.force_authenticate(user=self.client_user)
        payload = {
            'product': self.p1.id,
            'total_amount': 90.00,
            'subtotal_amount': 100.00,
            'discount_amount': 10.00,
        }
        response = self.client.post('/api/v1/orders/', payload)
        assert response.status_code == 400
        assert 'discount_amount' in response.data


@pytest.mark.django_db
class TestStage3Features:
    def setup_method(self):
        from inventory.models import Store, ProductSerialKey
        from decimal import Decimal

        self.client = APIClient()
        self.product = Product.objects.create(name='Invitacion Premium Digital', base_price=150.00, product_type='DIGITAL', is_physical=False)

        # Admin
        self.admin_user = User.objects.create_user(username='admin_stage3', password='password123')
        self.admin_profile = UserProfile.objects.create(
            remote_auth_id=self.admin_user.id,
            custom_role=UserProfile.Role.ADMIN
        )

        self.client_user = User.objects.create_user(username='client_stage3', password='password123')
        self.client_profile = UserProfile.objects.create(
            remote_auth_id=self.client_user.id,
            custom_role=UserProfile.Role.CLIENT
        )

        # Crear keys
        self.key1 = ProductSerialKey.objects.create(product=self.product, key_value='INV-PREM-0001', is_assigned=False)
        self.key2 = ProductSerialKey.objects.create(product=self.product, key_value='INV-PREM-0002', is_assigned=False)
        self.key3 = ProductSerialKey.objects.create(product=self.product, key_value='INV-PREM-0003', is_assigned=False)

    def test_complete_pos_order_fifo_serial_keys_allocation(self):
        self.client.force_authenticate(user=self.admin_user)
        # Crear orden con cantidad = 2 del producto digital
        payload = {
            'total_amount': 300.00,
            'subtotal_amount': 300.00,
            'user': self.client_user.id,
            'customer_email': 'test@invitazyon.online',
            'items': [
                {'product': self.product.id, 'quantity': 2, 'price_at_sale': 150.00}
            ]
        }
        res_create = self.client.post('/api/v1/orders/', payload, format='json')
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        # Completar cobro
        response = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {
            'payment_method': 'CARD',
            'customer_email': 'buyer@invitazyon.online'
        })
        assert response.status_code == 200
        
        # Verificar asignación FIFO
        self.key1.refresh_from_db()
        self.key2.refresh_from_db()
        self.key3.refresh_from_db()

        assert self.key1.is_assigned is True
        assert self.key2.is_assigned is True
        assert self.key3.is_assigned is False  # Queda libre

        order = Order.objects.get(id=order_id)
        assert order.customer_email == 'buyer@invitazyon.online'
        assert order.status == Order.StatusChoices.COMPLETED

    def test_complete_pos_order_insufficient_serial_keys(self):
        self.client.force_authenticate(user=self.admin_user)
        # Crear orden solicitando 4 seriales (solo tenemos 3 disponibles)
        payload = {
            'total_amount': 600.00,
            'subtotal_amount': 600.00,
            'user': self.client_user.id,
            'items': [
                {'product': self.product.id, 'quantity': 4, 'price_at_sale': 150.00}
            ]
        }
        res_create = self.client.post('/api/v1/orders/', payload, format='json')
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        # Completar cobro debe fallar con un error semántico de negocio
        response = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {
            'payment_method': 'CARD'
        })
        assert response.status_code == 400
        assert 'No hay suficientes claves' in response.data['error']

    def test_issue_cfdi_mock_success_and_duplicate_error(self):
        self.client.force_authenticate(user=self.admin_user)
        # Crear orden ya completada
        payload = {
            'total_amount': 150.00,
            'subtotal_amount': 150.00,
            'user': self.client_user.id,
            'items': [
                {'product': self.product.id, 'quantity': 1, 'price_at_sale': 150.00}
            ]
        }
        res_create = self.client.post('/api/v1/orders/', payload, format='json')
        order_id = res_create.data['id']

        self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {
            'payment_method': 'CARD'
        })

        # Datos de facturación
        billing_payload = {
            'rfc': 'HELT880211AAA',
            'razon_social': 'THIAGO HELGUERA',
            'codigo_postal': '06600',
            'regimen_fiscal': '605',
            'uso_cfdi': 'G03'
        }

        # Timbrar
        response = self.client.post(f'/api/v1/orders/{order_id}/issue-cfdi/', billing_payload)
        assert response.status_code == 201
        assert response.data['success'] is True
        assert 'invoice' in response.data
        assert response.data['invoice']['rfc'] == 'HELT880211AAA'
        assert response.data['invoice']['uuid'] is not None

        # Re-timbrar la misma orden debe fallar
        res_duplicate = self.client.post(f'/api/v1/orders/{order_id}/issue-cfdi/', billing_payload)
        assert res_duplicate.status_code == 400
        assert 'ya cuenta con una factura' in res_duplicate.data['error']

    def test_issue_cfdi_validation_errors(self):
        self.client.force_authenticate(user=self.admin_user)
        # Crear orden
        payload = {
            'total_amount': 150.00,
            'subtotal_amount': 150.00,
            'user': self.client_user.id,
            'items': [
                {'product': self.product.id, 'quantity': 1, 'price_at_sale': 150.00}
            ]
        }
        res_create = self.client.post('/api/v1/orders/', payload, format='json')
        order_id = res_create.data['id']

        self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {
            'payment_method': 'CARD'
        })

        # CP inválido, RFC inválido
        billing_payload = {
            'rfc': 'CORTO',
            'razon_social': 'TEST CP',
            'codigo_postal': 'NO_NUM',
            'regimen_fiscal': '605',
            'uso_cfdi': 'G03'
        }
        response = self.client.post(f'/api/v1/orders/{order_id}/issue-cfdi/', billing_payload)
        assert response.status_code == 400
        assert 'rfc' in response.data
        assert 'codigo_postal' in response.data

    def test_shipping_address_creation(self):
        from sales.models import ShippingAddress
        self.client.force_authenticate(user=self.admin_user)
        payload = {
            'total_amount': 100.00,
            'subtotal_amount': 100.00,
            'user': self.client_user.id,
            'items': [
                {'product': self.product.id, 'quantity': 2, 'price_at_sale': 50.00}
            ],
            'shipping_address': {
                'recipient_name': 'Thiago Test',
                'address_line1': 'Av. Reforma 100',
                'address_line2': 'Piso 2',
                'city': 'CDMX',
                'state': 'DF',
                'postal_code': '06600',
                'phone': '5512345678'
            }
        }
        response = self.client.post('/api/v1/orders/', payload, format='json')
        assert response.status_code == 201
        order_id = response.data['id']
        
        addr = ShippingAddress.objects.get(order_id=order_id)
        assert addr.recipient_name == 'Thiago Test'
        assert addr.address_line1 == 'Av. Reforma 100'
        assert addr.city == 'CDMX'
        assert addr.postal_code == '06600'

    def test_stock_deduction_on_order_completed(self):
        from inventory.models import Store, StoreStock
        physical_product = Product.objects.create(
            name='Invitación Física Premium',
            base_price=80.00,
            product_type='PHYSICAL',
            is_physical=True,
            stock_quantity=15
        )
        
        store = Store.objects.create(name='Sucursal CDMX Central', is_active=True)
        store_stock = StoreStock.objects.create(store=store, product=physical_product, quantity=8)
        
        admin_user = User.objects.create_user(username='admin_sales', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)
        
        payload = {
            'total_amount': 160.00,
            'subtotal_amount': 160.00,
            'user': self.client_user.id,
            'store': store.id,
            'origin': 'POS',
            'items': [
                {'product': physical_product.id, 'quantity': 2, 'price_at_sale': 80.00}
            ]
        }
        res_create = self.client.post('/api/v1/orders/', payload, format='json')
        assert res_create.status_code == 201
        order_id = res_create.data['id']
        
        physical_product.refresh_from_db()
        store_stock.refresh_from_db()
        assert physical_product.stock_quantity == 15
        assert store_stock.quantity == 8
        
        res_complete = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {
            'payment_method': 'CARD'
        })
        assert res_complete.status_code == 200
        
        physical_product.refresh_from_db()
        store_stock.refresh_from_db()
        assert physical_product.stock_quantity == 13
        assert store_stock.quantity == 6
        
        order = Order.objects.get(id=order_id)
        assert order.is_stock_deducted is True

    def test_real_facturapi_integration_mocked_http(self):
        from unittest.mock import patch, MagicMock
        from django.test import override_settings
        
        admin_user = User.objects.create_user(username='admin_fact', password='password123')
        UserProfile.objects.create(remote_auth_id=admin_user.id, custom_role=UserProfile.Role.ADMIN)
        self.client.force_authenticate(user=admin_user)
        
        payload = {
            'total_amount': 150.00,
            'subtotal_amount': 150.00,
            'user': self.client_user.id,
            'items': [
                {'product': self.product.id, 'quantity': 1, 'price_at_sale': 150.00}
            ]
        }
        res_create = self.client.post('/api/v1/orders/', payload, format='json')
        order_id = res_create.data['id']
        self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CARD'})
        
        billing_payload = {
            'rfc': 'HELT880211AAA',
            'razon_social': 'THIAGO HELGUERA',
            'codigo_postal': '06600',
            'regimen_fiscal': '605',
            'uso_cfdi': 'G03'
        }
        
        with override_settings(FACTURAPI_API_KEY='sk_live_real_key_mock_123'):
            with patch('sys.argv', ['manage.py', 'runserver']):
                with patch('requests.post') as mock_post:
                    mock_response = MagicMock()
                    mock_response.status_code = 201
                    mock_response.json.return_value = {
                        'id': 'invoice_facturapi_555',
                        'uuid': 'SAT-UUID-12345-MOCK'
                    }
                    mock_post.return_value = mock_response
                    
                    response = self.client.post(f'/api/v1/orders/{order_id}/issue-cfdi/', billing_payload)
                    assert response.status_code == 201
                    assert response.data['success'] is True
                    assert response.data['invoice']['uuid'] == 'SAT-UUID-12345-MOCK'
                    assert response.data['invoice']['pdf_url'] == 'https://api.facturapi.com/v2/invoices/invoice_facturapi_555/pdf'
                    
                    mock_post.assert_called_once()
                    args, kwargs = mock_post.call_args
                    assert args[0] == 'https://api.facturapi.com/v2/invoices'
                    assert kwargs['headers']['Authorization'] == 'Bearer sk_live_real_key_mock_123'
                    
                    sent_payload = kwargs['json']
                    assert sent_payload['customer']['tax_id'] == 'HELT880211AAA'
                    assert sent_payload['use'] == 'G03'
                    assert len(sent_payload['items']) == 1
                    assert sent_payload['items'][0]['product']['tax_included'] is True

    def test_send_invoice_email_task(self):
        from unittest.mock import patch, MagicMock
        from django.test import override_settings
        from django.core import mail
        from sales.models import Invoice
        from sales.tasks import send_invoice_email_task

        # Crear orden con email
        order = Order.objects.create(
            user=self.client_user.id,
            total_amount=150.00,
            subtotal_amount=150.00,
            customer_email='buyer_email@example.com'
        )

        # Crear invoice
        invoice = Invoice.objects.create(
            order=order,
            rfc='HELT880211AAA',
            razon_social='THIAGO HELGUERA',
            codigo_postal='06600',
            regimen_fiscal='605',
            uso_cfdi='G03',
            uuid='SAT-UUID-EMAIL-TEST',
            pdf_url='https://api.facturapi.com/v2/invoices/inv_123/pdf',
            xml_url='https://api.facturapi.com/v2/invoices/inv_123/xml'
        )

        # Mock requests.get para descargar adjuntos de Facturapi
        with override_settings(FACTURAPI_API_KEY='sk_live_real_key_mock_123'):
            with patch('requests.get') as mock_get:
                mock_pdf = MagicMock()
                mock_pdf.status_code = 200
                mock_pdf.content = b"PDF-CONTENT-TEST"
                
                mock_xml = MagicMock()
                mock_xml.status_code = 200
                mock_xml.content = b"XML-CONTENT-TEST"
                
                mock_get.side_effect = [mock_pdf, mock_xml]

                # Ejecutar la tarea de Celery de forma sincrónica
                result = send_invoice_email_task(invoice.id)
                assert result is True

                # Verificar que se envió el correo
                assert len(mail.outbox) == 1
                sent_mail = mail.outbox[0]
                assert sent_mail.to == ['buyer_email@example.com']
                assert "Factura Electrónica CFDI 4.0" in sent_mail.subject
                assert len(sent_mail.attachments) == 2
                
                # Verificar nombre de los adjuntos y su contenido
                pdf_attach = sent_mail.attachments[0]
                assert pdf_attach[0].startswith("Factura-")
                assert pdf_attach[0].endswith(".pdf")
                assert pdf_attach[1] == b"PDF-CONTENT-TEST"
                assert pdf_attach[2] == "application/pdf"

                xml_attach = sent_mail.attachments[1]
                assert xml_attach[0].startswith("Factura-")
                assert xml_attach[0].endswith(".xml")
                assert xml_attach[1] == b"XML-CONTENT-TEST"
                assert xml_attach[2] == "application/xml"


@pytest.mark.django_db(databases=['default', 'telemetry_db'])
class TestSalesDeploymentIntegrity:
    def setup_method(self):
        from inventory.models import Store, ProductSerialKey
        from deployments.models import Deployment

        self.client = APIClient()
        self.store = Store.objects.create(name='Sucursal Integridad')

        self.admin_user = User.objects.create_user(username='admin_integrity', password='password123')
        self.admin_profile = UserProfile.objects.create(
            remote_auth_id=self.admin_user.id,
            custom_role=UserProfile.Role.ADMIN,
            assigned_store=self.store,
        )

        self.buyer_user = User.objects.create_user(username='buyer_integrity', password='password123')
        self.buyer_profile = UserProfile.objects.create(
            remote_auth_id=self.buyer_user.id,
            custom_role=UserProfile.Role.CLIENT,
        )

        self.template_product = Product.objects.create(
            name='Plantilla Boda Oro',
            base_price=799.00,
            product_type=Product.ProductType.DIGITAL,
            tier_level=Product.TierLevel.STANDARD,
            has_template=True,
            template_slug='boda-oro-maestra',
            is_physical=False,
        )
        self.master_template = Deployment.objects.create(
            user=self.admin_user.id,
            product=self.template_product,
            status=Deployment.StatusChoices.ACTIVE,
            is_paid=False,
            slug='boda-oro-maestra',
            creation_mode=Deployment.CreationMode.CATALOG,
            custom_data={'cover': {'title': 'Boda Oro Master'}},
        )

        ProductSerialKey.objects.create(product=self.template_product, key_value='KEY-INT-001', is_assigned=False)
        ProductSerialKey.objects.create(product=self.template_product, key_value='KEY-INT-002', is_assigned=False)

    def test_complete_pos_order_sets_deployment_to_live_not_active(self):
        from deployments.models import Deployment

        draft_dep = Deployment.objects.create(
            user=self.buyer_user.id,
            product=self.template_product,
            status=Deployment.StatusChoices.DRAFT,
            is_paid=False,
            slug='client-draft-pos',
        )

        self.client.force_authenticate(user=self.admin_user)
        res_create = self.client.post('/api/v1/orders/', {
            'user': self.buyer_user.id,
            'deployment': draft_dep.id,
            'total_amount': 799.00,
            'subtotal_amount': 799.00,
            'items': [
                {'product': self.template_product.id, 'quantity': 1, 'price_at_sale': 799.00}
            ],
        }, format='json')
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        res_pos = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CARD'})
        assert res_pos.status_code == 200

        draft_dep.refresh_from_db()
        assert draft_dep.status == Deployment.StatusChoices.LIVE
        assert draft_dep.is_paid is True

    def test_order_perform_create_does_not_hijack_active_master_template(self):
        from deployments.models import Deployment

        self.client.force_authenticate(user=self.buyer_user)
        res_create = self.client.post('/api/v1/orders/', {
            'product': self.template_product.id,
            'deployment': self.master_template.id,
            'total_amount': 799.00,
            'subtotal_amount': 799.00,
        }, format='json')
        assert res_create.status_code == 201

        # La plantilla maestra debe permanecer intacta (dueño admin, status ACTIVE, sin pagar)
        self.master_template.refresh_from_db()
        assert self.master_template.user == self.admin_user.id
        assert self.master_template.status == Deployment.StatusChoices.ACTIVE
        assert self.master_template.is_paid is False

        # La orden debe apuntar a un borrador clonado propio del comprador, no a la plantilla maestra
        order = Order.objects.get(id=res_create.data['id'])
        assert order.deployment is not None
        assert order.deployment.id != self.master_template.id
        assert order.deployment.user == self.buyer_user.id
        assert order.deployment.status == Deployment.StatusChoices.DRAFT
        assert order.deployment.custom_data == self.master_template.custom_data

    def test_signal_clones_when_order_has_active_template_attached(self):
        from unittest.mock import patch
        from deployments.models import Deployment
        from sales.models import OrderItem

        order = Order.objects.create(
            user=self.buyer_user.id,
            deployment=self.master_template,
            subtotal_amount=799.00,
            total_amount=799.00,
            status=Order.StatusChoices.PENDING,
        )
        OrderItem.objects.create(
            order=order,
            product=self.template_product,
            quantity=1,
            price_at_sale=799.00,
        )

        with patch('deployments.tasks.schedule_og_card_generation'):
            order.status = Order.StatusChoices.COMPLETED
            order.save()

        self.master_template.refresh_from_db()
        assert self.master_template.status == Deployment.StatusChoices.ACTIVE
        assert self.master_template.user == self.admin_user.id
        assert self.master_template.is_paid is False

        order.refresh_from_db()
        assert order.deployment is not None
        assert order.deployment.id != self.master_template.id
        assert order.deployment.user == self.buyer_user.id
        assert order.deployment.status == Deployment.StatusChoices.LIVE
        assert order.deployment.is_paid is True
        assert order.deployment.custom_data['cover'] == self.master_template.custom_data['cover']

    def test_direct_purchase_without_deployment_auto_clones_live_deployment(self):
        from unittest.mock import patch
        from deployments.models import Deployment
        from sales.models import OrderItem

        order = Order.objects.create(
            user=self.buyer_user.id,
            deployment=None,
            subtotal_amount=799.00,
            total_amount=799.00,
            status=Order.StatusChoices.PENDING,
        )
        OrderItem.objects.create(
            order=order,
            product=self.template_product,
            quantity=1,
            price_at_sale=799.00,
        )

        with patch('deployments.tasks.schedule_og_card_generation'):
            order.status = Order.StatusChoices.COMPLETED
            order.save()

        order.refresh_from_db()
        assert order.deployment is not None
        assert order.deployment.id != self.master_template.id
        assert order.deployment.user == self.buyer_user.id
        assert order.deployment.product == self.template_product
        assert order.deployment.status == Deployment.StatusChoices.LIVE
        assert order.deployment.is_paid is True
        assert order.deployment.creation_mode == Deployment.CreationMode.CATALOG
        assert order.deployment.custom_data['cover'] == self.master_template.custom_data['cover']

        # La plantilla maestra permanece intacta
        self.master_template.refresh_from_db()
        assert self.master_template.status == Deployment.StatusChoices.ACTIVE
        assert self.master_template.is_paid is False

    def test_pos_direct_purchase_without_deployment_auto_clones_live_deployment(self):
        from unittest.mock import patch
        from deployments.models import Deployment

        self.client.force_authenticate(user=self.admin_user)
        res_create = self.client.post('/api/v1/orders/', {
            'user': self.buyer_user.id,
            'total_amount': 799.00,
            'subtotal_amount': 799.00,
            'items': [
                {'product': self.template_product.id, 'quantity': 1, 'price_at_sale': 799.00}
            ],
        }, format='json')
        assert res_create.status_code == 201
        order_id = res_create.data['id']

        with patch('deployments.tasks.schedule_og_card_generation'):
            res_pos = self.client.post(f'/api/v1/orders/{order_id}/complete-pos/', {'payment_method': 'CARD'})
        assert res_pos.status_code == 200
        assert res_pos.data['order']['deployment'] is not None

        order = Order.objects.get(id=order_id)
        assert order.deployment is not None
        assert order.deployment.id != self.master_template.id
        assert order.deployment.user == self.buyer_user.id
        assert order.deployment.status == Deployment.StatusChoices.LIVE
        assert order.deployment.is_paid is True
        assert order.deployment.custom_data['cover'] == self.master_template.custom_data['cover']

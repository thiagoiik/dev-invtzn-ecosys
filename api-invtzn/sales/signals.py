from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import transaction
import copy
import logging
from .models import Order
from deployments.models import Deployment
from telemetry.models import SystemLog
from telemetry.services import record_activity
from inventory.models import Product, StoreStock

logger = logging.getLogger(__name__)

@receiver(post_save, sender=Order)
def activate_deployment_on_payment(sender, instance, created, **kwargs):
    """
    Cuando una orden se marca como COMPLETED:
    1. Activamos automáticamente el despliegue asociado (si existe), clonando si es una
       plantilla maestra ACTIVE, o clonando un despliegue nuevo si la orden no tiene
       deployment previo pero incluye un producto DIGITAL con plantilla.
    2. Descontamos stock de los productos físicos.
    3. Registramos eventos en SystemLog.
    """
    update_fields = kwargs.get('update_fields')
    if update_fields is not None and set(update_fields).issubset({'deployment', 'is_stock_deducted'}):
        return

    if instance.status == Order.StatusChoices.COMPLETED and not instance.is_stock_deducted:
        # Buscar username si es posible
        username = None
        if instance.user:
            from profiles.models import UserProfile
            try:
                profile = UserProfile.objects.get(remote_auth_id=instance.user)
                username = profile.email or profile.full_name or f"user_{instance.user}"
            except UserProfile.DoesNotExist:
                pass

        # 1. Activación / Clonación de Deployment y cambio de producto
        deployment = instance.deployment
        modified = False

        if deployment:
            order_product = instance.product
            if deployment.status == Deployment.StatusChoices.ACTIVE:
                # Jamás mutar una plantilla maestra ACTIVE a LIVE; clonar para el comprador
                target_product = order_product or deployment.product
                cloned_deployment = Deployment.objects.create(
                    user=instance.user,
                    product=target_product,
                    status=Deployment.StatusChoices.LIVE,
                    is_paid=True,
                    creation_mode=deployment.creation_mode,
                    custom_data=copy.deepcopy(deployment.custom_data) if isinstance(deployment.custom_data, dict) else {},
                )
                instance.deployment = cloned_deployment
                instance.save(update_fields=['deployment'])
                deployment = cloned_deployment
                modified = True
            else:
                if order_product and deployment.product != order_product:
                    deployment.product = order_product
                    modified = True
                if deployment.status != Deployment.StatusChoices.LIVE:
                    deployment.status = Deployment.StatusChoices.LIVE
                    modified = True
                if not deployment.is_paid:
                    deployment.is_paid = True
                    modified = True
                if modified:
                    deployment.save()
        else:
            # Compra directa sin deployment previo: buscar producto DIGITAL con plantilla
            digital_template_item = (
                instance.items.select_related('product')
                .filter(
                    product__product_type=Product.ProductType.DIGITAL,
                    product__has_template=True,
                )
                .first()
            )
            if digital_template_item:
                cloned_deployment = Deployment.objects.create(
                    user=instance.user,
                    product=digital_template_item.product,
                    status=Deployment.StatusChoices.LIVE,
                    is_paid=True,
                )
                instance.deployment = cloned_deployment
                instance.save(update_fields=['deployment'])
                deployment = cloned_deployment
                modified = True

        if deployment:
            if modified:
                print(f"DEBUG: Deployment {deployment.id} activado y actualizado por pago de Orden {instance.id}")
                try:
                    from deployments.tasks import schedule_og_card_generation
                    schedule_og_card_generation(deployment)
                except Exception:
                    pass

            # Registrar log del cambio de estado del Deployment (DB + Loki)
            record_activity(
                log_type=SystemLog.LogType.DEPLOYMENT_STATE,
                message=f"Deployment {deployment.slug} (ID: {deployment.id}) product updated to {deployment.product.name if deployment.product else 'None'} and activated (LIVE, paid).",
                user_id=instance.user,
                username=username,
                metadata={
                    'deployment_id': deployment.id,
                    'slug': deployment.slug,
                    'product_id': deployment.product.id if deployment.product else None,
                    'order_id': instance.id,
                    'is_paid': deployment.is_paid,
                    'status': deployment.status
                }
            )

        # Registrar log de flujo de pago (Stripe o POS/General)
        is_stripe = False
        payment_method = "UNKNOWN"
        provider = "UNKNOWN"
        try:
            if hasattr(instance, 'payment') and instance.payment:
                is_stripe = (instance.payment.provider == 'Stripe')
                payment_method = instance.payment.payment_method
                provider = instance.payment.provider
        except Exception:
            pass

        log_msg = f"Payment flow completed for Order #{instance.id}."
        if is_stripe:
            log_msg = f"Stripe payment webhook completed for Order #{instance.id}."

        record_activity(
            log_type=SystemLog.LogType.PAYMENT_FLOW,
            message=log_msg,
            user_id=instance.user,
            username=username,
            metadata={
                'order_id': instance.id,
                'total_amount': str(instance.total_amount),
                'payment_provider': provider,
                'payment_method': payment_method,
                'is_stripe': is_stripe
            }
        )
        
        # 2. Descuento de Stock
        if not instance.is_stock_deducted:
            with transaction.atomic():
                try:
                    order = Order.objects.select_for_update().get(id=instance.id)
                except Order.DoesNotExist:
                    return
                
                if not order.is_stock_deducted:
                    for item in order.items.all():
                        if item.product.is_physical:
                            # 1. Stock global
                            product = item.product
                            if product.stock_quantity < item.quantity:
                                logger.warning(
                                    f"Alerta de stock: Producto '{product.name}' (ID {product.id}) "
                                    f"tiene stock insuficiente ({product.stock_quantity} disponible, "
                                    f"se requieren {item.quantity}). Procediendo con stock negativo."
                                )
                            product.stock_quantity -= item.quantity
                            product.save()
                            
                            # 2. Stock por sucursal si aplica
                            if order.store:
                                store_stock, _ = StoreStock.objects.get_or_create(
                                    store=order.store,
                                    product=product,
                                    defaults={'quantity': 0}
                                )
                                if store_stock.quantity < item.quantity:
                                    logger.warning(
                                        f"Alerta de stock sucursal '{order.store.name}': "
                                        f"Producto '{product.name}' (ID {product.id}) "
                                        f"tiene stock insuficiente ({store_stock.quantity} disponible, "
                                        f"se requieren {item.quantity}). Procediendo."
                                    )
                                store_stock.quantity -= item.quantity
                                store_stock.save()

                    # Marcar como descontado
                    order.is_stock_deducted = True
                    order.save(update_fields=['is_stock_deducted'])
                    instance.is_stock_deducted = True

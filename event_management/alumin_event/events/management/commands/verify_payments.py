"""
Django management command to verify payment status with Razorpay
Usage: python manage.py verify_payments [--days=7] [--dry-run]
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from datetime import timedelta
import razorpay
from django.conf import settings
import logging

from events.models import Payment, Order

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Verify payment status with Razorpay for pending payments'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days to look back for pending payments (default: 7)'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be updated without making changes'
        )
        parser.add_argument(
            '--payment-id',
            type=int,
            help='Verify specific payment ID'
        )
        parser.add_argument(
            '--order-id',
            type=str,
            help='Verify specific order ID (provider_order_id)'
        )

    def handle(self, *args, **options):
        # Initialize Razorpay client
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        except Exception as e:
            raise CommandError(f'Failed to initialize Razorpay client: {e}')

        days = options['days']
        dry_run = options['dry_run']
        payment_id = options.get('payment_id')
        order_id = options.get('order_id')

        self.stdout.write(
            self.style.SUCCESS(f'Starting payment verification...')
        )

        if payment_id:
            # Verify specific payment
            self.verify_specific_payment(client, payment_id, dry_run)
        elif order_id:
            # Verify specific order
            self.verify_specific_order(client, order_id, dry_run)
        else:
            # Verify all pending payments within date range
            self.verify_pending_payments(client, days, dry_run)

        self.stdout.write(
            self.style.SUCCESS('Payment verification completed!')
        )

    def verify_specific_payment(self, client, payment_id, dry_run):
        """Verify a specific payment by ID"""
        try:
            payment = Payment.objects.get(id=payment_id)
            self.stdout.write(f'Verifying Payment ID: {payment_id}')
            
            if not payment.order:
                self.stdout.write(
                    self.style.WARNING(f'Payment {payment_id} has no associated order')
                )
                return

            self.verify_payment_with_razorpay(client, payment, dry_run)
            
        except Payment.DoesNotExist:
            raise CommandError(f'Payment with ID {payment_id} not found')

    def verify_specific_order(self, client, order_id, dry_run):
        """Verify a specific order by provider_order_id"""
        try:
            order = Order.objects.get(provider_order_id=order_id)
            self.stdout.write(f'Verifying Order ID: {order_id}')
            
            payments = Payment.objects.filter(order=order, status='pending')
            if not payments.exists():
                self.stdout.write(
                    self.style.WARNING(f'No pending payments found for order {order_id}')
                )
                return

            for payment in payments:
                self.verify_payment_with_razorpay(client, payment, dry_run)
                
        except Order.DoesNotExist:
            raise CommandError(f'Order with provider_order_id {order_id} not found')

    def verify_pending_payments(self, client, days, dry_run):
        """Verify all pending payments within the specified date range"""
        cutoff_date = timezone.now() - timedelta(days=days)
        
        # Get pending payments with orders within date range
        pending_payments = Payment.objects.filter(
            status='pending',
            order__isnull=False,
            created_at__gte=cutoff_date
        ).select_related('order', 'user')

        total_payments = pending_payments.count()
        self.stdout.write(f'Found {total_payments} pending payments to verify')

        if total_payments == 0:
            self.stdout.write(
                self.style.WARNING('No pending payments found in the specified date range')
            )
            return

        updated_count = 0
        failed_count = 0

        for payment in pending_payments:
            try:
                if self.verify_payment_with_razorpay(client, payment, dry_run):
                    updated_count += 1
            except Exception as e:
                self.stdout.write(
                    self.style.ERROR(f'Failed to verify payment {payment.id}: {e}')
                )
                failed_count += 1

        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f'Verification Summary: {updated_count} updated, {failed_count} failed'
            )
        )

    def verify_payment_with_razorpay(self, client, payment, dry_run):
        """Verify a single payment with Razorpay API"""
        order = payment.order
        
        try:
            # Get payment details from Razorpay
            razorpay_payment = client.payment.fetch(order.payment_id)
            
            self.stdout.write(f'  Payment {payment.id}: Razorpay status = {razorpay_payment["status"]}')
            
            if razorpay_payment['status'] == 'captured':
                # Payment is successful in Razorpay
                if payment.status != 'success':
                    if not dry_run:
                        # Update payment status
                        payment.status = 'success'
                        payment.save()
                        
                        # Update order status
                        order.status = 'ACCEPT'
                        order.save()
                        
                        # Create actual FormSubmission if pending submission exists
                        if payment.pending_submission:
                            self.create_actual_submission(payment)
                        
                        self.stdout.write(
                            self.style.SUCCESS(f'  ✅ Updated payment {payment.id} to success')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'  🔄 Would update payment {payment.id} to success (dry-run)')
                        )
                    return True
                else:
                    self.stdout.write(f'  ✅ Payment {payment.id} already marked as success')
                    return False
                    
            elif razorpay_payment['status'] == 'failed':
                # Payment failed in Razorpay
                if payment.status != 'failed':
                    if not dry_run:
                        payment.status = 'failed'
                        payment.save()
                        
                        order.status = 'REJECT'
                        order.save()
                        
                        self.stdout.write(
                            self.style.ERROR(f'  ❌ Updated payment {payment.id} to failed')
                        )
                    else:
                        self.stdout.write(
                            self.style.WARNING(f'  🔄 Would update payment {payment.id} to failed (dry-run)')
                        )
                    return True
                else:
                    self.stdout.write(f'  ❌ Payment {payment.id} already marked as failed')
                    return False
            else:
                # Payment is still pending in Razorpay
                self.stdout.write(f'  ⏳ Payment {payment.id} still pending in Razorpay')
                return False
                
        except razorpay.errors.BadRequestError as e:
            self.stdout.write(
                self.style.ERROR(f'  ❌ Razorpay API error for payment {payment.id}: {e}')
            )
            return False
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ❌ Unexpected error for payment {payment.id}: {e}')
            )
            return False

    def create_actual_submission(self, payment):
        """Create actual FormSubmission from pending submission"""
        try:
            pending_sub = payment.pending_submission
            from events.models import FormSubmission
            
            actual_submission = FormSubmission.objects.create(
                form=pending_sub.form,
                data=pending_sub.data,
                submitted_by=pending_sub.submitted_by
            )
            
            # Update payment to reference actual submission
            payment.user_registered_event = actual_submission
            payment.save()
            
            # Clean up pending submission
            pending_sub.delete()
            
            self.stdout.write(f'  📝 Created actual submission for payment {payment.id}')
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'  ❌ Failed to create submission for payment {payment.id}: {e}')
            )

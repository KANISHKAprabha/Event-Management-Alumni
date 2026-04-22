"""
Django management command to test payment verification system
Usage: python manage.py test_payment_verification
"""

from django.core.management.base import BaseCommand
from events.tasks import verify_pending_payments
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Test the payment verification system'

    def handle(self, *args, **options):
        self.stdout.write(
            self.style.SUCCESS('🧪 Testing payment verification system...')
        )
        
        try:
            # Run the verification task synchronously for testing
            result = verify_pending_payments(1)  # Check last 1 day
            
            self.stdout.write(
                self.style.SUCCESS(f'✅ Test completed successfully!')
            )
            self.stdout.write(f'📊 Results: {result}')
            
            if result.get('skipped'):
                self.stdout.write(
                    self.style.WARNING('ℹ️ No pending payments found - this is normal')
                )
            elif result.get('total_checked', 0) > 0:
                self.stdout.write(
                    self.style.SUCCESS(f'✅ Checked {result["total_checked"]} payments')
                )
                if result.get('updated_to_success', 0) > 0:
                    self.stdout.write(
                        self.style.SUCCESS(f'✅ Updated {result["updated_to_success"]} payments to success')
                    )
                if result.get('updated_to_failed', 0) > 0:
                    self.stdout.write(
                        self.style.WARNING(f'⚠️ Updated {result["updated_to_failed"]} payments to failed')
                    )
                if result.get('errors', 0) > 0:
                    self.stdout.write(
                        self.style.ERROR(f'❌ {result["errors"]} errors occurred')
                    )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'❌ Test failed: {e}')
            )
            raise

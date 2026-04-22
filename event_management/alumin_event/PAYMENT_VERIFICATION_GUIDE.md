# 🔍 Payment Verification System Guide

## Overview
This system provides comprehensive payment verification capabilities to ensure payment statuses are accurately reflected in the database, even if Razorpay callbacks are missed or fail.

## 🚀 Features

### 1. **Automatic Verification**
- **Scheduled Tasks**: Runs every hour and daily to verify pending payments
- **Background Processing**: Uses Celery for reliable background task execution
- **Smart Filtering**: Only checks payments from the last 7-30 days to avoid unnecessary API calls

### 2. **Manual Verification**
- **Django Management Command**: `python manage.py verify_payments`
- **Admin Interface**: Bulk actions in Django admin
- **Specific Payment/Order Verification**: Target specific payments or orders

### 3. **Comprehensive Coverage**
- **Status Updates**: Updates both Payment and Order models
- **Form Submission Creation**: Creates actual FormSubmissions from pending submissions
- **Error Handling**: Robust error handling with detailed logging

## 📋 Usage

### **Management Command**

```bash
# Verify all pending payments from last 7 days
python manage.py verify_payments

# Verify payments from last 30 days
python manage.py verify_payments --days=30

# Dry run (show what would be updated without making changes)
python manage.py verify_payments --dry-run

# Verify specific payment
python manage.py verify_payments --payment-id=123

# Verify specific order
python manage.py verify_payments --order-id=order_RMZnqZZeTUb7Al
```

### **Admin Interface**

1. **Go to Django Admin** → **Events** → **Payments**
2. **Select payments** you want to verify
3. **Choose action**:
   - **"Verify selected payments with Razorpay"** - Check with Razorpay API
   - **"Mark selected payments as success"** - Manual success marking
   - **"Mark selected payments as failed"** - Manual failure marking

### **Scheduled Tasks**

The system automatically runs:
- **Every hour**: Checks payments from last 7 days
- **Daily at 2 AM**: Checks payments from last 30 days

## 🔧 Setup

### **1. Enable Celery Beat (if not already enabled)**

Add to your `docker-compose.yml`:
```yaml
services:
  celery-beat:
    build: .
    command: celery -A alumin_event beat --loglevel=info
    volumes:
      - .:/app
    depends_on:
      - redis
      - db
```

### **2. Update Celery Configuration**

Add to your `alumin_event/celery.py`:
```python
from events.celery_beat_schedule import PAYMENT_VERIFICATION_SCHEDULE

# Add payment verification schedule
app.conf.beat_schedule.update(PAYMENT_VERIFICATION_SCHEDULE)
```

### **3. Restart Services**

```bash
docker-compose restart alumni_web alumni_celery alumni_celery_beat
```

## 📊 Monitoring

### **Check Task Status**
```bash
# View Celery logs
docker logs alumni_celery

# View Celery Beat logs
docker logs alumni_celery_beat

# Check task results
docker exec alumni_web python manage.py shell -c "from celery.result import AsyncResult; print(AsyncResult('task-id').result)"
```

### **Database Queries**
```python
# Check pending payments
from events.models import Payment
pending_payments = Payment.objects.filter(status='pending')
print(f"Pending payments: {pending_payments.count()}")

# Check recent verification activity
from events.models import Order
recent_accepts = Order.objects.filter(status='ACCEPT', updated_at__gte=timezone.now() - timedelta(days=1))
print(f"Recent successful payments: {recent_accepts.count()}")
```

## 🚨 Troubleshooting

### **Common Issues**

1. **"No pending payments found"**
   - Check if payments exist in the database
   - Verify date range is appropriate
   - Ensure payments have associated orders

2. **"Razorpay API error"**
   - Verify RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET are set
   - Check network connectivity
   - Verify payment IDs exist in Razorpay

3. **"Task not running"**
   - Check Celery Beat is running
   - Verify schedule configuration
   - Check Redis connection

### **Debug Commands**

```bash
# Test Razorpay connection
docker exec alumni_web python manage.py shell -c "
import razorpay
from django.conf import settings
client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
print('Razorpay connection successful')
"

# Check pending payments
docker exec alumni_web python manage.py shell -c "
from events.models import Payment
print(f'Pending payments: {Payment.objects.filter(status=\"pending\").count()}')
"

# Manual task execution
docker exec alumni_web python manage.py shell -c "
from events.tasks import verify_pending_payments
result = verify_pending_payments.delay(7)
print(f'Task ID: {result.id}')
"
```

## 📈 Performance Considerations

### **API Rate Limits**
- Razorpay allows 1000 API calls per minute
- System processes payments in batches to avoid rate limits
- Failed API calls are retried with exponential backoff

### **Database Optimization**
- Uses `select_related()` for efficient queries
- Processes payments in batches
- Updates only changed records

### **Monitoring**
- Logs all verification activities
- Tracks success/failure rates
- Monitors API response times

## 🔒 Security

### **API Key Protection**
- Razorpay keys stored in environment variables
- Keys not logged or exposed in error messages
- Secure API communication over HTTPS

### **Data Integrity**
- Verifies payment signatures before updates
- Maintains audit trail of all changes
- Prevents duplicate processing

## 📝 Logging

### **Log Levels**
- **INFO**: Successful verifications
- **WARNING**: Non-critical issues
- **ERROR**: Failed verifications
- **DEBUG**: Detailed processing information

### **Log Locations**
- **Django logs**: Application logs
- **Celery logs**: Task execution logs
- **Docker logs**: Container logs

## 🎯 Best Practices

1. **Regular Monitoring**: Check logs daily for any issues
2. **Backup Before Bulk Operations**: Always backup before mass updates
3. **Test in Staging**: Test verification commands in staging environment first
4. **Monitor API Usage**: Keep track of Razorpay API usage
5. **Document Issues**: Log any recurring problems for future reference

## 📞 Support

For issues or questions:
1. Check the logs first
2. Run debug commands
3. Verify configuration
4. Contact system administrator

---

**Last Updated**: September 2025  
**Version**: 1.0  
**Maintainer**: Development Team

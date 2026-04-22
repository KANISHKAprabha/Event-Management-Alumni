from datetime import datetime
import csv
from urllib.parse import urlencode
import json
import csv
from django.views.decorators.http import require_POST
from io import BytesIO
from reportlab.pdfgen import canvas
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from django.forms import modelformset_factory
from django.db.models import Count
from django.contrib.auth.decorators import login_required,user_passes_test
from django.db import transaction
from .tasks import *
from django.urls import reverse_lazy, reverse
from django.db.models import Prefetch
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.db.models import Q 
from django.urls import reverse_lazy
from .decorators import event_login_required
from django.conf import settings
from django.utils import timezone
from django.shortcuts import render
from .permissions import is_admin, is_user
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import Group
from django.utils.text import slugify
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
# Create your views here.
from django.shortcuts import render, get_object_or_404, redirect

def get_user_phone_number(user, form_data=None, pending_submission=None):
    """
    Helper function to extract phone number from various sources.
    Priority: form_data > pending_submission > Student record > default
    """
    import logging
    logger = logging.getLogger(__name__)
    
    user_contact = ''
    phone_keywords = ['phone', 'mobile', 'contact', 'phone_number', 'mobile_number', 'contact_number', 'tel', 'telephone']
    
    # Check form data first
    if form_data:
        for key, value in form_data.items():
            if any(keyword in key.lower() for keyword in phone_keywords) and value and value.strip():
                user_contact = value.strip()
                logger.info(f"Found phone number in form data: {key} = {user_contact}")
                break
    
    # If not found in form_data, check pending_submission.data
    if not user_contact and pending_submission:
        for key, value in pending_submission.data.items():
            if any(keyword in key.lower() for keyword in phone_keywords) and value and value.strip():
                user_contact = value.strip()
                logger.info(f"Found phone number in pending submission: {key} = {user_contact}")
                break
    
    # If no phone found in form data, try to find a Student record
    if not user_contact:
        try:
            # Try to find student by email match (using personal_email_id field)
            student = Student.objects.filter(personal_email_id=user.email).first()
            if student and student.mobile_number and student.mobile_number != '0000000000':
                user_contact = student.mobile_number
                logger.info(f"Found phone number in Student record (mobile_number): {user_contact}")
            elif student and student.phone_number and student.phone_number != '0000000000':
                user_contact = student.phone_number
                logger.info(f"Found phone number in Student record (phone_number): {user_contact}")
            elif student and student.phone_number2 and student.phone_number2 != '1000000000':
                user_contact = student.phone_number2
                logger.info(f"Found phone number in Student record (phone_number2): {user_contact}")
        except Exception as e:
            logger.warning(f"Error looking up Student record: {e}")
    
    # Final fallback - use a default number if still empty
    if not user_contact:
        user_contact = '9999999999'  # Default fallback
        logger.warning(f"No phone number found for user {user.username}, using default: {user_contact}")
    else:
        logger.info(f"Using phone number for user {user.username}: {user_contact}")
    
    return user_contact
from django.http import JsonResponse
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from .models import *
from .forms import *
import re
from django.contrib.auth.models import User

def send_registration_notification(user, event, form_def):
    """Send email notification for new registration"""
    try:
        subject = f"New Registration - {event.name}"
        html_message = render_to_string('emails/registration_notification.html', {
            'user': user,
            'event': event,
            'form': form_def,
        })
        plain_message = strip_tags(html_message)
        
        # Send to all admin users
        from django.contrib.auth.models import User
        admin_emails = User.objects.filter(is_staff=True).values_list('email', flat=True)
        
        send_mail(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL,
            list(admin_emails),
            html_message=html_message,
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Error sending registration notification: {e}")

def send_payment_notification(user, event, form_def, amount):
    """Send email notification for successful payment"""
    try:
        subject = f"Payment Received - {event.name}"
        html_message = render_to_string('emails/payment_notification.html', {
            'user': user,
            'event': event,
            'form': form_def,
            'amount': amount,
        })
        plain_message = strip_tags(html_message)
        
        # Send to all admin users
        from django.contrib.auth.models import User
        admin_emails = User.objects.filter(is_staff=True).values_list('email', flat=True)
        
        send_mail(
            subject,
            plain_message,
            settings.DEFAULT_FROM_EMAIL,
            list(admin_emails),
            html_message=html_message,
            fail_silently=True,
        )
    except Exception as e:
        logger.error(f"Error sending payment notification: {e}")

@login_required
@user_passes_test(is_admin)
def test_email(request):
    """Test email functionality"""
    try:
        from django.contrib.auth.models import User
        admin_emails = User.objects.filter(is_staff=True).values_list('email', flat=True)
        
        if admin_emails:
            send_mail(
                'Test Email - Alumni Event Portal',
                'This is a test email to verify email configuration.',
                settings.DEFAULT_FROM_EMAIL,
                list(admin_emails),
                fail_silently=False,
            )
            messages.success(request, f"✅ Test email sent successfully to {list(admin_emails)}")
        else:
            messages.warning(request, "⚠️ No admin users found to send test email")
            
    except Exception as e:
        logger.error(f"Error sending test email: {e}")
        messages.error(request, f"❌ Error sending test email: {str(e)}")
    
    return redirect('events_dashboard')
from django.contrib.auth.decorators import user_passes_test
import warnings
import razorpay
from django.conf import settings
import os
from os import path 
from django.conf import settings
from django.shortcuts import render, redirect
from django.http import HttpResponse
from .forms import StudentUploadForm
from .tasks import import_students_from_excel
import logging
from django.shortcuts import render
logger = logging.getLogger(__name__)

warnings.filterwarnings("ignore", category=UserWarning, module="razorpay")

def signup_view(request):
  try:
    messages.info(request, "Please Register for event  to continue")
    return redirect('event_overview')
    if request.method == 'POST':
        form = CustomSignupForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data['first_name']
            user.last_name = form.cleaned_data['last_name']
            user.email = form.cleaned_data['email']
            user.save()
            try:
                group, _ = Group.objects.get_or_create(name='User')
                user.groups.add(group)
            except Exception as group_err:
                logger.warning("Unable to add user to 'User' group: %s", group_err, exc_info=True)
            login(request, user)
            return redirect('login')  # redirect to events page
    else:
        form = CustomSignupForm()
    return render(request, 'accounts/signup.html', {'form': form})
  except Exception as e:
    logger.info(f"line no 53: {e}")
    messages.error(request, "An error occurred during signup. Please try again.")
    return render(request, 'errors/error.html',)


# Login view
def login_view(request):
 try:
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            
            login(request, user)
            
            if user.groups.filter(name='Admin').exists():
                return redirect('admin_dashboard')
             # redirect after login
            return redirect('event_overview')
        else:
            messages.info(request, " Log is not successful .Please Register for event  to continue")
    else:
        messages.info(request, "Please Register for event  to continue")
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})
 except Exception as e:
     logger.info(f"line 293: {e}")
     logger.error(f"Error in login_view: {e}", exc_info=True)
     messages.error(request, "An error occurred during login. Please try again.")
     return render(request, 'errors/error.html',)

def user_login(request,event_id):
 try:
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            
            login(request, user)
            
            if user.groups.filter(name='Admin').exists():
                return redirect('admin_dashboard')
             # redirect after login
            return redirect('register_event', event_id=event_id)
    else:
        form = AuthenticationForm()
    return render(request, 'accounts/login.html', {'form': form})
 except Exception as e:
     logger.info(f"line 293: {str(e)}")
     logger.error(f"Error in login_view: {e}", exc_info=True)
     messages.error(request, "An error occurred during login. Please try again.")
     return render(request, 'errors/error.html',)

# Logout view
def logout_view(request):
    logout(request)
    return redirect('event_overview')

# ---------- Event Views ----------
@login_required
@user_passes_test(is_admin)
def admin_dashboard(request):
    """Enhanced admin dashboard with event management overview"""
    try:
        print("entered event management")
        # Get statistics
        total_events = Event.objects.count()
        active_events = Event.objects.filter(is_active=True).count()
        total_registrations = EventRegistration.objects.count()
        total_forms = FormDefinition.objects.count()
        total_submissions = FormSubmission.objects.count()
        total_payments = Payment.objects.count()
        total_testimonials = Testimonial.objects.count()
        
        # Recent events
        recent_events = Event.objects.order_by('-created_at')[:5]
        
        # Events with most registrations
        popular_events = Event.objects.annotate(
            reg_count=Count('registrations')
        ).order_by('-reg_count')[:5]
        
        # Recent registrations
        recent_registrations = EventRegistration.objects.select_related('user', 'event').order_by('-created_at')[:10]
        
        # Recent form submissions
        recent_submissions = FormSubmission.objects.select_related('form', 'submitted_by').order_by('-created_at')[:10]
        
        # Payment statistics
        successful_payments = Order.objects.filter(status='ACCEPT').count()
        pending_payments = Payment.objects.filter(status='pending').count()
        failed_payments = Payment.objects.filter(status='failed').count()
        
        # Kumaraguru institution breakdown
        try:
            # Use Student.KUMARAGURU_CHOICES to preserve ordering and labels
            total_students = Student.objects.count()
            kumaraguru_stats = []
            for choice, label in Student.KUMARAGURU_CHOICES:
                cnt = Student.objects.filter(kumaraguru_institution_name=choice).count()
                kumaraguru_stats.append({'key': choice, 'label': label, 'count': cnt})

            unknown_count = Student.objects.filter(
                Q(kumaraguru_institution_name__isnull=True) | Q(kumaraguru_institution_name__exact='')
            ).count()
        except Exception:
            # If Student model / choices are not available for any reason, fall back safely
            total_students = 0
            kumaraguru_stats = []
            unknown_count = 0
        
        context = {
            'total_events': total_events,
            'active_events': active_events,
            'total_registrations': total_registrations,
            'total_forms': total_forms,
            'total_submissions': total_submissions,
            'total_payments': total_payments,
            'recent_events': recent_events,
            'popular_events': popular_events,
            'recent_registrations': recent_registrations,
            'recent_submissions': recent_submissions,
            'successful_payments': successful_payments,
            'pending_payments': pending_payments,
            'failed_payments': failed_payments,
            'total_students': total_students,
            'kumaraguru_stats': kumaraguru_stats,
            'unknown_kumaraguru_count': unknown_count,
            'total_testimonials': total_testimonials,
        }
        
        return render(request, 'admin/dashboard.html', context)
        
    except Exception as e:
        logger.error(f"Error in admin_dashboard: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading the dashboard. Please try again.")
        return render(request, 'errors/error.html')

@login_required
@user_passes_test(is_admin)
def events_dashboard(request):
    """Main events dashboard with comprehensive overview"""
    try:
        # Get all events with related data
        events = Event.objects.all().prefetch_related(
            'registrations',
            'form_definitions',
            'form_definitions__submissions'
        ).order_by('-created_at')
        
        # Calculate overall stats
        total_events = events.count()
        active_events = events.filter(status='published').count()
        total_registrations = sum(event.registrations.count() for event in events)
        
        # Calculate total revenue from payments
        total_revenue = 0
        for event in events:
            for form_def in event.form_definitions.all():
                for submission in form_def.submissions.all():
                    if hasattr(submission, 'payment') and submission.payment.status == 'success':
                        total_revenue += float(submission.payment.amount)
        
        # Get events by status
        events_by_status = {}
        for status, _ in Event.STATUS_CHOICES:
            events_by_status[status] = events.filter(status=status)
        
        context = {
            'events': events,
            'total_events': total_events,
            'active_events': active_events,
            'total_registrations': total_registrations,
            'total_revenue': total_revenue,
            'events_by_status': events_by_status,
            'status_choices': Event.STATUS_CHOICES,
        }
        return render(request, 'events/events_dashboard_simple.html', context)
    except Exception as e:
        logger.error(f"Error in events_dashboard: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading the dashboard. Please try again.")
        return render(request, 'errors/error.html')

@login_required
@user_passes_test(is_admin)
def event_list(request):
    try:
        ordered_agendas_queryset = AgendaItem.objects.order_by('order')
        events = Event.objects.all().prefetch_related(
            Prefetch('agenda_items', queryset=ordered_agendas_queryset),
            'beverages',
            'form_definitions__submissions',  # prefetch submissions
        )

        # Prepare a list of events with all related data
        event_data = []

        for event in events:
            forms_data = []
            for form in event.form_definitions.all():
                # Get submissions for current user
                submissions = form.submissions.filter(submitted_by=request.user)
                submitted = submissions.exists()
                paid = submissions.filter(payment__status='success').exists() if submitted else False

                forms_data.append({
                    'form': form,
                    'submitted': submitted,
                    'paid': paid,
                })

            event_data.append({
                'event': event,
                'forms_data': forms_data,
            })

        context = {
            'event_data': event_data,
            'now': timezone.now(),
        }

        return render(request, 'events/event_list.html', context)

    except Exception as e:
        logger.error(f"Error in event_list: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading events. Please try again.")
        return render(request, 'errors/error.html')

@login_required
@user_passes_test(is_admin)
def event_manage_dashboard(request, event_id):
    """Individual event management dashboard"""
    try:
        event = get_object_or_404(Event, id=event_id)
        
        # Get event statistics
        registrations_count = event.registrations.count()
        forms_count = event.form_definitions.count()
        submissions_count = sum(form.submissions.count() for form in event.form_definitions.all())
        
        # Calculate revenue
        total_revenue = 0
        for form_def in event.form_definitions.all():
            for submission in form_def.submissions.all():
                if hasattr(submission, 'payment') and submission.payment.status == 'success':
                    total_revenue += float(submission.payment.amount)
        
        # Get form-wise breakdown
        form_stats = []
        for form_def in event.form_definitions.all():
            form_submissions = form_def.submissions.count()
            form_revenue = 0
            for submission in form_def.submissions.all():
                if hasattr(submission, 'payment') and submission.payment.status == 'success':
                    form_revenue += float(submission.payment.amount)
            
            form_stats.append({
                'form': form_def,
                'submissions': form_submissions,
                'revenue': form_revenue,
                'payment_required': form_def.requires_payment,
            })
        
        context = {
            'event': event,
            'registrations_count': registrations_count,
            'forms_count': forms_count,
            'submissions_count': submissions_count,
            'total_revenue': total_revenue,
            'form_stats': form_stats,
            'status_choices': Event.STATUS_CHOICES,
        }
        return render(request, 'events/event_manage_dashboard.html', context)
    except Exception as e:
        logger.error(f"Error in event_manage_dashboard: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading the event dashboard. Please try again.")
        return render(request, 'errors/error.html')

@event_login_required
def event_detail(request, pk):
 try:
    event = get_object_or_404(Event, pk=pk)
    agenda_items = event.agenda_items.all()
    return render(request, 'events/event_detail.html', {'event': event, 'agenda_items': agenda_items})
 except Exception as e:
     logger.error(f"Error in event_detail: {e}", exc_info=True)
     messages.error(request, "An error occurred while loading event details. Please try again.")
     return render(request, 'errors/error.html',)
@login_required
@user_passes_test(is_admin)
def export_event_data(request, event_id, format):
    """Export event data in various formats"""
    try:
        event = get_object_or_404(Event, id=event_id)
        
        if format == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = f'attachment; filename="{event.name}_data.csv"'
            
            writer = csv.writer(response)
            writer.writerow(['Form Name', 'User', 'Email', 'Submission Date', 'Payment Status', 'Amount'])
            
            for form_def in event.form_definitions.all():
                for submission in form_def.submissions.all():
                    payment_status = 'Paid' if hasattr(submission, 'payment') and submission.payment.status == 'success' else 'Free'
                    amount = submission.payment.amount if hasattr(submission, 'payment') and submission.payment.status == 'success' else '0'
                    writer.writerow([
                        form_def.name,
                        submission.submitted_by.username,
                        submission.submitted_by.email,
                        submission.created_at.strftime('%Y-%m-%d %H:%M'),
                        payment_status,
                        amount
                    ])
            return response
            
        elif format == 'pdf':
            response = HttpResponse(content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{event.name}_data.pdf"'
            
            # Simple PDF generation (you might want to use reportlab for better formatting)
            buffer = BytesIO()
            p = canvas.Canvas(buffer)
            p.drawString(100, 750, f"Event: {event.name}")
            p.drawString(100, 730, f"Export Date: {timezone.now().strftime('%Y-%m-%d %H:%M')}")
            
            y = 700
            for form_def in event.form_definitions.all():
                p.drawString(100, y, f"Form: {form_def.name}")
                y -= 20
                for submission in form_def.submissions.all():
                    payment_status = 'Paid' if hasattr(submission, 'payment') and submission.payment.status == 'success' else 'Free'
                    p.drawString(120, y, f"{submission.submitted_by.username} - {payment_status}")
                    y -= 15
                    if y < 100:
                        p.showPage()
                        y = 750
            
            p.save()
            pdf = buffer.getvalue()
            buffer.close()
            response.write(pdf)
            return response
            
        elif format == 'excel':
            response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = f'attachment; filename="{event.name}_data.xlsx"'
            
            workbook = Workbook()
            worksheet = workbook.active
            worksheet.title = 'Event Data'
            
            # Headers
            headers = ['Form Name', 'User', 'Email', 'Submission Date', 'Payment Status', 'Amount']
            for col, header in enumerate(headers, 1):
                worksheet.cell(row=1, column=col, value=header)
            
            row = 2
            for form_def in event.form_definitions.all():
                for submission in form_def.submissions.all():
                    payment_status = 'Paid' if hasattr(submission, 'payment') and submission.payment.status == 'success' else 'Free'
                    amount = submission.payment.amount if hasattr(submission, 'payment') and submission.payment.status == 'success' else '0'
                    
                    worksheet.cell(row=row, column=1, value=form_def.name)
                    worksheet.cell(row=row, column=2, value=submission.submitted_by.username)
                    worksheet.cell(row=row, column=3, value=submission.submitted_by.email)
                    worksheet.cell(row=row, column=4, value=submission.created_at.strftime('%Y-%m-%d %H:%M'))
                    worksheet.cell(row=row, column=5, value=payment_status)
                    worksheet.cell(row=row, column=6, value=amount)
                    row += 1
            
            workbook.save(response)
            return response
            
        else:
            messages.error(request, "⚠️ Unsupported export format")
            return redirect('event_manage', event_id=event_id)
            
    except Exception as e:
        logger.error(f"Error in export_event_data: {e}", exc_info=True)
        messages.error(request, "An error occurred while exporting data. Please try again.")
        return redirect('event_manage', event_id=event_id)

@login_required
@user_passes_test(is_admin)
def event_analytics(request, event_id):
    """Event analytics dashboard"""
    try:
        event = get_object_or_404(Event, id=event_id)
        
        # Get detailed analytics
        form_analytics = []
        for form_def in event.form_definitions.all():
            submissions = form_def.submissions.all()
            paid_submissions = submissions.filter(payment__status='success')
            
            form_analytics.append({
                'form': form_def,
                'total_submissions': submissions.count(),
                'paid_submissions': paid_submissions.count(),
                'free_submissions': submissions.count() - paid_submissions.count(),
                'revenue': sum(float(sub.payment.amount) for sub in paid_submissions if hasattr(sub, 'payment')),
                'completion_rate': (submissions.count() / max(1, form_def.max_submissions_per_user * submissions.values('submitted_by').distinct().count())) * 100,
            })
        
        # Registration analytics
        registrations = event.registrations.all()
        registration_analytics = {
            'total': registrations.count(),
            'by_date': {},
        }
        
        # Group registrations by date
        for reg in registrations:
            date_str = reg.created_at.strftime('%Y-%m-%d')
            registration_analytics['by_date'][date_str] = registration_analytics['by_date'].get(date_str, 0) + 1
        
        context = {
            'event': event,
            'form_analytics': form_analytics,
            'registration_analytics': registration_analytics,
        }
        return render(request, 'events/event_analytics.html', context)
    except Exception as e:
        logger.error(f"Error in event_analytics: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading analytics. Please try again.")
        return render(request, 'errors/error.html')

@login_required
@user_passes_test(is_admin)
def change_event_status(request, event_id):
    """Change event status"""
    try:
        event = get_object_or_404(Event, id=event_id)
        if request.method == 'POST':
            new_status = request.POST.get('status')
            if new_status in [choice[0] for choice in Event.STATUS_CHOICES]:
                event.status = new_status
                event.save()
                messages.success(request, f"✅ Event status changed to {new_status.title()}")
            else:
                messages.error(request, "⚠️ Invalid status selected")
        return redirect('event_manage', event_id=event_id)
    except Exception as e:
        logger.error(f"Error in change_event_status: {e}", exc_info=True)
        messages.error(request, "An error occurred while changing event status. Please try again.")
        return redirect('event_manage', event_id=event_id)

@login_required
@user_passes_test(is_admin)
def event_create(request):
 try:
    if request.method == 'POST':
        form = EventForm(request.POST,request.FILES)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, "✅ Event created successfully!")
            return redirect('event_detail', pk=event.id)
        else:
            logger.info(f"form.errors.as_json(): {form.errors.as_json()}")
            
            messages.error(request, "⚠️ Please correct the errors below.")
    else:
        form = EventForm()
    return render(request, 'events/event_form.html', {'form': form})
 except Exception as e:
     logger.error(f"Error in event_create: {e}", exc_info=True)
     messages.error(request, "An error occurred while creating the event. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def event_update(request, pk):
 try:
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        form = EventForm(request.POST, instance=event)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Event updated successfully!")
            return redirect('event_detail', pk=event.pk)
    else:
        form = EventForm(instance=event)
    return render(request, 'events/event_form.html', {'form': form})
 except Exception as e:
     logger.error(f"Error in event_update: {e}", exc_info=True)
     messages.error(request, "An error occurred while updating the event. Please try again.")
     return render(request, 'errors/error.html',)
@login_required
@user_passes_test(is_admin)
def event_delete(request, pk):
 try:
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        event.delete()
        return redirect('event_list')
    return render(request, 'events/event_confirm_delete.html', {'event': event})
 except Exception as e:
     logger.error(f"Error in event_delete: {e}", exc_info=True)
     messages.error(request, "An error occurred while deleting the event. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def event_hide(request, pk):
    try:
        # We get the event regardless of its active status because an admin needs to see it
        event = get_object_or_404(Event, pk=pk)
        
        if request.method == 'POST':
            # --- THIS IS THE LOGIC CHANGE ---
            # Instead of event.delete(), we set the flag to False
            event.is_active = False
            event.save()
            
            messages.success(request, f"The event '{event.name}' has been successfully hidden.")
            return redirect('admin_dashboard') # Or redirect to an admin dashboard
            
        # Rename your template for clarity
        return render(request, 'events/event_confirm_hide.html', {'event': event})

    except Exception as e:
        logger.error(f"Error in event_hide: {e}", exc_info=True)
        messages.error(request, "An error occurred while hiding the event. Please try again.")
        return render(request, 'errors/error.html')
@login_required
@user_passes_test(is_admin)
def event_reactivate(request, pk):
    try:
        event = get_object_or_404(Event, pk=pk)
        if request.method == 'POST':
            event.is_active = True
            event.save()
            messages.success(request, f"The event '{event.name}' has been successfully reactivated.")
            return redirect('admin_dashboard') # e.g., 'event_list_admin'

        # It renders the SAME template as event_hide
        return render(request, 'events/confirm_event_status.html', {'event': event})

    except Exception as e:
        logger.error(f"Error in event_reactivate: {e}", exc_info=True)
        messages.error(request, "An error occurred while reactivating the event. Please try again.")
        return render(request, 'errors/error.html')
@login_required
@user_passes_test(is_admin)
def agenda_create(request, event_pk):
 try:
    event = get_object_or_404(Event, pk=event_pk)
     
    if request.method == 'POST':
        form = AgendaItemForm(request.POST,event=event)
        logger.info(f"form in 55: {request.POST}")
        logger.info(f"form.is_valid(): {form.is_valid()}")
        if form.is_valid():
            agenda_item = form.save(commit=False)
            agenda_item.event = event
            agenda_item.save()
            messages.success(request, "✅ Agenda created successfully!")

            logger.info(f"form in 60: {request.POST}")
            logger.info(f"Saved agenda item: {agenda_item.pk}, {agenda_item.title}, {agenda_item.event}")
            return redirect('event_detail', pk=event.pk)
    else:
        form = AgendaItemForm()
    return render(request, 'events/agenda_form.html', {'form': form, 'event': event})
 except Exception as e:
     logger.error(f"Error in agenda_create: {e}", exc_info=True)
     messages.error(request, "An error occurred while creating the agenda item. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def agenda_update(request, pk):
 try:
    agenda_item = get_object_or_404(AgendaItem, pk=pk)
    if request.method == 'POST':
        form = AgendaItemForm(request.POST, instance=agenda_item)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Agenda updated  successfully!")
            return redirect('event_detail', pk=agenda_item.event.pk)
    else:
        form = AgendaItemForm(instance=agenda_item)
    return render(request, 'events/agenda_form.html', {'form': form, 'event': agenda_item.event})
 except Exception as e:
     logger.error(f"Error in agenda_update: {e}", exc_info=True)
     messages.error(request, "An error occurred while updating the agenda item. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def agenda_delete(request, pk):
 try:
    agenda_item = get_object_or_404(AgendaItem, pk=pk)
    event_pk = agenda_item.event.pk
    if request.method == 'POST':
        agenda_item.delete()
        return redirect('event_detail', pk=event_pk)
    return render(request, 'events/agenda_confirm_delete.html', {'agenda_item': agenda_item})
 except Exception as e:
     logger.error(f"Error in agenda_delete: {e}", exc_info=True)
     messages.error(request, "An error occurred while deleting the agenda item. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def beverage_create(request, event_pk):
 try:
    event = get_object_or_404(Event, pk=event_pk)
    if request.method == 'POST':
        form = BeverageForm(request.POST)
        if form.is_valid():
            beverage = form.save(commit=False)
            beverage.event = event
            beverage.save()
            messages.success(request, "✅ Beverage added successfully!")
            return redirect('event_detail', pk=event.pk)
    else:
        form = BeverageForm()
    return render(request, 'events/beverage_form.html', {'form': form, 'event': event})
 except Exception as e:
     logger.error(f"Error in beverage_create: {e}", exc_info=True)
     messages.error(request, "An error occurred while creating the beverage. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def beverage_update(request, pk):
 try:
    beverage = get_object_or_404(Beverage, pk=pk)
    if request.method == 'POST':
        form = BeverageForm(request.POST, instance=beverage)
        if form.is_valid():
            form.save()
            messages.success(request, "✅ Beverage updated successfully!")
            return redirect('event_detail', pk=beverage.event.pk)
    else:
        form = BeverageForm(instance=beverage)
    return render(request, 'events/beverage_form.html', {'form': form, 'event': beverage.event})
 except Exception as e:
     logger.error(f"Error in beverage_update: {e}", exc_info=True)
     messages.error(request, "An error occurred while updating the beverage. Please try again.")
     return render(request, 'errors/error.html',)

@user_passes_test(is_admin)
def beverage_delete(request, pk):
 try:
    beverage = get_object_or_404(Beverage, pk=pk)
    event_pk = beverage.event.pk
    if request.method == 'POST':
        beverage.delete()
        return redirect('event_detail', pk=event_pk)
    return render(request, 'events/beverage_confirm_delete.html', {'beverage': beverage})
 except Exception as e:
     logger.error(f"Error in beverage_delete: {e}", exc_info=True)
     messages.error(request, "An error occurred while deleting the beverage. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def create_form(request, event_id=None):
 try:
    if request.method == "POST":
        form = FormDefinitionForm(request.POST)
        if form.is_valid():
            form_def = form.save()
            return redirect("add_field", form_id=form_def.id)
    else:
        # Pre-select the event if event_id is provided
        initial_data = {}
        if event_id:
            try:
                event = Event.objects.get(id=event_id)
                initial_data['event_name'] = event.id
            except Event.DoesNotExist:
                pass
        form = FormDefinitionForm(initial=initial_data)
    return render(request, "forms/create_form.html", {"form": form})
 except Exception as e:
     logger.error(f"Error in create_form: {e}", exc_info=True)
     messages.error(request, "An error occurred while creating the form. Please try again.")
     return render(request, 'errors/error.html',)

# Create already exists (your create_form)
@login_required
@user_passes_test(is_admin)
def update_form(request, pk):
 try:
    form_def = get_object_or_404(FormDefinition, pk=pk)
    if request.method == "POST":
        form = FormDefinitionForm(request.POST, instance=form_def)
        if form.is_valid():
            form.save()
            return redirect("event_list")  # redirect to listing page
    else:
        form = FormDefinitionForm(instance=form_def)
    return render(request, "forms/update_form.html", {"form": form, "form_def": form_def})
 except Exception as e:
     logger.error(f"Error in update_form: {e}", exc_info=True)
     messages.error(request, "An error occurred while updating the form. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def delete_form(request, pk):
 try:
    form_def = get_object_or_404(FormDefinition, pk=pk)
    if request.method == "POST":
        form_def.delete()
        return redirect("event_list")
    return render(request, "forms/delete_form.html", {"form_def": form_def})
 except Exception as e:
     logger.error(f"Error in delete_form: {e}", exc_info=True)
     messages.error(request, "An error occurred while deleting the form. Please try again.")
     return render(request, 'errors/error.html',)




# --- Admin: Add fields to a Form ---
@login_required
@user_passes_test(is_admin)
def add_field(request, form_id):
 try:
    form_def = get_object_or_404(FormDefinition, id=form_id)
    if request.method == "POST":
        field_form = DynamicFieldForm(request.POST)
        if field_form.is_valid():
            field = field_form.save(commit=False)
            field.form = form_def
            field.save()
            return redirect("add_field", form_id=form_def.id)
    else:
        field_form = DynamicFieldForm()
    return render(request, "forms/add_field.html", {"form_def": form_def, "field_form": field_form})
 except Exception as e:
     logger.error(f"Error in add_field: {e}", exc_info=True)
     messages.error(request, "An error occurred while adding the field. Please try again.")
     return render(request, 'errors/error.html',)

# --- User: Fill the form ---
@login_required
def fill_form(request, form_id):
  try:
    logger.info("entered_fill form")
    form_def = get_object_or_404(FormDefinition, id=form_id)
    event_id = form_def.event_name.id
    logger.info(f"line no 415: event_id is {event_id}")

    DynamicFormClass = generate_dynamic_form(form_def)
    # Count completed submissions (these always consume the user's allowed tries)
    completed_count = FormSubmission.objects.filter(
        form=form_def, submitted_by=request.user
    ).count()

    # Count any pending (unpaid) submissions
    try:
        pending_count = PendingFormSubmission.objects.filter(
            form=form_def, submitted_by=request.user, expires_at__gt=timezone.now()
        ).count()
    except Exception:
        pending_count = 0

    # Only completed (actual) submissions consume the user's allowed tries.
    # pending/failed payments should not reduce the submission count.
    effective_count = completed_count

    remaining_submissions = max(0, form_def.max_submissions_per_user - effective_count)
    
    # Check if user has already successfully paid for this form
    has_successful_payment = FormSubmission.objects.filter(
        form=form_def, 
        submitted_by=request.user, 
        payment__status='success'
    ).exists()
    
    logger.info(
        f"fill_form: completed={completed_count}, pending={pending_count}, effective={effective_count}, remaining={remaining_submissions}, has_successful_payment={has_successful_payment}"
    )
    
    
    
 

    if request.method == "POST":
        form = DynamicFormClass(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                payment_amount = form_def.payment_amount or 0
                
                # Ensure minimum payment amount for Razorpay (₹1.00)
                if payment_amount > 0 and payment_amount < 1.00:
                    error_message = f"Payment amount (₹{payment_amount}) is below the minimum required amount of ₹1.00. Please contact the administrator to update the form payment amount."
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': False,
                            'error': error_message
                        })
                    messages.error(request, f"⚠️ {error_message}")
                    return redirect("fill_form", form_id=form_def.id)
                if payment_amount == 0:
                    for value in form.data.values():
                        if isinstance(value, str) and "Rs." in value:
                            try:
                                payment_amount = int(value.split("Rs.")[-1].strip())
                            except ValueError:
                                pass

                if form_def.requires_payment:
                    # Re-check counts to avoid races: recompute completed only. Pending
                    # submissions do not consume the user's allowed tries.
                    completed_count = FormSubmission.objects.filter(
                        form=form_def, submitted_by=request.user
                    ).count()

                    # Check if user has already successfully paid for this form
                    has_successful_payment = FormSubmission.objects.filter(
                        form=form_def, 
                        submitted_by=request.user, 
                        payment__status='success'
                    ).exists()

                    # If user has already successfully paid, prevent new submissions
                    if has_successful_payment:
                        err_msg = (
                            "You have already successfully paid for this form. "
                            "Please view your submission or contact support if you need to make changes."
                        )
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                            return JsonResponse({'success': False, 'error': err_msg})
                        messages.error(request, err_msg)
                        return redirect('fill_form', form_id=form_def.id)

                    # If completed_count already reached max, block new submissions
                    if completed_count >= form_def.max_submissions_per_user:
                        err_msg = (
                            "You have alraedy submitted this form. "
                            "Please complete or cancel pending payments before submitting more."
                        )
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                            return JsonResponse({'success': False, 'error': err_msg})
                        messages.error(request, err_msg)
                        return redirect('fill_form', form_id=form_def.id)

                    # Create pending submission instead of actual submission
                    from datetime import timedelta
                    pending_submission = PendingFormSubmission.objects.create(
                        form=form_def,
                        data=form.data,
                        submitted_by=request.user,
                        expires_at=timezone.now() + timedelta(hours=24)
                    )
                    
                    # Store file uploads temporarily (we'll move them after payment success)
                    temp_files = []
                    for field_def in form_def.fields.all():
                        field_key = f"field_{field_def.id}"
                        value = form.cleaned_data.get(field_key)
                        if field_def.field_type.lower() == "file" and value:
                            temp_files.append((field_def, value))
                    try:
                        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
                        razorpay_order = client.order.create(
                            {"amount": int(payment_amount * 100), "currency": "INR", "payment_capture": "1"}
                        )
                    except Exception as e:
                        logger.error(f"Razorpay API error: {str(e)}")
                        
                        # Provide specific error messages based on the error type
                        error_message = "Payment service is temporarily unavailable. Please try again in a few moments."
                        if "Order amount less than minimum amount allowed" in str(e):
                            error_message = f"Payment amount (₹{payment_amount}) is below the minimum required amount of ₹1.00. Please contact the administrator."
                        elif "Authentication failed" in str(e):
                            error_message = "Payment service authentication failed. Please contact the administrator."
                        elif "Invalid amount" in str(e):
                            error_message = f"Invalid payment amount (₹{payment_amount}). Please contact the administrator."
                        
                        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                            return JsonResponse({
                                'success': False,
                                'error': error_message
                            })
                        messages.error(request, f"⚠️ {error_message}")
                        return redirect("fill_form", form_id=form_def.id)

                    # Create Order first
                    order = Order.objects.create(
                        user_name=request.user,
                        amount=payment_amount,
                        provider_order_id=razorpay_order["id"],
                        status="PENDING"
                    )

                    # Create Payment with order relationship
                    payment = Payment.objects.create(
                        user=request.user,
                        
                        pending_submission=pending_submission,
                        order=order,  # Link payment to order
                        amount=payment_amount,
                        status="pending"
                    )

                    callback_url = request.build_absolute_uri(reverse("razorpay_callback"))
                    
                    # Extract user data from form submission
                    user_name = request.user.get_full_name() or request.user.username
                    user_email = request.user.email
                    
                    # Get phone number using the helper function
                    user_contact = get_user_phone_number(request.user, form.data, pending_submission)
                    
                    # Get form data for description
                    form_data_summary = []
                    for key, value in pending_submission.data.items():
                        if value:  # Only include non-empty values
                            form_data_summary.append(f"{key}: {value}")
                    
                    # Create payment display name with Kumaraguru Institutions
                    event_name = form_def.event_name.name if form_def.event_name else form_def.name
                    payment_name = f"{event_name} - Kumaraguru Institutions"
                    description = f"Payment for {form_def.name} - {', '.join(form_data_summary[:3])}"  # Limit to first 3 fields
                    
                    # Check if this is an AJAX request
                    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                        return JsonResponse({
                            'success': True,
                            'razorpay_key': settings.RAZORPAY_KEY_ID,
                            'amount_paise': int(payment_amount * 100),
                            'order_id': order.provider_order_id,
                            'callback_url': callback_url,
                            'user_name': user_name,
                            'user_email': user_email,
                            'user_contact': user_contact,
                            'description': description,
                            'payment_name': payment_name
                        })
                    else:
                        # Fallback for non-AJAX requests (shouldn't happen with new flow)
                        return render(
                            request,
                            "events/callback.html",
                            {
                                "callback_url": callback_url,
                                "razorpay_key": settings.RAZORPAY_KEY_ID,
                                "amount": payment_amount,
                                "amount_paise": int(payment_amount * 100),
                                "order": order,
                                "user_name": user_name,
                                "user_email": user_email,
                                "user_contact": user_contact,
                                "description": description,
                                "payment_name": payment_name,
                                "form_def": form_def
                            },
                        )
                else:
                    # No payment required - create submission immediately
                    submission = FormSubmission.objects.create(
                        form=form_def,
                        data=form.data,
                        submitted_by=request.user
                    )

                    # Handle file uploads
                    for field_def in form_def.fields.all():
                        field_key = f"field_{field_def.id}"
                        value = form.cleaned_data.get(field_key)
                        if field_def.field_type.lower() == "file" and value:
                            SubmissionFile.objects.create(
                                user=request.user,
                                submission=submission,
                                field=field_def,
                                file=value
                            )

                    submission.save()
                    
                    # Send registration notification
                    send_registration_notification(request.user, form_def.event_name, form_def)
                    
                    messages.success(request, "✅ Submitted successfully!")
                    return redirect("event_detail", pk=event_id)
        else:
            logger.info("error")
            logger.debug("Form errors: %s", form.errors)
    else:
        form = DynamicFormClass()

    return render(
        request,
        "forms/fill_form.html",
        {
            "form_def": form_def,
            "form": form,
            "remaining_submissions": remaining_submissions,
            "event_id": event_id,
            "completed_count": completed_count,
            "pending_count": pending_count,
            "effective_count": effective_count,
            "max_submissions_per_user": form_def.max_submissions_per_user,
            "has_successful_payment": has_successful_payment,
        },
    )
  except Exception as e:
    logger.info(f"line 285: {e}")
    logger.error("Error in fill_form: %s", e, exc_info=True)
    messages.error(request, "An error occurred while filling the form. Please try again.")
    return render(request, 'errors/error.html')


@csrf_exempt
def callback(request):
    logger.info(f"request.POST: {request.POST}")
    def verify_signature(response_data):
        logger.info(f"line 292: {response_data}")
        logger.info(f"line 293: {request.user}")
        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        try:
            return client.utility.verify_payment_signature(response_data)
        except razorpay.errors.SignatureVerificationError:
            return False

    if "razorpay_signature" in request.POST:
        payment_id = request.POST.get("razorpay_payment_id", "")
        provider_order_id = request.POST.get("razorpay_order_id", "")
        signature_id = request.POST.get("razorpay_signature", "")
        order = Order.objects.get(provider_order_id=provider_order_id)
        logger.info(f"line 302: order.amount is {order.amount}")
        order.payment_id = payment_id
        order.signature_id = signature_id
        order.save()
        
        if verify_signature(request.POST):
            order.status = 'ACCEPT'
            order.save()
            context={
                'order':order,
                'payment_amount': order.amount
            }
            # Find the payment using the order relationship (more reliable)
            try:
                payment = Payment.objects.get(order=order, status="pending")
                logger.info(f"Found payment {payment.id} linked to order {order.id}")
            except Payment.DoesNotExist:
                # Fallback to the old method if order relationship is not set
                payment = Payment.objects.filter(user=order.user_name, amount=order.amount, status="pending").first()
                if not payment:
                    logger.error(f"No pending payment found for order {order.provider_order_id}")
                    return render(request, "events/failed.html")
                else:
                    logger.info(f"Found payment {payment.id} using fallback method for order {order.id}")
                    # Update the payment to link it to the order
                    payment.order = order
                    payment.save()
            
            payment.status = "success"
            print(payment,"lin ni 1253 from callback")
            payment.save()
            logger.info(f"Updated payment {payment.id} status to success for order {order.id}")
            
            # Create actual FormSubmission from pending submission
            if payment.pending_submission:
                pending_sub = payment.pending_submission
                actual_submission = FormSubmission.objects.create(
                    form=pending_sub.form,
                    data=pending_sub.data,
                    submitted_by=pending_sub.submitted_by
                )
                
                # Update payment to reference actual submission
                payment.user_registered_event = actual_submission
                payment.save()
                # If payment is linked to a completed submission
                
                
                # Send payment notification
                logger.info(f"Sending payment notification to {pending_sub.submitted_by} for event {pending_sub.form.event_name}")
                send_payment_notification(
                    pending_sub.submitted_by, 
                    pending_sub.form.event_name, 
                    pending_sub.form, 
                    payment.amount
                )
                
                # Clean up pending submission
                
            
            from events.tasks import send_payment_receipt_email
            send_payment_receipt_email.delay(payment.id, order.id)
            
            logger.info("SUCCESS")
            return render(request, "events/success.html",context)
        else:
            order.status = 'REJECT'
            order.save()
            payment = Payment.objects.get(user=order.user_name, amount=order.amount, status="pending")
            payment.status = "failed"
            payment.save()
            
            # On payment failure, expire the pending submission immediately so it
            # no longer reduces the user's remaining submission count. The data
            # is preserved (not deleted) for admins to inspect or for a retry UI,
            # but it will be treated as expired.
            if payment.pending_submission:
                try:
                    pending = payment.pending_submission
                    pending.expires_at = timezone.now()
                    pending.save()
                    logger.info("Expired pending submission due to payment failure for user %s, form %s", payment.user.username if payment.user else 'unknown', pending.form.id)
                except Exception:
                    logger.exception("Error while expiring pending submission on failure")

            logger.info("FAILURE: Signature verification failed.")
            return render(request, "events/failed.html", context={'order':order})
    else:
        try:
            payment_id = json.loads(request.POST.get("error[metadata]")).get("payment_id")
            provider_order_id = json.loads(request.POST.get("error[metadata]")).get("order_id")
        except (TypeError, json.JSONDecodeError, AttributeError) as e:
            logger.info(f"Error parsing error metadata: {e}")
            return render(request, "events/callback.html", context={"status": 'REJECT'})

        order = Order.objects.get(provider_order_id=provider_order_id)
        order.payment_id = payment_id
        order.status = 'REJECT'
        order.save()
        payment = Payment.objects.get(user=order.user_name, amount=order.amount, status="pending")
        payment.status = "failed"
        payment.save()
        
        # On payment error, expire the pending submission immediately so it
        # no longer reduces the user's remaining submission count.
        if payment.pending_submission:
            try:
                pending = payment.pending_submission
                pending.expires_at = timezone.now()
                pending.save()
                logger.info("Expired pending submission due to payment error for user %s, form %s", payment.user.username if payment.user else 'unknown', pending.form.id)
            except Exception:
                logger.exception("Error while expiring pending submission on payment error")

        logger.info("FAILURE: Error in payment process.")
        return render(request, "events/callback.html", context={"status": order.status})
    
    
    




# # --- Admin: View submissions ---
def form_submissions(request, form_id):
    form_def = get_object_or_404(FormDefinition, id=form_id)
    submissions = form_def.submissions.all()
    return render(request, "forms/form_submissions.html", {"form_def": form_def, "submissions": submissions})




def event_overview(request):
    try:
        # 1. Start with a base queryset for all events, ordered as you like.
        events_queryset = Event.objects.filter(is_active=True).order_by('-date')
        approved_testimonials = Testimonial.objects.filter(is_approved=True).order_by('-submitted_at')


        # 2. Get the search query from the URL. It's good practice to strip whitespace.
        search_query = request.GET.get('q', '').strip()
        
        # 3. If a search query exists, filter the *existing* queryset.
        if search_query:
            # This modifies the events_queryset to be a filtered list.
            # If there's no query, this block is skipped, and the queryset remains unfiltered.
            events_queryset = events_queryset.filter(name__icontains=search_query)

        # 4. Now, apply prefetching to the final queryset (which is either all events or the filtered ones).
        # This is more efficient as you're only prefetching for the events you'll actually display.
        ordered_agendas_queryset = AgendaItem.objects.order_by('order')
        final_events = events_queryset.prefetch_related(
            Prefetch('agenda_items', queryset=ordered_agendas_queryset),
            'beverages'
        )

        # 5. Build the context with the single, correct queryset.
        # It's also helpful to pass the search query back to the template.
        context = {
            'events': final_events,
            'now': timezone.now(),
            'search_query': search_query, # Useful for showing "Results for '...'" or pre-filling the search box
            'testimonials': approved_testimonials
        }
        
        return render(request, "events/event_overview.html", context)

    except Exception as e:
        # Your error handling is good.
        logger.error(f"Error in event_overview: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading the event overview. Please try again.")
        return render(request, 'errors/error.html')


def list_event_registertion(request, event_id):
    """
    This view lists event registrations and provides a CSV download option.
    """
    try:
        # 1. CHECK FOR THE CSV DOWNLOAD REQUEST FIRST
        # We check if the URL has a query parameter `?format=csv`
        if request.GET.get('format') == 'csv':
            
            # Fetch the data again, just for this block
            registrations = EventRegistration.objects.select_related("event", "user").filter(event_id=event_id)
            
            # It's good practice to get the event itself for the filename
            try:
                event = Event.objects.get(id=event_id)
                # Create a clean, safe filename from the event's name
                safe_filename = slugify(event.name)
            except Event.DoesNotExist:
                safe_filename = "event_registrations"

            # 2. CREATE THE HTTP RESPONSE OBJECT
            # Set the content type to 'text/csv' to tell the browser it's a CSV file.
            response = HttpResponse(content_type='text/csv')
            # Set the Content-Disposition header to 'attachment'. This is the key part
            # that tells the browser to trigger a download dialog.
            response['Content-Disposition'] = f'attachment; filename="{safe_filename}_registrations.csv"'

            # 3. CREATE A CSV WRITER
            # This writer object will write data to the response object.
            writer = csv.writer(response)

            # 4. WRITE THE HEADER ROW
            # Define the columns you want in your CSV file.
            writer.writerow(['Registration ID', 'Username', 'Email', 'Event Name', 'Registered At (UTC)'])

            # 5. WRITE THE DATA ROWS
            # Loop through the queryset and write one row for each registration.
            for reg in registrations:
                writer.writerow([
                    reg.id,
                    reg.user.username,
                    reg.user.email, # It's useful to include more data in exports
                    reg.event.name,
                    reg.created_at.strftime('%Y-%m-%d %H:%M:%S') # Format datetime for consistency
                ])
            
            # 6. RETURN THE RESPONSE
            # The response now contains the complete CSV file data.
            return response

        # --- IF NOT A CSV REQUEST, PROCEED AS NORMAL ---
        # This part of the code only runs if the `if` condition above was false.
        registrations = EventRegistration.objects.select_related("event", "user").filter(event_id=event_id)
        return render(request, "events/event_registeration_list.html", {"registrations": registrations})

    except Exception as e:
        logger.error(f"Error in list_event_registertion: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading the registrations. Please try again.")
        return render(request, 'errors/error.html',)





def  register_event(request, event_id):
    try:
        event = get_object_or_404(Event, id=event_id)

        # 1. Guard Clause: Registration is closed
        if event.registration_deadline and timezone.now() > event.registration_deadline:
            return render(request, 'events/registration_closed.html', {'event': event})

        # 2. Guard Clause: User is not logged in
        if not request.user.is_authenticated:
            post_login_redirect_url = reverse('register_event', kwargs={'event_id': event.id})
            google_login_url = reverse('social:begin', args=['google-oauth2'])
            params = urlencode({'next': post_login_redirect_url})
            google_login_url_with_next = f'{google_login_url}?{params}'
            
            context = {
                "event": event,
                "google_login_url": request.build_absolute_uri(google_login_url_with_next),
            }
            # This template should handle the login prompt
            return render(request, "events/registered_user.html", context)

        # --- From this point, the user is authenticated ---
        user = request.user

        # Find the student record associated with the logged-in user's email
        student = Student.objects.filter(personal_email_id=user.email).first()

        # Determine a display phone number to show in the registration UI.
        # Use the helper which checks form data, pending submissions, and Student record.
        try:
            phone_display = get_user_phone_number(user)
            # Prefer explicit student mobile fields if present
            if student:
                if getattr(student, 'mobile_number', None) and student.mobile_number not in ('0000000000', '', None):
                    phone_display = student.mobile_number
                elif getattr(student, 'phone_number', None) and student.phone_number not in ('0000000000', '', None):
                    phone_display = student.phone_number
                elif getattr(student, 'phone_number2', None) and student.phone_number2 not in ('1000000000', '', None):
                    phone_display = student.phone_number2
        except Exception:
            phone_display = ''

        # Determine if the user belongs to the temporary 'Others' group
        is_others_group = user.groups.filter(name='Others').exists()

        # If no student profile exists, allow the user to fill the StudentRegistrationForm
        # and mark the user as 'Others' while the details are verified by admin.
        if not student:
            if request.method == 'POST':
                registration_form = StudentRegistrationForm(request.POST)
                if registration_form.is_valid():
                    new_student = registration_form.save(commit=False)
                    # Ensure the student record is linked to the current authenticated email
                    # so we can identify who submitted it for verification.
                    try:
                        new_student.personal_email_id = user.email
                    except Exception:
                        # If the form/model doesn't have personal_email_id field, ignore quietly
                        pass
                    # If the registration form didn't provide a valid mobile_number, persist the detected phone
                    try:
                        if (not getattr(new_student, 'mobile_number', None)) or new_student.mobile_number in ('0000000000', '', None):
                            if phone_display:
                                new_student.mobile_number = phone_display
                    except Exception:
                        pass
                    new_student.save()

                    # Add user to 'Others' group so they are classified until admin verifies
                    others_group, _ = Group.objects.get_or_create(name='Others')
                    EventRegistration.objects.create(event=event, user=user)
                    if not user.groups.filter(name='Others').exists():
                        user.groups.add(others_group)

                    messages.info(request, "Your details have been submitted and will be verified by admin shortly.")
                    # After submission, Others users must wait for admin verification and cannot register yet.
                    return redirect('event_overview')
                else:
                    messages.error(request, "Please correct the errors in the registration form below.")
            else:
                # GET - show empty registration form so the user can fill their details
                try:
                    # Pre-fill mobile number into the form so the user can edit it if no student exists.
                    registration_form = StudentRegistrationForm(initial={'personal_email_id': user.email, 'mobile_number': phone_display})
                except Exception:
                    registration_form = StudentRegistrationForm()

            context = {
                'event': event,
                'student': None,
                'is_registered': False,
                'registration_form': registration_form,
                'phone_display': phone_display,
                'phone_editable': True,
                'others_restricted': is_others_group,
            }
            return render(request, "events/registered_user.html", context)

        # If a student record exists for the logged in user's email, ensure the user
        # is placed into the 'Alumni' group (so they get alumni permissions/role).
        else:
            alumni_group, _ = Group.objects.get_or_create(name='Alumni')
            if not user.groups.filter(name='Alumni').exists() and not user.groups.filter(name='Others').exists():
                user.groups.add(alumni_group)

        # Check if the user is already registered for this event
        is_registered = EventRegistration.objects.filter(event=event, user=user).exists()
        if is_registered:
            if is_others_group:
                # If the user is still in 'Others' group, they cannot be registered yet.
                messages.info(request, "Your account is pending admin verification; you cannot access event features until approved.")
                return redirect('event_overview')

        # --- FLOW 1: User is ALREADY REGISTERED for the event ---
        if is_registered:
            # Get all active forms for this event
            forms_sub = event.form_definitions.filter(is_active=True)
            
            # Get the count of submissions the user has made for each form
            user_submissions = FormSubmission.objects.filter(form__in=forms_sub, submitted_by=user)
            submission_counts = {
                item['form_id']: item['submission_count'] 
                for item in user_submissions.values('form_id').annotate(submission_count=Count('id'))
            }

            # Attach the submission count to each form object for easy access in the template
            for form_def in forms_sub:
                form_def.user_submission_count = submission_counts.get(form_def.id, 0)
            
            context = {
                'event': event,
                'forms_sub': forms_sub,
            }
            return render(request, 'events/already_registered.html', context)

        # --- FLOW 2: User is NOT YET REGISTERED. Show/Process the registration form ---
        if request.method == 'POST':
            print(request.POST,"Line no 1609")
            # Populate the form with submitted data and the existing student instance
            registration_form = StudentRegistrationForm(request.POST, instance=student)
            if registration_form.is_valid():
                student_instance = registration_form.save(commit=False)
                new_status = student_instance.current_status
                
                
                # --- DATA CLEANUP LOGIC ---
                # (This logic correctly clears fields that are not relevant to the new status)
                if new_status != 'private':
                    student_instance.organization = None
                if new_status != 'public':
                    student_instance.public_org_name = None
                if new_status not in ('private', 'public'):
                    student_instance.designation = None
                    student_instance.joining_date = None
                    student_instance.current_location = None
                if new_status != 'business':
                    student_instance.business_org_name = None
                    student_instance.business_designation = None
                    student_instance.business_type = None
                    student_instance.company_type = None
                    student_instance.business_location = None
                    student_instance.website = None
                if new_status != 'education':
                    student_instance.degree_program = None
                    student_instance.institution = None
                    student_instance.education_location = None
                if new_status != 'others':
                    student_instance.other_status_details = ""
                
                student_instance.save()

                # If the user is still in the 'Others' group, they are not allowed to register.
                # if user.groups.filter(name='Others').exists():
                #     messages.info(request, "Your profile has been updated. Your account is pending admin verification; you cannot register until approved.")
                #     return redirect('event_overview')

                # Create the official registration record for the event
                EventRegistration.objects.create(event=event, user=user)
                if is_others_group:
                    messages.info(request, "You have registered for the event. Your account is pending admin verification...")

                messages.success(request, f"✅ You have successfully registered for {event.name}!")

                # BEST PRACTICE: Redirect after a successful POST to prevent re-submission.
                # The user will be redirected back to this same view, where `is_registered` will now be True.
                return redirect('register_event', event_id=event.id)
            else:
                logger.warning(f"Registration form errors for user {user.email}: {registration_form.errors.as_json()}")
                messages.error(request, "⚠️ Please correct the errors in the registration form below.")
        
        else: # This is a GET request
            # Create a new, pre-filled form instance using the student's data
            registration_form = StudentRegistrationForm(instance=student)

        # Prepare context for the registration page (e.g., registered_user.html)
        context = {
            'event': event,
            'student': student,
            'is_registered': False,
            'registration_form': registration_form,
            # Provide phone display for readonly view when student exists
            'phone_display': phone_display,
            'phone_editable': False,
            'others_restricted': is_others_group,
        }
        return render(request, "events/registered_user.html", context)

    except Exception as e:
        logger.error(f"Error in register_event view for event {event_id}: {str(e)}", exc_info=True)
        return render(request, "errors/error.html", {"error": "An unexpected error occurred."})
@user_passes_test(is_user)
def already_registered_view(request):
    user = request.user
    # form_submission =
    
    # Pass any context if needed
    context = {}
    return render(request, 'events/already_registered.html', context)

@login_required
@user_passes_test(is_admin)
def event_list_view(request):
 try:
    events = Event.objects.all()
    
    return render(request, "events/events_admin_list.html", {"events": events})
 except Exception as e:
     logger.error(f"Error in event_list_view: {e}", exc_info=True)
     messages.error(request, "An error occurred while loading the event list. Please try again.")
     return render(request, 'errors/error.html',)

@login_required
@user_passes_test(is_admin)
def event_submissions_view(request, event_id):
    try:
        event = get_object_or_404(Event, id=event_id)
        registrations = EventRegistration.objects.filter(event=event).select_related("user")
        logger.info(f"registrations: {registrations}")

        user_data = []
        for reg in registrations:
            submissions = FormSubmission.objects.filter(
                form__event_name=event, submitted_by=reg.user
            ).prefetch_related("files", "files__field")
            logger.info(f"submissions: {submissions}")

            submission_details = []
            for sub in submissions:
                # Map field_xx -> DynamicField.label
                labeled_data = {}
                for key, value in sub.data.items():
                    if key.startswith("field_"):  
                        try:
                            field_id = key.split("_")[1]
                            field = DynamicField.objects.get(id=field_id, form=sub.form)
                            labeled_data[field.label] = value
                        except (IndexError, DynamicField.DoesNotExist):
                            labeled_data[key] = value
                    else:
                        labeled_data[key] = value

                submission_details.append({
                    "submitted_at": sub.created_at,
                    "data": labeled_data,   # now labels instead of field_45
                    "files": sub.files.all()
                })

            user_data.append({
                "user": reg.user,
                "submissions": submission_details
            })

        return render(request, "events/events_admin_submission_view.html", {
            "event": event,
            "user_data": user_data
        })
    except Exception as e:
        logger.info(f"line niiii: {e}")
        logger.error(f"Error in event_submissions_view: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading event submissions. Please try again.")
        return render(request, 'errors/error.html')


@login_required
@user_passes_test(is_admin)

def event_payments_view(request, event_id):
 try:
    event = get_object_or_404(Event, id=event_id)

    # Get all payments related to this event
    payments = Payment.objects.filter(
    user_registered_event__form__event_name=event
).select_related("user", "order", "user_registered_event")
    print("Event name:", event.name)
    print("Payments count:", payments.count())
    for p in payments:
        print("Payment:", p, "Submission:", p.user_registered_event)


    context = {
        "event": event,
        "payments": payments
    }
    return render(request, "accounts/event_payment_view.html", context)
 except Exception as e:
    logger.error(f"Error in event_payments_view: {e}", exc_info=True)
    messages.error(request, "An error occurred while loading event payments. Please try again.")
    return render(request, 'errors/error.html',)




def upload_students(request):
    if request.method == "POST":
        form = StudentUploadForm(request.POST, request.FILES)
        if form.is_valid():
            excel_file = form.cleaned_data["file"]

            # Save to MEDIA folder
            upload_dir = os.path.join(settings.MEDIA_ROOT, "uploads")
            os.makedirs(upload_dir, exist_ok=True)
            file_path = os.path.join(upload_dir, excel_file.name)

            with open(file_path, "wb+") as f:
                for chunk in excel_file.chunks():
                    f.write(chunk)

            # Run Celery task
            import_students_from_excel.delay(file_path)

            return HttpResponse("✅ Import started! Check Celery worker logs.")
    else:
        form = StudentUploadForm()

    return render(request, "students/upload_student.html", {"form": form})





class StudentListView(ListView):
    model = Student
    template_name = 'students/student_list.html'
    context_object_name = 'students'
    paginate_by = 50

    def get_queryset(self):
        """
        Override the default queryset to filter based on a search query.
        """
        queryset = super().get_queryset().order_by('f_name', 'lname')
        query = self.request.GET.get('q') # Get the search query from the URL parameter 'q'

        if query:
            # Filter the queryset to find students where the first name OR last name
            # contains the search query. icontains is case-insensitive.
            queryset = queryset.filter(
                Q(f_name__icontains=query) | Q(lname__icontains=query)
            )
        return queryset

    def get_context_data(self, **kwargs):
        """
        Pass the search query back to the template for display.
        """
        context = super().get_context_data(**kwargs)
        # Pass the search query back to the template
        context['search_query'] = self.request.GET.get('q', '')
        return context

# CREATE VIEW
class StudentCreateView(CreateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('student_list')

# UPDATE VIEW
class StudentUpdateView(UpdateView):
    model = Student
    form_class = StudentForm
    template_name = 'students/student_form.html'
    success_url = reverse_lazy('student_list')

# DELETE VIEW
class StudentDeleteView(DeleteView):
    model = Student
    template_name = 'students/student_delete_confirm.html'
    success_url = reverse_lazy('student_list')

# COMPREHENSIVE USER MANAGEMENT VIEW
@login_required
@user_passes_test(is_admin)
def user_management_dashboard(request):
    """
    Comprehensive user management page with list, edit, bulk import, and change tracking
    """
    try:
        # Handle download requests
        download_format = request.GET.get('download')
        if download_format in ['csv', 'excel']:
            return download_students_data(request, download_format)
        
        # Get search query
        search_query = request.GET.get('q', '')
        
        # Get students with search filter
        students = Student.objects.all().order_by('f_name', 'lname')
        if search_query:
            students = students.filter(
                Q(f_name__icontains=search_query) | 
                Q(lname__icontains=search_query) |
                Q(student_name__icontains=search_query) |
                Q(personal_email_id__icontains=search_query) |
                Q(official_email_id__icontains=search_query) |
                Q(email_id__icontains=search_query) |
                Q(mobile_number__icontains=search_query) |
                Q(phone_number__icontains=search_query) |
                Q(phone_number2__icontains=search_query) |
                Q(roll_no__icontains=search_query) |
                Q(university_register_number__icontains=search_query) |
                Q(batch__icontains=search_query) |
                Q(department__icontains=search_query) |
                Q(current_company__icontains=search_query) |
                Q(organization__icontains=search_query) |
                Q(business_org_name__icontains=search_query) |
                Q(institution__icontains=search_query) |
                Q(father_name__icontains=search_query) |
                Q(mother_name__icontains=search_query)
            )
        
        # Pagination
        from django.core.paginator import Paginator
        paginator = Paginator(students, 25)  # 25 students per page
        page_number = request.GET.get('page')
        page_obj = paginator.get_page(page_number)
        
        # Handle AJAX save requests
        if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            try:
                # Debug log incoming AJAX payload to help diagnose save issues
               
                student_id = request.POST.get('student_id')
                if not student_id:
                    return JsonResponse({'success': False, 'error': 'Student ID is required'})
                
                student = get_object_or_404(Student, id=student_id)
                
                # Update student fields
                # Basic Info
                student.is_alumni = request.POST.get('is_alumni', 'false') == 'true'
                student.university_register_number = request.POST.get('university_register_number', student.university_register_number)
                student.roll_no = request.POST.get('roll_no', student.roll_no)
                student.f_name = request.POST.get('f_name', student.f_name)
                student.lname = request.POST.get('lname', student.lname)
                student.student_name = request.POST.get('student_name', student.student_name)
                student.gender = request.POST.get('gender', student.gender)
                student.date_of_birth = request.POST.get('date_of_birth', student.date_of_birth)
                student.state = request.POST.get('state', student.state)
                
                # Contact Info
                student.mobile_number = request.POST.get('mobile_number', student.mobile_number)
                student.phone_number = request.POST.get('phone_number', student.phone_number)
                student.phone_number2 = request.POST.get('phone_number2', student.phone_number2)
                student.email_id = request.POST.get('email_id', student.email_id)
                student.personal_email_id = request.POST.get('personal_email_id', student.personal_email_id)
                student.official_email_id = request.POST.get('official_email_id', student.official_email_id)
                student.linkedin_link = request.POST.get('linkedin_link', student.linkedin_link)
                
                # Academic Info
                student.batch = request.POST.get('batch', student.batch)
                student.department = request.POST.get('department', student.department)
                # Kumaraguru institution
                student.kumaraguru_institution_name = request.POST.get('kumaraguru_institution_name', student.kumaraguru_institution_name)
                
                # Current Status
                student.current_status = request.POST.get('current_status', student.current_status)
                student.current_location = request.POST.get('current_location', student.current_location)
                student.current_company = request.POST.get('current_company', student.current_company)
                student.designation = request.POST.get('designation', student.designation)
                student.position = request.POST.get('position', student.position)
                student.job_domain = request.POST.get('job_domain', student.job_domain)
                
                # Private Organization
                student.organization = request.POST.get('organization', student.organization)
                student.joining_date = request.POST.get('joining_date', student.joining_date)
                
                # Business
                student.business_type = request.POST.get('business_type', student.business_type)
                student.company_type = request.POST.get('company_type', student.company_type)
                student.business_org_name = request.POST.get('business_org_name', student.business_org_name)
                student.business_designation = request.POST.get('business_designation', student.business_designation)
                student.business_location = request.POST.get('business_location', student.business_location)
                student.website = request.POST.get('website', student.website)
                
                # Education
                student.degree_program = request.POST.get('degree_program', student.degree_program)
                student.institution = request.POST.get('institution', student.institution)
                student.education_location = request.POST.get('education_location', student.education_location)
                
                # Family Info
                student.father_name = request.POST.get('father_name', student.father_name)
                student.father_mobile_number = request.POST.get('father_mobile_number', student.father_mobile_number)
                student.father_occupation = request.POST.get('father_occupation', student.father_occupation)
                student.father_organization = request.POST.get('father_organization', student.father_organization)
                student.mother_name = request.POST.get('mother_name', student.mother_name)
                student.mother_mobile_number = request.POST.get('mother_mobile_number', student.mother_mobile_number)
                student.mother_occupation = request.POST.get('mother_occupation', student.mother_occupation)
                student.mother_organization = request.POST.get('mother_organization', student.mother_organization)
                
                # Others
                student.other_status_details = request.POST.get('other_status_details', student.other_status_details)
                
                student.save()
                
                return JsonResponse({'success': True, 'message': 'Student updated successfully'})
                
            except Exception as e:
                logger.error(f"Error updating student: {e}", exc_info=True)
                return JsonResponse({'success': False, 'error': str(e)})
        
        # Handle bulk import
        import_message = None
        if request.method == 'POST' and 'upload_file' in request.FILES:
            try:
                uploaded_file = request.FILES['upload_file']
                # Save file temporarily
                import tempfile
                import os
                with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp_file:
                    for chunk in uploaded_file.chunks():
                        tmp_file.write(chunk)
                    tmp_file_path = tmp_file.name
                
                # Import students
                print(tmp_file_path,"lin no 1857")
                result = import_students_from_excel(tmp_file_path)
                print(result,"lin no 1234")
                import_message = result
                
                # Clean up temp file
                os.unlink(tmp_file_path)
                
                # Refresh the page to show updated data
                return redirect('user_management_dashboard')
                
            except Exception as e:
                import_message = f"❌ Error importing file: {str(e)}"
        
        # Get recent changes (you can implement this based on your needs)
        recent_changes = []  # Placeholder for change tracking
        
        # Prepare group-based summaries for the dashboard
        groups_summary = {}

        # Helper to build summary for a group name
        def build_group_summary(group_name):
            grp = Group.objects.filter(name=group_name).first()
            if not grp:
                return {
                    'group_name': group_name,
                    'user_count': 0,
                    'total_registrations': 0,
                    'total_submissions': 0,
                    'users': []
                }

            users_qs = grp.user_set.all()
            user_count = users_qs.count()

            # Aggregate registrations and submissions for this group's users
            total_registrations = EventRegistration.objects.filter(user__in=users_qs).count()
            total_submissions = FormSubmission.objects.filter(submitted_by__in=users_qs).count()

            # Build a lightweight list of users with their recent activity
            users_list = []
            for u in users_qs.select_related().all()[:50]:  # limit to first 50 users for dashboard
                student_obj = Student.objects.filter(personal_email_id=u.email).first()
                registrations = EventRegistration.objects.filter(user=u).select_related('event').order_by('-created_at')[:10]
                submissions = FormSubmission.objects.filter(submitted_by=u).select_related('form').order_by('-created_at')[:10]

                users_list.append({
                    'user': u,
                    'student': student_obj,
                    'registration_count': registrations.count(),
                    'recent_registrations': list(registrations),
                    'submission_count': submissions.count(),
                    'recent_submissions': list(submissions),
                })

            return {
                'group_name': group_name,
                'user_count': user_count,
                'total_registrations': total_registrations,
                'total_submissions': total_submissions,
                'users': users_list,
            }

        groups_summary['Others'] = build_group_summary('Others')
        groups_summary['Alumni'] = build_group_summary('Alumni')

        context = {
            'students': page_obj,
            'search_query': search_query,
            'import_message': import_message,
            'recent_changes': recent_changes,
            'total_students': Student.objects.count(),
            'groups_summary': groups_summary,
            'others_count': groups_summary['Others']['user_count'],
            'alumni_count': groups_summary['Alumni']['user_count'],
        }
        
        return render(request, 'students/user_management_dashboard.html', context)
        
    except Exception as e:
        logger.error(f"Error in user_management_dashboard: {e}", exc_info=True)
        messages.error(request, "An error occurred while loading the user management dashboard.")
        return render(request, 'errors/error.html')
    
@login_required
@user_passes_test(is_admin)
@require_POST  # Ensures this view only accepts POST requests for security
def change_user_group(request, user_id):
    """
    Moves a user from the 'Others' group to the 'Alumni' group.
    """
    try:
        # Find the user we want to modify
        user_to_change = get_object_or_404(User, id=user_id)
        
        # Get the 'Alumni' and 'Others' groups
        alumni_group, _ = Group.objects.get_or_create(name='Alumni')
        others_group, _ = Group.objects.get_or_create(name='Others')

        # Perform the group change
        user_to_change.groups.remove(others_group)
        user_to_change.groups.add(alumni_group)

        messages.success(request, f"✅ User '{user_to_change.username}' has been approved and moved to the Alumni group.")

    except Exception as e:
        logger.error(f"Error changing user group for user_id {user_id}: {e}", exc_info=True)
        messages.error(request, f"⚠️ An error occurred while changing the user's group: {e}")
        
    # Redirect back to the dashboard to see the updated lists
    return redirect('user_management_dashboard')   
    
    
def custom_404_view(request, exception):
    """
    Renders the 404.html template when a page is not found.
    The 'exception' variable is passed by Django but we don't need to use it here.
    """
    return render(request, 'errors/404.html', status=404)

def custom_500_view(request):
    """
    Renders the 500.html template for internal server errors.
    """
    return render(request, 'errors/500.html', status=500)



def trigger_error_view(request):
    # This will cause a ZeroDivisionError
    result = 1 / 0
    return render(request, 'some_template.html')


@csrf_exempt
def lookup_contact(request):
    """AJAX endpoint: given a phone number or an email, return the matching counterpart.
    POST params:
      - q: the input string (phone or email)
    Response JSON:
      { found: bool, type: 'phone'|'email', phone: '...', email: '...', message: '...' }
    """
    try:
        q = request.POST.get('q') or request.GET.get('q')
        if not q:
            return JsonResponse({'found': False, 'message': 'No input provided'})

        q = q.strip()

        # Simple email detection
        if '@' in q:
            # treat as email -> find Student or User with this email and return phone
            student = Student.objects.filter(personal_email_id__iexact=q).first() or Student.objects.filter(email_id__iexact=q).first()
            if student:
                phone = student.mobile_number or student.phone_number or student.phone_number2 or ''
                return JsonResponse({'found': True, 'type': 'email', 'email': q, 'phone': phone})

            # Also check Django User table for email
            user = User.objects.filter(email__iexact=q).first()
            if user:
                # try to map to Student by email
                student = Student.objects.filter(personal_email_id__iexact=user.email).first()
                phone = student.mobile_number if student else ''
                return JsonResponse({'found': True, 'type': 'email', 'email': q, 'phone': phone})

            return JsonResponse({'found': False, 'message': 'No record found for this email'})
        else:
            # treat as phone -> normalize digits
            digits = re.sub(r'\D', '', q)
            if not digits:
                return JsonResponse({'found': False, 'message': 'Invalid phone number'})

            student = Student.objects.filter(Q(mobile_number__icontains=digits) | Q(phone_number__icontains=digits) | Q(phone_number2__icontains=digits)).first()
            if student:
                # if Student has associated user, try to find user with personal_email_id
                email = student.personal_email_id or student.email_id or ''
                return JsonResponse({'found': True, 'type': 'phone', 'phone': q, 'email': email})

            # As fallback, try User table to find a matching profile by username or profile (rare)
            user = User.objects.filter(Q(username__icontains=digits) | Q(email__icontains=digits)).first()
            if user:
                return JsonResponse({'found': True, 'type': 'phone', 'phone': q, 'email': user.email})

            return JsonResponse({'found': False, 'message': 'No record found for this phone number'})
    except Exception as e:
        logger.exception('Error in lookup_contact')
        return JsonResponse({'found': False, 'message': str(e)})


def search_login(request):
    """Server-rendered page where admin/user can input phone or email to look up the counterpart.
    GET: show empty form
    POST: process 'q' and render result on the same template
    """
    result = None
    query = ''
    message = ''
    try:
        if request.method == 'POST':
            query = request.POST.get('q', '').strip()
            if not query:
                message = 'Please provide a phone number or email.'
            else:
                # Determine email vs phone
                if '@' in query:
                    student = Student.objects.filter(personal_email_id__iexact=query).first() or Student.objects.filter(email_id__iexact=query).first()
                    if student:
                        phone = student.mobile_number or student.phone_number or student.phone_number2 or ''
                        result = {'type': 'email', 'email': query, 'phone': phone}
                    else:
                        # fall back to User table
                        user = User.objects.filter(email__iexact=query).first()
                        if user:
                            student = Student.objects.filter(personal_email_id__iexact=user.email).first()
                            phone = student.mobile_number if student else ''
                            result = {'type': 'email', 'email': query, 'phone': phone}
                        else:
                            message = 'No record found for this email.'
                else:
                    digits = re.sub(r'\D', '', query)
                    if not digits:
                        message = 'Invalid phone number.'
                    else:
                        student = Student.objects.filter(Q(mobile_number__icontains=digits) | Q(phone_number__icontains=digits) | Q(phone_number2__icontains=digits)).first()
                        if student:
                            email = student.personal_email_id or student.email_id or ''
                            result = {'type': 'phone', 'phone': query, 'email': email}
                        else:
                            message = 'No record found for this phone number.'
    except Exception as e:
        logger.exception('Error in search_login')
        message = str(e)

    return render(request, 'events/search_login.html', {
        'query': query,
        'result': result,
        'message': message,
    })
















@login_required
@user_passes_test(is_admin)
def hide_form(request, pk):  # <-- Renamed the function
    try:
        form_def = get_object_or_404(FormDefinition, pk=pk)
        if form_def.is_active==False:
            pass
        
        if request.method == "POST":
            # --- THIS IS THE LOGIC CHANGE ---
            # Instead of deleting, we set the flag to False and save
            form_def.is_active = False
            form_def.save()
            
            messages.success(request, f"The form '{form_def.name}' has been successfully hidden.")
            return redirect("event_list") # Or wherever you list your forms
            
        # Suggest renaming the template for clarity
        return render(request, "forms/confirm_hide_form.html", {"form_def": form_def})

    except Exception as e:
        logger.info(f"line niiii: {e}")
        logger.error(f"Error in hide_form: {e}", exc_info=True)
        messages.error(request, "An error occurred while hiding the form. Please try again.")
        return render(request, 'errors/error.html')
    
    
    
@login_required
@user_passes_test(is_admin)
def reactivate_form(request, pk):
    form_def = get_object_or_404(FormDefinition, pk=pk)
    if request.method == "POST":
        form_def.is_active = True
        form_def.save()
        messages.success(request, f"The form '{form_def.name}' has been reactivated.")
        return redirect("event_list") # Or your forms list
    # It renders the SAME template as hide_form
    return render(request, "forms/confirm_form_status.html", {"form_def": form_def})


@login_required
@user_passes_test(is_admin)
def download_students_data(request, format_type):
    """
    Download students data in CSV or Excel format
    """
    try:
        # Get search query if any
        search_query = request.GET.get('q', '')
        
        # Get students with search filter (same as dashboard)
        students = Student.objects.all().order_by('f_name', 'lname')
        if search_query:
            students = students.filter(
                Q(f_name__icontains=search_query) | 
                Q(lname__icontains=search_query) |
                Q(student_name__icontains=search_query) |
                Q(personal_email_id__icontains=search_query) |
                Q(official_email_id__icontains=search_query) |
                Q(email_id__icontains=search_query) |
                Q(mobile_number__icontains=search_query) |
                Q(phone_number__icontains=search_query) |
                Q(phone_number2__icontains=search_query) |
                Q(roll_no__icontains=search_query) |
                Q(university_register_number__icontains=search_query) |
                Q(batch__icontains=search_query) |
                Q(department__icontains=search_query) |
                Q(current_company__icontains=search_query) |
                Q(organization__icontains=search_query) |
                Q(business_org_name__icontains=search_query) |
                Q(institution__icontains=search_query) |
                Q(father_name__icontains=search_query) |
                Q(mother_name__icontains=search_query)
            )
        
        # Define field names for export
        field_names = [
            'ID', 'Registration Number', 'Roll Number', 'First Name', 'Last Name', 'Full Name',
            'Gender', 'Date of Birth', 'State', 'Mobile Number', 'Phone 1', 'Phone 2',
            'Email ID', 'Personal Email', 'Official Email', 'LinkedIn Link', 'Batch', 'Department',
            'Current Status', 'Current Location', 'Current Company', 'Designation', 'Position',
            'Kumaraguru Institution',
            'Job Domain', 'Organization', 'Joining Date', 'Business Type', 'Company Type',
            'Business Organization', 'Business Designation', 'Business Location', 'Website',
            'Degree Program', 'Institution', 'Education Location', 'Father Name', 'Father Mobile',
            'Father Occupation', 'Father Organization', 'Mother Name', 'Mother Mobile',
            'Mother Occupation', 'Mother Organization', 'Other Status Details'
        ]
        
        # Define field mappings
        field_mappings = [
            'id', 'university_register_number', 'roll_no', 'f_name', 'lname', 'student_name',
            'gender', 'date_of_birth', 'state', 'mobile_number', 'phone_number', 'phone_number2',
            'email_id', 'personal_email_id', 'official_email_id', 'linkedin_link', 'batch', 'department',
            'current_status', 'current_location', 'current_company', 'designation', 'position',
            'kumaraguru_institution_name',
            'job_domain', 'organization', 'joining_date', 'business_type', 'company_type',
            'business_org_name', 'business_designation', 'business_location', 'website',
            'degree_program', 'institution', 'education_location', 'father_name', 'father_mobile_number',
            'father_occupation', 'father_organization', 'mother_name', 'mother_mobile_number',
            'mother_occupation', 'mother_organization', 'other_status_details'
        ]
        
        if format_type == 'csv':
            return download_csv(students, field_names, field_mappings, search_query)
        elif format_type == 'excel':
            return download_excel(students, field_names, field_mappings, search_query)
            
    except Exception as e:
        logger.error(f"Error downloading students data: {e}", exc_info=True)
        messages.error(request, "An error occurred while downloading the data.")
        return redirect('user_management_dashboard')


def download_csv(students, field_names, field_mappings, search_query):
    """
    Download students data as CSV
    """
    response = HttpResponse(content_type='text/csv')
    
    # Create filename with timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'students_data_{timestamp}.csv'
    if search_query:
        filename = f'students_data_{search_query}_{timestamp}.csv'
    
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    writer = csv.writer(response)
    
    # Write header
    writer.writerow(field_names)
    
    # Write data rows
    for student in students:
        row = []
        for field in field_mappings:
            value = getattr(student, field, '')
            # Handle date fields
            if hasattr(value, 'strftime'):
                value = value.strftime('%Y-%m-%d')
            # Handle None values
            if value is None:
                value = ''
            row.append(str(value))
        writer.writerow(row)
    
    return response


def download_excel(students, field_names, field_mappings, search_query):
    """
    Download students data as Excel
    """
    # Create workbook and worksheet
    wb = Workbook()
    ws = wb.active
    ws.title = "Students Data"
    
    # Create filename with timestamp
    from datetime import datetime
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f'students_data_{timestamp}.xlsx'
    if search_query:
        filename = f'students_data_{search_query}_{timestamp}.xlsx'
    
    # Style for header
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_alignment = Alignment(horizontal="center", vertical="center")
    
    # Write header
    for col, field_name in enumerate(field_names, 1):
        cell = ws.cell(row=1, column=col, value=field_name)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment
    
    # Write data rows
    
    for row_idx, student in enumerate(students, 2):
        for col_idx, field in enumerate(field_mappings, 1):
            value = getattr(student, field, '')
            # Handle date fields
            if hasattr(value, 'strftime'):
                value = value.strftime('%Y-%m-%d')
            # Handle None values
            if value is None:
                value = ''
            ws.cell(row=row_idx, column=col_idx, value=value)
    
    # Auto-adjust column widths
    for column in ws.columns:
        max_length = 0
        column_letter = column[0].column_letter
        for cell in column:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)  # Cap at 50 characters
        ws.column_dimensions[column_letter].width = adjusted_width
    
    # Create response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    
    # Save workbook to response
    wb.save(response)
    
    return response




def add_testimonial(request):
    if request.method == 'POST':
        form = TestimonialForm(request.POST, request.FILES)
        if form.is_valid():
            form.save() # The 'is_approved' field is False by default
            messages.success(request, 'Thank you! Your testimonial has been submitted for approval.')
            return redirect('event_overview') # Redirect to event overview after submission
    else:
        form = TestimonialForm()
        
    return render(request, 'students/add_testimonial.html', {'form': form})












def manage_testimonials(request):
    # This part handles POST requests (when an admin clicks "Approve" or "Reject")
    if request.method == 'POST':
        # Get the testimonial's ID and the action from the form submission
        testimonial_pk = request.POST.get('testimonial_pk')
        action = request.POST.get('action')
        
        testimonial = get_object_or_404(Testimonial, pk=testimonial_pk)
        
        if action == 'approve':
            testimonial.is_approved = True
            testimonial.save()
            messages.success(request, f"Testimonial by {testimonial.author} has been approved.")
        
        elif action == 'reject':
            author_name = testimonial.author
            testimonial.delete()
            messages.warning(request, f"Testimonial by {author_name} has been rejected.")
            
        return redirect('manage_testimonials') # Redirect back to the same page

    # This part handles GET requests (when the page is first loaded)
    pending_testimonials = Testimonial.objects.filter(is_approved=False).order_by('submitted_at')
    context = {
        'pending_testimonials': pending_testimonials
    }
    return render(request, 'admin/testimonial_approval_list.html', context)
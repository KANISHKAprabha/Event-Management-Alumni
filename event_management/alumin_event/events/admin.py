from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from django.contrib.admin import SimpleListFilter

from .models import *

# --- Inlines ---

class AgendaItemInline(admin.TabularInline):
    model = AgendaItem
    extra = 1
    fields = ('title', 'description', 'start_time', 'end_time', 'speaker', 'order')
    ordering = ('order',)

class BeverageInline(admin.TabularInline):
    model = Beverage
    extra = 1
    fields = ('name', 'quantity', 'notes')

class FormDefinitionInline(admin.TabularInline):
    model = FormDefinition
    extra = 0
    fields = ('name', 'description', 'requires_payment', 'payment_amount', 'max_submissions_per_user', 'is_active')
    readonly_fields = ('name',)

class EventRegistrationInline(admin.TabularInline):
    model = EventRegistration
    extra = 0
    readonly_fields = ('user', 'created_at')
    fields = ('user', 'created_at')
    can_delete = False

class DynamicFieldInline(admin.TabularInline):
    model = DynamicField
    extra = 1
    fields = ('label', 'field_type', 'required', 'choices')
    ordering = ('id',)

class SubmissionFileInline(admin.TabularInline):
    model = SubmissionFile
    extra = 0
    readonly_fields = ('file', 'field')
    fields = ('field', 'file')
    can_delete = False

# --- Filters ---

class ActiveEventFilter(SimpleListFilter):
    title = 'Event Status'
    parameter_name = 'is_active'

    def lookups(self, request, model_admin):
        return (
            ('active', 'Active Events'),
            ('inactive', 'Inactive Events'),
        )

    def queryset(self, request, queryset):
        if self.value() == 'active':
            return queryset.filter(is_active=True)
        if self.value() == 'inactive':
            return queryset.filter(is_active=False)

# --- ModelAdmins ---

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ('name', 'event_type', 'date', 'location_type', 'registration_count', 'form_count', 'is_active', 'created_at')
    list_filter = ('event_type', 'location_type', ActiveEventFilter, 'created_at')
    search_fields = ('name', 'host', 'physical_address')
    date_hierarchy = 'date'
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'event_type', 'about', 'image')
        }),
        ('Schedule', {
            'fields': ('date', 'event_end_date', 'registration_deadline')
        }),
        ('Location', {
            'fields': ('location_type', 'physical_address', 'online_link')
        }),
        ('Host & Status', {
            'fields': ('host', 'is_active')
        }),
    )
    
    inlines = [AgendaItemInline, BeverageInline, FormDefinitionInline, EventRegistrationInline]
    
    def registration_count(self, obj):
        count = obj.registrations.count()
        if count > 0:
            url = reverse('admin:events_eventregistration_changelist') + f'?event__id__exact={obj.id}'
            return format_html('<a href="{}">{} registrations</a>', url, count)
        return '0 registrations'
    registration_count.short_description = 'Registrations'
    
    def form_count(self, obj):
        count = obj.form_definitions.count()
        if count > 0:
            url = reverse('admin:events_formdefinition_changelist') + f'?event_name__id__exact={obj.id}'
            return format_html('<a href="{}">{} forms</a>', url, count)
        return '0 forms'
    form_count.short_description = 'Forms'
    
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('registrations', 'form_definitions')

@admin.register(FormDefinition)
class FormDefinitionAdmin(admin.ModelAdmin):
    list_display = ('name', 'event_name', 'requires_payment', 'payment_amount', 'submission_count', 'is_active', 'created_at')
    list_filter = ('requires_payment', 'is_active', 'event_name', 'created_at')
    search_fields = ('name', 'description', 'event_name__name')
    ordering = ('-created_at',)
    
    fieldsets = (
        ('Form Details', {
            'fields': ('name', 'event_name', 'description')
        }),
        ('Payment Settings', {
            'fields': ('requires_payment', 'payment_amount', 'max_submissions_per_user')
        }),
        ('Status', {
            'fields': ('is_active',)
        }),
    )
    
    inlines = [DynamicFieldInline]
    
    def submission_count(self, obj):
        count = obj.submissions.count()
        if count > 0:
            url = reverse('admin:events_formsubmission_changelist') + f'?form__id__exact={obj.id}'
            return format_html('<a href="{}">{} submissions</a>', url, count)
        return '0 submissions'
    submission_count.short_description = 'Submissions'

@admin.register(FormSubmission)
class FormSubmissionAdmin(admin.ModelAdmin):
    list_display = ('form', 'submitted_by', 'submission_preview', 'created_at')
    list_filter = ('form', 'created_at', 'submitted_by')
    search_fields = ('form__name', 'submitted_by__username', 'submitted_by__email')
    readonly_fields = ('form', 'submitted_by', 'data', 'created_at', 'submission_data_display')
    ordering = ('-created_at',)
    
    inlines = [SubmissionFileInline]
    
    def submission_preview(self, obj):
        data_items = list(obj.data.items())[:3]
        preview = ', '.join([f"{k}: {str(v)[:20]}..." for k, v in data_items])
        return preview[:100] + "..." if len(preview) > 100 else preview
    submission_preview.short_description = 'Data Preview'
    
    def submission_data_display(self, obj):
        if not obj.data:
            return "No data"
        
        html = "<table class='table table-striped'>"
        for key, value in obj.data.items():
            html += f"<tr><td><strong>{key}</strong></td><td>{value}</td></tr>"
        html += "</table>"
        return mark_safe(html)
    submission_data_display.short_description = 'Full Submission Data'
    
    def has_add_permission(self, request):
        return False

@admin.register(EventRegistration)
class EventRegistrationAdmin(admin.ModelAdmin):
    list_display = ('user', 'event', 'created_at')
    list_filter = ('event', 'created_at')
    search_fields = ('user__username', 'user__email', 'event__name')
    readonly_fields = ('user', 'event', 'created_at')
    ordering = ('-created_at',)
    
    def has_add_permission(self, request):
        return False

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('user', 'amount', 'status', 'order', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'user__email', 'order__provider_order_id')
    readonly_fields = ('user', 'user_registered_event', 'order', 'amount', 'status', 'created_at')
    ordering = ('-created_at',)
    actions = ['verify_payments_with_razorpay', 'mark_as_success', 'mark_as_failed']
    
    def has_add_permission(self, request):
        return False
    
    def verify_payments_with_razorpay(self, request, queryset):
        """Admin action to verify selected payments with Razorpay"""
        import razorpay
        from django.conf import settings
        from django.contrib import messages
        
        try:
            client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
            updated_count = 0
            
            for payment in queryset:
                if payment.order and payment.order.payment_id:
                    try:
                        razorpay_payment = client.payment.fetch(payment.order.payment_id)
                        
                        if razorpay_payment['status'] == 'captured' and payment.status != 'success':
                            payment.status = 'success'
                            payment.save()
                            
                            payment.order.status = 'ACCEPT'
                            payment.order.save()
                            
                            # Create actual FormSubmission if pending submission exists
                            if payment.pending_submission:
                                from events.models import FormSubmission
                                pending_sub = payment.pending_submission
                                
                                actual_submission = FormSubmission.objects.create(
                                    form=pending_sub.form,
                                    data=pending_sub.data,
                                    submitted_by=pending_sub.submitted_by
                                )
                                
                                payment.user_registered_event = actual_submission
                                payment.save()
                                
                                pending_sub.delete()
                            
                            updated_count += 1
                            
                        elif razorpay_payment['status'] == 'failed' and payment.status != 'failed':
                            payment.status = 'failed'
                            payment.save()
                            
                            payment.order.status = 'REJECT'
                            payment.order.save()
                            
                            updated_count += 1
                            
                    except Exception as e:
                        messages.error(request, f'Error verifying payment {payment.id}: {e}')
                        continue
            
            if updated_count > 0:
                messages.success(request, f'Successfully verified {updated_count} payments with Razorpay')
            else:
                messages.info(request, 'No payments needed verification')
                
        except Exception as e:
            messages.error(request, f'Failed to verify payments: {e}')
    
    verify_payments_with_razorpay.short_description = "Verify selected payments with Razorpay"
    
    def mark_as_success(self, request, queryset):
        """Admin action to manually mark payments as success"""
        updated_count = queryset.filter(status='pending').update(status='success')
        
        # Also update associated orders
        for payment in queryset.filter(status='success'):
            if payment.order:
                payment.order.status = 'ACCEPT'
                payment.order.save()
        
        messages.success(request, f'Marked {updated_count} payments as success')
    
    mark_as_success.short_description = "Mark selected payments as success"
    
    def mark_as_failed(self, request, queryset):
        """Admin action to manually mark payments as failed"""
        updated_count = queryset.filter(status='pending').update(status='failed')
        
        # Also update associated orders
        for payment in queryset.filter(status='failed'):
            if payment.order:
                payment.order.status = 'REJECT'
                payment.order.save()
        
        messages.success(request, f'Marked {updated_count} payments as failed')
    
    mark_as_failed.short_description = "Mark selected payments as failed"

from django.contrib import admin
from .models import Student

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    # Added 'program_level' to the list view for quick reference
    list_display = ('student_name', 'roll_no', 'batch', 'department', 'program_level', 'current_status', 'is_alumni')
    
    # Added your new choice fields to the filters for easy sorting
    list_filter = ('current_status', 'is_alumni', 'batch', 'department', 'gender', 'kumaraguru_institution_name', 'program_level')
    
    search_fields = ('student_name', 'roll_no', 'email_id', 'personal_email_id')
    ordering = ('student_name',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('university_register_number', 'roll_no', 'f_name', 'lname', 'student_name', 'gender', 'date_of_birth', 'is_alumni')
        }),
        ('Contact Information', {
            'fields': ('mobile_number', 'phone_number', 'phone_number2', 'email_id', 'personal_email_id', 'official_email_id', 'linkedin_link')
        }),
        # Added the new fields to this section
        ('Academic Information', {
            'fields': ('kumaraguru_institution_name', 'program_level', 'batch', 'department', 'state')
        }),
        ('Current General Status', {
            'fields': ('current_status', 'current_location', 'current_company', 'designation', 'position', 'job_domain')
        }),
        ('Family Information', {
            'fields': ('father_name', 'father_mobile_number', 'father_occupation', 'father_organization', 'mother_name', 'mother_mobile_number', 'mother_occupation', 'mother_organization'),
            'classes': ('collapse',)
        }),
        ('Detailed Professional Status', {
            'description': "Fields specific to the 'Current Status' choice above.",
            'fields': (
                'organization', 
                'joining_date', 
                'public_org_name', 
                'business_type', 
                'company_type', 
                'business_org_name', 
                'business_designation', 
                'business_location', 
                'website',
                'degree_program', 
                'institution', 
                'education_location',
                'other_status_details',
            ),
            'classes': ('collapse',)
        }),
    )

# Register remaining models with basic admin
admin.site.register(AgendaItem)
admin.site.register(DynamicField)
admin.site.register(Beverage)
admin.site.register(SubmissionFile)
admin.site.register(Order)




@admin.register(Testimonial)
class TestimonialAdmin(admin.ModelAdmin):
    list_display = ('author', 'role', 'is_approved', 'submitted_at')
    list_filter = ('is_approved', 'submitted_at')
    list_editable = ('is_approved',) # Allows direct editing in the list view
    search_fields = ('author', 'text')
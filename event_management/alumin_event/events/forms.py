from django import forms
from .models import *
from django.utils import timezone
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.forms.widgets import ClearableFileInput
from tinymce.widgets import TinyMCE
from django.core.validators import URLValidator
from django.core.exceptions import ValidationError

class CustomSignupForm(UserCreationForm):
    """
    A custom user creation form that includes first name, last name, and email,
    and applies Bootstrap styling to all fields.
    """
    # Define the additional fields you want on your sign-up form.
    # The parent UserCreationForm already handles username and passwords.
    first_name = forms.CharField(max_length=30, required=True, label='First Name')
    last_name = forms.CharField(max_length=30, required=True, label='Last Name')
    email = forms.EmailField(max_length=254, required=True, label='Email address')

    class Meta(UserCreationForm.Meta):
        model = User
        # Specify all the fields to be displayed on the form.
        # The password fields are handled by the form's logic, not by Meta.
        fields = ('username', 'first_name', 'last_name', 'email')

    def __init__(self, *args, **kwargs):
        """
        This is where we apply the styling.
        This method runs when the form is created.
        """
        # First, run the original __init__ method from the parent class.
        super().__init__(*args, **kwargs)
        
        # Now, loop over all the fields that the form has...
        for field_name, field in self.fields.items():
            # ...and add the 'form-control' class to each one's widget.
            # This is what makes them look like the Bootstrap-styled email field.
            field.widget.attrs['class'] = 'form-control'
            
            # Optional but recommended: Add a placeholder based on the field's label.
            if field.label and not field.widget.attrs.get('placeholder'):
                field.widget.attrs['placeholder'] = field.label

    def save(self, commit=True):
        """
        Override the save method to save the extra data (first_name, last_name, email).
        """
        # First, run the parent's save method to create the user object.
        user = super().save(commit=False)
        
        # Then, add your custom data from the form's cleaned_data dictionary.
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        
        # Finally, save the user to the database if commit is True.
        if commit:
            user.save()
            
        return user

class EventForm(forms.ModelForm):
    date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'})
    )
    event_end_date = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'})
    )
    registration_deadline = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'})
    )
    status = forms.ChoiceField(
        choices=Event.STATUS_CHOICES,
        initial='draft',
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    class Meta:
        model = Event
        fields = [
            'name',
            'event_type',
            'date',
            'event_end_date',
            'location_type',
            'physical_address',
            'online_link',
            'host',
            "registration_deadline",
            "image",
            "about",
            "status"
        ]
        
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'event_type': forms.Select(attrs={'class': 'form-select'}),
            'location_type': forms.Select(attrs={'class': 'form-select'}),
            'physical_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'online_link': forms.URLInput(attrs={'class': 'form-control'}),
            'host': forms.TextInput(attrs={'class': 'form-control'}),
            'about': TinyMCE(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_date(self):
        event_date = self.cleaned_data.get("date")
        if event_date and event_date < timezone.now():
            raise forms.ValidationError("Event date cannot be in the past.")
        return event_date

    def clean_registration_deadline(self):
        deadline = self.cleaned_data.get("registration_deadline")
        if deadline and deadline < timezone.now():
            raise forms.ValidationError("Registration deadline cannot be in the past.")
        return deadline
    def clean_event_end_date(self):
        event_end_date = self.cleaned_data.get("event_end_date")
        if event_end_date and event_end_date < timezone.now():
            raise forms.ValidationError("Event end date cannot be in the past.")
        return event_end_date

    def clean(self):
        cleaned_data = super().clean()
        event_date = cleaned_data.get("date")
        event_end_date = cleaned_data.get("event_end_date")
        deadline = cleaned_data.get("registration_deadline")

        if event_date and event_end_date and event_end_date < event_date:
            raise forms.ValidationError("Event end date must be after event start date.")

        return cleaned_data



class AgendaItemForm(forms.ModelForm):
    start_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'})
    )
    end_time = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local'})
    )
    
    class Meta:
        model = AgendaItem
        fields = ['title', 'description', 'start_time', 'end_time', 'speaker']
        # 2. Add the widgets dictionary to define the TinyMCE widget
        widgets = {
            'description': TinyMCE(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        self.event = kwargs.pop('event', None)
        super().__init__(*args, **kwargs)

        # 3. Simplified loop to add Bootstrap class to all OTHER fields
        for field_name, field in self.fields.items():
            # The description field is already handled in Meta.widgets, so we skip it here.
            if field_name != 'description' and not isinstance(field.widget, forms.HiddenInput):
                field.widget.attrs.update({'class': 'form-control'})

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('start_time')
        end = cleaned_data.get('end_time')

        if self.event:
            event_start = self.event.date
            event_end = self.event.event_end_date

            if start and start < event_start:
                event_start_str = event_start.strftime("%B %d, %Y at %I:%M %p")
                raise forms.ValidationError(f"Agenda start time cannot be before the event starts. Event starts on {event_start_str}.")
            if end and end > event_end:
                event_end_str = event_end.strftime("%B %d, %Y at %I:%M %p")
                raise forms.ValidationError(f"Agenda end time cannot be after the event ends. Event ends on {event_end_str}.")

        if start and end and end <= start:
            event_start_str = self.event.date.strftime("%B %d, %Y at %I:%M %p") if self.event else "the event"
            event_end_str = self.event.event_end_date.strftime("%B %d, %Y at %I:%M %p") if self.event else "the event"
            start_str = start.strftime("%B %d, %Y at %I:%M %p")
            end_str = end.strftime("%B %d, %Y at %I:%M %p")
            raise forms.ValidationError(f"Agenda end time ({end_str}) must be after start time ({start_str}). Event runs from {event_start_str} to {event_end_str}.")

        return cleaned_data


        
class BeverageForm(forms.ModelForm):
    class Meta:
        model = Beverage
        fields = ['name', 'quantity', 'notes']




class FormDefinitionForm(forms.ModelForm):
    class Meta:
        model = FormDefinition
        fields = [
            "name", "event_name", "description", 
            "requires_payment", "payment_amount",  
            "max_submissions_per_user"
        ]
        widgets = {
            # UPDATED: We now use the TinyMCE widget directly for the 'description' field.
            "description": TinyMCE(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # This loop correctly applies 'form-control' to other fields
        # and leaves your custom 'description' widget alone.
        for field_name, field in self.fields.items():
            if field_name != "description":  # The widget is already defined above
                if not isinstance(field.widget, forms.CheckboxInput):
                    field.widget.attrs.update({'class': 'form-control'})

    def clean_payment_amount(self):
        payment_amount = self.cleaned_data.get('payment_amount')
        requires_payment = self.cleaned_data.get('requires_payment')
        
        if requires_payment and payment_amount is not None:
            if payment_amount < 1.00:
                raise forms.ValidationError(
                    "Payment amount must be at least ₹1.00 (Razorpay minimum requirement)."
                )
        
        return payment_amount




class DynamicFieldForm(forms.ModelForm):
    class Meta:
        model = DynamicField
        fields = ["label", "field_type", "required", "choices"]
        widgets = {
            "choices": forms.Textarea(
                attrs={
                    "placeholder": "Enter options separated by commas, e.g. User-Rs.0,Royal-Rs.2000",
                    "class": "form-control"  # add form-control here
                }
            )
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if not isinstance(field.widget, forms.CheckboxInput):
                if "class" in field.widget.attrs:
                    field.widget.attrs["class"] += " form-control"
                else:
                    field.widget.attrs["class"] = "form-control"



    



def generate_dynamic_form(form_definition):
    """
    Build a Django Form dynamically from FormDefinition + DynamicField,
    with Bootstrap-friendly widgets.
    """
    fields = {}

    for field in form_definition.fields.all():
        field_key = f"field_{field.id}"  # safe unique name

        if field.field_type.lower() == "text":
            fields[field_key] = forms.CharField(
                label=field.label,
                required=field.required,
                widget=forms.TextInput(attrs={"class": "form-control"})
            )
        elif field.field_type.lower() == "number":
            fields[field_key] = forms.IntegerField(
                label=field.label,
                required=field.required,
                widget=forms.NumberInput(attrs={"class": "form-control"})
            )
        elif field.field_type.lower() == "email":
            fields[field_key] = forms.EmailField(
                label=field.label,
                required=field.required,
                widget=forms.EmailInput(attrs={"class": "form-control"})
            )
        elif field.field_type.lower() == "textarea":
            fields[field_key] = forms.CharField(
                label=field.label,
                required=field.required,
                widget=forms.Textarea(attrs={"class": "form-control", "rows": 3})
            )
        elif field.field_type.lower() == "date":
            fields[field_key] = forms.DateField(
                label=field.label,
                required=field.required,
                widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
            )
        elif field.field_type.lower() == "file":
            fields[field_key] = forms.FileField(
                label=field.label,
                required=field.required,
                widget=ClearableFileInput(attrs={
                    "accept": "*/*",
                    "class": "form-control"
                })
            )
        elif field.field_type.lower() == "dropdown":
            choice_list = []
            if hasattr(field, 'choices') and field.choices:
                for c in field.choices.split(","):
                    if ":" in c:
                        val, display = c.split(":", 1)
                        choice_list.append((val.strip(), display.strip()))
                    else:
                        choice_list.append((c.strip(), c.strip()))

            fields[field_key] = forms.ChoiceField(
                label=field.label,
                choices=choice_list,
                required=field.required,
                widget=forms.Select(attrs={"class": "form-select"})
            )
        else:
            fields[field_key] = forms.CharField(
                label=field.label,
                required=field.required,
                widget=forms.TextInput(attrs={"class": "form-control"})
            )

    # Dynamically create form class
    DynamicSubmissionForm = type('DynamicSubmissionForm', (forms.Form,), fields)
    return DynamicSubmissionForm


class StudentRegistrationForm(forms.ModelForm):
    joining_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "month", "class": "form-control"})
    )
    class Meta:
        model = Student
        fields = [
            "f_name",
            "lname",
            "personal_email_id",
            "mobile_number",
            "department",
            "program_level",
            "linkedin_link",
            "kumaraguru_institution_name",
            "current_status",
            "organization",
            "public_org_name",
            "designation",
            "current_location",
            "joining_date",
            "business_org_name",
            "business_designation",
            "business_type",
            "company_type",
            "business_location",
            "website",
            "degree_program",
            "institution",
            "education_location",
            "other_status_details",
        ]
        labels = {   # 👈 Add this block
            "f_name": "First Name",
            "lname": "Last Name",
            "organization":"Organization Name",
            "institution":"University Name",
        }
        widgets = {
            "f_name": forms.TextInput(attrs={"class": "form-control"}),
            "lname": forms.TextInput(attrs={"class": "form-control"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "personal_email_id": forms.EmailInput(attrs={"class": "form-control","readonly": "readonly"}),
            "linkedin_link": forms.URLInput(attrs={"class": "form-control"}),
            "mobile_number": forms.TextInput(attrs={"class": "form-control", "placeholder": "Mobile number"}),
            "kumaraguru_institution_name": forms.Select(attrs={"class": "form-select"}),
            "program_level": forms.Select(attrs={"class": "form-select"}),
            "current_status": forms.Select(attrs={"class": "form-control", "id": "current_status"}),
            "organization": forms.TextInput(attrs={"class": "form-control"}),
            "designation": forms.TextInput(attrs={"class": "form-control"}),
           
            "business_org_name": forms.TextInput(attrs={"class": "form-control"}),
            "business_designation": forms.TextInput(attrs={"class": "form-control"}),
            "business_location": forms.TextInput(attrs={"class": "form-control"}),
            "website": forms.URLInput(attrs={"class": "form-control"}),
            "degree_program": forms.TextInput(attrs={"class": "form-control"}),
            "institution": forms.TextInput(attrs={"class": "form-control"}),
            "education_location": forms.TextInput(attrs={"class": "form-control"}),
            "other_status_details": forms.Textarea(attrs={"class": "form-control"}),
        }
    def clean(self):
        """
        This comprehensive method validates the entire form. It ensures that:
        1. General user information is always provided and not a placeholder.
        2. Fields are conditionally required based on the professional status dropdown.
        3. Data for unselected professional statuses is cleared before saving.
        """
        cleaned_data = super().clean()

        # ===================================================================
        #  1. General Information Validation (Always Required)
        # ===================================================================
        required_fields = {
            'f_name': 'First Name',
            'lname': 'Last Name',
            'department': 'Department',
            'mobile_number': 'Mobile Number',
            'kumaraguru_institution_name': 'Kumaraguru Institution Name',
            'program_level': 'Program Level',
        }

        for field_name, friendly_name in required_fields.items():
            value = cleaned_data.get(field_name)
            # Check for empty values OR common placeholders like 'N/A'
            if not value or str(value).strip().lower() == 'n/a':
                self.add_error(field_name, f'A valid {friendly_name} is required.')

        # Specific check for LinkedIn URL format if a value is provided
        linkedin_link = cleaned_data.get('linkedin_link')
        if linkedin_link:
            if str(linkedin_link).strip() == 'http://example.com':
                 self.add_error('linkedin_link', 'Please remove "N/A" or provide a valid LinkedIn URL.')
            else:
                try:
                    URLValidator()(linkedin_link) # A more concise way to call the validator
                except ValidationError:
                    self.add_error('linkedin_link', 'Please enter a valid URL for your LinkedIn profile.')

        # ===================================================================
        #  2. Conditional Validation based on "Current Professional Status"
        # ===================================================================
        status = cleaned_data.get("current_status")

        if not status:
            self.add_error('current_status', 'You must select your current professional status.')
            return cleaned_data # Exit early if no status is selected

        if status in ['private', 'public']:
            if not cleaned_data.get('designation'):
                self.add_error('designation', 'Designation is required.')
            if not cleaned_data.get('current_location'):
                self.add_error('current_location', 'Location is required.')
            if status == 'private' and not cleaned_data.get('organization'):
                self.add_error('organization', 'Organization name is required.')
            elif status == 'public' and not cleaned_data.get('public_org_name'):
                self.add_error('public_org_name', 'Government organization name is required.')
        
        elif status == 'business':
            business_fields = {
                'business_org_name': 'Organization Name',
                'business_designation': 'Designation',
                'business_type': 'Business Type',
                'company_type': 'Company Type',
                'business_location': 'Location',
            }
            for field_name, friendly_name in business_fields.items():
                if not cleaned_data.get(field_name):
                    self.add_error(field_name, f'{friendly_name} is required.')
            
            website = cleaned_data.get('website')
            if website:
                try:
                    URLValidator()(website)
                except ValidationError:
                    self.add_error('website', 'Please enter a valid URL for the website.')

        elif status == 'education':
            if not cleaned_data.get('degree_program'):
                self.add_error('degree_program', 'Degree/Program is required.')
            if not cleaned_data.get('institution'):
                self.add_error('institution', 'University name is required.')
            if not cleaned_data.get('education_location'):
                self.add_error('education_location', 'Country is required.')

        elif status == 'others':
            if not cleaned_data.get('other_status_details'):
                self.add_error('other_status_details', 'Please provide details about your status.')
        
        # ===================================================================
        #  3. Data Cleanup (To ensure data integrity)
        # ===================================================================
        if status != 'private':
            cleaned_data['organization'] = None
        if status != 'public':
            cleaned_data['public_org_name'] = None
        if status not in ('private', 'public'):
            cleaned_data['designation'] = None
            cleaned_data['joining_date'] = None
            cleaned_data['current_location'] = None
        if status != 'business':
            cleaned_data['business_org_name'] = None
            cleaned_data['business_designation'] = None
            cleaned_data['business_type'] = None
            cleaned_data['company_type'] = None
            cleaned_data['business_location'] = None
            cleaned_data['website'] = None
        if status != 'education':
            cleaned_data['degree_program'] = None
            cleaned_data['institution'] = None
            cleaned_data['education_location'] = None
        if status != 'others':
            cleaned_data['other_status_details'] = ""

        return cleaned_data



class StudentUploadForm(forms.Form):
    file = forms.FileField(label="Upload Excel File")




class CustomSignupForm(UserCreationForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'password1': forms.PasswordInput(attrs={'class': 'form-control'}),
            'password2': forms.PasswordInput(attrs={'class': 'form-control'}),
        }
        
        
        
# your_app/forms.py

from django import forms
from .models import Student

class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = '__all__'
        
        # Add Bootstrap classes and appropriate input types to each field's widget
        widgets = {
            # Basic student info
            'university_register_number': forms.TextInput(attrs={'class': 'form-control'}),
            'roll_no': forms.TextInput(attrs={'class': 'form-control'}),
            'f_name': forms.TextInput(attrs={'class': 'form-control'}),
            'lname': forms.TextInput(attrs={'class': 'form-control'}),
            'student_name': forms.TextInput(attrs={'class': 'form-control'}),
            'gender': forms.Select(attrs={'class': 'form-select'}),
            'date_of_birth': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'mobile_number': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'email_id': forms.EmailInput(attrs={'class': 'form-control'}),
            
            # Father info
            'father_name': forms.TextInput(attrs={'class': 'form-control'}),
            'father_mobile_number': forms.TextInput(attrs={'class': 'form-control'}),
            'father_occupation': forms.TextInput(attrs={'class': 'form-control'}),
            'father_organization': forms.TextInput(attrs={'class': 'form-control'}),
            
            # Mother info
            'mother_name': forms.TextInput(attrs={'class': 'form-control'}),
            'mother_mobile_number': forms.TextInput(attrs={'class': 'form-control'}),
            'mother_occupation': forms.TextInput(attrs={'class': 'form-control'}),
            'mother_organization': forms.TextInput(attrs={'class': 'form-control'}),
            
            # Education / Placement (General)
            'batch': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'current_location': forms.TextInput(attrs={'class': 'form-control'}),
            'current_company': forms.TextInput(attrs={'class': 'form-control'}),
            'designation': forms.TextInput(attrs={'class': 'form-control'}),
            'position': forms.TextInput(attrs={'class': 'form-control'}),
            'job_domain': forms.TextInput(attrs={'class': 'form-control'}),
            
            # Current Status - The key field for our dynamic form
            'current_status': forms.Select(attrs={'class': 'form-select', 'id': 'id_current_status'}),
            'public_org_name': forms.TextInput(attrs={'class': 'form-control'}),  # Public/Govt Org Name

            # --- Private Organization ---
            'organization': forms.TextInput(attrs={'class': 'form-control'}),
            'joining_date': forms.DateInput(
                format='%Y-%m-%d', # This line ensures correct date handling
                attrs={'class': 'form-control', 'type': 'date'}
            ),

            # --- Business ---
            'business_type': forms.TextInput(attrs={'class': 'form-control'}),
            'company_type': forms.TextInput(attrs={'class': 'form-control'}),
            'business_org_name': forms.TextInput(attrs={'class': 'form-control'}),
            'business_designation': forms.TextInput(attrs={'class': 'form-control'}),
            'business_location': forms.TextInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),

            # --- Higher Education ---
            'degree_program': forms.TextInput(attrs={'class': 'form-control'}),
            'institution': forms.TextInput(attrs={'class': 'form-control'}),
            'education_location': forms.TextInput(attrs={'class': 'form-control'}),

            # --- Others ---
            'other_status_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            
            # Contact info
            'phone_number': forms.TextInput(attrs={'class': 'form-control'}),
            'phone_number2': forms.TextInput(attrs={'class': 'form-control'}),
            'personal_email_id': forms.EmailInput(attrs={'class': 'form-control'}),
            'official_email_id': forms.EmailInput(attrs={'class': 'form-control'}),
            'linkedin_link': forms.URLInput(attrs={'class': 'form-control'}),
        }
        
        
        
class StudentVerificationForm(forms.Form):
    university_register_number = forms.CharField(label="University Register Number", widget=forms.TextInput(attrs={'class': 'form-control'}))
    batch = forms.CharField(label="Batch (e.g., 2018-2022)", widget=forms.TextInput(attrs={'class': 'form-control'}))
    department = forms.CharField(label="Department", widget=forms.TextInput(attrs={'class': 'form-control'}))

    def clean(self):
        cleaned_data = super().clean()
        reg_no = cleaned_data.get("university_register_number")
        batch = cleaned_data.get("batch")
        dept = cleaned_data.get("department")

        # Try to find matching student
        student = Student.objects.filter(
            university_register_number=reg_no,
            batch=batch,
            department=dept
        ).first()

        if not student:
            raise forms.ValidationError("❌ No matching student record found.")

        cleaned_data["student_instance"] = student
        return cleaned_data
    
    
    
    
    
    
class TestimonialForm(forms.ModelForm):
    class Meta:
        model = Testimonial
        fields = ['author', 'role', 'text', 'image']
        # You can add labels here if you want to customize them
        labels = {
            'author': 'Your Full Name',
            'role': 'Your College & Class (e.g., KCT, 2018)',
            'text': 'Your Testimonial',
            'image': 'Upload Your Photo',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # This loop adds the 'form-control' class to each field's widget
        for field_name, field in self.fields.items():
            # For the image field, Django's default widget doesn't need 'form-control'
            # as it's a file input, which browsers style differently.
            if field_name != 'image':
                 field.widget.attrs.update({'class': 'form-control'})
from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import COUNTRY_CHOICES, Photo, Profile, User, calculate_age


class RegistrationForm(forms.Form):
    """Full 18+ member registration form with required profile photo and terms agreement."""

    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'placeholder': 'Your full name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'you@example.com'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Minimum 8 characters'}))
    confirm_password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Re-enter your password'}))
    date_of_birth = forms.DateField(widget=forms.DateInput(attrs={'type': 'date'}))
    gender = forms.ChoiceField(choices=Profile.GENDER_CHOICES)
    country = forms.ChoiceField(choices=COUNTRY_CHOICES)
    city = forms.CharField(max_length=100, required=False, widget=forms.TextInput(attrs={'placeholder': 'City or town (optional)'}))
    profile_photo = forms.ImageField(required=True)
    confirmed_18_plus = forms.BooleanField(
        required=True,
        label='I confirm that I am 18 years of age or older.',
    )
    agreed_to_terms = forms.BooleanField(
        required=True,
        label='I have read and agree to the Terms & Conditions and Safety Guidelines.',
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email=email).exists():
            raise ValidationError('An account with this email address already exists.')
        return email

    def clean_date_of_birth(self):
        dob = self.cleaned_data['date_of_birth']
        age = calculate_age(dob)
        if age is None or age < 18:
            raise ValidationError('Sorry, only adults aged 18 and above may register on Global Hearts.')
        if age > 105:
            raise ValidationError('Please enter a valid date of birth.')
        return dob

    def clean_password(self):
        pw = self.cleaned_data.get('password')
        validate_password(pw)
        return pw

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get('password')
        cpw = cleaned.get('confirm_password')
        if pw and cpw and pw != cpw:
            self.add_error('confirm_password', 'Passwords do not match.')
        return cleaned


class LoginForm(forms.Form):
    """Email + password authentication form."""

    email = forms.EmailField(widget=forms.EmailInput(attrs={'placeholder': 'you@example.com'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'placeholder': 'Your password'}))

    def clean(self):
        cleaned = super().clean()
        email = (cleaned.get('email') or '').strip().lower()
        password = cleaned.get('password')
        if email and password:
            user = authenticate(username=email, password=password)
            if user is None:
                raise ValidationError('Invalid email address or password.')
            if not user.is_active:
                raise ValidationError('This account has been deactivated. Contact Customer Care.')
            if hasattr(user, 'profile') and user.profile.is_suspended:
                raise ValidationError('This profile is currently suspended. Contact Customer Care.')
            cleaned['user'] = user
        return cleaned


class ProfileUpdateForm(forms.ModelForm):
    """Member profile editing form."""

    full_name = forms.CharField(max_length=150)

    class Meta:
        model = Profile
        fields = [
            'gender',
            'interested_in',
            'country',
            'city',
            'looking_for',
            'bio',
            'interests',
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Share a warm, honest introduction about yourself...'}),
            'interests': forms.TextInput(attrs={'placeholder': 'e.g. Travel, Coffee, Cooking, Music'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            self.fields['full_name'].initial = user.full_name

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if self.user is not None:
            self.user.full_name = self.cleaned_data['full_name'].strip()
            if commit:
                self.user.save(update_fields=['full_name'])
        return profile


class AccountSettingsForm(forms.ModelForm):
    """Privacy & account settings form."""

    full_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    class Meta:
        model = Profile
        fields = ['show_age', 'show_online_status', 'allow_messages_from']

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if user is not None:
            self.fields['full_name'].initial = user.full_name
            self.fields['email'].initial = user.email

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if self.user and User.objects.filter(email=email).exclude(pk=self.user.pk).exists():
            raise ValidationError('That email address is already in use.')
        return email

    def save(self, commit=True):
        profile = super().save(commit=commit)
        if self.user is not None:
            self.user.full_name = self.cleaned_data['full_name'].strip()
            self.user.email = self.cleaned_data['email']
            if commit:
                self.user.save(update_fields=['full_name', 'email'])
        return profile


class PhotoUploadForm(forms.ModelForm):
    """Upload additional profile photos."""

    class Meta:
        model = Photo
        fields = ['image', 'caption', 'is_primary']
        widgets = {
            'caption': forms.TextInput(attrs={'placeholder': 'Optional caption'}),
        }

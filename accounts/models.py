from datetime import date
from io import BytesIO
from PIL import Image
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import models
from django.utils import timezone


COUNTRIES = [
    'Kenya', 'Uganda', 'Tanzania', 'Rwanda', 'Ethiopia', 'South Africa',
    'Nigeria', 'Ghana', 'Cameroon', 'Egypt', 'Morocco', 'Botswana',
    'Namibia', 'Zambia', 'Zimbabwe', 'Malawi', 'Senegal', 'Ivory Coast',
    'DR Congo', 'Somalia', 'Burundi', 'South Sudan', 'United Kingdom',
    'United States', 'Canada', 'Germany', 'France', 'United Arab Emirates',
    'Australia', 'India', 'Other International',
]
COUNTRY_CHOICES = [(c, c) for c in COUNTRIES]


class UserManager(BaseUserManager):
    """Custom manager using email as the unique login identifier."""

    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('An email address is required.')
        email = self.normalize_email(email).lower()
        extra_fields.setdefault('is_active', True)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('admin_role', User.ADMIN_ROLE_SUPER)
        extra_fields.setdefault('full_name', 'Global Hearts Administrator')
        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Primary user model for members and platform administrators."""

    ADMIN_ROLE_NONE = 'none'
    ADMIN_ROLE_SUPER = 'super_admin'
    ADMIN_ROLE_MODERATOR = 'moderator'
    ADMIN_ROLE_FINANCE = 'finance_admin'
    ADMIN_ROLE_SUPPORT = 'support_admin'

    ADMIN_ROLE_CHOICES = [
        (ADMIN_ROLE_NONE, 'Member (No Admin Role)'),
        (ADMIN_ROLE_SUPER, 'Super Administrator'),
        (ADMIN_ROLE_MODERATOR, 'Safety Moderator'),
        (ADMIN_ROLE_FINANCE, 'Finance & Payments Admin'),
        (ADMIN_ROLE_SUPPORT, 'Customer Care & Support Admin'),
    ]

    email = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=150)
    admin_role = models.CharField(
        max_length=24,
        choices=ADMIN_ROLE_CHOICES,
        default=ADMIN_ROLE_NONE,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    class Meta:
        ordering = ['-date_joined']

    def __str__(self):
        return f'{self.full_name} ({self.email})'

    @property
    def is_platform_admin(self):
        return self.is_superuser or (self.is_staff and self.admin_role != self.ADMIN_ROLE_NONE)

    def has_admin_permission(self, area: str) -> bool:
        """Role-based access check for the custom administrator dashboard."""
        if self.is_superuser or self.admin_role == self.ADMIN_ROLE_SUPER:
            return True
        if not self.is_staff or self.admin_role == self.ADMIN_ROLE_NONE:
            return False
        role_map = {
            self.ADMIN_ROLE_FINANCE: {'overview', 'payments', 'memberships', 'pricing'},
            self.ADMIN_ROLE_MODERATOR: {'overview', 'members', 'reports', 'support'},
            self.ADMIN_ROLE_SUPPORT: {'overview', 'members', 'support', 'payments'},
        }
        return area in role_map.get(self.admin_role, set())


def calculate_age(dob: date) -> int | None:
    if not dob:
        return None
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class Profile(models.Model):
    """Member dating profile linked 1-to-1 with User."""

    GENDER_FEMALE = 'woman'
    GENDER_MALE = 'man'
    GENDER_CHOICES = [
        (GENDER_FEMALE, 'Woman'),
        (GENDER_MALE, 'Man'),
    ]

    INTERESTED_WOMEN = 'women'
    INTERESTED_MEN = 'men'
    INTERESTED_EVERYONE = 'everyone'
    INTERESTED_CHOICES = [
        (INTERESTED_EVERYONE, 'Everyone'),
        (INTERESTED_WOMEN, 'Women'),
        (INTERESTED_MEN, 'Men'),
    ]

    LOOKING_FOR_CHOICES = [
        ('relationship', 'Serious Relationship'),
        ('marriage', 'Marriage-Minded'),
        ('companionship', 'Meaningful Companionship'),
        ('friendship', 'Friendship First'),
    ]

    ALLOW_MESSAGES_CHOICES = [
        ('everyone', 'All Verified Singles'),
        ('paid_only', 'Paid Members Only'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=20, choices=GENDER_CHOICES, default=GENDER_FEMALE, db_index=True)
    interested_in = models.CharField(max_length=20, choices=INTERESTED_CHOICES, default=INTERESTED_EVERYONE)
    country = models.CharField(max_length=100, choices=COUNTRY_CHOICES, default='Kenya', db_index=True)
    city = models.CharField(max_length=100, blank=True)
    looking_for = models.CharField(max_length=30, choices=LOOKING_FOR_CHOICES, default='relationship')
    bio = models.TextField(blank=True)
    interests = models.CharField(max_length=255, blank=True, help_text='Comma-separated interests, e.g. Travel, Coffee, Music')
    agreed_to_terms = models.BooleanField(default=False)
    confirmed_18_plus = models.BooleanField(default=False)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    is_verified = models.BooleanField(default=False)
    is_suspended = models.BooleanField(default=False)
    suspension_reason = models.CharField(max_length=255, blank=True)
    show_age = models.BooleanField(default=True)
    show_online_status = models.BooleanField(default=True)
    allow_messages_from = models.CharField(max_length=20, choices=ALLOW_MESSAGES_CHOICES, default='everyone')
    last_seen_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user.full_name} — {self.country}'

    def clean(self):
        if self.date_of_birth:
            age = calculate_age(self.date_of_birth)
            if age is not None and age < 18:
                raise ValidationError({'date_of_birth': 'Members must be at least 18 years old.'})

    @property
    def age(self) -> int | None:
        return calculate_age(self.date_of_birth)

    @property
    def primary_photo(self):
        primary = self.photos.filter(is_primary=True, is_approved=True).first()
        if primary:
            return primary
        return self.photos.filter(is_approved=True).first()

    @property
    def is_online(self) -> bool:
        if not self.show_online_status or not self.last_seen_at:
            return False
        return (timezone.now() - self.last_seen_at).total_seconds() < 600

    @property
    def interests_list(self) -> list[str]:
        return [item.strip() for item in self.interests.split(',') if item.strip()]

    @property
    def has_active_membership(self) -> bool:
        return self.user.subscriptions.filter(
            status='active',
            expires_at__gt=timezone.now(),
        ).exists()


class Photo(models.Model):
    """Profile photo uploaded by a member."""

    profile = models.ForeignKey(Profile, on_delete=models.CASCADE, related_name='photos')
    image = models.ImageField(upload_to='profiles/%Y/%m/')
    is_primary = models.BooleanField(default=False)
    caption = models.CharField(max_length=140, blank=True)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-is_primary', '-created_at']

    def __str__(self):
        return f'Photo for {self.profile.user.full_name} (primary={self.is_primary})'

    def save(self, *args, **kwargs):
        if self.image and self._state.adding:
            try:
                self.image.file.seek(0)
                img = Image.open(self.image)
                if img.width > 1200 or img.height > 1500 or img.mode in ('RGBA', 'P'):
                    img = img.convert('RGB')
                    img.thumbnail((1200, 1500), Image.Resampling.LANCZOS)
                    buffer = BytesIO()
                    img.save(buffer, format='JPEG', quality=86, optimize=True)
                    base_name = self.image.name.rsplit('.', 1)[0].split('/')[-1]
                    self.image.save(f'{base_name}.jpg', ContentFile(buffer.getvalue()), save=False)
            except Exception:
                pass
        super().save(*args, **kwargs)
        if self.is_primary:
            Photo.objects.filter(profile=self.profile).exclude(pk=self.pk).update(is_primary=False)

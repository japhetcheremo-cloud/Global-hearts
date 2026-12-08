from datetime import timedelta
from django.conf import settings
from django.db import models
from django.utils import timezone


class MembershipPlan(models.Model):
    """Configurable membership tier (e.g., Global Hearts 30-Day Unlimited Messaging)."""

    name = models.CharField(max_length=100, default='Global Hearts Membership')
    slug = models.SlugField(unique=True, default='standard-30-days')
    description = models.TextField(
        default='Unlock unlimited private messaging, reply to every match, and enjoy priority support.'
    )
    duration_days = models.PositiveIntegerField(default=30)
    base_price_kes = models.DecimalField(max_digits=10, decimal_places=2, default=1000.00)
    features_text = models.TextField(
        default=(
            'Send unlimited private messages\n'
            'Reply to everyone who writes to you\n'
            'Browse all member profiles and photos\n'
            'Report & block tools and priority customer care'
        ),
        help_text='One feature per line',
    )
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['base_price_kes']

    def __str__(self):
        return f'{self.name} ({self.duration_days} days)'

    @property
    def features_list(self) -> list[str]:
        return [line.strip() for line in self.features_text.splitlines() if line.strip()]


class CountryPricing(models.Model):
    """Administrator-editable country pricing, currency, duration, and instructions."""

    country_name = models.CharField(max_length=100, unique=True)
    country_code = models.CharField(max_length=10, blank=True, default='')
    currency_code = models.CharField(max_length=10, default='KES')
    currency_symbol = models.CharField(max_length=12, default='KSh')
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=1000.00)
    duration_days = models.PositiveIntegerField(default=30)
    payment_instructions = models.TextField(
        default='Pay via M-Pesa Buy Goods (Till) using the Till number configured by our team, then submit your transaction code.'
    )
    is_kenya = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ['display_order', 'country_name']
        verbose_name = 'Country Pricing'
        verbose_name_plural = 'Country Pricing'

    def __str__(self):
        return f'{self.country_name} — {self.currency_symbol} {self.amount:,.0f} / {self.duration_days}d'

    @property
    def formatted_price(self) -> str:
        if self.amount == int(self.amount):
            return f'{self.currency_symbol} {int(self.amount):,}'
        return f'{self.currency_symbol} {self.amount:,.2f}'


class PaymentMethod(models.Model):
    """Configurable payment methods (M-Pesa Buy Goods Till, International Manual Payment)."""

    SCOPE_KENYA = 'kenya'
    SCOPE_INTERNATIONAL = 'international'
    SCOPE_ALL = 'all'
    SCOPE_CHOICES = [
        (SCOPE_KENYA, 'Kenya Only'),
        (SCOPE_INTERNATIONAL, 'International Only'),
        (SCOPE_ALL, 'All Countries'),
    ]

    name = models.CharField(max_length=100)
    code = models.SlugField(unique=True)
    country_scope = models.CharField(max_length=20, choices=SCOPE_CHOICES, default=SCOPE_ALL)
    till_number = models.CharField(max_length=50, blank=True, default='', help_text='M-Pesa Buy Goods Till Number')
    account_name = models.CharField(max_length=120, blank=True, default='GLOBAL HEARTS')
    instructions = models.TextField()
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class Subscription(models.Model):
    """Tracks member paid membership validity and expiry."""

    STATUS_ACTIVE = 'active'
    STATUS_EXPIRED = 'expired'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_EXPIRED, 'Expired'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT, related_name='subscriptions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)
    starts_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-expires_at']

    def __str__(self):
        return f'{self.user.email} — {self.status} until {self.expires_at:%Y-%m-%d}'

    @property
    def is_currently_active(self) -> bool:
        return self.status == self.STATUS_ACTIVE and self.expires_at > timezone.now()

    @classmethod
    def sync_expired(cls, user=None):
        """Mark elapsed active subscriptions as expired."""
        qs = cls.objects.filter(status=cls.STATUS_ACTIVE, expires_at__lte=timezone.now())
        if user is not None:
            qs = qs.filter(user=user)
        return qs.update(status=cls.STATUS_EXPIRED)

    @classmethod
    def activate_for_user(cls, user, plan: MembershipPlan, duration_days: int | None = None):
        """Extend an active subscription or create a fresh 30-day (or plan duration) subscription."""
        now = timezone.now()
        days = duration_days or plan.duration_days or 30
        cls.sync_expired(user=user)
        active = cls.objects.filter(user=user, status=cls.STATUS_ACTIVE, expires_at__gt=now).first()
        if active:
            active.expires_at = active.expires_at + timedelta(days=days)
            active.save(update_fields=['expires_at'])
            return active
        return cls.objects.create(
            user=user,
            plan=plan,
            status=cls.STATUS_ACTIVE,
            starts_at=now,
            expires_at=now + timedelta(days=days),
        )


class Payment(models.Model):
    """Manual payment submission verified by administrator before activating membership."""

    STATUS_PENDING = 'pending'
    STATUS_APPROVED = 'approved'
    STATUS_REJECTED = 'rejected'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending Verification'),
        (STATUS_APPROVED, 'Approved'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payments')
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT, related_name='payments')
    country_pricing = models.ForeignKey(CountryPricing, null=True, blank=True, on_delete=models.SET_NULL)
    payment_method = models.ForeignKey(PaymentMethod, null=True, blank=True, on_delete=models.SET_NULL)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='KES')
    transaction_reference = models.CharField(max_length=100, unique=True, db_index=True)
    payer_phone_or_note = models.CharField(max_length=160, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    admin_note = models.TextField(blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='reviewed_payments',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    subscription = models.ForeignKey(Subscription, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.transaction_reference} ({self.currency} {self.amount}) — {self.status}'

    def save(self, *args, **kwargs):
        if self.transaction_reference:
            self.transaction_reference = self.transaction_reference.strip().upper()
        super().save(*args, **kwargs)

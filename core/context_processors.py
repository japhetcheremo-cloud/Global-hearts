from django.utils import timezone
from billing.models import CountryPricing, MembershipPlan, PaymentMethod
from core.models import WebsiteSettings
from messaging.models import Message
from moderation.models import Notification


def site_context(request):
    """Inject dynamic branding, customer care URLs, pricing, and unread counts globally."""
    site_settings = WebsiteSettings.get_solo()
    kenya_pricing = CountryPricing.objects.filter(is_kenya=True, is_active=True).first()
    default_plan = MembershipPlan.objects.filter(is_active=True).first()
    mpesa_method = PaymentMethod.objects.filter(code='mpesa_till', is_active=True).first()

    unread_notifications_count = 0
    unread_messages_count = 0
    has_active_membership = False

    if request.user.is_authenticated:
        unread_notifications_count = Notification.objects.filter(
            user=request.user,
            is_read=False,
        ).count()
        unread_messages_count = Message.objects.filter(
            conversation__user_one=request.user,
            is_read=False,
        ).exclude(sender=request.user).count() + Message.objects.filter(
            conversation__user_two=request.user,
            is_read=False,
        ).exclude(sender=request.user).count()
        has_active_membership = request.user.subscriptions.filter(
            status='active',
            expires_at__gt=timezone.now(),
        ).exists()

    return {
        'site_settings': site_settings,
        'whatsapp_url': site_settings.whatsapp_url,
        'telegram_url': site_settings.telegram_url,
        'kenya_pricing': kenya_pricing,
        'default_plan': default_plan,
        'mpesa_method': mpesa_method,
        'unread_notifications_count': unread_notifications_count,
        'unread_messages_count': unread_messages_count,
        'has_active_membership': has_active_membership,
    }

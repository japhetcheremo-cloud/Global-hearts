from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils import timezone
from moderation.models import Notification
from .models import CountryPricing, MembershipPlan, Payment, PaymentMethod, Subscription


@login_required
def membership_status_view(request):
    """Display current membership status, country pricing, payment instructions, and submission form."""
    Subscription.sync_expired(user=request.user)
    active_sub = request.user.subscriptions.filter(status='active', expires_at__gt=timezone.now()).first()
    plan = MembershipPlan.objects.filter(is_active=True).first()
    countries = CountryPricing.objects.filter(is_active=True)
    mpesa = PaymentMethod.objects.filter(code='mpesa_till', is_active=True).first()
    intl_method = PaymentMethod.objects.filter(code='intl_support', is_active=True).first()

    user_country_name = getattr(getattr(request.user, 'profile', None), 'country', 'Kenya')
    selected_country = (
        countries.filter(country_name__iexact=user_country_name).first()
        or countries.filter(is_kenya=True).first()
        or countries.first()
    )
    pending_payments = request.user.payments.filter(status=Payment.STATUS_PENDING)

    return render(
        request,
        'billing/membership.html',
        {
            'active_sub': active_sub,
            'plan': plan,
            'countries': countries,
            'selected_country': selected_country,
            'mpesa': mpesa,
            'intl_method': intl_method,
            'pending_payments': pending_payments,
        },
    )


@login_required
def submit_payment_view(request):
    """Handle manual payment reference submission with duplicate reference protection."""
    if request.method != 'POST':
        return redirect('billing:membership')

    plan = MembershipPlan.objects.filter(is_active=True).first()
    if not plan:
        messages.error(request, 'No active membership plan is configured right now.')
        return redirect('billing:membership')

    country_id = request.POST.get('country_pricing_id')
    tx_ref = (request.POST.get('transaction_reference') or '').strip().upper()
    payer_note = (request.POST.get('payer_phone_or_note') or '').strip()

    if not tx_ref or len(tx_ref) < 4:
        messages.error(request, 'Please enter a valid payment transaction reference code.')
        return redirect('billing:membership')

    if Payment.objects.filter(transaction_reference__iexact=tx_ref).exists():
        messages.error(
            request,
            f'Transaction code "{tx_ref}" has already been submitted. Duplicate transaction references are not allowed.',
        )
        return redirect('billing:membership')

    country_pricing = CountryPricing.objects.filter(pk=country_id, is_active=True).first()
    if not country_pricing:
        country_pricing = CountryPricing.objects.filter(is_kenya=True, is_active=True).first()

    method_code = 'mpesa_till' if (country_pricing and country_pricing.is_kenya) else 'intl_support'
    payment_method = PaymentMethod.objects.filter(code=method_code).first()

    amount = country_pricing.amount if country_pricing else plan.base_price_kes
    currency = country_pricing.currency_code if country_pricing else 'KES'

    Payment.objects.create(
        user=request.user,
        plan=plan,
        country_pricing=country_pricing,
        payment_method=payment_method,
        amount=amount,
        currency=currency,
        transaction_reference=tx_ref,
        payer_phone_or_note=payer_note,
        status=Payment.STATUS_PENDING,
    )

    Notification.objects.create(
        user=request.user,
        title='Payment submitted for verification',
        body=f'We received your payment reference {tx_ref} ({currency} {amount}). Our team will verify and activate your membership shortly.',
        category='payment',
        link='/billing/history/',
    )

    messages.success(
        request,
        f'Payment reference {tx_ref} submitted! Our administrator team will verify it and activate your membership shortly.',
    )
    return redirect('billing:history')


@login_required
def payment_history_view(request):
    """Member payment & subscription history."""
    Subscription.sync_expired(user=request.user)
    payments = request.user.payments.select_related('plan', 'country_pricing', 'payment_method').all()
    subscriptions = request.user.subscriptions.select_related('plan').all()
    return render(
        request,
        'billing/history.html',
        {
            'payments': payments,
            'subscriptions': subscriptions,
        },
    )

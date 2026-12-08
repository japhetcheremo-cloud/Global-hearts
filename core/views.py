from django.contrib import messages
from django.shortcuts import redirect, render
from accounts.models import Profile
from billing.models import CountryPricing, MembershipPlan, PaymentMethod
from core.models import WebsiteSettings
from moderation.models import SupportTicket


def _parse_safety_cards(raw_text: str) -> list[dict]:
    blocks = [b.strip() for b in (raw_text or '').split('\n\n') if b.strip()]
    cards = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines() if line.strip()]
        if not lines:
            continue
        title = lines[0]
        body = ' '.join(lines[1:]) if len(lines) > 1 else ''
        cards.append({'title': title, 'body': body})
    return cards


def _parse_terms_sections(raw_text: str) -> list[dict]:
    return _parse_safety_cards(raw_text)


def home(request):
    """Public homepage mirroring the reference structure with Global Hearts pink branding."""
    featured_profiles = (
        Profile.objects.filter(is_suspended=False, user__is_active=True, photos__is_approved=True)
        .select_related('user')
        .prefetch_related('photos')
        .distinct()[:4]
    )
    return render(
        request,
        'core/home.html',
        {
            'featured_profiles': featured_profiles,
        },
    )


def pricing(request):
    """Public membership and country pricing calculator page."""
    countries = CountryPricing.objects.filter(is_active=True)
    plan = MembershipPlan.objects.filter(is_active=True).first()
    mpesa = PaymentMethod.objects.filter(code='mpesa_till', is_active=True).first()
    kenya = countries.filter(is_kenya=True).first() or countries.first()
    return render(
        request,
        'core/pricing.html',
        {
            'countries': countries,
            'plan': plan,
            'mpesa': mpesa,
            'default_country': kenya,
        },
    )


def safety(request):
    """Public safety guidelines page."""
    ws = WebsiteSettings.get_solo()
    cards = _parse_safety_cards(ws.safety_guidelines_content)
    return render(request, 'core/safety.html', {'safety_cards': cards})


def terms(request):
    """Public terms and conditions + refund policy page."""
    ws = WebsiteSettings.get_solo()
    sections = _parse_terms_sections(ws.terms_and_conditions_content)
    return render(request, 'core/terms.html', {'terms_sections': sections})


def contact(request):
    """Public customer care & support request page."""
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        subject = request.POST.get('subject', '').strip()
        tx_ref = request.POST.get('transaction_reference', '').strip()
        body = request.POST.get('message', '').strip()

        if not name or not email or not subject or not body:
            messages.error(request, 'Please fill in your name, email, subject, and message.')
        else:
            SupportTicket.objects.create(
                user=request.user if request.user.is_authenticated else None,
                name=name,
                email=email,
                subject=subject,
                transaction_reference=tx_ref,
                message=body,
            )
            messages.success(
                request,
                'Your support request has been received. Our Customer Care team will respond shortly.',
            )
            return redirect('core:contact')

    return render(request, 'core/contact.html')

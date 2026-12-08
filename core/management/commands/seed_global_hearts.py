from datetime import date, timedelta
from pathlib import Path
from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils import timezone
from accounts.models import Photo, Profile, User
from billing.models import CountryPricing, MembershipPlan, Payment, PaymentMethod, Subscription
from core.models import WebsiteSettings
from messaging.models import Conversation, Message
from moderation.models import Notification


COUNTRY_PRICING_SEED = [
    ('Kenya', 'KE', 'KES', 'KSh', 1000, 30, True, 1, 'Pay via M-Pesa Lipa na M-Pesa -> Buy Goods and Services using our official Till number below, then submit your M-Pesa transaction code.'),
    ('Uganda', 'UG', 'UGX', 'UGX', 28000, 30, False, 2, 'Tap Contact Customer Care on WhatsApp for MTN / Airtel Mobile Money payment instructions, then enter your transaction code below.'),
    ('Tanzania', 'TZ', 'TZS', 'TZS', 21000, 30, False, 3, 'Message Customer Care on WhatsApp for M-Pesa Tanzania / Tigo Pesa / Airtel Money details, then submit your reference code.'),
    ('Rwanda', 'RW', 'RWF', 'RWF', 11000, 30, False, 4, 'Message Customer Care on WhatsApp for MTN MoMo Rwanda payment details, then submit your transaction reference.'),
    ('Nigeria', 'NG', 'NGN', '₦', 12500, 30, False, 5, 'Contact Customer Care on WhatsApp for instant Nigerian bank transfer details, then submit your transfer reference.'),
    ('South Africa', 'ZA', 'ZAR', 'R', 150, 30, False, 6, 'Contact Customer Care on WhatsApp for EFT / Instant Pay details, then submit your payment reference.'),
    ('Ghana', 'GH', 'GHS', 'GH₵', 120, 30, False, 7, 'Contact Customer Care on WhatsApp for MTN Mobile Money Ghana details, then submit your transaction reference.'),
    ('Ethiopia', 'ET', 'ETB', 'ETB', 950, 30, False, 8, 'Contact Customer Care on WhatsApp for Telebirr / bank transfer guidance, then submit your reference.'),
    ('United Kingdom', 'GB', 'GBP', '£', 7, 30, False, 9, 'Contact Customer Care on WhatsApp for UK bank transfer / card payment guidance, then submit your reference.'),
    ('United States', 'US', 'USD', '$', 8, 30, False, 10, 'Contact Customer Care on WhatsApp for USD payment guidance, then submit your transaction reference.'),
    ('Canada', 'CA', 'CAD', 'CA$', 11, 30, False, 11, 'Contact Customer Care on WhatsApp for Interac / USD payment guidance, then submit your reference.'),
    ('United Arab Emirates', 'AE', 'AED', 'AED', 30, 30, False, 12, 'Contact Customer Care on WhatsApp for UAE transfer details, then submit your transaction reference.'),
    ('Other International', 'INTL', 'USD', '$', 8, 30, False, 99, 'Message our Customer Care team on WhatsApp or Telegram for payment options in your country, then submit your reference code.'),
]

SAMPLE_PROFILES = [
    {
        'email': 'amina@example.com',
        'full_name': 'Amina Wanjiku',
        'dob': date(1999, 6, 14),
        'gender': 'woman',
        'interested_in': 'men',
        'country': 'Kenya',
        'city': 'Nairobi',
        'looking_for': 'relationship',
        'bio': 'Architect who loves morning coffee in Kilimani, weekend road trips to Naivasha, and honest conversations about dreams and family.',
        'interests': 'Architecture, Coffee, Road Trips, Gospel & Jazz',
        'photo': 'amina-nairobi.jpg',
        'verified': True,
        'active_member': True,
    },
    {
        'email': 'brian@example.com',
        'full_name': 'Brian Ochieng',
        'dob': date(1996, 3, 22),
        'gender': 'man',
        'interested_in': 'women',
        'country': 'Kenya',
        'city': 'Nairobi',
        'looking_for': 'marriage',
        'bio': 'Software product lead based in Westlands. Warm, grounded, enjoys cooking Swahili dishes, running at Karura Forest, and building a peaceful home.',
        'interests': 'Tech, Running, Cooking, Travel',
        'photo': 'brian-nairobi.jpg',
        'verified': True,
        'active_member': True,
    },
    {
        'email': 'halima@example.com',
        'full_name': 'Halima Hassan',
        'dob': date(1998, 11, 5),
        'gender': 'woman',
        'interested_in': 'men',
        'country': 'Kenya',
        'city': 'Mombasa',
        'looking_for': 'relationship',
        'bio': 'Coastal soul working in hospitality. Looking for a kind, emotionally mature gentleman who values loyalty, laughter, and ocean sunsets.',
        'interests': 'Beach Walks, Hospitality, Reading, Photography',
        'photo': 'halima-mombasa.jpg',
        'verified': True,
        'active_member': False,
    },
    {
        'email': 'chidi@example.com',
        'full_name': 'Chidi Okafor',
        'dob': date(1994, 8, 19),
        'gender': 'man',
        'interested_in': 'women',
        'country': 'Nigeria',
        'city': 'Lagos',
        'looking_for': 'marriage',
        'bio': 'Entrepreneur and music lover splitting time between Lagos and Nairobi. Seeking a thoughtful, ambitious partner ready for something real.',
        'interests': 'Entrepreneurship, Afrobeats, Fine Dining, Fitness',
        'photo': 'chidi-lagos.jpg',
        'verified': True,
        'active_member': True,
    },
    {
        'email': 'zinhle@example.com',
        'full_name': 'Zinhle Mkhize',
        'dob': date(1997, 4, 28),
        'gender': 'woman',
        'interested_in': 'everyone',
        'country': 'South Africa',
        'city': 'Cape Town',
        'looking_for': 'companionship',
        'bio': 'Clinical nutritionist in Cape Town. I adore sunrise hikes, farmers markets, and meeting sincere people across the continent and beyond.',
        'interests': 'Wellness, Hiking, Wine Tasting, Art',
        'photo': 'zinhle-capetown.jpg',
        'verified': True,
        'active_member': False,
    },
    {
        'email': 'claire@example.com',
        'full_name': 'Claire Bennett',
        'dob': date(1996, 9, 9),
        'gender': 'woman',
        'interested_in': 'men',
        'country': 'United Kingdom',
        'city': 'London',
        'looking_for': 'relationship',
        'bio': 'Pediatric nurse with a soft spot for East Africa after volunteering in Eldoret. Looking for warmth, faith, humor, and genuine connection.',
        'interests': 'Healthcare, Volunteering, Baking, Nature Walks',
        'photo': 'claire-london.jpg',
        'verified': True,
        'active_member': True,
    },
]


class Command(BaseCommand):
    help = 'Seed Global Hearts settings, pricing, payment methods, admin account, and sample singles.'

    def handle(self, *args, **options):
        ws = WebsiteSettings.get_solo()
        if not ws.whatsapp_country_code and not ws.whatsapp_phone_number:
            ws.whatsapp_enabled = True
            ws.whatsapp_country_code = '254'
            ws.whatsapp_phone_number = '700000000'
            ws.whatsapp_display_name = 'WhatsApp Customer Care'
            ws.whatsapp_welcome_message = 'Hello Global Hearts Customer Care, I need assistance with my account.'
        if not ws.telegram_username:
            ws.telegram_enabled = True
            ws.telegram_username = 'GlobalHeartsCare'
            ws.telegram_display_name = 'Telegram Customer Care'
        if not ws.contact_email:
            ws.contact_email = 'care@globalhearts.app'
        ws.save()

        plan, _ = MembershipPlan.objects.get_or_create(
            slug='standard-30-days',
            defaults={
                'name': 'Global Hearts Membership',
                'duration_days': 30,
                'base_price_kes': 1000.00,
                'is_active': True,
            },
        )

        for name, code, curr, sym, amt, days, is_ke, order, instr in COUNTRY_PRICING_SEED:
            CountryPricing.objects.get_or_create(
                country_name=name,
                defaults={
                    'country_code': code,
                    'currency_code': curr,
                    'currency_symbol': sym,
                    'amount': amt,
                    'duration_days': days,
                    'is_kenya': is_ke,
                    'display_order': order,
                    'payment_instructions': instr,
                },
            )

        PaymentMethod.objects.get_or_create(
            code='mpesa_till',
            defaults={
                'name': 'M-Pesa Buy Goods (Till)',
                'country_scope': PaymentMethod.SCOPE_KENYA,
                'till_number': '000000',
                'account_name': 'GLOBAL HEARTS',
                'instructions': (
                    '1. Open M-Pesa on your phone and select Lipa na M-Pesa.\n'
                    '2. Choose Buy Goods and Services.\n'
                    '3. Enter the Till Number shown above and the membership amount.\n'
                    '4. Confirm with your M-Pesa PIN, then enter your M-Pesa transaction code (e.g. TJK8A12BCD) in the form below.'
                ),
            },
        )
        PaymentMethod.objects.get_or_create(
            code='intl_support',
            defaults={
                'name': 'International Payment (Customer Care)',
                'country_scope': PaymentMethod.SCOPE_INTERNATIONAL,
                'till_number': '',
                'account_name': 'GLOBAL HEARTS',
                'instructions': (
                    '1. Message our Customer Care team via WhatsApp or Telegram for local payment options in your country.\n'
                    '2. Complete your transfer and receive your payment reference.\n'
                    '3. Submit the payment reference code below for admin verification and instant 30-day activation.'
                ),
            },
        )

        admin_user, created = User.objects.get_or_create(
            email='admin@globalhearts.app',
            defaults={
                'full_name': 'Global Hearts Admin',
                'admin_role': User.ADMIN_ROLE_SUPER,
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if created:
            admin_user.set_password('AdminPass123!')
            admin_user.save()
            Profile.objects.get_or_create(
                user=admin_user,
                defaults={
                    'date_of_birth': date(1992, 1, 15),
                    'gender': 'woman',
                    'country': 'Kenya',
                    'city': 'Nairobi',
                    'bio': 'Official Global Hearts platform administrator.',
                    'agreed_to_terms': True,
                    'confirmed_18_plus': True,
                    'terms_accepted_at': timezone.now(),
                    'is_verified': True,
                },
            )

        seed_dir = Path(settings.MEDIA_ROOT) / 'profiles' / 'seed'
        created_users = []
        for item in SAMPLE_PROFILES:
            user, u_created = User.objects.get_or_create(
                email=item['email'],
                defaults={'full_name': item['full_name']},
            )
            if u_created:
                user.set_password('MemberPass123!')
                user.save()
            profile, _ = Profile.objects.get_or_create(
                user=user,
                defaults={
                    'date_of_birth': item['dob'],
                    'gender': item['gender'],
                    'interested_in': item['interested_in'],
                    'country': item['country'],
                    'city': item['city'],
                    'looking_for': item['looking_for'],
                    'bio': item['bio'],
                    'interests': item['interests'],
                    'agreed_to_terms': True,
                    'confirmed_18_plus': True,
                    'terms_accepted_at': timezone.now(),
                    'is_verified': item['verified'],
                    'last_seen_at': timezone.now() - timedelta(minutes=3),
                },
            )
            photo_path = seed_dir / item['photo']
            if not profile.photos.exists() and photo_path.exists():
                with open(photo_path, 'rb') as fh:
                    photo = Photo(profile=profile, is_primary=True, is_approved=True)
                    photo.image.save(item['photo'], File(fh), save=True)
            if item['active_member'] and not user.subscriptions.filter(status='active').exists():
                Subscription.activate_for_user(user, plan, duration_days=30)
            created_users.append(user)

        # Seed a sample conversation & payment so dashboards show realistic live state
        if len(created_users) >= 2:
            amina, brian = created_users[0], created_users[1]
            conv, c_created = Conversation.get_or_create_for_users(amina, brian)
            if c_created:
                Message.objects.create(
                    conversation=conv,
                    sender=brian,
                    body='Hi Amina! Your architecture work and love for Karura Forest caught my eye. How is your week going?',
                    is_read=True,
                    read_at=timezone.now(),
                )
                Message.objects.create(
                    conversation=conv,
                    sender=amina,
                    body='Hello Brian! Thank you so much, my week is going great. Which trail at Karura is your favorite?',
                    is_read=False,
                )
            if not Payment.objects.filter(user=brian).exists():
                ke_pricing = CountryPricing.objects.filter(is_kenya=True).first()
                mpesa = PaymentMethod.objects.filter(code='mpesa_till').first()
                sub = brian.subscriptions.filter(status='active').first()
                Payment.objects.create(
                    user=brian,
                    plan=plan,
                    country_pricing=ke_pricing,
                    payment_method=mpesa,
                    amount=1000,
                    currency='KES',
                    transaction_reference='GHSEED901KE',
                    payer_phone_or_note='0712345678',
                    status=Payment.STATUS_APPROVED,
                    reviewed_by=admin_user,
                    reviewed_at=timezone.now(),
                    subscription=sub,
                )
            if not Notification.objects.filter(user=brian).exists():
                Notification.objects.create(
                    user=brian,
                    title='Welcome to Global Hearts!',
                    body='Your 30-day membership is active. You can now enjoy unlimited private messaging.',
                    category='membership',
                    link='/billing/membership/',
                )

        self.stdout.write(self.style.SUCCESS('Global Hearts database seeded successfully.'))

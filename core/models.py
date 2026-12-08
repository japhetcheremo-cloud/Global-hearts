from urllib.parse import quote
from django.db import models


DEFAULT_SAFETY_GUIDELINES = """1. Never send money to another member
Global Hearts will never ask you to send money to another member, and no genuine match will pressure you for emergency cash, transport fare, or gifts. Report anyone who asks for money immediately.

2. Keep personal and financial details private
Protect your home address, workplace, ID numbers, M-Pesa PIN, and bank details. Keep early conversations inside Global Hearts private messaging until trust is built.

3. Watch for common warning signs
Be cautious of anyone who professes deep love immediately, refuses video calls, claims to be stranded abroad, or tries to rush you off the platform right away.

4. Meet safely in public places
For your first in-person meeting, choose a busy public cafe or restaurant during daytime, arrange your own transport, and let a trusted friend or family member know where you are going.

5. Block without guilt
If someone makes you uncomfortable, disrespectful, or pushy, use the one-click Block button immediately. Blocked members cannot view your profile or message you.

6. Report suspicious behavior
Every report is reviewed by our moderation team. Reporting protects you and keeps the entire Global Hearts community respectful and genuine."""


DEFAULT_TERMS_CONTENT = """1. Eligibility (18+ Only)
Global Hearts is strictly for adults aged 18 years and older. By registering, you confirm that you are at least 18 years old and that all profile details, photos, and age information you provide are truthful.

2. Free Registration & Membership
Creating an account and browsing member profiles on Global Hearts is free. Paid Membership unlocks unlimited private messaging for the active plan duration (30 days by default) once your payment is verified by our team.

3. Community Standards
We are a respectful community of genuine singles. Harassment, hate speech, nudity, impersonation, fake profiles, spam, and soliciting money from other members are strictly prohibited and result in permanent suspension.

4. Payments & Refunds
Manual payments (including M-Pesa Buy Goods Till and international transfers) are activated after our team verifies your unique transaction reference. Refund requests within 48 hours of activation may be reviewed by Customer Care if no private messages have been sent.

5. Privacy & Your Data
You control what appears on your profile, including age visibility, online status, and photo gallery. You may block members or request account deactivation at any time."""


class WebsiteSettings(models.Model):
    """Singleton CMS & Customer Care configuration editable from the Admin Dashboard."""

    site_name = models.CharField(max_length=80, default='GLOBAL HEARTS')
    site_tagline = models.CharField(max_length=160, default='Where genuine singles meet.')
    logo = models.ImageField(upload_to='site/', null=True, blank=True)

    announcement_active = models.BooleanField(default=False)
    announcement_text = models.CharField(max_length=255, blank=True)

    # Hero Section
    hero_badge_text = models.CharField(max_length=80, default='GENUINE SINGLES WORLDWIDE')
    hero_heading = models.CharField(max_length=140, default='Where genuine singles')
    hero_heading_emphasis = models.CharField(max_length=60, default='meet.')
    hero_description = models.TextField(
        default='Create your profile, discover genuine singles in Kenya, across Africa, and worldwide, and start real conversations.'
    )
    hero_image = models.ImageField(upload_to='site/', null=True, blank=True)

    # How It Works Section
    how_it_works_eyebrow = models.CharField(max_length=60, default='HOW IT WORKS')
    how_it_works_heading = models.CharField(
        max_length=160,
        default='Three simple steps to your next great conversation',
    )
    step_1_title = models.CharField(max_length=80, default='Create your profile')
    step_1_description = models.CharField(
        max_length=240,
        default="Sign up free, upload a clear photo, and share what you're looking for in a genuine partner.",
    )
    step_2_title = models.CharField(max_length=80, default='Discover singles')
    step_2_description = models.CharField(
        max_length=240,
        default='Browse verified profiles from Kenya, across Africa, and around the world at no cost.',
    )
    step_3_title = models.CharField(max_length=80, default='Start talking')
    step_3_description = models.CharField(
        max_length=240,
        default='Unlock membership to send private messages and get to know someone special at your own pace.',
    )

    # Our Promise Section
    promise_eyebrow = models.CharField(max_length=60, default='OUR PROMISE')
    promise_heading = models.CharField(
        max_length=160,
        default='Built on honesty, so love has room to grow',
    )
    promise_description = models.TextField(
        default="Global Hearts is a respectful members' community. You decide who to talk to — we keep the space safe, genuine, and welcoming."
    )
    promise_1_title = models.CharField(max_length=80, default='Real people only')
    promise_1_description = models.CharField(
        max_length=220,
        default='Every profile belongs to a real member aged 18+. We never pad our community with fake profiles.',
    )
    promise_2_title = models.CharField(max_length=80, default='Free to join')
    promise_2_description = models.CharField(
        max_length=220,
        default='Registration and profile discovery are completely free. Upgrade only when you are ready to message.',
    )
    promise_3_title = models.CharField(max_length=80, default='Report & block')
    promise_3_description = models.CharField(
        max_length=220,
        default='One tap to block or report anyone. Our moderation team reviews every report promptly.',
    )

    # Membership & CTA Section
    membership_eyebrow = models.CharField(max_length=60, default='MEMBERSHIP')
    membership_summary = models.TextField(
        default='Joining and browsing are free. Paid membership unlocks unlimited private messaging. Outside Kenya you pay the equivalent value in your local currency.'
    )
    customer_care_heading = models.CharField(max_length=80, default='Need help?')
    customer_care_description = models.CharField(
        max_length=220,
        default='Our customer care team is ready to assist you on WhatsApp and Telegram.',
    )
    final_cta_heading = models.CharField(max_length=120, default='Your story could start')
    final_cta_emphasis = models.CharField(max_length=40, default='today.')
    final_cta_subheading = models.CharField(
        max_length=180,
        default='Create your free profile in under two minutes.',
    )

    # Public Pages Content
    safety_guidelines_intro = models.CharField(
        max_length=240,
        default='A few simple habits protect your heart, your money, and your privacy.',
    )
    safety_guidelines_content = models.TextField(default=DEFAULT_SAFETY_GUIDELINES)
    terms_and_conditions_content = models.TextField(default=DEFAULT_TERMS_CONTENT)
    contact_heading = models.CharField(max_length=100, default="We're here to help")
    contact_subheading = models.CharField(
        max_length=220,
        default='Questions about your account, membership, or a payment? Message our team any time.',
    )
    contact_email = models.EmailField(blank=True, default='')
    contact_note = models.TextField(
        default='When asking about a payment, include your account email and transaction reference code. Our team will never ask for your password, PIN, or money beyond your membership fee.'
    )

    # Footer
    footer_description = models.TextField(
        default='A respectful place for genuine singles to meet, talk, and build something real — in Kenya, across Africa, and around the world.'
    )
    footer_copyright_note = models.CharField(
        max_length=240,
        default='© 2026 GLOBAL HEARTS. Members must be 18+. Never send money to another member.',
    )

    # Dynamic WhatsApp Settings (Admin-configurable, never hardcoded)
    whatsapp_enabled = models.BooleanField(default=False)
    whatsapp_country_code = models.CharField(max_length=10, blank=True, default='', help_text='Digits only, e.g. 254')
    whatsapp_phone_number = models.CharField(max_length=30, blank=True, default='', help_text='Phone number without leading 0 or +')
    whatsapp_display_name = models.CharField(max_length=80, default='WhatsApp Customer Care')
    whatsapp_welcome_message = models.CharField(
        max_length=300,
        blank=True,
        default='Hello Global Hearts Customer Care, I need assistance with my account.',
    )

    # Dynamic Telegram Settings (Admin-configurable, never hardcoded)
    telegram_enabled = models.BooleanField(default=False)
    telegram_username = models.CharField(max_length=80, blank=True, default='', help_text='Telegram username without @')
    telegram_display_name = models.CharField(max_length=80, default='Telegram Customer Care')

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Website Settings'
        verbose_name_plural = 'Website Settings'

    def __str__(self):
        return f'{self.site_name} Settings'

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def whatsapp_clean_digits(self) -> str:
        cc = ''.join(ch for ch in (self.whatsapp_country_code or '') if ch.isdigit())
        num = ''.join(ch for ch in (self.whatsapp_phone_number or '') if ch.isdigit()).lstrip('0')
        if not cc and not num:
            return ''
        return f'{cc}{num}'

    @property
    def whatsapp_url(self) -> str:
        if not self.whatsapp_enabled:
            return ''
        digits = self.whatsapp_clean_digits
        if not digits:
            return ''
        base = f'https://wa.me/{digits}'
        if self.whatsapp_welcome_message:
            return f'{base}?text={quote(self.whatsapp_welcome_message)}'
        return base

    @property
    def whatsapp_formatted_number(self) -> str:
        digits = self.whatsapp_clean_digits
        return f'+{digits}' if digits else ''

    @property
    def telegram_clean_username(self) -> str:
        return (self.telegram_username or '').strip().lstrip('@')

    @property
    def telegram_url(self) -> str:
        if not self.telegram_enabled:
            return ''
        uname = self.telegram_clean_username
        if not uname:
            return ''
        return f'https://t.me/{uname}'

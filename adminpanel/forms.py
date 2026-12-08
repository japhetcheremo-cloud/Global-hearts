from django import forms
from billing.models import CountryPricing, MembershipPlan, PaymentMethod
from core.models import WebsiteSettings


class WebsiteContentForm(forms.ModelForm):
    """CMS form allowing administrators to edit branding, hero, copy, safety, terms, and footer."""

    class Meta:
        model = WebsiteSettings
        fields = [
            'site_name',
            'site_tagline',
            'logo',
            'announcement_active',
            'announcement_text',
            'hero_badge_text',
            'hero_heading',
            'hero_heading_emphasis',
            'hero_description',
            'hero_image',
            'how_it_works_eyebrow',
            'how_it_works_heading',
            'step_1_title',
            'step_1_description',
            'step_2_title',
            'step_2_description',
            'step_3_title',
            'step_3_description',
            'promise_eyebrow',
            'promise_heading',
            'promise_description',
            'promise_1_title',
            'promise_1_description',
            'promise_2_title',
            'promise_2_description',
            'promise_3_title',
            'promise_3_description',
            'membership_eyebrow',
            'membership_summary',
            'customer_care_heading',
            'customer_care_description',
            'final_cta_heading',
            'final_cta_emphasis',
            'final_cta_subheading',
            'safety_guidelines_intro',
            'safety_guidelines_content',
            'terms_and_conditions_content',
            'contact_heading',
            'contact_subheading',
            'contact_email',
            'contact_note',
            'footer_description',
            'footer_copyright_note',
        ]
        widgets = {
            'hero_description': forms.Textarea(attrs={'rows': 3}),
            'promise_description': forms.Textarea(attrs={'rows': 3}),
            'membership_summary': forms.Textarea(attrs={'rows': 3}),
            'safety_guidelines_content': forms.Textarea(attrs={'rows': 10}),
            'terms_and_conditions_content': forms.Textarea(attrs={'rows': 10}),
            'contact_note': forms.Textarea(attrs={'rows': 3}),
            'footer_description': forms.Textarea(attrs={'rows': 3}),
        }


class CustomerCareChannelsForm(forms.ModelForm):
    """Dedicated WhatsApp & Telegram customer care configuration form."""

    class Meta:
        model = WebsiteSettings
        fields = [
            'whatsapp_enabled',
            'whatsapp_country_code',
            'whatsapp_phone_number',
            'whatsapp_display_name',
            'whatsapp_welcome_message',
            'telegram_enabled',
            'telegram_username',
            'telegram_display_name',
        ]
        widgets = {
            'whatsapp_welcome_message': forms.Textarea(attrs={'rows': 2}),
        }


class MembershipPlanForm(forms.ModelForm):
    class Meta:
        model = MembershipPlan
        fields = ['name', 'duration_days', 'base_price_kes', 'description', 'features_text', 'is_active']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 2}),
            'features_text': forms.Textarea(attrs={'rows': 4}),
        }


class CountryPricingForm(forms.ModelForm):
    class Meta:
        model = CountryPricing
        fields = [
            'country_name',
            'country_code',
            'currency_code',
            'currency_symbol',
            'amount',
            'duration_days',
            'payment_instructions',
            'is_kenya',
            'is_active',
            'display_order',
        ]
        widgets = {
            'payment_instructions': forms.Textarea(attrs={'rows': 2}),
        }


class PaymentMethodForm(forms.ModelForm):
    class Meta:
        model = PaymentMethod
        fields = ['name', 'till_number', 'account_name', 'instructions', 'is_active']
        widgets = {
            'instructions': forms.Textarea(attrs={'rows': 4}),
        }

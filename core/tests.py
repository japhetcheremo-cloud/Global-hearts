from datetime import date, timedelta
from io import BytesIO
from PIL import Image
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from accounts.models import Photo, Profile, User
from adminpanel.models import AdminActivityLog
from billing.models import CountryPricing, MembershipPlan, Payment, PaymentMethod, Subscription
from core.models import WebsiteSettings
from messaging.models import Conversation, Message
from moderation.models import BlockedMember, Notification, Report, SupportTicket


def make_test_image(name='avatar.jpg', color=(214, 51, 132)):
    buf = BytesIO()
    Image.new('RGB', (320, 400), color).save(buf, format='JPEG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/jpeg')


class GlobalHeartsFullSystemTests(TestCase):
    def setUp(self):
        self.ws = WebsiteSettings.get_solo()
        self.ws.whatsapp_enabled = True
        self.ws.whatsapp_country_code = '254'
        self.ws.whatsapp_phone_number = '711223344'
        self.ws.whatsapp_welcome_message = 'Hello Global Hearts'
        self.ws.telegram_enabled = True
        self.ws.telegram_username = 'GlobalHeartsOfficial'
        self.ws.save()

        self.plan = MembershipPlan.objects.create(
            name='Global Hearts 30 Days',
            slug='standard-30-days',
            duration_days=30,
            base_price_kes=1000,
        )
        self.kenya = CountryPricing.objects.create(
            country_name='Kenya',
            country_code='KE',
            currency_code='KES',
            currency_symbol='KSh',
            amount=1000,
            duration_days=30,
            is_kenya=True,
        )
        self.uganda = CountryPricing.objects.create(
            country_name='Uganda',
            country_code='UG',
            currency_code='UGX',
            currency_symbol='UGX',
            amount=28000,
            duration_days=30,
            is_kenya=False,
        )
        self.mpesa = PaymentMethod.objects.create(
            name='M-Pesa Buy Goods (Till)',
            code='mpesa_till',
            country_scope='kenya',
            till_number='887766',
            instructions='Pay to Till 887766',
        )

        self.admin = User.objects.create_superuser(
            email='superadmin@globalhearts.app',
            password='StrongAdminPassword1!',
            full_name='Super Admin',
        )
        self.finance_admin = User.objects.create_user(
            email='finance@globalhearts.app',
            password='FinancePassword1!',
            full_name='Finance Officer',
            admin_role=User.ADMIN_ROLE_FINANCE,
            is_staff=True,
        )

        self.alice = User.objects.create_user(
            email='alice@example.com',
            password='AlicePassword1!',
            full_name='Alice Kamau',
        )
        self.alice_profile = Profile.objects.create(
            user=self.alice,
            date_of_birth=date(1998, 5, 10),
            gender='woman',
            country='Kenya',
            city='Nairobi',
            bio='Love coffee and travel.',
            agreed_to_terms=True,
            confirmed_18_plus=True,
        )
        Photo.objects.create(profile=self.alice_profile, image=make_test_image('alice.jpg'), is_primary=True)

        self.bob = User.objects.create_user(
            email='bob@example.com',
            password='BobPassword1!',
            full_name='Bob Mugisha',
        )
        self.bob_profile = Profile.objects.create(
            user=self.bob,
            date_of_birth=date(1993, 2, 14),
            gender='man',
            country='Uganda',
            city='Kampala',
            bio='Architect in Kampala.',
            agreed_to_terms=True,
            confirmed_18_plus=True,
        )
        Photo.objects.create(profile=self.bob_profile, image=make_test_image('bob.jpg'), is_primary=True)

    def test_public_pages_and_dynamic_contact_links(self):
        for url_name in ('core:home', 'core:pricing', 'core:safety', 'core:terms', 'core:contact'):
            resp = self.client.get(reverse(url_name))
            self.assertEqual(resp.status_code, 200)

        home_html = self.client.get(reverse('core:home')).content.decode()
        self.assertIn('GLOBAL HEARTS', home_html)
        self.assertIn('https://wa.me/254711223344', home_html)
        self.assertIn('https://t.me/GlobalHeartsOfficial', home_html)

    def test_registration_enforces_18_plus_and_creates_profile_with_photo(self):
        # Under-18 rejected
        underage_dob = (date.today() - timedelta(days=365 * 16)).isoformat()
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'Young User',
                'email': 'young@example.com',
                'password': 'ValidPassword123!',
                'confirm_password': 'ValidPassword123!',
                'date_of_birth': underage_dob,
                'gender': 'woman',
                'country': 'Kenya',
                'profile_photo': make_test_image(),
                'confirmed_18_plus': 'on',
                'agreed_to_terms': 'on',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(User.objects.filter(email='young@example.com').exists())

        # Valid 18+ user succeeds
        adult_dob = (date.today() - timedelta(days=365 * 24)).isoformat()
        resp = self.client.post(
            reverse('accounts:register'),
            {
                'full_name': 'Grace Wambui',
                'email': 'grace@example.com',
                'password': 'ValidPassword123!',
                'confirm_password': 'ValidPassword123!',
                'date_of_birth': adult_dob,
                'gender': 'woman',
                'country': 'Kenya',
                'city': 'Nakuru',
                'profile_photo': make_test_image('grace.jpg'),
                'confirmed_18_plus': 'on',
                'agreed_to_terms': 'on',
            },
        )
        self.assertRedirects(resp, reverse('discovery:dashboard'))
        grace = User.objects.get(email='grace@example.com')
        self.assertTrue(grace.profile.photos.exists())
        self.assertTrue(grace.profile.confirmed_18_plus)

    def test_login_logout_and_password_reset(self):
        client = Client()
        resp = client.post(
            reverse('accounts:login'),
            {'email': 'alice@example.com', 'password': 'AlicePassword1!'},
        )
        self.assertRedirects(resp, reverse('discovery:dashboard'))

        resp = client.post(reverse('accounts:password_reset'), {'email': 'alice@example.com'})
        self.assertRedirects(resp, reverse('accounts:password_reset_done'))

        resp = client.post(reverse('accounts:logout'))
        self.assertRedirects(resp, reverse('core:home'))

    def test_profile_edit_and_photo_management(self):
        self.client.force_login(self.alice)
        self.client.post(
            reverse('accounts:my_profile'),
            {
                'full_name': 'Alice Kamau Updated',
                'gender': 'woman',
                'interested_in': 'men',
                'country': 'Kenya',
                'city': 'Mombasa',
                'looking_for': 'marriage',
                'bio': 'Updated bio here.',
                'interests': 'Reading, Beach',
            },
        )
        self.alice.refresh_from_db()
        self.assertEqual(self.alice.full_name, 'Alice Kamau Updated')

        resp = self.client.post(
            reverse('accounts:upload_photo'),
            {'image': make_test_image('second.jpg'), 'caption': 'Beach', 'is_primary': 'on'},
        )
        self.assertRedirects(resp, reverse('accounts:my_profile'))
        self.assertEqual(self.alice_profile.photos.count(), 2)
        self.assertEqual(self.alice_profile.photos.filter(is_primary=True).count(), 1)

    def test_discover_filtering_and_blocking(self):
        self.client.force_login(self.alice)
        resp = self.client.get(reverse('discovery:discover'), {'country': 'Uganda', 'gender': 'man'})
        self.assertContains(resp, 'Bob Mugisha')

        resp_ke = self.client.get(reverse('discovery:discover'), {'country': 'Kenya'})
        self.assertNotContains(resp_ke, 'Bob Mugisha')

        # Age filter
        resp_age = self.client.get(reverse('discovery:discover'), {'min_age': '30', 'max_age': '45'})
        self.assertContains(resp_age, 'Bob Mugisha')

        # Blocking hides member from discovery and profile view
        self.client.post(reverse('moderation:block', args=[self.bob.pk]), follow=True)
        self.assertTrue(BlockedMember.is_blocked_between(self.alice, self.bob))
        resp_after_block = self.client.get(reverse('discovery:discover'))
        self.assertNotIn(self.bob_profile, resp_after_block.context['profiles'])
        self.assertNotContains(resp_after_block, 'Bob Mugisha')

    def test_payment_submission_duplicate_prevention_approval_and_expiry(self):
        self.client.force_login(self.alice)

        # Free user cannot send message
        conv, _ = Conversation.get_or_create_for_users(self.alice, self.bob)
        resp = self.client.post(reverse('messaging:chat_detail', args=[conv.pk]), {'body': 'Hi Bob!'})
        self.assertRedirects(resp, reverse('billing:membership'))
        self.assertEqual(Message.objects.count(), 0)

        # Submit payment
        resp = self.client.post(
            reverse('billing:submit_payment'),
            {
                'country_pricing_id': self.kenya.pk,
                'transaction_reference': 'tjk999xyz',
                'payer_phone_or_note': '0712345678',
            },
        )
        self.assertRedirects(resp, reverse('billing:history'))
        pay = Payment.objects.get(transaction_reference='TJK999XYZ')
        self.assertEqual(pay.status, Payment.STATUS_PENDING)

        # Duplicate transaction reference rejected (case-insensitive)
        resp_dup = self.client.post(
            reverse('billing:submit_payment'),
            {
                'country_pricing_id': self.kenya.pk,
                'transaction_reference': 'TJK999XYZ',
            },
        )
        self.assertRedirects(resp_dup, reverse('billing:membership'))
        self.assertEqual(Payment.objects.count(), 1)

        # Finance admin approves payment -> activates 30-day membership
        self.client.force_login(self.finance_admin)
        resp_app = self.client.post(reverse('adminpanel:approve_payment', args=[pay.pk]))
        self.assertRedirects(resp_app, reverse('adminpanel:payments'))
        pay.refresh_from_db()
        self.assertEqual(pay.status, Payment.STATUS_APPROVED)
        self.assertTrue(self.alice_profile.has_active_membership)
        self.assertTrue(Notification.objects.filter(user=self.alice, category='membership').exists())

        # Now Alice can send private messages
        self.client.force_login(self.alice)
        resp_msg = self.client.post(reverse('messaging:chat_detail', args=[conv.pk]), {'body': 'Hello Bob, lovely profile!'})
        self.assertRedirects(resp_msg, reverse('messaging:chat_detail', args=[conv.pk]))
        self.assertEqual(Message.objects.count(), 1)

        # Bob views chat -> unread becomes read
        self.client.force_login(self.bob)
        self.client.get(reverse('messaging:chat_detail', args=[conv.pk]))
        self.assertFalse(Message.objects.filter(is_read=False).exists())

        # Membership expiry disables messaging again
        sub = self.alice.subscriptions.first()
        sub.expires_at = timezone.now() - timedelta(minutes=1)
        sub.save(update_fields=['expires_at'])
        Subscription.sync_expired(user=self.alice)
        sub.refresh_from_db()
        self.assertEqual(sub.status, Subscription.STATUS_EXPIRED)
        self.assertFalse(self.alice_profile.has_active_membership)

    def test_admin_roles_cms_and_dynamic_whatsapp_telegram_updates(self):
        # Finance admin blocked from CMS
        self.client.force_login(self.finance_admin)
        resp_denied = self.client.get(reverse('adminpanel:cms'))
        self.assertRedirects(resp_denied, reverse('discovery:dashboard'))

        # Super admin updates WhatsApp, Telegram, and CMS
        self.client.force_login(self.admin)
        self.client.post(
            reverse('adminpanel:care_settings'),
            {
                'whatsapp_enabled': 'on',
                'whatsapp_country_code': '254',
                'whatsapp_phone_number': '799887766',
                'whatsapp_display_name': 'GH Care WA',
                'whatsapp_welcome_message': 'Hi Team',
                'telegram_enabled': 'on',
                'telegram_username': '@NewGlobalHeartsTG',
                'telegram_display_name': 'GH Care TG',
            },
        )
        home_html = self.client.get(reverse('core:home')).content.decode()
        self.assertIn('https://wa.me/254799887766', home_html)
        self.assertIn('https://t.me/NewGlobalHeartsTG', home_html)
        self.assertNotIn('711223344', home_html)

        # Disabling WhatsApp hides WhatsApp link everywhere
        self.client.post(
            reverse('adminpanel:care_settings'),
            {
                'whatsapp_country_code': '254',
                'whatsapp_phone_number': '799887766',
                'whatsapp_display_name': 'GH Care WA',
                'telegram_enabled': 'on',
                'telegram_username': 'NewGlobalHeartsTG',
                'telegram_display_name': 'GH Care TG',
            },
        )
        contact_html = self.client.get(reverse('core:contact')).content.decode()
        self.assertNotIn('https://wa.me/', contact_html)
        self.assertIn('https://t.me/NewGlobalHeartsTG', contact_html)

        # CMS update changes hero heading and announcement
        self.client.post(
            reverse('adminpanel:cms'),
            {
                'site_name': 'GLOBAL HEARTS',
                'site_tagline': 'Where genuine singles meet.',
                'announcement_active': 'on',
                'announcement_text': 'Welcome Weekend Promo!',
                'hero_badge_text': 'GENUINE SINGLES',
                'hero_heading': 'Find real love',
                'hero_heading_emphasis': 'today.',
                'hero_description': 'Discover singles across Africa.',
                'how_it_works_eyebrow': 'HOW IT WORKS',
                'how_it_works_heading': 'Three steps',
                'step_1_title': 'Step 1', 'step_1_description': 'Desc 1',
                'step_2_title': 'Step 2', 'step_2_description': 'Desc 2',
                'step_3_title': 'Step 3', 'step_3_description': 'Desc 3',
                'promise_eyebrow': 'OUR PROMISE', 'promise_heading': 'Honest space',
                'promise_description': 'Respectful.',
                'promise_1_title': 'P1', 'promise_1_description': 'D1',
                'promise_2_title': 'P2', 'promise_2_description': 'D2',
                'promise_3_title': 'P3', 'promise_3_description': 'D3',
                'membership_eyebrow': 'MEMBERSHIP', 'membership_summary': 'Summary',
                'customer_care_heading': 'Need help?', 'customer_care_description': 'Chat with us.',
                'final_cta_heading': 'Start', 'final_cta_emphasis': 'now.', 'final_cta_subheading': 'Join free.',
                'safety_guidelines_intro': 'Stay safe.', 'safety_guidelines_content': 'Tip 1\nBody 1',
                'terms_and_conditions_content': 'Terms\nBody',
                'contact_heading': 'Help', 'contact_subheading': 'Message us',
                'contact_note': 'Note', 'footer_description': 'Footer desc',
                'footer_copyright_note': 'Copyright',
            },
        )
        updated_home = self.client.get(reverse('core:home')).content.decode()
        self.assertIn('Welcome Weekend Promo!', updated_home)
        self.assertIn('Find real love', updated_home)
        self.assertTrue(AdminActivityLog.objects.exists())

    def test_reporting_and_support_tickets(self):
        self.client.force_login(self.alice)
        self.client.post(
            reverse('moderation:report', args=[self.bob.pk]),
            {
                'category': 'scam_money_request',
                'description': 'Asked for bus fare.',
                'also_block': 'on',
            },
        )
        report = Report.objects.get(reported_user=self.bob)
        self.assertTrue(BlockedMember.is_blocked_between(self.alice, self.bob))

        # Admin resolves report & suspends Bob
        self.client.force_login(self.admin)
        self.client.post(
            reverse('adminpanel:resolve_report', args=[report.pk]),
            {'status': 'resolved', 'resolution_note': 'Confirmed', 'suspend_user': 'on'},
        )
        self.bob_profile.refresh_from_db()
        self.assertTrue(self.bob_profile.is_suspended)

        # Support ticket
        self.client.force_login(self.alice)
        self.client.post(
            reverse('moderation:support'),
            {'subject': 'Need help', 'message': 'Checking my account'},
        )
        ticket = SupportTicket.objects.get(user=self.alice)
        self.client.force_login(self.admin)
        self.client.post(
            reverse('adminpanel:reply_ticket', args=[ticket.pk]),
            {'status': 'resolved', 'admin_reply': 'Sorted!'},
        )
        ticket.refresh_from_db()
        self.assertEqual(ticket.status, SupportTicket.STATUS_RESOLVED)
        self.assertEqual(ticket.admin_reply, 'Sorted!')

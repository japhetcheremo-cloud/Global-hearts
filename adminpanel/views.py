from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from accounts.models import Profile, User
from billing.models import CountryPricing, MembershipPlan, Payment, PaymentMethod, Subscription
from core.models import WebsiteSettings
from moderation.models import Notification, Report, SupportTicket
from .decorators import admin_area_required
from .forms import (
    CountryPricingForm,
    CustomerCareChannelsForm,
    MembershipPlanForm,
    PaymentMethodForm,
    WebsiteContentForm,
)
from .models import AdminActivityLog


@admin_area_required('overview')
def overview_view(request):
    Subscription.sync_expired()
    stats = {
        'total_members': User.objects.filter(is_staff=False).count(),
        'active_memberships': Subscription.objects.filter(status='active', expires_at__gt=timezone.now()).count(),
        'pending_payments': Payment.objects.filter(status=Payment.STATUS_PENDING).count(),
        'open_reports': Report.objects.filter(status__in=[Report.STATUS_OPEN, Report.STATUS_REVIEW]).count(),
        'open_tickets': SupportTicket.objects.filter(status__in=[SupportTicket.STATUS_OPEN, SupportTicket.STATUS_IN_PROGRESS]).count(),
    }
    pending_payments = Payment.objects.filter(status=Payment.STATUS_PENDING).select_related('user', 'country_pricing')[:5]
    recent_logs = AdminActivityLog.objects.select_related('admin_user')[:8]
    return render(
        request,
        'adminpanel/overview.html',
        {
            'stats': stats,
            'pending_payments': pending_payments,
            'recent_logs': recent_logs,
        },
    )


@admin_area_required('members')
def members_view(request):
    q = request.GET.get('q', '').strip()
    qs = User.objects.select_related('profile').all()
    if q:
        qs = qs.filter(Q(full_name__icontains=q) | Q(email__icontains=q) | Q(profile__country__icontains=q))
    return render(
        request,
        'adminpanel/members.html',
        {
            'members': qs,
            'q': q,
            'admin_roles': User.ADMIN_ROLE_CHOICES,
        },
    )


@admin_area_required('members')
def toggle_verify_member_view(request, user_id):
    if request.method == 'POST':
        target = get_object_or_404(User, pk=user_id)
        profile, _ = Profile.objects.get_or_create(user=target)
        profile.is_verified = not profile.is_verified
        profile.save(update_fields=['is_verified'])
        state = 'Verified' if profile.is_verified else 'Unverified'
        AdminActivityLog.record(request, f'{state} member profile', 'User', target.pk, target.email)
        messages.success(request, f'{target.full_name} marked as {state}.')
    return redirect('adminpanel:members')


@admin_area_required('members')
def toggle_suspend_member_view(request, user_id):
    if request.method == 'POST':
        target = get_object_or_404(User, pk=user_id)
        if target == request.user:
            messages.error(request, 'You cannot suspend your own account.')
            return redirect('adminpanel:members')
        profile, _ = Profile.objects.get_or_create(user=target)
        profile.is_suspended = not profile.is_suspended
        profile.suspension_reason = request.POST.get('reason', '').strip() if profile.is_suspended else ''
        profile.save(update_fields=['is_suspended', 'suspension_reason'])
        action = 'Suspended member' if profile.is_suspended else 'Unsuspended member'
        AdminActivityLog.record(request, action, 'User', target.pk, target.email)
        messages.info(request, f'{action}: {target.full_name}.')
    return redirect('adminpanel:members')


@admin_area_required('roles')
def update_member_role_view(request, user_id):
    if request.method == 'POST':
        target = get_object_or_404(User, pk=user_id)
        role = request.POST.get('admin_role', User.ADMIN_ROLE_NONE)
        valid_roles = {choice[0] for choice in User.ADMIN_ROLE_CHOICES}
        if role in valid_roles:
            target.admin_role = role
            target.is_staff = role != User.ADMIN_ROLE_NONE or target.is_superuser
            target.save(update_fields=['admin_role', 'is_staff'])
            AdminActivityLog.record(request, f'Updated admin role to {role}', 'User', target.pk, target.email)
            messages.success(request, f'Role updated for {target.full_name}.')
    return redirect('adminpanel:members')


@admin_area_required('payments')
def payments_view(request):
    status_filter = request.GET.get('status', '').strip()
    qs = Payment.objects.select_related('user', 'plan', 'country_pricing', 'payment_method', 'reviewed_by').all()
    if status_filter:
        qs = qs.filter(status=status_filter)
    return render(
        request,
        'adminpanel/payments.html',
        {'payments': qs, 'status_filter': status_filter},
    )


@admin_area_required('payments')
def approve_payment_view(request, payment_id):
    if request.method == 'POST':
        with transaction.atomic():
            payment = get_object_or_404(Payment.objects.select_for_update(), pk=payment_id)
            if payment.status == Payment.STATUS_APPROVED:
                messages.info(request, 'This payment has already been approved.')
                return redirect('adminpanel:payments')
            days = payment.country_pricing.duration_days if payment.country_pricing else payment.plan.duration_days
            sub = Subscription.activate_for_user(payment.user, payment.plan, duration_days=days)
            payment.status = Payment.STATUS_APPROVED
            payment.reviewed_by = request.user
            payment.reviewed_at = timezone.now()
            payment.subscription = sub
            payment.admin_note = request.POST.get('admin_note', '').strip() or 'Verified and activated.'
            payment.save()

            Notification.objects.create(
                user=payment.user,
                title='Membership Activated!',
                body=f'Your payment {payment.transaction_reference} has been verified. Your membership is active until {sub.expires_at:%b %d, %Y}.',
                category='membership',
                link='/billing/membership/',
            )
            AdminActivityLog.record(
                request,
                'Approved payment & activated membership',
                'Payment',
                payment.pk,
                f'{payment.transaction_reference} for {payment.user.email} ({days} days)',
            )
            messages.success(request, f'Payment {payment.transaction_reference} approved and membership activated!')
    return redirect('adminpanel:payments')


@admin_area_required('payments')
def reject_payment_view(request, payment_id):
    if request.method == 'POST':
        payment = get_object_or_404(Payment, pk=payment_id)
        note = request.POST.get('admin_note', '').strip() or 'Transaction reference could not be verified.'
        payment.status = Payment.STATUS_REJECTED
        payment.admin_note = note
        payment.reviewed_by = request.user
        payment.reviewed_at = timezone.now()
        payment.save()

        Notification.objects.create(
            user=payment.user,
            title='Payment verification update',
            body=f'Payment {payment.transaction_reference} could not be approved: {note}',
            category='payment',
            link='/billing/history/',
        )
        AdminActivityLog.record(
            request,
            'Rejected payment',
            'Payment',
            payment.pk,
            f'{payment.transaction_reference}: {note}',
        )
        messages.warning(request, f'Payment {payment.transaction_reference} rejected.')
    return redirect('adminpanel:payments')


@admin_area_required('memberships')
def memberships_view(request):
    Subscription.sync_expired()
    plan = MembershipPlan.objects.first()
    if request.method == 'POST' and plan:
        plan_form = MembershipPlanForm(request.POST, instance=plan)
        if plan_form.is_valid():
            plan_form.save()
            AdminActivityLog.record(request, 'Updated membership plan', 'MembershipPlan', plan.pk, plan.name)
            messages.success(request, 'Membership plan updated.')
            return redirect('adminpanel:memberships')
    else:
        plan_form = MembershipPlanForm(instance=plan)

    subscriptions = Subscription.objects.select_related('user', 'plan').all()
    return render(
        request,
        'adminpanel/memberships.html',
        {
            'plan': plan,
            'plan_form': plan_form,
            'subscriptions': subscriptions,
        },
    )


@admin_area_required('memberships')
def subscription_action_view(request, sub_id):
    if request.method == 'POST':
        sub = get_object_or_404(Subscription, pk=sub_id)
        action = request.POST.get('action')
        if action == 'extend':
            Subscription.activate_for_user(sub.user, sub.plan, duration_days=sub.plan.duration_days)
            AdminActivityLog.record(request, 'Extended subscription', 'Subscription', sub.pk, sub.user.email)
            messages.success(request, f'Extended membership for {sub.user.full_name}.')
        elif action == 'expire':
            sub.status = Subscription.STATUS_EXPIRED
            sub.expires_at = timezone.now()
            sub.save(update_fields=['status', 'expires_at'])
            AdminActivityLog.record(request, 'Expired subscription manually', 'Subscription', sub.pk, sub.user.email)
            messages.info(request, f'Membership marked expired for {sub.user.full_name}.')
    return redirect('adminpanel:memberships')


@admin_area_required('pricing')
def pricing_settings_view(request):
    countries = CountryPricing.objects.all()
    methods = PaymentMethod.objects.all()
    new_country_form = CountryPricingForm()

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'update_method':
            method = get_object_or_404(PaymentMethod, pk=request.POST.get('method_id'))
            m_form = PaymentMethodForm(request.POST, instance=method)
            if m_form.is_valid():
                m_form.save()
                AdminActivityLog.record(request, f'Updated payment method {method.name}', 'PaymentMethod', method.pk, f'Till: {method.till_number}')
                messages.success(request, f'{method.name} settings updated.')
                return redirect('adminpanel:pricing')
        elif form_type == 'update_country':
            cp = get_object_or_404(CountryPricing, pk=request.POST.get('country_id'))
            c_form = CountryPricingForm(request.POST, instance=cp)
            if c_form.is_valid():
                c_form.save()
                AdminActivityLog.record(request, f'Updated country pricing {cp.country_name}', 'CountryPricing', cp.pk, cp.formatted_price)
                messages.success(request, f'{cp.country_name} pricing updated.')
                return redirect('adminpanel:pricing')
        elif form_type == 'add_country':
            new_country_form = CountryPricingForm(request.POST)
            if new_country_form.is_valid():
                cp = new_country_form.save()
                AdminActivityLog.record(request, f'Added country pricing {cp.country_name}', 'CountryPricing', cp.pk, cp.formatted_price)
                messages.success(request, f'Added pricing for {cp.country_name}.')
                return redirect('adminpanel:pricing')

    return render(
        request,
        'adminpanel/pricing.html',
        {
            'countries': countries,
            'methods': methods,
            'new_country_form': new_country_form,
        },
    )


@admin_area_required('reports')
def reports_view(request):
    reports = Report.objects.select_related('reporter', 'reported_user', 'message', 'resolved_by').all()
    return render(request, 'adminpanel/reports.html', {'reports': reports})


@admin_area_required('reports')
def resolve_report_view(request, report_id):
    if request.method == 'POST':
        report = get_object_or_404(Report, pk=report_id)
        new_status = request.POST.get('status', Report.STATUS_RESOLVED)
        note = request.POST.get('resolution_note', '').strip()
        suspend_user = request.POST.get('suspend_user') == 'on'

        report.status = new_status
        report.resolution_note = note
        report.resolved_by = request.user
        report.resolved_at = timezone.now()
        report.save()

        if suspend_user and hasattr(report.reported_user, 'profile'):
            report.reported_user.profile.is_suspended = True
            report.reported_user.profile.suspension_reason = f'Suspended via safety report #{report.pk}'
            report.reported_user.profile.save(update_fields=['is_suspended', 'suspension_reason'])

        AdminActivityLog.record(
            request,
            f'Updated report #{report.pk} to {new_status}',
            'Report',
            report.pk,
            f'Suspend={suspend_user}',
        )
        messages.success(request, f'Report #{report.pk} updated.')
    return redirect('adminpanel:reports')


@admin_area_required('support')
def support_requests_view(request):
    tickets = SupportTicket.objects.select_related('user', 'replied_by').all()
    return render(request, 'adminpanel/support.html', {'tickets': tickets})


@admin_area_required('support')
def reply_ticket_view(request, ticket_id):
    if request.method == 'POST':
        ticket = get_object_or_404(SupportTicket, pk=ticket_id)
        ticket.status = request.POST.get('status', SupportTicket.STATUS_RESOLVED)
        ticket.admin_reply = request.POST.get('admin_reply', '').strip()
        ticket.replied_by = request.user
        ticket.save()

        if ticket.user:
            Notification.objects.create(
                user=ticket.user,
                title=f'Support reply: {ticket.subject}',
                body=ticket.admin_reply or 'Your support request has been updated.',
                category='system',
                link='/moderation/support/',
            )
        AdminActivityLog.record(request, f'Replied to support ticket #{ticket.pk}', 'SupportTicket', ticket.pk, ticket.status)
        messages.success(request, f'Support ticket #{ticket.pk} updated.')
    return redirect('adminpanel:support')


@admin_area_required('cms')
def cms_view(request):
    ws = WebsiteSettings.get_solo()
    if request.method == 'POST':
        form = WebsiteContentForm(request.POST, request.FILES, instance=ws)
        if form.is_valid():
            form.save()
            AdminActivityLog.record(request, 'Updated website content & CMS settings', 'WebsiteSettings', ws.pk, ws.site_name)
            messages.success(request, 'Website content and branding updated across the entire platform.')
            return redirect('adminpanel:cms')
    else:
        form = WebsiteContentForm(instance=ws)
    return render(request, 'adminpanel/cms.html', {'form': form, 'ws': ws})


@admin_area_required('cms')
def care_settings_view(request):
    ws = WebsiteSettings.get_solo()
    if request.method == 'POST':
        form = CustomerCareChannelsForm(request.POST, instance=ws)
        if form.is_valid():
            form.save()
            AdminActivityLog.record(
                request,
                'Updated WhatsApp & Telegram customer care links',
                'WebsiteSettings',
                ws.pk,
                f'WA={ws.whatsapp_url} | TG={ws.telegram_url}',
            )
            messages.success(request, 'Customer care WhatsApp & Telegram links updated everywhere on the website.')
            return redirect('adminpanel:care_settings')
    else:
        form = CustomerCareChannelsForm(instance=ws)
    return render(request, 'adminpanel/care_settings.html', {'form': form, 'ws': ws})


@admin_area_required('overview')
def logs_view(request):
    logs = AdminActivityLog.objects.select_related('admin_user')[:200]
    return render(request, 'adminpanel/logs.html', {'logs': logs})

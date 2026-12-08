from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from accounts.models import User
from messaging.models import Message
from .models import BlockedMember, Notification, Report, SupportTicket


@login_required
def notifications_view(request):
    items = Notification.objects.filter(user=request.user)
    return render(request, 'moderation/notifications.html', {'notifications': items})


@login_required
def mark_notifications_read_view(request):
    if request.method == 'POST':
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        messages.success(request, 'All notifications marked as read.')
    return redirect('moderation:notifications')


@login_required
def blocked_members_view(request):
    blocks = BlockedMember.objects.filter(blocker=request.user).select_related('blocked', 'blocked__profile')
    return render(request, 'moderation/blocked.html', {'blocks': blocks})


@login_required
def block_member_view(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        return redirect('discovery:discover')
    if request.method == 'POST':
        reason = request.POST.get('reason', '').strip()
        BlockedMember.objects.get_or_create(
            blocker=request.user,
            blocked=target,
            defaults={'reason': reason},
        )
        messages.info(request, f'{target.full_name} has been blocked and can no longer view or message you.')
        return redirect('moderation:blocked')
    return redirect('discovery:discover')


@login_required
def unblock_member_view(request, user_id):
    if request.method == 'POST':
        BlockedMember.objects.filter(blocker=request.user, blocked_id=user_id).delete()
        messages.success(request, 'Member unblocked.')
    return redirect('moderation:blocked')


@login_required
def report_member_view(request, user_id):
    target = get_object_or_404(User, pk=user_id)
    if target == request.user:
        return redirect('discovery:discover')

    msg_obj = None
    msg_id = request.GET.get('message_id') or request.POST.get('message_id')
    if msg_id and str(msg_id).isdigit():
        msg_obj = Message.objects.filter(pk=int(msg_id)).first()

    if request.method == 'POST':
        category = request.POST.get('category', 'other')
        description = request.POST.get('description', '').strip()
        also_block = request.POST.get('also_block') == 'on'
        if not description:
            messages.error(request, 'Please describe what happened so our moderation team can investigate.')
        else:
            Report.objects.create(
                reporter=request.user,
                reported_user=target,
                message=msg_obj,
                category=category,
                description=description,
            )
            if also_block:
                BlockedMember.objects.get_or_create(
                    blocker=request.user,
                    blocked=target,
                    defaults={'reason': f'Blocked when reporting ({category})'},
                )
            messages.success(request, 'Thank you. Your safety report has been submitted to our moderation team.')
            return redirect('discovery:discover')

    return render(
        request,
        'moderation/report.html',
        {
            'target_user': target,
            'reported_message': msg_obj,
            'categories': Report.CATEGORY_CHOICES,
        },
    )


@login_required
def member_support_view(request):
    if request.method == 'POST':
        subject = request.POST.get('subject', '').strip()
        tx_ref = request.POST.get('transaction_reference', '').strip()
        body = request.POST.get('message', '').strip()
        if not subject or not body:
            messages.error(request, 'Please enter a subject and message for Customer Care.')
        else:
            SupportTicket.objects.create(
                user=request.user,
                name=request.user.full_name,
                email=request.user.email,
                subject=subject,
                transaction_reference=tx_ref,
                message=body,
            )
            messages.success(request, 'Support ticket submitted. Our Customer Care team will reply soon.')
            return redirect('moderation:support')

    tickets = SupportTicket.objects.filter(user=request.user)
    return render(request, 'moderation/support.html', {'tickets': tickets})

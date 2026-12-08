from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from accounts.models import User
from billing.models import Subscription
from moderation.models import BlockedMember, Notification
from .models import Conversation, Message


def _build_conversation_summaries(user):
    conversations = Conversation.for_user(user).select_related('user_one', 'user_two')
    items = []
    for conv in conversations:
        other = conv.other_participant(user)
        if BlockedMember.is_blocked_between(user, other):
            continue
        last_msg = conv.messages.order_by('-created_at').first()
        unread = conv.messages.filter(is_read=False).exclude(sender=user).count()
        items.append(
            {
                'conversation': conv,
                'other': other,
                'last_message': last_msg,
                'unread_count': unread,
            }
        )
    return items


@login_required
def inbox_view(request):
    """Member private messaging conversation list."""
    Subscription.sync_expired(user=request.user)
    items = _build_conversation_summaries(request.user)
    return render(request, 'messaging/inbox.html', {'conversations': items})


@login_required
def start_conversation_view(request, user_id):
    """Create or open a private conversation with another member."""
    target = get_object_or_404(User, pk=user_id, is_active=True)
    if target == request.user:
        return redirect('messaging:inbox')
    if hasattr(target, 'profile') and target.profile.is_suspended:
        messages.warning(request, 'This member is currently unavailable.')
        return redirect('discovery:discover')
    if BlockedMember.is_blocked_between(request.user, target):
        messages.warning(request, 'You cannot message this member because one of you has blocked the other.')
        return redirect('discovery:discover')

    conv, _ = Conversation.get_or_create_for_users(request.user, target)
    return redirect('messaging:chat_detail', conversation_id=conv.pk)


@login_required
def chat_detail_view(request, conversation_id):
    """Private chat thread with timestamps, unread tracking, and membership gate."""
    Subscription.sync_expired(user=request.user)
    conv = get_object_or_404(Conversation, pk=conversation_id)
    if not conv.includes_user(request.user):
        messages.error(request, 'You do not have access to this conversation.')
        return redirect('messaging:inbox')

    other = conv.other_participant(request.user)
    is_blocked = BlockedMember.is_blocked_between(request.user, other)
    has_membership = request.user.subscriptions.filter(status='active', expires_at__gt=timezone.now()).exists()

    # Mark incoming messages as read
    conv.messages.filter(is_read=False).exclude(sender=request.user).update(
        is_read=True,
        read_at=timezone.now(),
    )

    if request.method == 'POST':
        if is_blocked:
            messages.error(request, 'Messaging is disabled because a block is active between you and this member.')
            return redirect('messaging:chat_detail', conversation_id=conv.pk)
        if not has_membership:
            messages.warning(request, 'An active 30-day Membership is required to send private messages.')
            return redirect('billing:membership')
        body = request.POST.get('body', '').strip()
        if not body:
            messages.error(request, 'Please type a message before sending.')
        else:
            Message.objects.create(conversation=conv, sender=request.user, body=body)
            conv.save(update_fields=['updated_at'])
            Notification.objects.create(
                user=other,
                title=f'New message from {request.user.full_name}',
                body=body[:120],
                category='message',
                link=f'/messages/{conv.pk}/',
            )
            return redirect('messaging:chat_detail', conversation_id=conv.pk)

    thread = conv.messages.select_related('sender').all()
    summaries = _build_conversation_summaries(request.user)

    return render(
        request,
        'messaging/chat_detail.html',
        {
            'conversation': conv,
            'other_user': other,
            'thread': thread,
            'conversations': summaries,
            'is_blocked': is_blocked,
            'has_membership': has_membership,
        },
    )

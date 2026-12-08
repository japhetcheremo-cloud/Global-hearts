from datetime import date
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from accounts.models import COUNTRIES, Profile
from billing.models import Subscription
from messaging.models import Conversation
from moderation.models import BlockedMember, Notification


def _blocked_user_ids(user) -> set[int]:
    ids = set(BlockedMember.objects.filter(blocker=user).values_list('blocked_id', flat=True))
    ids.update(BlockedMember.objects.filter(blocked=user).values_list('blocker_id', flat=True))
    return ids


@login_required
def dashboard_view(request):
    """Member dashboard overview."""
    Subscription.sync_expired(user=request.user)
    profile, _ = Profile.objects.get_or_create(user=request.user)
    active_sub = request.user.subscriptions.filter(status='active', expires_at__gt=timezone.now()).first()
    blocked_ids = _blocked_user_ids(request.user)

    recommended = (
        Profile.objects.filter(is_suspended=False, user__is_active=True)
        .exclude(user=request.user)
        .exclude(user_id__in=blocked_ids)
        .select_related('user')
        .prefetch_related('photos')[:4]
    )
    recent_notifications = Notification.objects.filter(user=request.user)[:4]
    conversations_count = Conversation.for_user(request.user).count()

    return render(
        request,
        'discovery/dashboard.html',
        {
            'profile': profile,
            'active_sub': active_sub,
            'recommended': recommended,
            'recent_notifications': recent_notifications,
            'conversations_count': conversations_count,
        },
    )


@login_required
def discover_view(request):
    """Browse, search, and filter genuine singles by country, age, and gender."""
    blocked_ids = _blocked_user_ids(request.user)
    qs = (
        Profile.objects.filter(is_suspended=False, user__is_active=True)
        .exclude(user=request.user)
        .exclude(user_id__in=blocked_ids)
        .select_related('user')
        .prefetch_related('photos')
    )

    country = request.GET.get('country', '').strip()
    gender = request.GET.get('gender', '').strip()
    min_age = request.GET.get('min_age', '').strip()
    max_age = request.GET.get('max_age', '').strip()
    q = request.GET.get('q', '').strip()

    if country:
        qs = qs.filter(country__iexact=country)
    if gender in ('woman', 'man'):
        qs = qs.filter(gender=gender)
    if q:
        qs = qs.filter(
            Q(user__full_name__icontains=q)
            | Q(city__icontains=q)
            | Q(country__icontains=q)
            | Q(bio__icontains=q)
            | Q(interests__icontains=q)
        )

    today = date.today()
    if min_age.isdigit():
        age_min = max(18, int(min_age))
        max_dob = date(today.year - age_min, today.month, today.day)
        qs = qs.filter(date_of_birth__lte=max_dob)
    if max_age.isdigit():
        age_max = min(105, int(max_age))
        min_dob = date(today.year - age_max - 1, today.month, today.day)
        qs = qs.filter(date_of_birth__gte=min_dob)

    return render(
        request,
        'discovery/discover.html',
        {
            'profiles': qs,
            'countries': COUNTRIES,
            'filters': {
                'country': country,
                'gender': gender,
                'min_age': min_age,
                'max_age': max_age,
                'q': q,
            },
        },
    )


@login_required
def member_detail_view(request, profile_id):
    """View individual member profile."""
    profile = get_object_or_404(
        Profile.objects.select_related('user').prefetch_related('photos'),
        pk=profile_id,
    )
    if profile.user == request.user:
        return redirect('accounts:my_profile')
    if profile.is_suspended or not profile.user.is_active:
        messages.warning(request, 'This profile is currently unavailable.')
        return redirect('discovery:discover')
    if BlockedMember.is_blocked_between(request.user, profile.user):
        messages.warning(request, 'This member profile is not accessible due to a block.')
        return redirect('discovery:discover')

    return render(request, 'discovery/member_detail.html', {'member_profile': profile})

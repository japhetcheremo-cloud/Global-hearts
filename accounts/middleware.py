from django.utils import timezone


class UpdateLastSeenMiddleware:
    """Update authenticated member's last_seen_at timestamp cleanly."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            profile = request.user.profile
            now = timezone.now()
            if not profile.last_seen_at or (now - profile.last_seen_at).total_seconds() > 120:
                type(profile).objects.filter(pk=profile.pk).update(last_seen_at=now)
        return self.get_response(request)

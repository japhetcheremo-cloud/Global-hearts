from functools import wraps
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def admin_area_required(area: str):
    """Ensure the authenticated user has role permission for the requested admin area."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.has_admin_permission(area):
                messages.error(request, 'Administrator permission is required to access that area.')
                return redirect('discovery:dashboard')
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator

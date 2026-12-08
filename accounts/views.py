from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from moderation.models import Notification
from .forms import (
    AccountSettingsForm,
    LoginForm,
    PhotoUploadForm,
    ProfileUpdateForm,
    RegistrationForm,
)
from .models import Photo, Profile, User


def register_view(request):
    if request.user.is_authenticated:
        return redirect('discovery:dashboard')

    if request.method == 'POST':
        form = RegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            with transaction.atomic():
                user = User.objects.create_user(
                    email=form.cleaned_data['email'],
                    password=form.cleaned_data['password'],
                    full_name=form.cleaned_data['full_name'].strip(),
                )
                profile = Profile.objects.create(
                    user=user,
                    date_of_birth=form.cleaned_data['date_of_birth'],
                    gender=form.cleaned_data['gender'],
                    country=form.cleaned_data['country'],
                    city=form.cleaned_data.get('city', '').strip(),
                    agreed_to_terms=True,
                    confirmed_18_plus=True,
                    terms_accepted_at=timezone.now(),
                    last_seen_at=timezone.now(),
                )
                Photo.objects.create(
                    profile=profile,
                    image=form.cleaned_data['profile_photo'],
                    is_primary=True,
                    is_approved=True,
                )
                Notification.objects.create(
                    user=user,
                    title='Welcome to Global Hearts!',
                    body='Your profile is live. Complete your bio and start discovering genuine singles today.',
                    category='system',
                    link='/discover/',
                )
            login(request, user)
            messages.success(request, 'Welcome to Global Hearts! Your free profile has been created.')
            return redirect('discovery:dashboard')
    else:
        form = RegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('discovery:dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data['user']
            login(request, user)
            messages.success(request, f'Welcome back, {user.full_name}!')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            if user.is_platform_admin:
                return redirect('adminpanel:overview')
            return redirect('discovery:dashboard')
    else:
        form = LoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next_url': next_url})


def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been signed out safely.')
    else:
        logout(request)
    return redirect('core:home')


@login_required
def my_profile_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('accounts:my_profile')
    else:
        form = ProfileUpdateForm(instance=profile, user=request.user)

    photo_form = PhotoUploadForm()
    photos = profile.photos.all()
    return render(
        request,
        'accounts/my_profile.html',
        {
            'profile': profile,
            'form': form,
            'photo_form': photo_form,
            'photos': photos,
        },
    )


@login_required
def upload_photo_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = PhotoUploadForm(request.POST, request.FILES)
        if form.is_valid():
            photo = form.save(commit=False)
            photo.profile = profile
            if not profile.photos.exists():
                photo.is_primary = True
            photo.save()
            messages.success(request, 'Photo uploaded successfully.')
        else:
            messages.error(request, 'Please select a valid image file to upload.')
    return redirect('accounts:my_profile')


@login_required
def set_primary_photo_view(request, photo_id):
    if request.method == 'POST':
        photo = get_object_or_404(Photo, pk=photo_id, profile__user=request.user)
        photo.is_primary = True
        photo.save()
        messages.success(request, 'Primary profile photo updated.')
    return redirect('accounts:my_profile')


@login_required
def delete_photo_view(request, photo_id):
    if request.method == 'POST':
        photo = get_object_or_404(Photo, pk=photo_id, profile__user=request.user)
        was_primary = photo.is_primary
        photo.delete()
        if was_primary:
            replacement = Photo.objects.filter(profile__user=request.user).first()
            if replacement:
                replacement.is_primary = True
                replacement.save()
        messages.info(request, 'Photo removed from your gallery.')
    return redirect('accounts:my_profile')


@login_required
def account_settings_view(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = AccountSettingsForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Account and privacy settings saved.')
            return redirect('accounts:settings')
    else:
        form = AccountSettingsForm(instance=profile, user=request.user)

    return render(request, 'accounts/settings.html', {'form': form, 'profile': profile})

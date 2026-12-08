from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Photo, Profile, User


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 0


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('email', 'full_name', 'admin_role', 'is_staff', 'is_active', 'date_joined')
    list_filter = ('admin_role', 'is_staff', 'is_active')
    search_fields = ('email', 'full_name')
    ordering = ('-date_joined',)
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        ('Personal Info', {'fields': ('full_name',)}),
        ('Permissions & Roles', {'fields': ('admin_role', 'is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important Dates', {'fields': ('last_login', 'date_joined')}),
    )
    add_fieldsets = (
        (None, {'classes': ('wide',), 'fields': ('email', 'full_name', 'password1', 'password2', 'admin_role', 'is_staff')}),
    )


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'gender', 'country', 'city', 'age', 'is_verified', 'is_suspended', 'created_at')
    list_filter = ('gender', 'country', 'is_verified', 'is_suspended')
    search_fields = ('user__full_name', 'user__email', 'city', 'country')
    inlines = [PhotoInline]


@admin.register(Photo)
class PhotoAdmin(admin.ModelAdmin):
    list_display = ('profile', 'is_primary', 'is_approved', 'created_at')
    list_filter = ('is_primary', 'is_approved')

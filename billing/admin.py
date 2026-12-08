from django.contrib import admin
from .models import CountryPricing, MembershipPlan, Payment, PaymentMethod, Subscription


@admin.register(MembershipPlan)
class MembershipPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'duration_days', 'base_price_kes', 'is_active')


@admin.register(CountryPricing)
class CountryPricingAdmin(admin.ModelAdmin):
    list_display = ('country_name', 'currency_code', 'currency_symbol', 'amount', 'duration_days', 'is_kenya', 'is_active')
    list_filter = ('is_kenya', 'is_active')
    search_fields = ('country_name', 'currency_code')


@admin.register(PaymentMethod)
class PaymentMethodAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'country_scope', 'till_number', 'is_active')


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'status', 'starts_at', 'expires_at')
    list_filter = ('status',)
    search_fields = ('user__email', 'user__full_name')


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('transaction_reference', 'user', 'currency', 'amount', 'status', 'created_at')
    list_filter = ('status', 'currency')
    search_fields = ('transaction_reference', 'user__email', 'user__full_name')

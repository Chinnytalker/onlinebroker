"""Admin registration for the custom user model."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = (
        'username', 'email', 'display_name', 'account_tier',
        'is_verified', 'is_staff', 'created_at',
    )
    list_filter = ('account_tier', 'is_verified', 'is_staff', 'is_superuser', 'is_active')
    search_fields = ('username', 'email', 'first_name', 'last_name')
    ordering = ('-created_at',)

    fieldsets = UserAdmin.fieldsets + (
        ('Trading profile', {
            'fields': ('phone', 'country', 'is_verified', 'account_tier'),
        }),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Trading profile', {
            'fields': ('email', 'first_name', 'last_name', 'country'),
        }),
    )

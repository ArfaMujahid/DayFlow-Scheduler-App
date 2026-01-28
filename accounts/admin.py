from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserSettings


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    """Custom user admin"""
    list_display = ('email', 'username', 'first_name', 'last_name', 'is_premium', 'is_staff')
    list_filter = ('is_premium', 'is_staff', 'is_superuser', 'groups')
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering = ('email',)

    fieldsets = (
        (None, {'fields': ('email', 'username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'avatar_url')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'is_premium', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'username', 'password1', 'password2'),
        }),
    )


@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    """User settings admin"""
    list_display = ('user', 'theme', 'start_of_day_hour', 'is_24_hour', 'auto_apply_defaults')
    list_filter = ('theme', 'is_24_hour', 'auto_apply_defaults', 'delete_calendar_events')
    search_fields = ('user__email', 'user__username')
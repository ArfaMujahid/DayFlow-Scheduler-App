from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom user model"""
    google_id = models.CharField(max_length=100, blank=True, null=True, unique=True)
    avatar_url = models.URLField(blank=True, null=True)
    is_premium = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.email


class UserSettings(models.Model):
    """User settings and preferences"""
    THEME_CHOICES = [
        ('light', 'Light'),
        ('dark', 'Dark'),
        ('system', 'System'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='settings')
    default_activity = models.ForeignKey('activities.Activity', on_delete=models.SET_NULL,
                                        null=True, blank=True, related_name='default_for_users')
    default_reminders = models.JSONField(default=list, blank=True)
    auto_apply_defaults = models.BooleanField(default=False)
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default='system')
    start_of_day_hour = models.IntegerField(default=0)
    is_24_hour = models.BooleanField(default=True)
    show_ended_blocks = models.BooleanField(default=True)
    default_calendar_id = models.CharField(max_length=255, blank=True, null=True)
    delete_calendar_events = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email} - Settings"
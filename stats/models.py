from django.db import models
from django.conf import settings


class TimeTrackingSession(models.Model):
    """Time tracking session for blocks"""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='time_tracking_sessions')
    block = models.ForeignKey('schedule.Block', on_delete=models.SET_NULL, null=True, blank=True)
    activity = models.ForeignKey('activities.Activity', on_delete=models.CASCADE, related_name='time_tracking_sessions')
    start_timestamp = models.DateTimeField()
    end_timestamp = models.DateTimeField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.email} - {self.activity.name} - {self.start_timestamp}"

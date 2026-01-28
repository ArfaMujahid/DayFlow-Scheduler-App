from datetime import time

from django.conf import settings
from django.db import models


class Block(models.Model):
    """Time block for scheduling"""
    SOURCE_CHOICES = [
        ('manual', 'Manual'),
        ('template_applied', 'Template Applied'),
        ('imported_external', 'Imported External'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='blocks')
    date = models.DateField()
    start_time_minutes = models.IntegerField()  # Minutes from midnight
    end_time_minutes = models.IntegerField()
    title = models.CharField(max_length=200, blank=True, null=True)
    activities = models.ManyToManyField('activities.Activity', related_name='blocks')
    tags = models.ManyToManyField('activities.Tag', related_name='blocks', blank=True)
    notes = models.TextField(blank=True, null=True)
    location = models.CharField(max_length=200, blank=True, null=True)
    is_locked = models.BooleanField(default=False)
    source = models.CharField(max_length=20, choices=SOURCE_CHOICES, default='manual')
    template_assignment = models.ForeignKey(
        'templates_app.TemplateAssignment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    external_event_ref = models.CharField(max_length=255, blank=True, null=True)
    reminder_config = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'start_time_minutes']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['user', 'date', 'start_time_minutes']),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.date} {self.get_start_time()}"

    def get_start_time(self):
        """Return start time as time object"""
        hours = self.start_time_minutes // 60
        minutes = self.start_time_minutes % 60
        return f"{hours:02d}:{minutes:02d}"

    def get_end_time(self):
        """Return end time as time object"""
        hours = self.end_time_minutes // 60
        minutes = self.end_time_minutes % 60
        return f"{hours:02d}:{minutes:02d}"

    def start_time_minutes_to_time(self):
        hours = self.start_time_minutes // 60
        minutes = self.start_time_minutes % 60
        return time(hour=hours, minute=minutes)

    def end_time_minutes_to_time(self):
        hours = self.end_time_minutes // 60
        minutes = self.end_time_minutes % 60
        return time(hour=hours, minute=minutes)


class CalendarSync(models.Model):
    """Google Calendar sync information"""
    SYNC_STATUS_CHOICES = [
        ('idle', 'Idle'),
        ('pending', 'Pending'),
        ('success', 'Success'),
        ('error', 'Error'),
    ]

    block = models.OneToOneField(Block, on_delete=models.CASCADE, related_name='calendar_sync')
    is_synced = models.BooleanField(default=False)
    calendar_id = models.CharField(max_length=255)
    event_id = models.CharField(max_length=255, blank=True, null=True)
    event_html_link = models.URLField(blank=True, null=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    sync_status = models.CharField(max_length=10, choices=SYNC_STATUS_CHOICES, default='idle')
    sync_error = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Sync for {self.block}"

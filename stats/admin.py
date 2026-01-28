from django.contrib import admin
from .models import TimeTrackingSession


@admin.register(TimeTrackingSession)
class TimeTrackingSessionAdmin(admin.ModelAdmin):
    """Time tracking session admin"""
    list_display = ('user', 'activity', 'start_timestamp', 'end_timestamp', 'is_active')
    list_filter = ('is_active', 'start_timestamp', 'activity')
    search_fields = ('user__email', 'activity__name', 'notes')
    date_hierarchy = 'start_timestamp'
    ordering = ('-start_timestamp',)

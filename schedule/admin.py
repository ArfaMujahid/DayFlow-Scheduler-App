from django.contrib import admin
from .models import Block, CalendarSync


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    """Block admin"""
    list_display = ('title', 'user', 'date', 'get_start_time', 'get_end_time', 'source', 'is_locked')
    list_filter = ('date', 'source', 'is_locked', 'created_at')
    search_fields = ('title', 'user__email', 'notes', 'location')
    date_hierarchy = 'date'
    ordering = ('-date', 'start_time_minutes')
    filter_horizontal = ('activities', 'tags')

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(user=request.user)


@admin.register(CalendarSync)
class CalendarSyncAdmin(admin.ModelAdmin):
    """Calendar sync admin"""
    list_display = ('block', 'calendar_id', 'is_synced', 'sync_status', 'last_synced_at')
    list_filter = ('is_synced', 'sync_status', 'last_synced_at')
    search_fields = ('block__title', 'calendar_id', 'event_id')
    ordering = ('-last_synced_at',)

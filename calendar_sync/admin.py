from django.contrib import admin
from .models import GoogleAuth, SyncQueue


@admin.register(GoogleAuth)
class GoogleAuthAdmin(admin.ModelAdmin):
    """Google auth admin"""
    list_display = ('user', 'token_expiry', 'scope')
    search_fields = ('user__email',)
    readonly_fields = ('access_token', 'refresh_token', 'scope')


@admin.register(SyncQueue)
class SyncQueueAdmin(admin.ModelAdmin):
    """Sync queue admin"""
    list_display = ('user', 'block', 'operation', 'is_processed', 'retry_count', 'created_at')
    list_filter = ('operation', 'is_processed', 'created_at')
    search_fields = ('user__email', 'block__title')
    ordering = ('-created_at',)

from django.contrib import admin
from .models import Activity, Tag


@admin.register(Activity)
class ActivityAdmin(admin.ModelAdmin):
    """Activity admin"""
    list_display = ('name', 'user', 'color', 'icon', 'is_archived', 'sort_order')
    list_filter = ('is_archived', 'created_at')
    search_fields = ('name', 'user__email')
    list_editable = ('color', 'icon', 'is_archived', 'sort_order')
    ordering = ('user', 'sort_order', 'name')


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    """Tag admin"""
    list_display = ('name', 'user', 'color', 'sort_order')
    search_fields = ('name', 'user__email')
    list_editable = ('color', 'sort_order')
    ordering = ('user', 'sort_order', 'name')

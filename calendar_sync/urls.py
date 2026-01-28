from django.urls import path
from . import views

app_name = 'calendar_sync'

urlpatterns = [
    path('status/', views.SyncStatusView.as_view(), name='sync_status'),
    path('settings/', views.CalendarSettingsView.as_view(), name='calendar_settings'),
    path('connect/', views.connect_google, name='connect_google'),
    path('disconnect/', views.disconnect_google, name='disconnect_google'),
    path('callback/', views.google_callback, name='google_callback'),
    path('sync-today/', views.sync_today, name='sync_today'),
    path('sync-range/', views.sync_range, name='sync_range'),
]

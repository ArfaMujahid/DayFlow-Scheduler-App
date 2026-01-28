from django.urls import path
from . import views

app_name = 'stats'

urlpatterns = [
    path('', views.StatisticsView.as_view(), name='statistics'),
    path('time-tracking/', views.TimeTrackingView.as_view(), name='time_tracking'),
    path('api/activity-breakdown/', views.api_activity_breakdown, name='api_activity_breakdown'),
    path('api/daily-stats/', views.api_daily_stats, name='api_daily_stats'),
]
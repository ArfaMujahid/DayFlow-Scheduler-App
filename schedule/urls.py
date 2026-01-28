from django.urls import path
from . import views

app_name = 'schedule'

urlpatterns = [
    path('', views.ScheduleView.as_view(), name='schedule'),
    path('week/', views.WeekScheduleView.as_view(), name='week_schedule'),
    path('week/<str:date>/', views.WeekScheduleView.as_view(), name='week_schedule_date'),
    path('blocks/', views.BlockLibraryView.as_view(), name='blocks_library'),
    path('api/current/', views.api_current_block, name='api_current_block'),
    path('block/create/', views.BlockCreateView.as_view(), name='block_create'),
    path('block/<int:pk>/edit/', views.BlockEditView.as_view(), name='block_edit'),
    path('block/<int:pk>/delete/', views.BlockDeleteView.as_view(), name='block_delete'),
    path('block/<int:pk>/move/', views.move_block, name='block_move'),
    path('block/batch-shift/', views.batch_shift_blocks, name='batch_shift'),
    path('block/batch-delete/', views.batch_delete_blocks, name='batch_delete'),
    path('gap/insert/', views.insert_gap, name='insert_gap'),
    path('conflicts/<str:date>/', views.conflicts_view, name='conflicts'),
    path('day/<str:date>/', views.DayScheduleView.as_view(), name='day_schedule'),
]

from django.urls import path

from . import views

app_name = 'templates_app'

urlpatterns = [
    path('', views.TemplatesListView.as_view(), name='templates_list'),
    path('save-day/', views.save_day_as_template, name='save_day_as_template'),
    path('week/', views.TemplateWeekView.as_view(), name='template_week'),
    path('week/<str:date>/', views.TemplateWeekView.as_view(), name='template_week_date'),
    path('calendar/', views.TemplateCalendarView.as_view(), name='template_calendar'),
    path('calendar/<int:year>/<int:month>/', views.TemplateCalendarView.as_view(), name='template_calendar_month'),
    path('calendar/day/<str:date>/', views.TemplateCalendarDayView.as_view(), name='template_calendar_day'),
    path('create/', views.TemplateCreateView.as_view(), name='template_create'),
    path('<int:pk>/', views.TemplateDetailView.as_view(), name='template_detail'),
    path('<int:pk>/edit/', views.TemplateEditView.as_view(), name='template_edit'),
    path('<int:pk>/delete/', views.TemplateDeleteView.as_view(), name='template_delete'),
    path('<int:pk>/duplicate/', views.template_duplicate, name='template_duplicate'),
    path('<int:pk>/apply/', views.TemplateApplyView.as_view(), name='template_apply'),
    path('<int:template_id>/blocks/create/', views.TemplateBlockCreateView.as_view(), name='template_block_create'),
    path('blocks/<int:pk>/edit/', views.TemplateBlockEditView.as_view(), name='template_block_edit'),
    path('blocks/<int:pk>/delete/', views.TemplateBlockDeleteView.as_view(), name='template_block_delete'),
]

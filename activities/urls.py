from django.urls import path
from . import views

app_name = 'activities'

urlpatterns = [
    path('', views.ActivitiesListView.as_view(), name='activities_list'),
    path('picker/', views.ActivitiesPickerView.as_view(), name='activities_picker'),
    path('create/', views.ActivityCreateView.as_view(), name='activity_create'),
    path('<int:pk>/edit/', views.ActivityEditView.as_view(), name='activity_edit'),
    path('<int:pk>/delete/', views.ActivityDeleteView.as_view(), name='activity_delete'),
    path('<int:pk>/reorder/<str:direction>/', views.activity_reorder, name='activity_reorder'),
    path('tags/', views.TagsListView.as_view(), name='tags_list'),
    path('tags/picker/', views.TagsPickerView.as_view(), name='tags_picker'),
    path('tags/create/', views.TagCreateView.as_view(), name='tag_create'),
    path('tags/<int:pk>/edit/', views.TagEditView.as_view(), name='tag_edit'),
    path('tags/<int:pk>/delete/', views.TagDeleteView.as_view(), name='tag_delete'),
    path('tags/<int:pk>/reorder/<str:direction>/', views.tag_reorder, name='tag_reorder'),
]

from django.urls import path

from .views import BlockLibraryView

app_name = 'blocks'

urlpatterns = [
    path('', BlockLibraryView.as_view(), name='blocks_library'),
]

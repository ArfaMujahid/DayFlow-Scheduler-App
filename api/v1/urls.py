from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response

@api_view(['GET'])
def api_root(request):
    return Response({
        'message': 'TimeTune API v1',
        'endpoints': {
            'blocks': '/api/v1/blocks/',
            'activities': '/api/v1/activities/',
            'templates': '/api/v1/templates/',
        }
    })

urlpatterns = [
    path('', api_root, name='api_root'),
]
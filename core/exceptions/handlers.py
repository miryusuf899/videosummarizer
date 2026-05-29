from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status


def custom_exception_handler(exc, context):
    response = exception_handler(exc, context)

    if response is not None:
        return Response({
            'success': False,
            'message': 'An error occurred',
            'data': None,
            'errors': response.data,
        }, status=response.status_code)

    return Response({
        'success': False,
        'message': str(exc),
        'data': None,
        'errors': [],
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

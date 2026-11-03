from rest_framework.views import exception_handler
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)

class QuotaExceededException(Exception):
    pass

def custom_exception_handler(exc, context):
    if isinstance(exc, QuotaExceededException):
        return Response({
            "error": "Quota limit reached",
            "detail": str(exc),
            "code": "QUOTA_EXCEEDED"
        }, status=status.HTTP_402_PAYMENT_REQUIRED)

    response = exception_handler(exc, context)
    if response is not None:
        if isinstance(response.data, dict):
            detail = response.data.get('detail', 'Request failed')
            has_single_detail = 'detail' in response.data and len(response.data) == 1
            response.data = {
                "error": detail if isinstance(detail, str) else "Validation error",
                "status_code": response.status_code,
                "errors": response.data if not has_single_detail else None
            }
        elif isinstance(response.data, list):
            response.data = {
                "error": response.data[0] if response.data and isinstance(response.data[0], str) else "Request failed",
                "status_code": response.status_code,
                "errors": response.data
            }
        else:
            response.data = {
                "error": str(response.data),
                "status_code": response.status_code,
                "errors": None
            }
    else:
        logger.error(f"Unhandled server exception: {exc}", exc_info=True)
        response = Response({
            "error": "Internal server error occurred.",
            "detail": str(exc),
            "status_code": 500
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    return response

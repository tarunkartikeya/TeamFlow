from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, permissions
from .services.stripe_service import StripeService
import logging

logger = logging.getLogger(__name__)

class StripeWebhookView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request, *args, **kwargs):
        payload = request.body
        sig_header = request.headers.get('Stripe-Signature', '')

        try:
            result = StripeService.process_webhook_event(payload, sig_header)
            return Response(result, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Stripe webhook failure: {e}")
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

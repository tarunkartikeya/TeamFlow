import time
from django.core.cache import cache
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from .tenant_context import get_current_tenant_id

class APIRateLimitMiddleware(MiddlewareMixin):
    """
    Provides sliding window rate limiting based on client IP for unauthenticated routes,
    and based on Organization ID for API endpoints to prevent abusive request bursts.
    """
    BURST_LIMIT_PER_MINUTE = 300 # 300 requests per minute per tenant

    def process_request(self, request):
        if not request.path.startswith('/api/'):
            return None

        tenant_id = getattr(request, 'tenant_id', None) or get_current_tenant_id()
        key_identifier = f"ratelimit:{tenant_id}" if tenant_id else f"ratelimit:ip:{self._get_client_ip(request)}"
        
        current_minute = int(time.time() / 60)
        cache_key = f"{key_identifier}:{current_minute}"

        try:
            requests_count = cache.get(cache_key, 0)
            if requests_count >= self.BURST_LIMIT_PER_MINUTE:
                return JsonResponse({
                    "error": "Rate limit exceeded. Please throttle your requests.",
                    "code": "RATE_LIMIT_EXCEEDED",
                    "retry_after_seconds": 60 - int(time.time() % 60)
                }, status=429)
            
            cache.set(cache_key, requests_count + 1, timeout=65)
        except Exception:
            # Fallback smoothly if Redis cache is temporarily unreachable
            pass

        return None

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '127.0.0.1')

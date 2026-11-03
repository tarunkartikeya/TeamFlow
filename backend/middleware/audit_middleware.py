import logging
from django.utils.deprecation import MiddlewareMixin
from .tenant_context import get_current_tenant_id

logger = logging.getLogger('teamflow.audit')

class AuditLoggingMiddleware(MiddlewareMixin):
    """
    Captures mutating API requests (POST, PUT, PATCH, DELETE) and creates structured audit log entries.
    """
    MUTATING_METHODS = {'POST', 'PUT', 'PATCH', 'DELETE'}

    def process_response(self, request, response):
        if request.method in self.MUTATING_METHODS and request.path.startswith('/api/'):
            # Skip high frequency / noisy webhook endpoints from standard audit logging
            if not request.path.startswith('/api/webhooks/'):
                user = getattr(request, 'user', None)
                user_id = getattr(user, 'id', None) if user and user.is_authenticated else None
                tenant_id = getattr(request, 'tenant_id', None) or get_current_tenant_id()
                
                # Asynchronously record or queue audit log
                try:
                    if user_id and tenant_id:
                        from apps.audit.models import AuditLog
                        AuditLog.objects.create(
                            organization_id=tenant_id,
                            actor=user,
                            action=f"{request.method} {request.path}",
                            ip_address=self._get_client_ip(request),
                            status_code=response.status_code,
                            metadata={
                                "method": request.method,
                                "path": request.path,
                                "status": response.status_code
                            }
                        )
                except Exception as ex:
                    logger.warning(f"Failed to record audit log: {ex}")

        return response

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '127.0.0.1')

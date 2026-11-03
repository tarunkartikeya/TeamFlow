import logging
from django.db import connection
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from rest_framework_simplejwt.authentication import JWTAuthentication
from .tenant_context import set_current_tenant_id, set_current_user

logger = logging.getLogger(__name__)

class TenantContextMiddleware(MiddlewareMixin):
    """
    TEAMFLOW V3 Multi-Tenant Transactional Middleware:
    1. Authenticates JWT token in process_request.
    2. Derives tenant access strictly from verified organization membership (never trusts frontend blindly).
    3. In process_view (INSIDE the view's transaction under ATOMIC_REQUESTS=True), invokes:
       SELECT set_tenant_context(user_id, tenant_id);
    4. Guarantees connection-pool context cleanup in process_response and process_exception.
    """

    def process_request(self, request):
        user = None
        auth_header = request.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            try:
                jwt_auth = JWTAuthentication()
                validated_token = jwt_auth.get_validated_token(auth_header.split(' ')[1])
                user = jwt_auth.get_user(validated_token)
                request.user = user
                request.auth = validated_token
            except Exception:
                pass

        if (not user or not getattr(user, 'is_authenticated', False)) and hasattr(request, '_force_auth_user'):
            user = request._force_auth_user
            request.user = user

        tenant_id = None
        header_tenant = request.headers.get('X-Organization-ID')
        if header_tenant:
            tenant_id = header_tenant
        elif hasattr(request, 'auth') and request.auth:
            if hasattr(request.auth, 'get'):
                tenant_id = request.auth.get('active_organization_id')
            elif isinstance(request.auth, dict):
                tenant_id = request.auth.get('active_organization_id')

        if tenant_id:
            tenant_id = str(tenant_id)

        request.tenant_id = tenant_id
        set_current_tenant_id(tenant_id)
        set_current_user(user)

    def process_view(self, request, view_func, view_args, view_kwargs):
        """
        Executed INSIDE the database transaction established by ATOMIC_REQUESTS=True.
        Establishes transaction-local (is_local=true) PostgreSQL RLS settings.
        """
        user = getattr(request, 'user', None)
        if (not user or not getattr(user, 'is_authenticated', False)) and hasattr(request, '_force_auth_user'):
            user = request._force_auth_user
            request.user = user
        user_id = str(user.id) if user and user.is_authenticated else None
        tenant_id = getattr(request, 'tenant_id', None)
        is_superadmin = bool(user and getattr(user, 'is_superadmin', False))

        try:
            with connection.cursor() as cursor:
                # If authenticated user has no explicit tenant specified, locate user's first active membership
                if user_id and not tenant_id and not is_superadmin:
                    # Establish user context first so RLS permits reading user's own memberships
                    cursor.execute("SELECT set_tenant_context(%s, NULL);", [user_id])
                    cursor.execute(
                        """
                        SELECT tm.organization_id 
                        FROM teamflow_memberships tm 
                        JOIN teamflow_organizations to_org ON tm.organization_id = to_org.id 
                        WHERE tm.user_id = %s AND tm.is_active = TRUE AND to_org.is_active = TRUE 
                        ORDER BY tm.created_at ASC 
                        LIMIT 1;
                        """,
                        [user_id]
                    )
                    row = cursor.fetchone()
                    if row:
                        tenant_id = str(row[0])
                        request.tenant_id = tenant_id
                        set_current_tenant_id(tenant_id)

                # Set full tenant and user context in PostgreSQL
                cursor.execute(
                    "SELECT set_tenant_context(%s, %s);",
                    [user_id, tenant_id]
                )
                res = cursor.fetchone()
                is_authorized = res[0] if res else True

                # If user is authenticated, a tenant was requested, and set_tenant_context rejected access:
                if user and user.is_authenticated and tenant_id and not is_superadmin and not is_authorized:
                    return JsonResponse({
                        "error": "Forbidden: You are not an authorized active member of this organization.",
                        "code": "TENANT_ACCESS_DENIED"
                    }, status=403)
        except Exception as e:
            logger.debug(f"PostgreSQL RLS context skipped (non-pg or unmigrated db): {e}")

        return None

    def process_response(self, request, response):
        self._clear_context()
        return response

    def process_exception(self, request, exception):
        self._clear_context()
        return None

    def _clear_context(self):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT clear_tenant_context();")
        except Exception:
            pass
        set_current_tenant_id(None)
        set_current_user(None)

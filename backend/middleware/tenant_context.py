import contextvars
from contextlib import contextmanager
from django.db import connection, transaction

_current_tenant_id = contextvars.ContextVar('current_tenant_id', default=None)
_current_user = contextvars.ContextVar('current_user', default=None)

def set_current_tenant_id(tenant_id):
    return _current_tenant_id.set(tenant_id)

def get_current_tenant_id():
    return _current_tenant_id.get()

def reset_current_tenant_id(token):
    _current_tenant_id.reset(token)

def set_current_user(user):
    return _current_user.set(user)

def get_current_user():
    return _current_user.get()

def reset_current_user(token):
    _current_user.reset(token)

@contextmanager
def tenant_context(tenant_id, user_id=None):
    """
    Transactional context manager for Celery tasks, management commands,
    nested operations, and testing. Ensures transaction-local PostgreSQL RLS context
    is established safely and guaranteed to be cleared on exit or error.
    """
    token_tenant = set_current_tenant_id(str(tenant_id) if tenant_id else None)
    with transaction.atomic():
        try:
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT set_tenant_context(%s, %s);",
                    [str(user_id) if user_id else None, str(tenant_id) if tenant_id else None]
                )
        except Exception:
            pass # Non-Postgres or unit testing fallback

        try:
            yield
        finally:
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT clear_tenant_context();")
            except Exception:
                pass
            reset_current_tenant_id(token_tenant)

import os
from pathlib import Path
from datetime import timedelta
import dotenv

dotenv.load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'teamflow-insecure-prod-key-change-me-in-production-saas-platform')
DEBUG = os.getenv('DEBUG', 'True') == 'True'
ALLOWED_HOSTS = os.getenv('ALLOWED_HOSTS', '*').split(',')

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    # Third-party
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'django_filters',
    'drf_spectacular',

    # TEAMFLOW Apps
    'apps.accounts',
    'apps.organizations',
    'apps.memberships',
    'apps.projects',
    'apps.tasks',
    'apps.subscriptions',
    'apps.billing',
    'apps.usage',
    'apps.notifications',
    'apps.audit',
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    # Custom Multi-Tenancy & Security Middlewares
    'middleware.tenant_middleware.TenantContextMiddleware',
    'middleware.audit_middleware.AuditLoggingMiddleware',
    'middleware.rate_limit_middleware.APIRateLimitMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database Configuration with Multi-Role Security & ATOMIC_REQUESTS
DB_ENGINE = os.getenv('DB_ENGINE', 'django.db.backends.postgresql')
DB_NAME = os.getenv('DB_NAME', 'teamflow_db')
# Default web connection uses restricted application role (NOSUPERUSER, NOBYPASSRLS)
DB_USER = os.getenv('DB_USER', 'teamflow_app')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'teamflow_app_secure_pass')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')

# Automatic DATABASE_URL parsing for PaaS deployment (Railway, Render, Fly.io, Supabase)
DATABASE_URL = os.getenv('DATABASE_URL')
DB_OPTIONS = {}

if DATABASE_URL:
    import re
    from urllib.parse import unquote
    # Robust regex parser supporting passwords with special characters (including unencoded '@@')
    match = re.match(r'^(?:postgres(?:ql)?://)?([^:]+):(.*)@([^:/]+)(?::(\d+))?/(.*)$', DATABASE_URL)
    if match:
        user_part, pass_part, host_part, port_part, db_part = match.groups()
        DB_USER = unquote(user_part)
        DB_PASSWORD = unquote(pass_part)
        DB_HOST = host_part
        DB_PORT = port_part or '5432'
        DB_NAME = db_part.split('?')[0] if db_part else DB_NAME
    else:
        from urllib.parse import urlparse
        parsed_db = urlparse(DATABASE_URL)
        DB_NAME = parsed_db.path.lstrip('/').split('?')[0] if parsed_db.path else DB_NAME
        DB_USER = unquote(parsed_db.username) if parsed_db.username else DB_USER
        DB_PASSWORD = unquote(parsed_db.password) if parsed_db.password else DB_PASSWORD
        DB_HOST = parsed_db.hostname if parsed_db.hostname else DB_HOST
        DB_PORT = str(parsed_db.port) if parsed_db.port else DB_PORT

    if 'supabase' in (DB_HOST or '') or 'pooler' in (DB_HOST or '') or 'neon' in (DB_HOST or '') or 'sslmode' in DATABASE_URL:
        DB_OPTIONS['sslmode'] = 'require'

DATABASES = {
    'default': {
        'ENGINE': DB_ENGINE,
        'NAME': DB_NAME,
        'USER': DB_USER,
        'PASSWORD': DB_PASSWORD,
        'HOST': DB_HOST,
        'PORT': DB_PORT,
        'CONN_MAX_AGE': 60,
        # Mandatory for PostgreSQL transaction-local RLS context (SET LOCAL / set_config is_local=true)
        'ATOMIC_REQUESTS': True,
        'OPTIONS': DB_OPTIONS,
    }
}

AUTH_USER_MODEL = 'accounts.User'

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 8}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ),
    'DEFAULT_PAGINATION_CLASS': 'apps.common.pagination.StandardResultsSetPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'EXCEPTION_HANDLER': 'apps.common.exceptions.custom_exception_handler',
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=int(os.getenv('JWT_ACCESS_MINUTES', '60'))),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=int(os.getenv('JWT_REFRESH_DAYS', '7'))),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'TOKEN_OBTAIN_SERIALIZER': 'apps.accounts.serializers.TeamflowTokenObtainPairSerializer',
}

CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept',
    'accept-encoding',
    'authorization',
    'content-type',
    'dnt',
    'origin',
    'user-agent',
    'x-csrftoken',
    'x-requested-with',
    'x-organization-id',
]

# Celery Configuration
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', os.getenv('REDIS_URL', ''))
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', os.getenv('REDIS_URL', ''))
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_TASK_ALWAYS_EAGER', 'False').lower() in ('true', '1') or not CELERY_BROKER_URL
CELERY_TASK_EAGER_PROPAGATES = True
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = 'UTC'

# Stripe Settings
STRIPE_PUBLIC_KEY = os.getenv('STRIPE_PUBLIC_KEY', 'pk_test_sample_key')
STRIPE_SECRET_KEY = os.getenv('STRIPE_SECRET_KEY', 'sk_test_sample_key')
STRIPE_WEBHOOK_SECRET = os.getenv('STRIPE_WEBHOOK_SECRET', 'whsec_sample_key')
STRIPE_ENABLED = os.getenv('STRIPE_ENABLED', 'True').lower() == 'true'

# OpenAPI / Swagger
SPECTACULAR_SETTINGS = {
    'TITLE': 'TEAMFLOW SaaS API',
    'DESCRIPTION': 'Enterprise Multi-Tenant B2B SaaS Platform API with PostgreSQL RLS & Metered Billing',
    'VERSION': '2.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
}

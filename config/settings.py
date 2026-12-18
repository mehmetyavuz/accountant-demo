"""
Django settings for the accountant-demo project.

Ortam degiskenleri (environment variables):
    DJANGO_DEBUG            'True' / 'False'   (varsayilan: False)
    DJANGO_SECRET_KEY       zorunlu (DEBUG=False iken)
    DJANGO_ALLOWED_HOSTS    virgulle ayrilmis host listesi
    DJANGO_CSRF_ORIGINS     virgulle ayrilmis https origin listesi
    DJANGO_LOG_LEVEL        DEBUG/INFO/WARNING/ERROR (varsayilan: INFO)
    DB_PATH                 SQLite dosyasinin tam yolu
    DEMO_IDLE_MINUTES       bosta kalan calisma alaninin silinme suresi (varsayilan: 60)
    DEMO_MAX_WORKSPACES     es zamanli calisma alani tavani (varsayilan: 50)
"""

import os

from django.core.exceptions import ImproperlyConfigured

# Build paths inside the project like this: os.path.join(BASE_DIR, ...)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def env_list(name, default=''):
    """Virgulle ayrilmis ortam degiskenini listeye cevirir."""
    return [item.strip() for item in os.environ.get(name, default).split(',') if item.strip()]


# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DJANGO_DEBUG', 'False').strip().lower() == 'true'

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '').strip()
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-yerel-gelistirme-icin'
    else:
        raise ImproperlyConfigured(
            'DJANGO_SECRET_KEY ortam degiskeni tanimli degil. '
            "Uretmek icin: python -c \"import secrets; print(secrets.token_urlsafe(64))\""
        )

ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1' if DEBUG else '')

# Northflank / Cloudflare gibi bir ters vekil (reverse proxy) arkasinda TLS sonlandirildigi icin
# Django'nun istegi "guvenli" saymasi ve POST/CSRF kontrollerinin calismasi icin gerekli.
CSRF_TRUSTED_ORIGINS = env_list('DJANGO_CSRF_ORIGINS')
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

    # Asagidakiler alan adi calistigi DOGRULANDIKTAN sonra acilmali.
    # TLS zaten Northflank/Cloudflare tarafinda sonlandiriliyor; erken acilirsa
    # yonlendirme dongusune veya alan adina erisememeye yol acabilir.
    SECURE_SSL_REDIRECT = os.environ.get('DJANGO_SSL_REDIRECT', 'False').strip().lower() == 'true'
    SECURE_HSTS_SECONDS = int(os.environ.get('DJANGO_HSTS_SECONDS', '0'))
    if SECURE_HSTS_SECONDS:
        SECURE_HSTS_INCLUDE_SUBDOMAINS = True
        SECURE_HSTS_PRELOAD = True

# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'demo',
    'Personel',
    'muhasebe',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.locale.LocaleMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'demo.middleware.WorkspaceMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.template.context_processors.i18n',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'demo.context.shell',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database
# Demo kalici kayit tutmaz: SQLite dosyasi gecici diskte durur.

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.environ.get('DB_PATH', os.path.join(BASE_DIR, 'demo.db')),
        # Es zamanli yazmalarda "database is locked" hatasini onlemek icin bekleme suresi.
        'OPTIONS': {'timeout': 20},
    }
}

DEFAULT_AUTO_FIELD = 'django.db.models.AutoField'

# Password validation

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization

# Kaynak dil Turkce; Ingilizce ceviriler locale/en altinda. Dil, tarayicinin
# Accept-Language basligindan secilir ve arayuzdeki dugmeyle degistirilebilir.
LANGUAGE_CODE = 'tr'
LANGUAGES = [('tr', 'Türkçe'), ('en', 'English')]
LOCALE_PATHS = [os.path.join(BASE_DIR, 'locale')]

TIME_ZONE = 'Europe/Istanbul'

USE_I18N = True

USE_L10N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedStaticFilesStorage',
    },
}

LOGIN_URL = '/'
LOGIN_REDIRECT_URL = '/kasa'
LOGOUT_REDIRECT_URL = '/'

# Demo calisma alanlari: her ziyaretci kendi gecici kullanicisi ve verisiyle calisir.
DEMO_IDLE_MINUTES = int(os.environ.get('DEMO_IDLE_MINUTES', '60'))
DEMO_MAX_WORKSPACES = int(os.environ.get('DEMO_MAX_WORKSPACES', '50'))

# Konteyner ortaminda loglar dosyaya degil stdout'a yazilir.
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '[{asctime}] {levelname} {name}: {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.environ.get('DJANGO_LOG_LEVEL', 'INFO').strip().upper(),
    },
}

"""
Configuración para la suite de tests (pytest).

Usa SQLite en memoria, almacenamiento local y email en memoria para que los
tests no dependan de PostgreSQL, Cloudinary, SMTP ni del servicio de IA.
"""
import tempfile

from .settings import *  # noqa: F401,F403
from .settings import SIMPLE_JWT

SECRET_KEY = 'test-secret-key-not-for-production'
DEBUG = False

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}

MEDIA_ROOT = tempfile.mkdtemp(prefix='dataticket-test-media-')
STORAGES = {
    'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}
CLOUDINARY_STORAGE = {
    'CLOUD_NAME': 'test',
    'API_KEY': 'test',
    'API_SECRET': 'test',
}

EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'

PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']

SIMPLE_JWT = {**SIMPLE_JWT, 'SIGNING_KEY': SECRET_KEY}

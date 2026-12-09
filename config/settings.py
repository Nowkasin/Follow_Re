"""
ตั้งค่า Django ของรายงาน rp_followup_03

โปรเจคนี้ไม่มี Model ของตัวเอง อ่านข้อมูลอย่างเดียวจาก SQL Server (SAP_FM)
ผ่าน pyodbc ใน reports/services/ ค่าเชื่อมต่อทั้งหมดมาจาก .env
"""
import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


DEBUG = env_bool("DJANGO_DEBUG", False)
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY") or ("dev-only-not-for-production" if DEBUG else None)
if not SECRET_KEY:
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured("ตั้ง DJANGO_SECRET_KEY ใน .env (เซิร์ฟเวอร์ใช้ DJANGO_DEBUG=False)")
ALLOWED_HOSTS = [h.strip() for h in os.getenv("DJANGO_ALLOWED_HOSTS", "127.0.0.1,localhost").split(",") if h.strip()]

# ---- อยู่หลัง IIS แบบเดียวกับ CMS: https://erpcore.swu.ac.th/followup/ -> IIS ตัด /followup -> waitress ----
# shortcut: รองรับเฉพาะ rule ที่ตัด prefix (แบบเครื่องจริงของ CMS), ถ้า IIS ส่ง path เต็มต้องเพิ่ม prefix ใน urls.py
_prefix = os.getenv("DJANGO_SCRIPT_NAME", "").strip().strip("/")
FORCE_SCRIPT_NAME = f"/{_prefix}" if _prefix else None
if env_bool("DJANGO_BEHIND_PROXY", False):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    USE_X_FORWARDED_HOST = True
if env_bool("DJANGO_HTTPS", False):
    SECURE_HSTS_SECONDS = int(os.getenv("DJANGO_HSTS_SECONDS", "3600"))
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]

WSGI_APPLICATION = "config.wsgi.application"

# ไม่ใช้ฐานข้อมูลของ Django (ไม่มี Model, Session, Auth)
DATABASES = {}

LANGUAGE_CODE = "th"
TIME_ZONE = "Asia/Bangkok"
USE_I18N = True
USE_TZ = True

STATIC_URL = f"{FORCE_SCRIPT_NAME or ''}/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# ---- SQL Server (SAP_FM) ----
SQLSERVER = {
    "HOST": os.getenv("DB_HOST", ""),
    "PORT": os.getenv("DB_PORT", "1433"),
    "NAME": os.getenv("DB_NAME", "SAP_FM"),
    "DRIVER": os.getenv("DB_ODBC_DRIVER", "ODBC Driver 17 for SQL Server"),
    "TRUST_SERVER_CERT": env_bool("DB_TRUST_SERVER_CERT", False),
    "TRUSTED_CONNECTION": env_bool("DB_TRUSTED_CONNECTION", False),
    "USER": os.getenv("DB_USER", ""),
    "PASSWORD": os.getenv("DB_PASSWORD", ""),
    "PASSWORD_ENC": os.getenv("DB_PASSWORD_ENC", ""),  # บนเซิร์ฟเวอร์ ถอดตอนเชื่อมต่อ (services/db.py)
    "TIMEOUT": int(os.getenv("DB_TIMEOUT", "30")),
}

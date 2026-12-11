import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def strip_prefix(app, prefix):
    """ตัด DJANGO_SCRIPT_NAME ออกจาก path แบบที่ IIS ทำ ให้เครื่อง dev เปิด /followup/... ได้
    บนเซิร์ฟเวอร์ IIS ตัดไปแล้ว path จึงไม่ขึ้นต้นด้วย prefix และไม่มีผล"""
    if not prefix:
        return app

    def wrapper(environ, start_response):
        path = environ.get("PATH_INFO", "")
        if path == prefix or path.startswith(prefix + "/"):
            environ["PATH_INFO"] = path[len(prefix):] or "/"
        return app(environ, start_response)

    return wrapper


application = get_wsgi_application()
from django.conf import settings  # noqa: E402  (หลัง setup)

application = strip_prefix(application, settings.FORCE_SCRIPT_NAME)

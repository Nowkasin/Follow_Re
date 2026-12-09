from django.conf import settings
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path("", include("reports.urls")),
    # waitress ไม่ส่งไฟล์ static เอง จึงส่งจาก STATIC_ROOT (collectstatic) ผ่าน Django แบบเดียวกับ CMS
    re_path(r"^static/(?P<path>.*)$", serve, {"document_root": settings.STATIC_ROOT}),
]

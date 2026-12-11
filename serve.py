"""
รันรายงานแบบ production ด้วย waitress (Windows Service ผ่าน NSSM หลัง IIS reverse proxy) -- ลอกจาก CMS
ค่าอ่านจาก .env:
  WAITRESS_HOST           ที่อยู่ที่ฟัง (ค่าเริ่มต้น 127.0.0.1 รับเฉพาะจาก IIS บนเครื่องเดียวกัน)
  WAITRESS_PORT           port ที่ฟัง (ค่าเริ่มต้น 5003)
  WAITRESS_THREADS        จำนวน thread (ค่าเริ่มต้น 8)
  WAITRESS_TRUSTED_PROXY  proxy ที่เชื่อถือ (ค่าเริ่มต้น 127.0.0.1 คือ IIS เครื่องเดียวกัน)
"""
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from waitress import serve  # noqa: E402

from config.wsgi import application  # noqa: E402  (โหลด .env ผ่าน settings แล้ว)


def main():
    host = os.getenv("WAITRESS_HOST", "127.0.0.1")
    port = int(os.getenv("WAITRESS_PORT", "5003"))
    threads = int(os.getenv("WAITRESS_THREADS", "8"))
    print(f"rp_followup_03: http://{host}:{port}/ (threads={threads})", flush=True)
    serve(
        application,
        host=host,
        port=port,
        threads=threads,
        trusted_proxy=os.getenv("WAITRESS_TRUSTED_PROXY", "127.0.0.1"),
        trusted_proxy_count=1,
        trusted_proxy_headers={"x-forwarded-for", "x-forwarded-proto"},
        ident="followup",
    )


if __name__ == "__main__":
    sys.exit(main())

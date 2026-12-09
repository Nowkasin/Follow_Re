"""เปิด connection ไป SQL Server (SAP_FM) แบบอ่านอย่างเดียว ผ่าน pyodbc"""
from django.conf import settings


class DatabaseNotConfigured(RuntimeError):
    pass


def build_connection_string(cfg=None):
    cfg = cfg or settings.SQLSERVER
    if not cfg["HOST"]:
        raise DatabaseNotConfigured("ยังไม่ได้ตั้งค่า DB_HOST ใน .env")
    parts = [
        f"DRIVER={{{cfg['DRIVER']}}}",
        f"SERVER={cfg['HOST']},{cfg['PORT']}",
        f"DATABASE={cfg['NAME']}",
        "ApplicationIntent=ReadOnly",
    ]
    if cfg["TRUSTED_CONNECTION"]:
        parts.append("Trusted_Connection=yes")
    else:
        if not cfg["USER"]:
            raise DatabaseNotConfigured("ยังไม่ได้ตั้งค่า DB_USER/DB_PASSWORD ใน .env")
        parts.append(f"UID={cfg['USER']}")
        password = cfg["PASSWORD"]
        if cfg.get("PASSWORD_ENC"):
            from .dpapi import unprotect
            password = unprotect(cfg["PASSWORD_ENC"])
        parts.append("PWD={" + password.replace("}", "}}") + "}")
    if cfg["TRUST_SERVER_CERT"]:
        parts.append("TrustServerCertificate=yes")
    return ";".join(parts)


def connect():
    import pyodbc  # import ตอนใช้ เพื่อให้เทสต์และโหมด demo รันได้แม้ไม่มี driver

    cfg = settings.SQLSERVER
    conn = pyodbc.connect(build_connection_string(cfg), timeout=cfg["TIMEOUT"], autocommit=True)
    conn.timeout = cfg["TIMEOUT"]
    return conn

# ติดตั้ง rp_followup_03 บนเซิร์ฟเวอร์จริง

ลอกรูปแบบจาก CMS: IIS (URL Rewrite + ARR) → waitress (`serve.py`) → Windows Service ด้วย NSSM

ปลายทาง: `https://erpcore.swu.ac.th/followup/` → IIS (ตัด `/followup` ออก) → `127.0.0.1:5003/` → service `Python-FollowUp`
ลิงก์จาก K2: `https://erpcore.swu.ac.th/followup/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=2570`

```
D:\webapps\followup\
├── Follow_Reort\   โค้ด (แตกจาก releases\followup_*.zip) + .env + venv\
├── releases\       followup_<วันเวลา>.zip และ backup_<วันเวลา>.zip
└── logs\           waitress-stdout.log / waitress-stderr.log
```

ต่างจาก CMS:
- ไม่มีฐานข้อมูลของ Django (ไม่มี `db.sqlite3`, `migrate`, ล็อกอิน) อ่าน `SAP_FM` อย่างเดียว ไม่เขียนอะไรลง SQL Server
- ไม่มี Tailwind ไม่ต้อง build CSS
- port 5003 (5005/5006 royal_web, 5007/5011 CMS) -- **ตรวจบนเครื่องจริงก่อนว่าว่าง** `Get-NetTCPConnection -LocalPort 5003`
- โค้ดอยู่ที่ GitHub `Nowkasin/Follow_Re` (private) zip มีเฉพาะไฟล์ที่ commit แล้ว

---

## 0. เตรียมเครื่อง (ครั้งแรกครั้งเดียว)

ใช้เครื่องเดียวกับ CMS ได้เลย ถ้ามีครบแล้วข้ามได้

| ต้องมี | ตรวจ |
|---|---|
| Python 64-bit 3.14 | `py -3.14 --version` |
| ODBC Driver 17 for SQL Server (หรือ 18 แล้วตั้ง `DB_ODBC_DRIVER` และ `DB_TRUST_SERVER_CERT=True`) | `Get-OdbcDriver` |
| NSSM ที่ `C:\Tools\NSSM\nssm.exe` | `C:\Tools\NSSM\nssm.exe version` |
| IIS + URL Rewrite + ARR (เปิด proxy แล้ว) | IIS Manager มีไอคอน URL Rewrite |
| เครื่องต่อ SQL Server `<SQL_SERVER_HOST>` port 1433 ได้ | `Test-NetConnection <SQL_SERVER_HOST> -Port 1433` |

## 1. ทำไฟล์เวอร์ชันและวางโค้ด

เครื่องพัฒนา (commit ครบแล้ว):
```
deploy\server\publish.bat
```
ได้ `releases\followup_<วันเวลา>.zip` (มี `VERSION.txt` บอก commit) คัดลอกไปที่ `D:\webapps\followup\releases\`
ครั้งแรก: แตก zip ไปที่ `D:\webapps\followup\Follow_Reort\` เอง (ครั้งต่อไปใช้ `update_server.bat`)

## 2. สร้าง venv และติดตั้ง package

```
cd /d D:\webapps\followup\Follow_Reort
py -3.14 -m venv venv
venv\Scripts\python.exe -m pip install --upgrade pip
venv\Scripts\python.exe -m pip install -r requirements.txt
```
เซิร์ฟเวอร์ออกอินเทอร์เน็ตไม่ได้: บนเครื่องที่ออกได้ `pip download -r requirements.txt -d wheels` แล้วคัดลอกไปติดตั้งด้วย
`pip install --no-index --find-links wheels -r requirements.txt`

## 3. ตั้งค่า .env

คัดลอก `.env.example` เป็น `.env` แล้วตั้งค่า:
```
DJANGO_SECRET_KEY=<สร้างใหม่ ดูด้านล่าง>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=erpcore.swu.ac.th,127.0.0.1,localhost
DJANGO_SCRIPT_NAME=followup
DJANGO_BEHIND_PROXY=True
DJANGO_HTTPS=True
WAITRESS_PORT=5003
DB_HOST=<SQL_SERVER_HOST>
DB_NAME=SAP_FM
DB_USER=<บัญชีที่อ่านได้อย่างเดียว ไม่ควรใช้ sa>
DB_PASSWORD=<รหัสผ่าน>
```
สร้าง SECRET_KEY: `venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(50))"`

## 4. ป้องกันรหัสผ่าน (Command Prompt แบบ Run as administrator)

```
cd /d D:\webapps\followup\Follow_Reort
deploy\server\encrypt_db_password.bat     (DB_PASSWORD -> DB_PASSWORD_ENC ถอดได้เฉพาะเครื่องนี้)
deploy\server\lock_env.bat                (ให้อ่าน .env ได้เฉพาะ Administrators และ SYSTEM)
```

## 5. เตรียมไฟล์ static

```
venv\Scripts\python.exe manage.py collectstatic --noinput
venv\Scripts\python.exe manage.py check --deploy
```

## 6. ลง Windows Service

ทดสอบด้วยมือก่อน: `venv\Scripts\python.exe serve.py` แล้วเปิด
`http://127.0.0.1:5003/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=2570` บนเซิร์ฟเวอร์ (ไม่มี `/followup` นำหน้า)
เห็นรายงานแล้วกด Ctrl+C ปิด

```
deploy\server\install_service.bat
C:\Tools\NSSM\nssm.exe start Python-FollowUp
C:\Tools\NSSM\nssm.exe status Python-FollowUp     (ต้องได้ SERVICE_RUNNING)
```

## 7. เพิ่ม rule ใน IIS

เปิด `web.config` ของเว็บไซต์ (ตัวเดียวกับที่มี rule ของ CMS) แล้วเพิ่ม rule `FollowUp Reverse Proxy` จาก
`deploy\server\iis_rewrite_rule.xml` ใต้ `<system.webServer><rewrite><rules>`

## 8. ทดสอบหลังติดตั้ง

1. `https://erpcore.swu.ac.th/followup/` เด้งไปรายงานแผน 58 ปี 2570 มีสีและตารางครบ (static โหลดได้)
2. ช่องรหัสแผนและปีแก้ไม่ได้ ปุ่มส่งออก Excel ได้ไฟล์ `rp_followup_03_58_2570.xlsx`
3. แก้ลิงก์ใน K2 ให้ชี้มาที่ `https://erpcore.swu.ac.th/followup/rp_followup_03/?p_FollowPlan_id=...&p_ReportYear=...`
4. `services.msc` → `rp_followup_03 Report (Python-FollowUp)` Startup Type เป็น Automatic

## อัปเดตเวอร์ชันภายหลัง

1. เครื่องพัฒนา: commit แล้ว `deploy\server\publish.bat` คัดลอก zip ไป `D:\webapps\followup\releases\`
2. เซิร์ฟเวอร์: `D:\webapps\followup\Follow_Reort\deploy\server\update_server.bat` (Run as administrator)
   สำรองโค้ดเดิม (รวม .env ไม่รวม venv) → หยุด service → แตกเวอร์ชันใหม่ (ไม่ทับ .env, venv\) → pip / collectstatic / check → เปิด service
3. ย้อนกลับ: `update_server.bat -Zip "D:\webapps\followup\releases\backup_<วันเวลา>.zip"`

แก้แค่ `.env`: `C:\Tools\NSSM\nssm.exe restart Python-FollowUp`

## แก้ปัญหา

| อาการ | ดูที่ |
|---|---|
| 502 | service หยุด: `nssm status Python-FollowUp` และ `D:\webapps\followup\logs\waitress-stderr.log` |
| 404 ทุกหน้า | port ใน rule IIS ไม่ตรงกับ `WAITRESS_PORT` |
| ลิงก์/ปุ่มไม่มี `/followup` นำหน้า | ไม่ได้ตั้ง `DJANGO_SCRIPT_NAME=followup` |
| หน้าเว็บไม่มีสี | ยังไม่ได้ `collectstatic` |
| 400 Bad Request | ชื่อเซิร์ฟเวอร์ไม่อยู่ใน `DJANGO_ALLOWED_HOSTS` |
| `ImproperlyConfigured` ตอนเปิด service | ไม่ได้ตั้ง `DJANGO_SECRET_KEY` |
| หน้ารายงานขึ้น "เชื่อมต่อฐานข้อมูลไม่ได้ ... IM002" | ไม่มี ODBC Driver ตามชื่อ `DB_ODBC_DRIVER` |
| "ถอดรหัส DB_PASSWORD_ENC ไม่ได้" | `.env` มาจากเครื่องอื่น รัน `encrypt_db_password.bat --ask` ใหม่ |

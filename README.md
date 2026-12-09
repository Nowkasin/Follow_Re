# รายงาน rp_followup_03 (Django)

รายงาน **ประวัติจัดซื้อจัดจ้างงบลงทุน (ค่าที่ดินและสิ่งก่อสร้าง)** ที่เขียนใหม่แทนหน้า SSRS
`ReportServiceBudget/Report.aspx?reportpath=FollowUp&ReportName=rp_followup_03`
รูปแบบเดียวกับ K2 แต่จำนวนเงินอยู่ที่แถวรายการ ไม่รวมซ้ำเป็นยอดสรุป
ข้อมูลมาจาก `[dbo].[SP_Follow_up_rp_03]` ในฐานข้อมูล `SAP_FM` (SELECT อย่างเดียว ผ่าน pyodbc)

## โครงสร้าง
```
config/                     settings (อ่านค่าจาก .env), urls
reports/
  services/db.py            เปิด connection SQL Server (ApplicationIntent=ReadOnly)
  services/followup.py      เรียก SP แล้วจัดกลุ่ม รายการ -> ประวัติรายเดือน
  services/excel.py         ส่งออก .xlsx
  views.py                  /rp_followup_03/ และ /rp_followup_03/excel/
  templates/, static/       หน้ารายงาน (พิมพ์เป็น PDF แนวนอน A4 ได้)
  tests.py                  เทสต์ (mock ฐานข้อมูลทั้งหมด)
```

## ติดตั้งและรัน
```powershell
py -3 -m venv venv
.\venv\Scripts\pip install -r requirements.txt
copy .env.example .env      # แล้วแก้ค่า
.\venv\Scripts\python manage.py runserver
```
เปิด http://127.0.0.1:8000/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=2570
(พารามิเตอร์ชื่อเดียวกับ SSRS ต้องใส่ทั้งสองตัว)

ขึ้นเซิร์ฟเวอร์จริง (IIS + waitress + NSSM แบบ CMS): ดู [DEPLOY.md](DEPLOY.md)

## ต่อฐานข้อมูลจริง
ใน `.env` ตั้ง `DB_HOST`, `DB_USER`, `DB_PASSWORD`
(หรือ `DB_TRUSTED_CONNECTION=True` เพื่อใช้ Windows Authentication)

ถ้า SP เปลี่ยนชื่อคอลัมน์ ให้แก้ `build_report()` ใน `reports/services/followup.py`

| ช่องในรายงาน | คอลัมน์จาก SP |
|---|---|
| ส่วนงาน | `fund_center_desc` |
| ประเภท | `Budget_Master_IO_Type_Name` |
| รายการ | `PAY_ITEM_NAME` (แยกรายการด้วย `Req_budget_no` + `Budget_dtl_seq`) |
| จำนวนเงิน | `amount` นับครั้งเดียวต่อรายการ |
| เดือนที่รายงาน | `ThaiMonth` เรียง ต.ค. -> ก.ย. |
| รายงาน | `FollowPlan_item_desc` (ถ้าว่างใช้ `FollowPlanValue`) |

หมายเหตุ: SP ส่งแถวละเดือน และ `amount` ซ้ำทุกแถว รายงาน SSRS เดิมรวมยอดทุกแถว
จึงได้ยอดเกินจริง (เช่น 1,500,000 x 3 เดือน = 4,500,000) โปรเจคนี้แสดงยอดที่แถวรายการครั้งเดียว

## เทสต์
```powershell
.\venv\Scripts\python manage.py test
```

"""
รายงาน rp_followup_03 : ประวัติจัดซื้อจัดจ้างงบลงทุน (ค่าที่ดินและสิ่งก่อสร้าง)

เรียก [dbo].[SP_Follow_up_rp_03] ใน SAP_FM (SELECT อย่างเดียว) แล้วจัดกลุ่ม
รายการ -> ประวัติรายเดือน  SP ส่งแถวละเดือน และ amount ซ้ำทุกแถว
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from . import db

REPORT_TITLE = "รายงาน ประวัติจัดซื้อจัดจ้างงบลงทุน (ค่าที่ดินและสิ่งก่อสร้าง)"
REPORT_CODE = "rp_followup_03"
SQL = "SET NOCOUNT ON; EXEC dbo.SP_Follow_up_rp_03 @p_FollowPlan_id=?, @p_ReportYear=?"

THAI_MONTHS = [
    "มกราคม", "กุมภาพันธ์", "มีนาคม", "เมษายน", "พฤษภาคม", "มิถุนายน",
    "กรกฎาคม", "สิงหาคม", "กันยายน", "ตุลาคม", "พฤศจิกายน", "ธันวาคม",
]
# ลำดับเดือนในปีงบประมาณ ต.ค. -> ก.ย.
FISCAL_ORDER = {m: (i - 9) % 12 for i, m in enumerate(THAI_MONTHS)}


class ReportError(RuntimeError):
    """ข้อผิดพลาดที่แสดงให้ผู้ใช้เห็นได้"""


@dataclass
class Item:
    org: str
    type: str
    name: str
    amount: Decimal
    months: list = field(default_factory=list)  # [(เดือน, ขั้นตอน)]


@dataclass
class Report:
    plan_id: int
    report_year: int
    items: list
    as_of: date

    @property
    def item_count(self):
        return len(self.items)

    @property
    def as_of_thai(self):
        d = self.as_of
        return f"{d.day} {THAI_MONTHS[d.month - 1]} {d.year + 543}"


def fetch_rows(plan_id: int, report_year: int):
    try:
        conn = db.connect()
    except db.DatabaseNotConfigured as exc:
        raise ReportError(str(exc)) from exc
    except Exception as exc:  # pyodbc.Error
        raise ReportError(f"เชื่อมต่อฐานข้อมูลไม่ได้: {exc}") from exc
    try:
        cur = conn.cursor()
        cur.execute(SQL, plan_id, str(report_year))  # SP รับปีเป็น NVARCHAR(4)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]
    except Exception as exc:
        raise ReportError(f"เรียก SP_Follow_up_rp_03 ไม่สำเร็จ: {exc}") from exc
    finally:
        conn.close()


def build_report(rows, plan_id, report_year, as_of=None):
    items = {}
    for r in rows:
        # ตัวระบุรายการ: เลขคำขอ + ลำดับในคำขอ
        key = (r["Req_budget_no"], r["Budget_dtl_seq"])
        if key not in items:
            items[key] = Item(r["fund_center_desc"] or "", r["Budget_Master_IO_Type_Name"] or "",
                              r["PAY_ITEM_NAME"] or "", Decimal(str(r["amount"] or 0)))
        if r["ThaiMonth"]:
            step = r["FollowPlan_item_desc"] or r["FollowPlanValue"] or ""
            items[key].months.append((r["ThaiMonth"], " ".join(step.split())))  # คำอธิบายมี \r\n ปน
    for item in items.values():
        item.months.sort(key=lambda m: FISCAL_ORDER.get(m[0], 99))
    return Report(plan_id, report_year, list(items.values()), as_of or date.today())


def get_report(plan_id: int, report_year: int):
    return build_report(fetch_rows(plan_id, report_year), plan_id, report_year)

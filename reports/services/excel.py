"""ส่งออกรายงาน rp_followup_03 เป็น Excel (.xlsx) โครงเดียวกับหน้าเว็บ"""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .followup import REPORT_TITLE

FONT = "TH Sarabun New"
THIN = Side(style="thin", color="999999")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="D9E1F2")
SUM_FILL = PatternFill("solid", fgColor="F2F2F2")
ITEM_FILL = PatternFill("solid", fgColor="FFF8E1")


def build_workbook(report) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "rp_followup_03"
    f = lambda **kw: Font(name=FONT, size=kw.pop("size", 14), **kw)  # noqa: E731

    ws.append([REPORT_TITLE]); ws["A1"].font = f(bold=True, size=18)
    ws.append([f"รายงานข้อมูล ณ วันที่ {report.as_of_thai}"]); ws["A2"].font = f()
    ws.append([f"ปีงบประมาณ {report.report_year}"]); ws["A3"].font = f()
    for r in (1, 2, 3):
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=4)
        ws.cell(r, 1).alignment = Alignment(horizontal="center")
    ws.append([])

    ws.append(["ส่วนงาน", "ประเภท/\nเดือนที่รายงาน", "รายการ/\nรายงาน", "จำนวนเงิน"])
    head = ws.max_row
    for c in ws[head]:
        c.font, c.fill, c.border = f(bold=True), HEAD_FILL, BORDER
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    ws.append(["", "", f"จำนวนรายการ {report.item_count}", None])
    _style(ws, ws.max_row, f(bold=True), SUM_FILL)

    for item in report.items:
        ws.append([item.org, item.type, item.name, float(item.amount)])
        _style(ws, ws.max_row, f(bold=True), ITEM_FILL)
        for month, step in item.months:
            ws.append(["", month, step, None])
            _style(ws, ws.max_row, f(), None)

    for col, width in zip("ABCD", (34, 24, 52, 18)):
        ws.column_dimensions[col].width = width
    ws.freeze_panes = ws.cell(head + 1, 1)
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0  # หลายหน้าได้ ไม่บีบทุกแถวลงหน้าเดียว
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = f"{head}:{head}"

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _style(ws, row, font, fill):
    for c in ws[row]:
        c.font, c.border = font, BORDER
        c.alignment = Alignment(vertical="top", wrap_text=True)
        if fill:
            c.fill = fill
    ws.cell(row, 4).number_format = "#,##0.00"

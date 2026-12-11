"""เทสต์ทั้งหมดไม่ต่อ SQL Server จริง (mock db.connect)"""
from datetime import date
from io import BytesIO
from unittest import mock

from django.test import SimpleTestCase, override_settings
from openpyxl import load_workbook

from reports.services.followup import SQL, ReportError, build_report, fetch_rows


def row(seq=1, month="ตุลาคม", desc="ขั้นตอน 1 จัดทำแผน\r\n", short="ขั้นตอน 1", **kw):
    """แถวรูปแบบเดียวกับที่ SP_Follow_up_rp_03 ส่งมา"""
    return {"fund_center_desc": "คณะ ก", "Budget_Master_IO_Type_Name": "สิ่งก่อสร้างปีเดียว",
            "Req_budget_no": "7001", "Budget_dtl_seq": seq, "PAY_ITEM_NAME": f"อาคาร {seq}",
            "amount": 1500000, "ThaiMonth": month, "FollowPlan_item_desc": desc,
            "FollowPlanValue": short, **kw}


# SP ส่งยอดเดียวกันซ้ำทุกเดือน และไม่รับประกันลำดับเดือน
ROWS = [
    row(month="ธันวาคม", desc=None, short="ขั้นตอน 2"),
    row(),
    row(seq=2, amount=500),
    row(seq=3, month=None, desc=None, short=None, amount=2000),
]


def fake_connect(rows=ROWS):
    cur = mock.Mock(description=[(c,) for c in rows[0]])
    cur.fetchall.return_value = [tuple(r.values()) for r in rows]
    return mock.Mock(**{"cursor.return_value": cur})


class BuildReportTests(SimpleTestCase):
    def test_groups_items_with_own_amount(self):
        r = build_report(ROWS, 58, 2570, as_of=date(2026, 12, 9))
        self.assertEqual(r.item_count, 3)  # Budget_dtl_seq ต่างกัน = คนละรายการ
        self.assertEqual([i.amount for i in r.items], [1500000, 500, 2000])  # ยอดต่อรายการ ไม่รวมซ้ำตามเดือน
        # เรียงตามปีงบ, ตัด \r\n, ใช้ FollowPlanValue เมื่อไม่มีคำอธิบาย
        self.assertEqual(r.items[0].months, [("ตุลาคม", "ขั้นตอน 1 จัดทำแผน"), ("ธันวาคม", "ขั้นตอน 2")])
        self.assertEqual(r.items[2].months, [])
        self.assertEqual(r.as_of_thai, "9 ธันวาคม 2569")


class FetchRowsTests(SimpleTestCase):
    def test_calls_sp_with_year_as_text(self):
        conn = fake_connect()
        with mock.patch("reports.services.db.connect", return_value=conn):
            self.assertEqual(fetch_rows(58, 2570), ROWS)
        conn.cursor().execute.assert_called_once_with(SQL, 58, "2570")  # SP รับปีเป็น NVARCHAR(4)
        conn.close.assert_called_once()

    def test_connection_error_is_friendly(self):
        with mock.patch("reports.services.db.connect", side_effect=Exception("timeout")):
            with self.assertRaisesMessage(ReportError, "เชื่อมต่อฐานข้อมูลไม่ได้"):
                fetch_rows(58, 2570)


@mock.patch("reports.services.db.connect", new=lambda: fake_connect(ROWS[:2]))
class ViewTests(SimpleTestCase):
    url = "/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=2570"

    def test_page_k2_layout(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        for text in ("อาคาร 1", "จำนวนรายการ 1", "ตุลาคม", "ขั้นตอน 2"):
            self.assertContains(r, text)
        self.assertContains(r, "1,500,000.00", count=1)  # ยอดอยู่ที่แถวรายการเท่านั้น

    def test_index_redirects(self):
        self.assertRedirects(self.client.get("/"), self.url, fetch_redirect_response=False)

    def test_plan_is_required(self):
        r = self.client.get("/rp_followup_03/?p_ReportYear=2570")
        self.assertContains(r, "p_FollowPlan_id", status_code=400)

    def test_bad_year(self):
        r = self.client.get("/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=99")
        self.assertContains(r, "p_ReportYear", status_code=400)

    def test_excel(self):
        r = self.client.get(self.url.replace("/?", "/excel/?"))
        self.assertEqual(r.status_code, 200)
        self.assertIn("rp_followup_03_58_2570.xlsx", r["Content-Disposition"])
        ws = load_workbook(BytesIO(r.content)).active
        self.assertEqual(ws.cell(6, 4).value, None)  # แถวสรุปไม่มียอด
        values = [c for line in ws.iter_rows(values_only=True) for c in line if c is not None]
        for v in ("จำนวนรายการ 1", 1500000.0, "ธันวาคม"):
            self.assertIn(v, values)


class DeployTests(SimpleTestCase):
    def test_dpapi_roundtrip(self):
        from reports.services import dpapi
        self.assertEqual(dpapi.unprotect(dpapi.protect("p@ss}word")), "p@ss}word")

    def test_encrypted_password_is_used(self):
        from reports.services import db, dpapi
        cfg = {"HOST": "h", "PORT": "1433", "NAME": "SAP_FM", "DRIVER": "d", "TRUSTED_CONNECTION": False,
               "TRUST_SERVER_CERT": False, "USER": "u", "PASSWORD": "", "PASSWORD_ENC": dpapi.protect("secret")}
        self.assertIn("PWD={secret}", db.build_connection_string(cfg))

    @override_settings(FORCE_SCRIPT_NAME="/followup")
    @mock.patch("reports.services.db.connect", new=lambda: fake_connect(ROWS[:2]))
    def test_links_keep_prefix_behind_iis(self):
        # เรียกผ่าน WSGIHandler จริงแบบที่ waitress เรียก (test client ไม่ใช้ FORCE_SCRIPT_NAME)
        from django.core.handlers.wsgi import WSGIHandler
        from django.test import RequestFactory
        from django.urls import set_script_prefix

        self.addCleanup(set_script_prefix, "/")  # handler ตั้ง prefix ค้างไว้ใน thread

        def call(path, query=""):
            out = {}
            env = RequestFactory()._base_environ(PATH_INFO=path, QUERY_STRING=query)
            body = b"".join(WSGIHandler()(env, lambda status, headers: out.update(headers=dict(headers))))
            return out["headers"], body.decode("utf-8")

        _, body = call("/rp_followup_03/", "p_FollowPlan_id=58&p_ReportYear=2570")
        self.assertIn('href="/followup/rp_followup_03/excel/?', body)
        headers, _ = call("/")
        self.assertEqual(headers["Location"], "/followup/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=2570")

    @override_settings(FORCE_SCRIPT_NAME="/followup")
    @mock.patch("reports.services.db.connect", new=lambda: fake_connect(ROWS[:2]))
    def test_dev_accepts_prefixed_path_like_iis(self):
        # เครื่อง dev ไม่มี IIS: wsgi ตัด /followup เอง จึงเปิด /followup/... ได้เหมือนบนเซิร์ฟเวอร์
        from django.core.handlers.wsgi import WSGIHandler
        from django.test import RequestFactory
        from django.urls import set_script_prefix

        from config.wsgi import strip_prefix

        self.addCleanup(set_script_prefix, "/")
        app = strip_prefix(WSGIHandler(), "/followup")

        def call(path, query=""):
            out = {}
            env = RequestFactory()._base_environ(PATH_INFO=path, QUERY_STRING=query)
            body = b"".join(app(env, lambda status, headers: out.update(status=status, headers=dict(headers))))
            return out, body.decode("utf-8")

        out, body = call("/followup/rp_followup_03/", "p_FollowPlan_id=58&p_ReportYear=2570")
        self.assertTrue(out["status"].startswith("200"))
        self.assertIn('href="/followup/rp_followup_03/excel/?', body)
        out, _ = call("/followup")
        self.assertEqual(out["headers"]["Location"], "/followup/rp_followup_03/?p_FollowPlan_id=58&p_ReportYear=2570")
        out, _ = call("/rp_followup_03/", "p_FollowPlan_id=58&p_ReportYear=2570")  # path ที่ IIS ตัดแล้วยังใช้ได้
        self.assertTrue(out["status"].startswith("200"))
        out, _ = call("/followupx/")
        self.assertTrue(out["status"].startswith("404"))

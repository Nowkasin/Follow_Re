from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET

from .services import excel
from .services.followup import REPORT_CODE, REPORT_TITLE, ReportError, get_report

DEFAULT_PLAN, DEFAULT_YEAR = 58, 2570


def _params(request):
    """อ่านพารามิเตอร์ชื่อเดียวกับ SSRS: p_FollowPlan_id, p_ReportYear"""
    raw_plan = request.GET.get("p_FollowPlan_id", "").strip()
    raw_year = request.GET.get("p_ReportYear", "").strip()
    plan = int(raw_plan) if raw_plan.isdigit() else None
    year = int(raw_year) if raw_year.isdigit() else None
    errors = []
    if plan is None:
        errors.append("กรุณาระบุรหัสแผนติดตาม (p_FollowPlan_id) เป็นตัวเลข")
    if year is None or not 2500 <= year <= 2700:
        errors.append("กรุณาระบุปีงบประมาณ พ.ศ. (p_ReportYear) เช่น 2570")
    return plan, year, raw_plan, raw_year, errors


@require_GET
def index(request):
    url = reverse("reports:followup_03")
    return redirect(f"{url}?p_FollowPlan_id={DEFAULT_PLAN}&p_ReportYear={DEFAULT_YEAR}")


@require_GET
def followup_03(request):
    plan, year, raw_plan, raw_year, errors = _params(request)
    report = None
    if not errors:
        try:
            report = get_report(plan, year)
        except ReportError as exc:
            errors.append(str(exc))
    return render(request, "reports/followup_03.html", {
        "title": REPORT_TITLE,
        "code": REPORT_CODE,
        "report": report,
        "errors": errors,
        "plan": raw_plan,
        "year": raw_year,
        "query": request.GET.urlencode(),
    }, status=200 if not errors else 400)


@require_GET
def followup_03_excel(request):
    plan, year, *_, errors = _params(request)
    if errors:
        return HttpResponse("\n".join(errors), status=400, content_type="text/plain; charset=utf-8")
    try:
        report = get_report(plan, year)
    except ReportError as exc:
        return HttpResponse(str(exc), status=502, content_type="text/plain; charset=utf-8")
    resp = HttpResponse(
        excel.build_workbook(report),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="{REPORT_CODE}_{plan}_{year}.xlsx"'
    return resp

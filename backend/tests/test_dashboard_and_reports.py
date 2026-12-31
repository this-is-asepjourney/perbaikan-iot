import csv
import io

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from perbaikan_iot.services.report_service import EXPORT_COLUMNS


def test_dashboard_summary_and_filtered_exports(
    client: TestClient,
    tech_headers: dict[str, str],
    factory_and_lines: dict,
) -> None:
    fa = factory_and_lines["factory_a"]
    fb = factory_and_lines["factory_b"]
    fa_l1 = factory_and_lines["fa_line_1"]
    fb_l1 = factory_and_lines["fb_line_1"]

    d1 = client.post(
        "/api/v1/devices",
        json={"mcid": "MCID-A1", "mac_address": "10:00:00:00:00:01", "factory_id": fa["id"], "line_id": fa_l1["id"]},
        headers=tech_headers,
    ).json()
    d2 = client.post(
        "/api/v1/devices",
        json={"mcid": "MCID-B1", "mac_address": "10:00:00:00:00:02", "factory_id": fb["id"], "line_id": fb_l1["id"]},
        headers=tech_headers,
    ).json()

    client.post(
        "/api/v1/repairs",
        json={
            "device_id": d1["id"],
            "factory_id": fa["id"],
            "line_id": fa_l1["id"],
            "repair_date": "2026-12-01",
            "problem_category": "power_supply",
            "problem": "No power",
            "repair_action": "Replaced fuse",
            "component_replaced": "2A Fuse",
            "status": "completed",
        },
        headers=tech_headers,
    )
    client.post(
        "/api/v1/repairs",
        json={
            "device_id": d2["id"],
            "factory_id": fb["id"],
            "line_id": fb_l1["id"],
            "repair_date": "2026-12-15",
            "problem_category": "sensor_failure",
            "problem": "Bad sensor",
            "repair_action": "",
            "status": "pending",
        },
        headers=tech_headers,
    )

    summary = client.get("/api/v1/dashboard/summary", headers=tech_headers)
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_devices"] == 2
    assert s["total_repairs"] == 2
    assert s["completed_repairs"] == 1
    assert s["pending_repairs"] == 1
    assert len(s["repairs_by_factory"]) == 2
    assert len(s["recent_repairs"]) == 2

    # Export Excel filtered to Factory A
    xlsx_resp = client.get(
        f"/api/v1/reports/export?format=xlsx&factory_id={fa['id']}",
        headers=tech_headers,
    )
    assert xlsx_resp.status_code == 200
    wb = load_workbook(io.BytesIO(xlsx_resp.content))
    ws = wb.active
    headers = [ws.cell(row=1, column=c).value for c in range(1, len(EXPORT_COLUMNS) + 1)]
    assert headers == EXPORT_COLUMNS
    assert ws.max_row == 2
    assert ws.cell(row=2, column=2).value == "MCID-A1"
    assert ws.cell(row=2, column=12).value == "Completed"

    # Export CSV filtered to status=pending
    csv_resp = client.get(
        "/api/v1/reports/export?format=csv&status=pending",
        headers=tech_headers,
    )
    assert csv_resp.status_code == 200
    reader = list(csv.reader(io.StringIO(csv_resp.content.decode("utf-8-sig"))))
    assert reader[0] == EXPORT_COLUMNS
    assert len(reader) == 2
    assert reader[1][1] == "MCID-B1"
    assert reader[1][11] == "Pending"

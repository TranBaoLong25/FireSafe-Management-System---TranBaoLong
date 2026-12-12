"""Thiết bị tới hạn bảo dưỡng, giấy kiểm định sắp hết hạn và tác vụ cảnh báo định kỳ.
Chạy: pytest -m alerts -v"""
import json
import logging
import sys
import threading
import types
import urllib.error
from datetime import date, timedelta

import pytest

from app.jobs import alerts as job
from app.services import uc04_rules as rules

from .conftest import API

pytestmark = pytest.mark.alerts

TODAY = date(2026, 12, 11)  # ngày cố định cho các test của tác vụ định kỳ


def d(offset):
    """Ngày hôm nay + offset ngày, dạng chuỗi ISO (cho test gọi API theo giờ thật)."""
    return (date.today() + timedelta(days=offset)).isoformat()


# ====================================================================== quy tắc thuần
@pytest.mark.parametrize("offset,expected", [
    (-1, "OVERDUE"), (0, "DUE_SOON"), (30, "DUE_SOON"), (31, None),
])
def test_phan_loai_han_bao_duong(offset, expected):
    assert rules.maintenance_state(TODAY + timedelta(days=offset), TODAY, 30) == expected


@pytest.mark.parametrize("offset,expected", [
    (-1, "EXPIRED"), (0, "EXPIRING"), (60, "EXPIRING"), (61, None),
])
def test_phan_loai_han_kiem_dinh(offset, expected):
    assert rules.certificate_state(TODAY + timedelta(days=offset), TODAY, 60) == expected


def test_so_ngay_con_lai_am_khi_qua_han():
    assert rules.days_left(date(2026, 12, 8), TODAY) == -3
    assert rules.days_left(date(2026, 12, 21), TODAY) == 10


@pytest.mark.parametrize("passed,failed,total,expected", [
    (0, 0, 0, "INCOMPLETE"), (0, 0, 3, "INCOMPLETE"), (2, 0, 3, "INCOMPLETE"),
    (3, 0, 3, "PASS"), (2, 1, 3, "FAIL"), (0, 3, 3, "FAIL"), (0, 1, 3, "FAIL"),
])
def test_ket_luan_chung_cua_co_so(passed, failed, total, expected):
    assert rules.overall_result(passed, failed, total) == expected


def test_noi_dung_canh_bao_bao_duong():
    row = {"equipment_id": 1, "code": "TB-1", "name": "Bình 1", "facility_id": 7,
           "next_maintenance_date": date(2026, 12, 8), "days_left": -3, "state": "OVERDUE"}
    a = rules.maintenance_alert(row)
    assert a["type"] == "MAINTENANCE_OVERDUE" and a["severity"] == "HIGH"
    assert a["due_date"] == "2026-12-08" and a["days_left"] == -3
    assert "quá hạn bảo dưỡng 3 ngày" in a["message"]

    row.update(days_left=0, state="DUE_SOON", next_maintenance_date=TODAY)
    a = rules.maintenance_alert(row)
    assert a["type"] == "MAINTENANCE_DUE_SOON" and a["severity"] == "MEDIUM"
    assert "hôm nay" in a["message"]


def test_noi_dung_canh_bao_kiem_dinh():
    row = {"equipment_id": 1, "code": "TB-1", "name": "Bình 1", "facility_id": 7,
           "certificate_no": "GKD-9", "expiry_date": date(2027, 1, 5),
           "days_left": 25, "state": "EXPIRING"}
    a = rules.certificate_alert(row)
    assert a["type"] == "CERTIFICATE_EXPIRING"
    assert a["certificate_no"] == "GKD-9"
    assert "GKD-9" in a["message"] and "còn 25 ngày" in a["message"]

    row.update(days_left=-10, state="EXPIRED", expiry_date=date(2026, 12, 1))
    a = rules.certificate_alert(row)
    assert a["type"] == "CERTIFICATE_EXPIRED" and a["severity"] == "HIGH"
    assert "đã hết hạn 10 ngày" in a["message"]


# ====================================================================== API danh sách tới hạn
def due(client, headers, **params):
    r = client.get(f"{API}/equipment/due-maintenance", headers=headers, params=params)
    assert r.status_code == 200, r.json()
    return r.json()


def test_liet_ke_thiet_bi_qua_han_va_sap_toi_han(client, full, make_type, make_equipment):
    t = make_type()["equipment_type_id"]
    make_equipment(t, code="XA", next_maintenance_date=d(100))
    make_equipment(t, code="QUA-HAN", next_maintenance_date=d(-3))
    make_equipment(t, code="SAP", next_maintenance_date=d(10))
    make_equipment(t, code="CHUA-CO-LICH")
    body = due(client, full, days=30)
    assert [(x["code"], x["state"], x["days_left"]) for x in body["data"]] == [
        ("QUA-HAN", "OVERDUE", -3), ("SAP", "DUE_SOON", 10)]
    assert body["meta"]["total"] == 2


def test_den_han_hom_nay_van_tinh_la_sap_toi_han(client, full, make_equipment):
    make_equipment(code="HOM-NAY", next_maintenance_date=d(0))
    item = due(client, full, days=0)["data"][0]
    assert (item["code"], item["state"], item["days_left"]) == ("HOM-NAY", "DUE_SOON", 0)


def test_so_ngay_canh_bao_cat_danh_sach(client, full, make_equipment):
    make_equipment(code="QUA-HAN", next_maintenance_date=d(-3))
    make_equipment(code="SAP", next_maintenance_date=d(10))
    assert [x["code"] for x in due(client, full, days=5)["data"]] == ["QUA-HAN"]
    assert [x["code"] for x in due(client, full, days=10)["data"]] == ["QUA-HAN", "SAP"]


def test_co_the_bo_thiet_bi_da_qua_han(client, full, make_equipment):
    make_equipment(code="QUA-HAN", next_maintenance_date=d(-3))
    make_equipment(code="SAP", next_maintenance_date=d(10))
    body = due(client, full, days=30, include_overdue="false")
    assert [x["code"] for x in body["data"]] == ["SAP"]


def test_loc_theo_co_so_va_tinh_trang(client, full, make_type, make_equipment):
    t = make_type()["equipment_type_id"]
    make_equipment(t, code="CS1", facility_id=1, next_maintenance_date=d(-1))
    make_equipment(t, code="CS2", facility_id=2, next_maintenance_date=d(-1))
    make_equipment(t, code="HONG", facility_id=1, status="BROKEN", next_maintenance_date=d(-1))
    assert [x["code"] for x in due(client, full, facility_id=2)["data"]] == ["CS2"]
    assert sorted(x["code"] for x in due(client, full, facility_id=1)["data"]) == ["CS1", "HONG"]
    assert [x["code"] for x in due(client, full, facility_id=1, status="ACTIVE")["data"]] == ["CS1"]


def test_co_ten_loai_thiet_bi_va_phan_trang(client, full, make_type, make_equipment):
    t = make_type()
    for n in range(3):
        make_equipment(t["equipment_type_id"], code=f"TB-{n}", next_maintenance_date=d(-3 + n))
    page2 = due(client, full, limit=2, page=2)
    assert [x["code"] for x in page2["data"]] == ["TB-2"]
    assert page2["meta"] == {"page": 2, "limit": 2, "total": 3, "total_pages": 2}
    assert page2["data"][0]["equipment_type_name"] == t["name"]


def test_bao_duong_xong_thi_roi_khoi_danh_sach(client, full, make_type, make_equipment, add_maintenance):
    t = make_type(cycle=180)["equipment_type_id"]
    e = make_equipment(t, code="QUA-HAN", next_maintenance_date=d(-3))
    assert [x["code"] for x in due(client, full)["data"]] == ["QUA-HAN"]
    r = add_maintenance(e["equipment_id"], maintenance_date=d(0))
    assert r.status_code == 201
    assert due(client, full)["data"] == []  # ngày kế tiếp = hôm nay + 180 ngày


def test_duong_dan_due_maintenance_khong_bi_hieu_la_ma_thiet_bi(client, full):
    r = client.get(f"{API}/equipment/due-maintenance", headers=full)
    assert r.status_code == 200
    assert r.json()["data"] == []


def test_so_ngay_khong_hop_le_tra_400(client, full):
    for bad in (-1, 366, "abc"):
        r = client.get(f"{API}/equipment/due-maintenance", headers=full, params={"days": bad})
        assert r.status_code == 400, bad


def test_danh_sach_toi_han_can_quyen_equipment_read(client, headers):
    assert client.get(f"{API}/equipment/due-maintenance").status_code == 401
    r = client.get(f"{API}/equipment/due-maintenance", headers=headers("safety:read"))
    assert r.status_code == 403
    r = client.get(f"{API}/equipment/due-maintenance", headers=headers("equipment:read"))
    assert r.status_code == 200


# ====================================================================== tác vụ cảnh báo
@pytest.fixture()
def seeded_alerts(make_type, make_equipment, add_certificate):
    """Dữ liệu cho TODAY = 2026-12-11. Kỳ vọng với 30 ngày bảo dưỡng, 60 ngày kiểm định:
    QUA-HAN (quá 3 ngày), SAP-TOI (còn 10 ngày), KD-HET-HAN (hết hạn 10 ngày),
    KD-SAP-HET (còn 25 ngày). Các thiết bị còn lại không được cảnh báo."""
    t = make_type()["equipment_type_id"]
    make_equipment(t, code="QUA-HAN", next_maintenance_date="2026-12-08")
    make_equipment(t, code="SAP-TOI", next_maintenance_date="2026-12-21")
    make_equipment(t, code="CON-LAU", next_maintenance_date="2027-06-01")
    make_equipment(t, code="HONG", status="BROKEN", next_maintenance_date="2026-12-01")

    het_han = make_equipment(t, code="KD-HET-HAN")["equipment_id"]
    add_certificate(het_han, issued_date="2025-01-01", expiry_date="2026-12-01")

    da_gia_han = make_equipment(t, code="KD-DA-GIA-HAN")["equipment_id"]
    add_certificate(da_gia_han, issued_date="2024-01-01", expiry_date="2025-01-01")
    add_certificate(da_gia_han, issued_date="2026-01-01", expiry_date="2027-12-31")

    sap_het = make_equipment(t, code="KD-SAP-HET")["equipment_id"]
    add_certificate(sap_het, certificate_no="GKD-SAP", issued_date="2026-01-05",
                    expiry_date="2027-01-05")


def run(app, **kw):
    kw.setdefault("today", TODAY)
    kw.setdefault("maintenance_days", 30)
    kw.setdefault("certificate_days", 60)
    return job.run_once(app.state.session_factory, **kw)


def test_quet_dung_thiet_bi_can_canh_bao(app, seeded_alerts):
    result = run(app, dry_run=True)
    assert result["counts"] == {
        "MAINTENANCE_OVERDUE": 1, "MAINTENANCE_DUE_SOON": 1,
        "CERTIFICATE_EXPIRED": 1, "CERTIFICATE_EXPIRING": 1}
    assert result["total"] == 4
    assert [(a["type"], a["equipment_code"], a["days_left"]) for a in result["alerts"]] == [
        ("MAINTENANCE_OVERDUE", "QUA-HAN", -3),
        ("MAINTENANCE_DUE_SOON", "SAP-TOI", 10),
        ("CERTIFICATE_EXPIRED", "KD-HET-HAN", -10),
        ("CERTIFICATE_EXPIRING", "KD-SAP-HET", 25),
    ]
    sap_het = result["alerts"][3]
    assert sap_het["certificate_no"] == "GKD-SAP" and sap_het["due_date"] == "2027-01-05"


def test_thiet_bi_da_gia_han_kiem_dinh_khong_bi_canh_bao(app, seeded_alerts):
    codes = [a["equipment_code"] for a in run(app, dry_run=True)["alerts"]]
    assert "KD-DA-GIA-HAN" not in codes


def test_thiet_bi_hong_khong_bi_nhac_bao_duong(app, seeded_alerts):
    codes = [a["equipment_code"] for a in run(app, dry_run=True)["alerts"]]
    assert "HONG" not in codes and "CON-LAU" not in codes


def test_so_ngay_canh_bao_lam_thay_doi_ket_qua(app, seeded_alerts):
    result = run(app, dry_run=True, maintenance_days=5, certificate_days=10)
    assert [a["equipment_code"] for a in result["alerts"]] == ["QUA-HAN", "KD-HET-HAN"]


def test_ghi_log_tung_canh_bao_va_dong_tong_ket(app, seeded_alerts, caplog):
    caplog.set_level(logging.INFO, logger="pccc.alerts")
    run(app, dry_run=True)
    text = caplog.text
    assert "[alerts] Bắt đầu: ngày=2026-12-11" in text
    assert "MAINTENANCE_OVERDUE | QUA-HAN" in text
    assert "CERTIFICATE_EXPIRING | KD-SAP-HET" in text
    assert "[alerts] Kết thúc: tổng=4" in text
    assert "gửi=DRY_RUN" in text


def test_chay_thu_khong_gui_di(app, seeded_alerts, monkeypatch):
    sent = []
    monkeypatch.setattr(job, "deliver", lambda *a, **k: sent.append(a) or True)
    result = run(app, dry_run=True, notification_url="http://noi-bo/alerts")
    assert result["delivery"] == "DRY_RUN" and sent == []


def test_gui_mot_lan_voi_toan_bo_canh_bao(app, seeded_alerts, monkeypatch):
    sent = []

    def fake_deliver(alerts, url, token=None, timeout=10):
        sent.append((alerts, url, token))
        return True

    monkeypatch.setattr(job, "deliver", fake_deliver)
    monkeypatch.setenv("NOTIFICATION_TOKEN", "bi-mat")
    result = run(app, notification_url="http://noi-bo/alerts")
    assert result["delivery"] == "SENT"
    assert len(sent) == 1
    alerts, url, token = sent[0]
    assert len(alerts) == 4 and url == "http://noi-bo/alerts" and token == "bi-mat"


def test_gui_loi_thi_bao_failed_nhung_khong_nem_loi(app, seeded_alerts, monkeypatch):
    monkeypatch.setattr(job, "deliver", lambda *a, **k: False)
    assert run(app, notification_url="http://noi-bo/alerts")["delivery"] == "FAILED"


def test_chua_cau_hinh_url_thi_chi_ghi_log(app, seeded_alerts, monkeypatch, caplog):
    monkeypatch.delenv("NOTIFICATION_URL", raising=False)
    caplog.set_level(logging.INFO, logger="pccc.alerts")
    result = run(app)
    assert result["delivery"] == "SKIPPED_NO_URL"
    assert "Chưa cấu hình NOTIFICATION_URL" in caplog.text


def test_khong_co_gi_de_gui(app, monkeypatch):
    monkeypatch.setattr(job, "deliver", lambda *a, **k: pytest.fail("không được gửi"))
    result = run(app, notification_url="http://noi-bo/alerts")
    assert result["total"] == 0 and result["delivery"] == "NOTHING_TO_SEND"


# ---------------------------------------------------------------- gửi HTTP
class FakeResponse:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_deliver_gui_dung_noi_dung(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout=None):
        seen["request"], seen["timeout"] = request, timeout
        return FakeResponse(200)

    monkeypatch.setattr(job.urllib.request, "urlopen", fake_urlopen)
    assert job.deliver([{"type": "X"}], "http://noi-bo/alerts", token="abc", timeout=3) is True
    request = seen["request"]
    assert request.full_url == "http://noi-bo/alerts" and request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer abc"
    body = json.loads(request.data.decode("utf-8"))
    assert body["source"] == "pccc-service-equipment"
    assert body["alerts"] == [{"type": "X"}] and "generated_at" in body
    assert seen["timeout"] == 3


def test_deliver_khong_gui_header_khi_khong_co_token(monkeypatch):
    seen = {}
    monkeypatch.setattr(job.urllib.request, "urlopen",
                        lambda request, timeout=None: seen.update(request=request) or FakeResponse(204))
    assert job.deliver([], "https://noi-bo/alerts") is True
    assert seen["request"].get_header("Authorization") is None


def test_deliver_tra_false_khi_loi_mang_hoac_ma_khong_phai_2xx(monkeypatch):
    def down(request, timeout=None):
        raise urllib.error.URLError("không kết nối được")

    monkeypatch.setattr(job.urllib.request, "urlopen", down)
    assert job.deliver([{"type": "X"}], "http://noi-bo/alerts") is False

    monkeypatch.setattr(job.urllib.request, "urlopen", lambda r, timeout=None: FakeResponse(500))
    assert job.deliver([{"type": "X"}], "http://noi-bo/alerts") is False


def test_deliver_tu_choi_url_khong_phai_http(monkeypatch):
    monkeypatch.setattr(job.urllib.request, "urlopen",
                        lambda *a, **k: pytest.fail("không được gọi"))
    assert job.deliver([{"type": "X"}], "file:///etc/passwd") is False


# ---------------------------------------------------------------- cấu hình và chạy nền
def test_doc_so_ngay_canh_bao_tu_bien_moi_truong(monkeypatch):
    monkeypatch.setenv("ALERT_MAINTENANCE_DAYS", "7")
    monkeypatch.setenv("ALERT_CERTIFICATE_DAYS", "90")
    assert job.read_settings() == (7, 90)
    for bad in ("abc", "-1", ""):
        monkeypatch.setenv("ALERT_MAINTENANCE_DAYS", bad)
        assert job.read_settings()[0] == 30  # giá trị sai thì dùng mặc định
    monkeypatch.delenv("ALERT_CERTIFICATE_DAYS")
    assert job.read_settings()[1] == 60


def test_mac_dinh_khong_bat_chay_nen(monkeypatch):
    monkeypatch.delenv("ALERT_JOB_ENABLED", raising=False)
    assert job.start_scheduler(object()) is None


def test_bat_chay_nen_theo_bien_moi_truong(monkeypatch):
    monkeypatch.setattr(job.AlertScheduler, "start", lambda self: None)
    monkeypatch.setenv("ALERT_JOB_ENABLED", "true")
    monkeypatch.delenv("ALERT_JOB_INTERVAL_HOURS", raising=False)
    assert job.start_scheduler(object()).interval == 24 * 3600
    monkeypatch.setenv("ALERT_JOB_INTERVAL_HOURS", "6")
    assert job.start_scheduler(object()).interval == 6 * 3600
    monkeypatch.setenv("ALERT_JOB_INTERVAL_HOURS", "khong-phai-so")
    assert job.start_scheduler(object()).interval == 24 * 3600


def test_scheduler_chay_ngay_khi_khoi_dong_va_dung_duoc(monkeypatch):
    called = threading.Event()
    monkeypatch.setattr(job, "run_once", lambda factory, **kw: called.set())
    scheduler = job.AlertScheduler(object(), interval_seconds=3600)
    scheduler.start()
    assert called.wait(2)
    scheduler.stop()
    assert not scheduler._thread.is_alive()


def test_scheduler_khong_chet_khi_mot_lan_chay_bi_loi(monkeypatch):
    calls, second_run = [], threading.Event()

    def flaky(factory, **kw):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("CSDL tạm thời lỗi")
        second_run.set()

    monkeypatch.setattr(job, "run_once", flaky)
    scheduler = job.AlertScheduler(object(), interval_seconds=0.05)
    scheduler.start()
    assert second_run.wait(2)
    scheduler.stop()


def test_chay_bang_dong_lenh(app, seeded_alerts, caplog, monkeypatch):
    # Không đọc file .env thật của máy đang chạy test
    monkeypatch.setitem(sys.modules, "dotenv", types.SimpleNamespace(load_dotenv=lambda *a, **k: False))
    caplog.set_level(logging.INFO, logger="pccc.alerts")
    assert job.main(["--dry-run", "--today", "2026-12-11"]) == 0
    assert "[alerts] Kết thúc: tổng=" in caplog.text
    assert "gửi=DRY_RUN" in caplog.text


# ---------------------------------------------------------------- API chạy tay
def test_api_chay_tay_mac_dinh_chi_liet_ke(client, full, make_type, make_equipment, monkeypatch):
    monkeypatch.setattr(job, "deliver", lambda *a, **k: pytest.fail("không được gửi"))
    monkeypatch.setenv("NOTIFICATION_URL", "http://noi-bo/alerts")
    t = make_type()["equipment_type_id"]
    make_equipment(t, code="QUA-HAN", next_maintenance_date=d(-3))
    r = client.post(f"{API}/jobs/alerts/run", headers=full)
    assert r.status_code == 200, r.json()
    data = r.json()["data"]
    assert data["dry_run"] is True and data["delivery"] == "DRY_RUN"
    assert data["counts"]["MAINTENANCE_OVERDUE"] == 1
    assert data["alerts"][0]["equipment_code"] == "QUA-HAN"


def test_api_chay_tay_gui_that_khi_dry_run_false(client, full, make_equipment, monkeypatch):
    sent = []
    monkeypatch.setattr(job, "deliver", lambda alerts, url, token=None, timeout=10: sent.append(url) or True)
    monkeypatch.setenv("NOTIFICATION_URL", "http://noi-bo/alerts")
    make_equipment(code="QUA-HAN", next_maintenance_date=d(-3))
    r = client.post(f"{API}/jobs/alerts/run", headers=full, params={"dry_run": "false"})
    assert r.json()["data"]["delivery"] == "SENT" and sent == ["http://noi-bo/alerts"]


def test_api_chay_tay_can_quyen_equipment_write(client, headers):
    assert client.post(f"{API}/jobs/alerts/run").status_code == 401
    r = client.post(f"{API}/jobs/alerts/run", headers=headers("equipment:read"))
    assert r.status_code == 403
    r = client.post(f"{API}/jobs/alerts/run", headers=headers("equipment:write"))
    assert r.status_code == 200

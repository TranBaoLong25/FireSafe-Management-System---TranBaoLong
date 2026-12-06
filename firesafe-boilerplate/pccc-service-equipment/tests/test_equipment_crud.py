"""CRUD thiết bị, bảo dưỡng, kiểm định, điều kiện an toàn, nguồn nước.
Chạy: pytest -m crud -v"""
import time
from decimal import Decimal

import pytest

from .conftest import ALL_PERMISSIONS, API, _token

pytestmark = pytest.mark.crud


def err(resp):
    return resp.json()["error"]


# ---------------------------------------------------------------- xác thực
def test_health_khong_can_token(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_khong_co_token_tra_401(client):
    r = client.get(f"{API}/equipment")
    assert r.status_code == 401
    assert err(r)["code"] == "UNAUTHORIZED"


def test_token_sai_tra_401(client):
    r = client.get(f"{API}/equipment", headers={"Authorization": "Bearer khong-hop-le"})
    assert r.status_code == 401


def test_token_het_han_tra_401(client):
    token = _token(ALL_PERMISSIONS, ttl=-10)
    r = client.get(f"{API}/equipment", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


def test_thieu_quyen_tra_403(client, headers):
    r = client.get(f"{API}/equipment", headers=headers("safety:read"))
    assert r.status_code == 403
    assert err(r)["code"] == "FORBIDDEN"


# ---------------------------------------------------------------- loại thiết bị
def test_tao_va_xem_loai_thiet_bi(client, full):
    r = client.post(f"{API}/equipment-types", headers=full, json={
        "code": "BCC_BOT", "name": "Bình chữa cháy bột",
        "category": "FIRE_EXTINGUISHING_EQUIPMENT", "maintenance_cycle_days": 180,
        "standard_ref": "TCVN 3890:2023"})
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["category"] == "FIRE_EXTINGUISHING_EQUIPMENT"
    assert data["maintenance_cycle_days"] == 180

    got = client.get(f"{API}/equipment-types/{data['equipment_type_id']}", headers=full)
    assert got.status_code == 200
    assert got.json()["data"]["code"] == "BCC_BOT"


def test_danh_sach_loai_co_phan_trang(client, full, make_type):
    for _ in range(3):
        make_type()
    r = client.get(f"{API}/equipment-types?limit=2&page=2", headers=full)
    assert r.status_code == 200
    assert len(r.json()["data"]) == 1
    assert r.json()["meta"] == {"page": 2, "limit": 2, "total": 3, "total_pages": 2}


def test_loc_loai_theo_nhom(client, full, make_type):
    make_type(category="EVACUATION_ROUTE")
    make_type(category="FIRE_ALARM_SYSTEM")
    r = client.get(f"{API}/equipment-types?category=EVACUATION_ROUTE", headers=full)
    assert [t["category"] for t in r.json()["data"]] == ["EVACUATION_ROUTE"]


def test_sua_loai_thiet_bi(client, full, make_type):
    t = make_type()
    r = client.put(f"{API}/equipment-types/{t['equipment_type_id']}", headers=full,
                   json={"name": "Tên mới", "maintenance_cycle_days": 90})
    assert r.status_code == 200
    assert r.json()["data"]["name"] == "Tên mới"
    assert r.json()["data"]["maintenance_cycle_days"] == 90


def test_xoa_loai_chua_dung(client, full, make_type):
    t = make_type()
    r = client.delete(f"{API}/equipment-types/{t['equipment_type_id']}", headers=full)
    assert r.status_code == 200
    assert r.json()["data"] == {"id": t["equipment_type_id"]}
    assert client.get(f"{API}/equipment-types/{t['equipment_type_id']}", headers=full).status_code == 404


def test_xem_loai_khong_ton_tai(client, full):
    r = client.get(f"{API}/equipment-types/9999", headers=full)
    assert r.status_code == 404
    assert err(r)["code"] == "NOT_FOUND"


def test_trung_ma_loai_tra_409(client, full, make_type):
    make_type(code="TRUNG")
    r = client.post(f"{API}/equipment-types", headers=full, json={
        "code": "TRUNG", "name": "Trùng", "category": "FIRE_ALARM_SYSTEM"})
    assert r.status_code == 409
    assert err(r)["code"] == "CONFLICT"


def test_tao_loai_thieu_truong(client, full):
    r = client.post(f"{API}/equipment-types", headers=full, json={})
    assert r.status_code == 400
    assert err(r)["code"] == "VALIDATION_ERROR"
    assert {"code", "name", "category"} <= set(err(r)["details"])


def test_tao_loai_truong_la_bi_tu_choi(client, full):
    r = client.post(f"{API}/equipment-types", headers=full, json={
        "code": "X", "name": "X", "category": "FIRE_ALARM_SYSTEM", "khong_co": 1})
    assert r.status_code == 400
    assert "khong_co" in err(r)["details"]


def test_chu_ky_bao_duong_phai_lon_hon_0(client, full):
    r = client.post(f"{API}/equipment-types", headers=full, json={
        "code": "X", "name": "X", "category": "FIRE_ALARM_SYSTEM", "maintenance_cycle_days": 0})
    assert r.status_code == 400
    assert "maintenance_cycle_days" in err(r)["details"]


def test_ghi_loai_can_quyen_rieng(client, headers):
    r = client.post(f"{API}/equipment-types", headers=headers("equipment:read", "equipment:write"),
                    json={"code": "X", "name": "X", "category": "FIRE_ALARM_SYSTEM"})
    assert r.status_code == 403


# ---------------------------------------------------------------- thiết bị
def test_tao_thiet_bi_mac_dinh_dang_hoat_dong(client, full, make_type):
    t = make_type()
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB001", "facility_id": 3, "equipment_type_id": t["equipment_type_id"],
        "name": "Bình bột tầng 1", "manufacturer": "ABC", "latitude": 10.77, "longitude": 106.69,
        "qr_code": "QR-TB001"})
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["status"] == "ACTIVE"
    assert data["facility_id"] == 3
    assert data["created_at"] and data["updated_at"]


def test_tao_thiet_bi_thieu_truong(client, full):
    r = client.post(f"{API}/equipment", headers=full, json={})
    assert r.status_code == 400
    assert {"code", "facility_id", "equipment_type_id", "name"} <= set(err(r)["details"])


def test_tao_thiet_bi_voi_loai_khong_ton_tai(client, full):
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB", "facility_id": 1, "equipment_type_id": 9999, "name": "X"})
    assert r.status_code == 400
    assert "equipment_type_id" in err(r)["details"]


def test_trung_ma_thiet_bi_tra_409(client, full, make_equipment):
    e = make_equipment(code="TB-TRUNG")
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB-TRUNG", "facility_id": 1, "equipment_type_id": e["equipment_type_id"], "name": "X"})
    assert r.status_code == 409


def test_trung_ma_qr_tra_409(client, full, make_equipment):
    e = make_equipment(qr_code="QR-1")
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB-KHAC", "facility_id": 1, "equipment_type_id": e["equipment_type_id"],
        "name": "X", "qr_code": "QR-1"})
    assert r.status_code == 409


def test_toa_do_ngoai_khoang_tra_400(client, full, make_type):
    t = make_type()
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB", "facility_id": 1, "equipment_type_id": t["equipment_type_id"],
        "name": "X", "latitude": 123})
    assert r.status_code == 400
    assert "latitude" in err(r)["details"]


def test_ngay_lap_khong_truoc_ngay_san_xuat(client, full, make_type):
    t = make_type()
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB", "facility_id": 1, "equipment_type_id": t["equipment_type_id"], "name": "X",
        "manufacture_date": "2026-06-01", "install_date": "2026-01-01"})
    assert r.status_code == 400
    assert "install_date" in err(r)["details"]


def test_chi_tiet_thiet_bi_kem_loai_va_giay_kiem_dinh(client, full, make_equipment, add_certificate):
    e = make_equipment()
    add_certificate(e["equipment_id"], certificate_no="GKD-A")
    r = client.get(f"{API}/equipment/{e['equipment_id']}", headers=full)
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["equipment_type"]["equipment_type_id"] == e["equipment_type_id"]
    assert [c["certificate_no"] for c in data["certificates"]] == ["GKD-A"]


def test_loc_thiet_bi_theo_co_so_va_tinh_trang(client, full, make_equipment, make_type):
    t = make_type()["equipment_type_id"]
    make_equipment(t, facility_id=1, code="A1")
    make_equipment(t, facility_id=2, code="B1", status="BROKEN")
    r = client.get(f"{API}/equipment?facility_id=2", headers=full)
    assert [e["code"] for e in r.json()["data"]] == ["B1"]
    r = client.get(f"{API}/equipment?status=BROKEN", headers=full)
    assert [e["code"] for e in r.json()["data"]] == ["B1"]


def test_loc_thiet_bi_theo_ma_qr_va_tim_kiem(client, full, make_equipment):
    make_equipment(code="A1", qr_code="QR-A1", name="Bình chữa cháy tầng 1")
    make_equipment(code="A2", name="Đầu báo khói tầng 2")
    r = client.get(f"{API}/equipment?qr_code=QR-A1", headers=full)
    assert [e["code"] for e in r.json()["data"]] == ["A1"]
    r = client.get(f"{API}/equipment?q=khói", headers=full)
    assert [e["code"] for e in r.json()["data"]] == ["A2"]


def test_loc_thiet_bi_theo_khoang_ngay_bao_duong(client, full, make_equipment, make_type):
    t = make_type()["equipment_type_id"]
    make_equipment(t, code="SOM", next_maintenance_date="2027-01-01")
    make_equipment(t, code="MUON", next_maintenance_date="2027-06-01")
    r = client.get(f"{API}/equipment?next_maintenance_date_to=2027-02-01", headers=full)
    assert [e["code"] for e in r.json()["data"]] == ["SOM"]
    r = client.get(f"{API}/equipment?next_maintenance_date_from=2027-02-01", headers=full)
    assert [e["code"] for e in r.json()["data"]] == ["MUON"]


def test_sua_thiet_bi(client, full, make_equipment):
    e = make_equipment()
    r = client.put(f"{API}/equipment/{e['equipment_id']}", headers=full, json={"name": "Tên mới"})
    assert r.status_code == 200
    assert r.json()["data"]["name"] == "Tên mới"
    r = client.patch(f"{API}/equipment/{e['equipment_id']}", headers=full, json={"manufacturer": "XYZ"})
    assert r.json()["data"]["manufacturer"] == "XYZ"


@pytest.mark.parametrize("field,value", [("facility_id", 9), ("code", "DOI-MA")])
def test_khong_doi_duoc_co_so_va_ma_thiet_bi(client, full, make_equipment, field, value):
    e = make_equipment()
    r = client.put(f"{API}/equipment/{e['equipment_id']}", headers=full, json={field: value})
    assert r.status_code == 400
    assert field in err(r)["details"]


def test_thiet_bi_khong_co_delete(client, full, make_equipment):
    e = make_equipment()
    r = client.delete(f"{API}/equipment/{e['equipment_id']}", headers=full)
    assert r.status_code == 405
    assert err(r)["code"] == "METHOD_NOT_ALLOWED"


# ---------------------------------------------------------------- bảo dưỡng
def test_ghi_va_xem_bao_duong(client, full, make_equipment, add_maintenance):
    e = make_equipment()
    r = add_maintenance(e["equipment_id"], maintenance_type="INSPECTION",
                        performed_by="Nguyễn Văn A", result="PASS", cost="150000.50",
                        attachment_url="https://files/bb.pdf")
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["maintenance_type"] == "INSPECTION"
    assert data["result"] == "PASS"
    assert Decimal(str(data["cost"])) == Decimal("150000.50")

    got = client.get(f"{API}/equipment-maintenances/{data['maintenance_id']}", headers=full)
    assert got.status_code == 200
    listing = client.get(f"{API}/equipment-maintenances?equipment_id={e['equipment_id']}", headers=full)
    assert listing.json()["meta"]["total"] == 1


def test_bao_duong_thiet_bi_khong_ton_tai(add_maintenance):
    r = add_maintenance(9999)
    assert r.status_code == 400
    assert "equipment_id" in err(r)["details"]


def test_loc_bao_duong_theo_loai_va_khoang_ngay(client, full, make_equipment, add_maintenance):
    e = make_equipment()["equipment_id"]
    add_maintenance(e, maintenance_date="2026-01-10", maintenance_type="PERIODIC")
    add_maintenance(e, maintenance_date="2026-06-10", maintenance_type="REPAIR")
    r = client.get(f"{API}/equipment-maintenances?maintenance_type=REPAIR", headers=full)
    assert [m["maintenance_date"] for m in r.json()["data"]] == ["2026-06-10"]
    r = client.get(f"{API}/equipment-maintenances?maintenance_date_to=2026-03-01", headers=full)
    assert [m["maintenance_date"] for m in r.json()["data"]] == ["2026-01-10"]


# ---------------------------------------------------------------- giấy kiểm định
def test_crud_giay_kiem_dinh(client, full, make_equipment, add_certificate):
    e = make_equipment()["equipment_id"]
    created = add_certificate(e, certificate_no="GKD-001", issuing_body="Cục PCCC")
    assert created.status_code == 201
    cid = created.json()["data"]["certificate_id"]

    assert client.get(f"{API}/equipment-certificates/{cid}", headers=full).status_code == 200
    r = client.put(f"{API}/equipment-certificates/{cid}", headers=full, json={"expiry_date": "2028-01-01"})
    assert r.status_code == 200
    assert r.json()["data"]["expiry_date"] == "2028-01-01"

    listing = client.get(f"{API}/equipment-certificates?equipment_id={e}", headers=full)
    assert listing.json()["meta"]["total"] == 1

    assert client.delete(f"{API}/equipment-certificates/{cid}", headers=full).status_code == 200
    assert client.get(f"{API}/equipment-certificates/{cid}", headers=full).status_code == 404


def test_loc_giay_kiem_dinh_sap_het_han(client, full, make_equipment, add_certificate):
    e = make_equipment()["equipment_id"]
    add_certificate(e, certificate_no="SAP-HET", expiry_date="2027-01-15")
    add_certificate(e, certificate_no="CON-LAU", expiry_date="2028-01-15")
    r = client.get(f"{API}/equipment-certificates?expiry_date_to=2027-02-01", headers=full)
    assert [c["certificate_no"] for c in r.json()["data"]] == ["SAP-HET"]


# ---------------------------------------------------------------- điều kiện an toàn
def test_crud_dieu_kien_an_toan(client, full):
    r = client.post(f"{API}/safety-conditions", headers=full, json={
        "code": "DK01", "name": "Nội quy và biển báo", "category": "Quản lý",
        "legal_basis": "Luật PCCC và CNCH 2024", "applicable_facility_types": [1, 2]})
    assert r.status_code == 201
    sid = r.json()["data"]["safety_condition_id"]
    assert r.json()["data"]["applicable_facility_types"] == [1, 2]

    r = client.put(f"{API}/safety-conditions/{sid}", headers=full, json={"name": "Tên mới"})
    assert r.json()["data"]["name"] == "Tên mới"
    assert client.get(f"{API}/safety-conditions?category=Quản lý", headers=full).json()["meta"]["total"] == 1
    assert client.delete(f"{API}/safety-conditions/{sid}", headers=full).status_code == 200


def test_trung_ma_dieu_kien_tra_409(client, full, make_condition):
    make_condition(code="DK-TRUNG")
    r = client.post(f"{API}/safety-conditions", headers=full, json={
        "code": "DK-TRUNG", "name": "X", "category": "Quản lý"})
    assert r.status_code == 409


def test_danh_gia_co_so_mac_dinh_chua_danh_gia(client, full, make_condition):
    c = make_condition()
    r = client.post(f"{API}/facility-safety-conditions", headers=full, json={
        "facility_id": 5, "safety_condition_id": c["safety_condition_id"]})
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["compliance_status"] == "NOT_ASSESSED"

    r = client.put(f"{API}/facility-safety-conditions/{data['facility_safety_condition_id']}",
                   headers=full, json={"compliance_status": "PASS", "assessed_by": 7,
                                       "note": "Đạt yêu cầu"})
    assert r.status_code == 200
    assert r.json()["data"]["compliance_status"] == "PASS"


def test_loc_danh_gia_theo_co_so(client, full, make_condition):
    c1, c2 = make_condition(), make_condition()
    for cid, facility in ((c1, 1), (c2, 2)):
        client.post(f"{API}/facility-safety-conditions", headers=full, json={
            "facility_id": facility, "safety_condition_id": cid["safety_condition_id"]})
    r = client.get(f"{API}/facility-safety-conditions?facility_id=2", headers=full)
    assert [x["facility_id"] for x in r.json()["data"]] == [2]


# ---------------------------------------------------------------- nguồn nước
def test_crud_nguon_nuoc(client, full):
    r = client.post(f"{API}/water-sources", headers=full, json={
        "facility_id": 1, "source_type": "TANK", "capacity": 50.5, "flow_rate": 10,
        "latitude": 10.77, "longitude": 106.69})
    assert r.status_code == 201
    data = r.json()["data"]
    assert data["status"] == "USABLE"

    r = client.patch(f"{API}/water-sources/{data['water_source_id']}", headers=full,
                     json={"status": "LIMITED"})
    assert r.json()["data"]["status"] == "LIMITED"
    assert client.delete(f"{API}/water-sources/{data['water_source_id']}", headers=full).status_code == 200


def test_loc_nguon_nuoc_cong_cong(client, full):
    client.post(f"{API}/water-sources", headers=full, json={"source_type": "HYDRANT"})
    client.post(f"{API}/water-sources", headers=full, json={"facility_id": 1, "source_type": "TANK"})
    r = client.get(f"{API}/water-sources?is_public=true", headers=full)
    assert [w["source_type"] for w in r.json()["data"]] == ["HYDRANT"]
    r = client.get(f"{API}/water-sources?is_public=false", headers=full)
    assert [w["source_type"] for w in r.json()["data"]] == ["TANK"]

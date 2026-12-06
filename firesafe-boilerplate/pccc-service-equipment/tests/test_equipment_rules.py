"""Quy tắc nghiệp vụ UC04.  Chạy: pytest -m rules -v"""
from datetime import date

import pytest

from app.services.equipment_maintenance_service import calc_next_maintenance_date

from .conftest import API

pytestmark = pytest.mark.rules


def err(resp):
    return resp.json()["error"]


def next_date_of(client, full, equipment_id):
    r = client.get(f"{API}/equipment/{equipment_id}", headers=full)
    return r.json()["data"]["next_maintenance_date"]


# ---------------------------------------------------------------- tính ngày bảo dưỡng kế tiếp
def test_calc_dung_next_due_date_khi_co_nhap():
    assert calc_next_maintenance_date(date(2026, 12, 5), date(2027, 1, 1), 180, None) == date(2027, 1, 1)


def test_calc_cong_chu_ky_khi_khong_nhap():
    assert calc_next_maintenance_date(date(2026, 12, 5), None, 180, None) == date(2027, 6, 3)


def test_calc_giu_nguyen_khi_khong_co_ca_hai():
    assert calc_next_maintenance_date(date(2026, 12, 5), None, None, date(2027, 3, 3)) == date(2027, 3, 3)


def test_ghi_bao_duong_tu_cong_chu_ky(client, full, make_equipment, add_maintenance):
    e = make_equipment()  # loại có chu kỳ 180 ngày
    assert add_maintenance(e["equipment_id"]).status_code == 201
    assert next_date_of(client, full, e["equipment_id"]) == "2027-06-03"


def test_ghi_bao_duong_uu_tien_next_due_date(client, full, make_equipment, add_maintenance):
    e = make_equipment()
    add_maintenance(e["equipment_id"], next_due_date="2027-01-15")
    assert next_date_of(client, full, e["equipment_id"]) == "2027-01-15"


def test_ghi_bao_duong_loai_khong_chu_ky_giu_nguyen(client, full, make_type, make_equipment, add_maintenance):
    t = make_type(cycle=None)
    e = make_equipment(t["equipment_type_id"], next_maintenance_date="2027-03-03")
    add_maintenance(e["equipment_id"])
    assert next_date_of(client, full, e["equipment_id"]) == "2027-03-03"


def test_loi_ghi_bao_duong_khong_doi_ngay_ke_tiep(client, full, make_equipment, add_maintenance):
    e = make_equipment(next_maintenance_date="2027-03-03")
    r = add_maintenance(e["equipment_id"], next_due_date="2020-01-01")  # trước ngày bảo dưỡng
    assert r.status_code == 400
    assert next_date_of(client, full, e["equipment_id"]) == "2027-03-03"


# ---------------------------------------------------------------- dữ liệu bảo dưỡng
def test_next_due_date_khong_truoc_ngay_bao_duong(make_equipment, add_maintenance):
    e = make_equipment()
    r = add_maintenance(e["equipment_id"], next_due_date="2026-01-01")
    assert r.status_code == 400
    assert "next_due_date" in err(r)["details"]


def test_chi_phi_am_bi_tu_choi(make_equipment, add_maintenance):
    e = make_equipment()
    r = add_maintenance(e["equipment_id"], cost="-1")
    assert r.status_code == 400
    assert "cost" in err(r)["details"]


@pytest.mark.parametrize("field,value", [("maintenance_type", "LA"), ("result", "TAM")])
def test_loai_va_ket_qua_bao_duong_chi_nhan_gia_tri_hop_le(make_equipment, add_maintenance, field, value):
    e = make_equipment()
    r = add_maintenance(e["equipment_id"], **{field: value})
    assert r.status_code == 400
    assert field in err(r)["details"]


def test_lich_su_bao_duong_moi_nhat_truoc(client, full, make_equipment, add_maintenance):
    e = make_equipment()["equipment_id"]
    add_maintenance(e, maintenance_date="2026-01-10")
    add_maintenance(e, maintenance_date="2026-06-10")
    r = client.get(f"{API}/equipment-maintenances?equipment_id={e}", headers=full)
    assert [m["maintenance_date"] for m in r.json()["data"]] == ["2026-06-10", "2026-01-10"]


# ---------------------------------------------------------------- lịch sử bảo dưỡng không sửa, không xóa
@pytest.mark.parametrize("method", ["put", "patch", "delete"])
def test_router_khong_cho_sua_xoa_bao_duong(client, full, make_equipment, add_maintenance, method):
    e = make_equipment()["equipment_id"]
    mid = add_maintenance(e).json()["data"]["maintenance_id"]
    r = getattr(client, method)(f"{API}/equipment-maintenances/{mid}", headers=full,
                                **({} if method == "delete" else {"json": {"result": "PASS"}}))
    assert r.status_code == 405
    # bản ghi vẫn còn nguyên
    assert client.get(f"{API}/equipment-maintenances/{mid}", headers=full).status_code == 200


def test_service_cung_chan_sua_xoa_bao_duong(app):
    from app.errors import ImmutableError
    from app.services import EquipmentMaintenanceService

    with app.state.session_factory() as db:
        with pytest.raises(ImmutableError):
            EquipmentMaintenanceService.update(db, 1, {"result": "PASS"})
        with pytest.raises(ImmutableError):
            EquipmentMaintenanceService.delete(db, 1)


# ---------------------------------------------------------------- giấy kiểm định
def test_ngay_het_han_khong_truoc_ngay_cap_khi_tao(make_equipment, add_certificate):
    e = make_equipment()
    r = add_certificate(e["equipment_id"], issued_date="2026-06-01", expiry_date="2026-01-01")
    assert r.status_code == 400
    assert "expiry_date" in err(r)["details"]


def test_ngay_het_han_khong_truoc_ngay_cap_khi_sua_mot_phan(client, full, make_equipment, add_certificate):
    e = make_equipment()
    cid = add_certificate(e["equipment_id"]).json()["data"]["certificate_id"]
    r = client.patch(f"{API}/equipment-certificates/{cid}", headers=full, json={"expiry_date": "2020-01-01"})
    assert r.status_code == 400
    assert "expiry_date" in err(r)["details"]
    # không lưu giá trị sai
    assert client.get(f"{API}/equipment-certificates/{cid}", headers=full).json()["data"]["expiry_date"] == "2027-01-01"


def test_khong_doi_thiet_bi_cua_giay_kiem_dinh(client, full, make_equipment, add_certificate):
    e = make_equipment()
    cid = add_certificate(e["equipment_id"]).json()["data"]["certificate_id"]
    r = client.put(f"{API}/equipment-certificates/{cid}", headers=full, json={"equipment_id": 99})
    assert r.status_code == 400
    assert "equipment_id" in err(r)["details"]


# ---------------------------------------------------------------- không xóa dữ liệu đang được dùng
def test_khong_xoa_loai_dang_co_thiet_bi(client, full, make_equipment):
    e = make_equipment()
    r = client.delete(f"{API}/equipment-types/{e['equipment_type_id']}", headers=full)
    assert r.status_code == 409
    assert err(r)["code"] == "CONFLICT"


def test_khong_xoa_dieu_kien_da_danh_gia(client, full, make_condition):
    c = make_condition()
    client.post(f"{API}/facility-safety-conditions", headers=full, json={
        "facility_id": 1, "safety_condition_id": c["safety_condition_id"]})
    r = client.delete(f"{API}/safety-conditions/{c['safety_condition_id']}", headers=full)
    assert r.status_code == 409


def test_moi_cap_co_so_dieu_kien_chi_mot_ban_ghi(client, full, make_condition):
    c = make_condition()["safety_condition_id"]
    body = {"facility_id": 1, "safety_condition_id": c}
    assert client.post(f"{API}/facility-safety-conditions", headers=full, json=body).status_code == 201
    assert client.post(f"{API}/facility-safety-conditions", headers=full, json=body).status_code == 409


def test_danh_gia_voi_dieu_kien_khong_ton_tai(client, full):
    r = client.post(f"{API}/facility-safety-conditions", headers=full, json={
        "facility_id": 1, "safety_condition_id": 9999})
    assert r.status_code == 400
    assert "safety_condition_id" in err(r)["details"]


# ---------------------------------------------------------------- nguồn nước
@pytest.mark.parametrize("body,missing", [
    ({"latitude": 10.7}, "longitude"),
    ({"longitude": 106.6}, "latitude"),
])
def test_nguon_nuoc_phai_nhap_du_cap_toa_do(client, full, body, missing):
    r = client.post(f"{API}/water-sources", headers=full, json={"source_type": "HYDRANT", **body})
    assert r.status_code == 400
    assert missing in err(r)["details"]


# ---------------------------------------------------------------- phân quyền theo permission
def test_inspector_chi_xem_va_doi_tinh_trang(client, headers, full, make_equipment, add_maintenance):
    e = make_equipment()
    eid = e["equipment_id"]
    inspector = headers("equipment:read", "equipment:update_status")

    assert client.get(f"{API}/equipment/{eid}", headers=inspector).status_code == 200
    assert client.get(f"{API}/equipment-maintenances", headers=inspector).status_code == 200

    r = client.patch(f"{API}/equipment/{eid}/status", headers=inspector, json={"status": "BROKEN"})
    assert r.status_code == 200
    assert r.json()["data"]["status"] == "BROKEN"

    # không sửa thông tin, không tạo thiết bị, không ghi bảo dưỡng
    assert client.put(f"{API}/equipment/{eid}", headers=inspector, json={"name": "Đổi"}).status_code == 403
    assert client.post(f"{API}/equipment", headers=inspector, json={
        "code": "X", "facility_id": 1, "equipment_type_id": e["equipment_type_id"], "name": "X"}).status_code == 403
    r = client.post(f"{API}/equipment-maintenances", headers=inspector, json={
        "equipment_id": eid, "maintenance_date": "2026-12-05", "maintenance_type": "PERIODIC"})
    assert r.status_code == 403


def test_doi_tinh_trang_can_quyen_update_status(client, headers, make_equipment):
    e = make_equipment()
    r = client.patch(f"{API}/equipment/{e['equipment_id']}/status",
                     headers=headers("equipment:read", "equipment:write"), json={"status": "BROKEN"})
    assert r.status_code == 403


def test_doi_tinh_trang_thiet_bi_khong_ton_tai(client, full):
    r = client.patch(f"{API}/equipment/9999/status", headers=full, json={"status": "BROKEN"})
    assert r.status_code == 404

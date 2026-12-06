"""6 nhóm hạng mục và 3 tình trạng thiết bị.  Chạy: pytest -m groups -v"""
import pytest

from .conftest import API

pytestmark = pytest.mark.groups

GROUPS = [
    "FIRE_EXTINGUISHING_EQUIPMENT",  # Phương tiện chữa cháy
    "FIRE_ALARM_SYSTEM",             # Hệ thống báo cháy
    "FIRE_FIGHTING_SYSTEM",          # Hệ thống chữa cháy
    "WATER_SUPPLY",                  # Nguồn nước chữa cháy
    "EVACUATION_ROUTE",              # Lối thoát nạn
    "ELECTRICAL_SYSTEM",             # Hệ thống điện liên quan PCCC
]
STATUSES = ["ACTIVE", "BROKEN", "NEEDS_REPLACEMENT"]  # Đang hoạt động / Hỏng / Cần thay thế


def err(resp):
    return resp.json()["error"]


@pytest.mark.parametrize("group", GROUPS)
def test_chap_nhan_du_6_nhom(client, full, group):
    r = client.post(f"{API}/equipment-types", headers=full, json={
        "code": f"T-{group}", "name": group, "category": group})
    assert r.status_code == 201
    assert r.json()["data"]["category"] == group


@pytest.mark.parametrize("group", ["RESCUE", "FIRE", "Phương tiện chữa cháy", ""])
def test_nhom_ngoai_6_nhom_bi_tu_choi(client, full, group):
    r = client.post(f"{API}/equipment-types", headers=full, json={
        "code": "X", "name": "X", "category": group})
    assert r.status_code == 400
    assert "category" in err(r)["details"]


def test_moi_nhom_loc_ra_dung_loai_cua_no(client, full, make_type):
    for group in GROUPS:
        make_type(category=group)
    for group in GROUPS:
        r = client.get(f"{API}/equipment-types?category={group}", headers=full)
        assert [t["category"] for t in r.json()["data"]] == [group]


@pytest.mark.parametrize("status", STATUSES)
def test_doi_sang_tung_tinh_trang_hop_le(client, full, make_equipment, status):
    e = make_equipment()
    r = client.patch(f"{API}/equipment/{e['equipment_id']}/status", headers=full, json={"status": status})
    assert r.status_code == 200
    assert r.json()["data"]["status"] == status


@pytest.mark.parametrize("status", ["THANH_LY", "UNDER_MAINTENANCE", "INACTIVE", "Hỏng", ""])
def test_tinh_trang_ngoai_3_gia_tri_bi_tu_choi(client, full, make_equipment, status):
    e = make_equipment()
    r = client.patch(f"{API}/equipment/{e['equipment_id']}/status", headers=full, json={"status": status})
    assert r.status_code == 400
    assert "status" in err(r)["details"]
    # tình trạng cũ không bị đổi
    assert client.get(f"{API}/equipment/{e['equipment_id']}", headers=full).json()["data"]["status"] == "ACTIVE"


@pytest.mark.parametrize("status", STATUSES)
def test_tao_thiet_bi_voi_tung_tinh_trang(make_equipment, status):
    assert make_equipment(status=status)["status"] == status


def test_tao_thiet_bi_voi_tinh_trang_cu_bi_tu_choi(client, full, make_type):
    t = make_type()
    r = client.post(f"{API}/equipment", headers=full, json={
        "code": "TB", "facility_id": 1, "equipment_type_id": t["equipment_type_id"],
        "name": "X", "status": "UNDER_MAINTENANCE"})
    assert r.status_code == 400
    assert "status" in err(r)["details"]


def test_tinh_trang_mac_dinh_la_dang_hoat_dong(make_equipment):
    assert make_equipment()["status"] == "ACTIVE"

"""Đánh giá an toàn PCCC của cơ sở: đạt / không đạt từng điều kiện và kết luận chung.
Chạy: pytest -m safety -v"""
import pytest

from .conftest import API

pytestmark = pytest.mark.safety


def url(facility_id, condition=None):
    base = f"{API}/safety-assessments/{facility_id}"
    if condition is None:
        return base
    return f"{base}/conditions/{condition['safety_condition_id']}"


def summary(client, headers, facility_id=1, **params):
    r = client.get(url(facility_id), headers=headers, params=params)
    assert r.status_code == 200, r.json()
    return r.json()["data"]


def assess(client, headers, facility_id, condition, status, **extra):
    return client.put(url(facility_id, condition), headers=headers,
                      json={"compliance_status": status, **extra})


# ---------------------------------------------------------------- kết luận chung
def test_co_so_chua_danh_gia_thi_ket_luan_chua_du(client, full, make_condition):
    make_condition()
    make_condition()
    data = summary(client, full)
    assert data["overall_result"] == "INCOMPLETE"
    assert data["counts"] == {"total": 2, "passed": 0, "failed": 0, "not_assessed": 2}
    assert {i["compliance_status"] for i in data["items"]} == {"NOT_ASSESSED"}


def test_chua_co_dieu_kien_nao_thi_chua_du(client, full):
    data = summary(client, full)
    assert data["overall_result"] == "INCOMPLETE"
    assert data["counts"]["total"] == 0
    assert data["items"] == []


def test_dat_tat_ca_dieu_kien_thi_co_so_dat(client, full, make_condition):
    c1, c2 = make_condition(), make_condition()
    assert assess(client, full, 1, c1, "PASS").status_code == 200
    assert assess(client, full, 1, c2, "PASS").status_code == 200
    data = summary(client, full)
    assert data["overall_result"] == "PASS"
    assert data["counts"] == {"total": 2, "passed": 2, "failed": 0, "not_assessed": 0}


def test_con_dieu_kien_chua_danh_gia_thi_chua_the_ket_luan_dat(client, full, make_condition):
    c1 = make_condition()
    make_condition()
    assess(client, full, 1, c1, "PASS")
    data = summary(client, full)
    assert data["overall_result"] == "INCOMPLETE"
    assert data["counts"] == {"total": 2, "passed": 1, "failed": 0, "not_assessed": 1}


def test_mot_dieu_kien_khong_dat_thi_co_so_khong_dat(client, full, make_condition):
    c1 = make_condition()
    make_condition()  # điều kiện này chưa đánh giá
    assess(client, full, 1, c1, "FAIL", note="Thiếu bình chữa cháy ở tầng 2")
    data = summary(client, full)
    assert data["overall_result"] == "FAIL"
    assert data["counts"]["failed"] == 1


# ---------------------------------------------------------------- ghi kết quả
def test_danh_gia_lai_thi_cap_nhat_khong_tao_ban_ghi_moi(client, full, make_condition):
    c = make_condition()
    first = assess(client, full, 1, c, "FAIL", note="Chưa đạt")
    second = assess(client, full, 1, c, "PASS", note="Đã khắc phục")
    assert first.status_code == second.status_code == 200
    assert (first.json()["data"]["facility_safety_condition_id"]
            == second.json()["data"]["facility_safety_condition_id"])
    assert second.json()["data"]["compliance_status"] == "PASS"

    r = client.get(f"{API}/facility-safety-conditions?facility_id=1", headers=full)
    assert r.json()["meta"]["total"] == 1


def test_ghi_nguoi_danh_gia_thoi_diem_ghi_chu_va_minh_chung(client, full, make_condition):
    c = make_condition()
    r = assess(client, full, 1, c, "PASS", note="Đạt yêu cầu",
               evidence_url="https://example.com/anh-1.jpg")
    data = r.json()["data"]
    assert data["assessed_by"] == 1  # token trong conftest có sub = "1"
    assert data["assessed_at"] is not None
    assert data["note"] == "Đạt yêu cầu"
    assert data["evidence_url"] == "https://example.com/anh-1.jpg"

    item = summary(client, full)["items"][0]
    assert item["compliance_status"] == "PASS"
    assert item["assessed_by"] == 1
    assert item["note"] == "Đạt yêu cầu"


def test_moi_co_so_duoc_danh_gia_rieng(client, full, make_condition):
    c = make_condition()
    assess(client, full, 1, c, "FAIL")
    assert summary(client, full, facility_id=1)["overall_result"] == "FAIL"
    assert summary(client, full, facility_id=2)["overall_result"] == "INCOMPLETE"


def test_dieu_kien_khong_ton_tai_tra_404(client, full):
    r = client.put(f"{API}/safety-assessments/1/conditions/9999", headers=full,
                   json={"compliance_status": "PASS"})
    assert r.status_code == 404
    assert r.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.parametrize("value", ["NOT_ASSESSED", "KHAC", ""])
def test_chi_nhan_dat_hoac_khong_dat(client, full, make_condition, value):
    c = make_condition()
    r = assess(client, full, 1, c, value)
    assert r.status_code == 400
    assert r.json()["error"]["code"] == "VALIDATION_ERROR"


def test_thieu_trang_thai_hoac_truong_la_bi_tu_choi(client, full, make_condition):
    c = make_condition()
    assert client.put(url(1, c), headers=full, json={}).status_code == 400
    r = client.put(url(1, c), headers=full, json={"compliance_status": "PASS", "assessed_by": 5})
    assert r.status_code == 400  # assessed_by lấy từ token, không cho tự khai


# ---------------------------------------------------------------- lọc theo loại cơ sở
def test_loc_dieu_kien_theo_loai_co_so(client, full):
    def make(code, types):
        r = client.post(f"{API}/safety-conditions", headers=full, json={
            "code": code, "name": code, "category": "Quản lý",
            "applicable_facility_types": types})
        assert r.status_code == 201, r.json()

    make("DK-A", [1])      # chỉ loại cơ sở 1
    make("DK-B", [2])      # chỉ loại cơ sở 2
    make("DK-C", None)     # mọi loại cơ sở

    codes = lambda data: [i["code"] for i in data["items"]]  # noqa: E731
    assert codes(summary(client, full, facility_type_id=1)) == ["DK-A", "DK-C"]
    assert codes(summary(client, full, facility_type_id=2)) == ["DK-B", "DK-C"]
    assert codes(summary(client, full)) == ["DK-A", "DK-B", "DK-C"]
    assert summary(client, full, facility_type_id=1)["counts"]["total"] == 2


# ---------------------------------------------------------------- phân quyền
def test_xem_can_quyen_safety_read(client, headers):
    assert client.get(url(1), headers=headers("equipment:read")).status_code == 403
    assert client.get(url(1), headers=headers("safety:read")).status_code == 200


def test_danh_gia_can_quyen_safety_write(client, headers, make_condition):
    c = make_condition()
    r = assess(client, headers("safety:read"), 1, c, "PASS")
    assert r.status_code == 403
    r = assess(client, headers("safety:read", "safety:write"), 1, c, "PASS")
    assert r.status_code == 200


def test_khong_co_token_tra_401(client, make_condition):
    c = make_condition()
    assert client.get(url(1)).status_code == 401
    r = client.put(url(1, c), json={"compliance_status": "PASS"})
    assert r.status_code == 401

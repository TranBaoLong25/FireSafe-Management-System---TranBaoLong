"""UC07 – ghi nhận tồn tại PCCC."""
from tests.conftest import auth

ADMIN = auth()
FAC = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"


def test_ghi_nhan_ton_tai_va_loc(client):
    r = client.post("/api/v1/findings", json={"facility_id": FAC, "source_type": "SELF_INSPECTION",
                                              "description": "Bình chữa cháy hết áp", "severity": "TRUNG_BÌNH"},
                    headers=ADMIN)
    assert r.status_code == 201 and r.json()["data"]["status"] == "MỚI"
    assert client.get(f"/api/v1/findings?facility_id={FAC}", headers=ADMIN).json()["meta"]["total"] == 1
    bad = client.post("/api/v1/findings", json={"facility_id": FAC, "source_type": "KHÁC", "description": "x",
                                                "severity": "NHẸ"}, headers=ADMIN)
    assert bad.status_code == 400


def test_health(client):
    assert client.get("/health").json()["db"] == "up"

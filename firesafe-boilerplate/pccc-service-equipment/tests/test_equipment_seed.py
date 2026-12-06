"""Dữ liệu khởi tạo CSDL và độ khớp giữa SQL, model, schema.  Chạy: pytest -m seed -v"""
import re
from pathlib import Path
from typing import get_args

import pytest

from app.models import (
    Equipment, EquipmentMaintenance, EquipmentType, FacilitySafetyCondition, WaterSource,
)
from app.schemas import common

from .conftest import API

pytestmark = pytest.mark.seed

DB_DIR = Path(__file__).resolve().parents[1] / "db" / "init"
SCHEMA_SQL = (DB_DIR / "01_schema.sql").read_text(encoding="utf-8")
SEED_SQL = (DB_DIR / "02_seed.sql").read_text(encoding="utf-8")


def sql_enum(name):
    """Lấy danh sách giá trị của `CREATE TYPE <name> AS ENUM (...)` trong 01_schema.sql."""
    no_comments = re.sub(r"--[^\n]*", "", SCHEMA_SQL)
    body = re.search(rf"CREATE TYPE {name} AS ENUM \((.*?)\);", no_comments, re.S).group(1)
    return re.findall(r"'([A-Z_]+)'", body)


ENUM_CASES = [
    (EquipmentType, "category", common.EquipmentGroup, "equipment_groups"),
    (Equipment, "status", common.EquipmentStatus, "equipment_statuses"),
    (EquipmentMaintenance, "maintenance_type", common.MaintenanceType, "maintenance_types"),
    (EquipmentMaintenance, "result", common.MaintenanceResult, "maintenance_results"),
    (FacilitySafetyCondition, "compliance_status", common.ComplianceStatus, "compliance_statuses"),
    (WaterSource, "source_type", common.WaterSourceType, "water_source_types"),
    (WaterSource, "status", common.WaterSourceStatus, "water_source_statuses"),
]


@pytest.mark.parametrize("model,column,literal,sql_name", ENUM_CASES)
def test_enum_khop_giua_model_schema_va_sql(model, column, literal, sql_name):
    in_model = list(model.__table__.c[column].type.enums)
    in_schema = list(get_args(literal))
    in_sql = sql_enum(sql_name)
    assert sorted(in_model) == sorted(in_schema) == sorted(in_sql)


def test_dung_6_nhom_va_3_tinh_trang():
    assert len(get_args(common.EquipmentGroup)) == 6
    assert sorted(get_args(common.EquipmentStatus)) == ["ACTIVE", "BROKEN", "NEEDS_REPLACEMENT"]


def test_ten_bang_trong_sql_khop_model():
    tables = set(re.findall(r"CREATE TABLE (\w+)", SCHEMA_SQL))
    expected = {m.__table__.name for m in
                (Equipment, EquipmentType, EquipmentMaintenance, FacilitySafetyCondition, WaterSource)}
    expected |= {"equipment_certificates", "safety_conditions"}
    assert tables == expected
    assert len(tables) == 7


@pytest.fixture()
def seeded(app):
    """Nạp 02_seed.sql vào CSDL test (SQLite hiểu cú pháp ON CONFLICT DO NOTHING)."""
    raw = app.state.engine.raw_connection()
    try:
        raw.driver_connection.executescript(SEED_SQL)
        raw.commit()
    finally:
        raw.close()


def test_seed_co_16_loai_thiet_bi(client, full, seeded):
    r = client.get(f"{API}/equipment-types?limit=100", headers=full)
    types = r.json()["data"]
    assert r.json()["meta"]["total"] == 16
    assert {t["category"] for t in types} <= set(get_args(common.EquipmentGroup))
    assert all(t["maintenance_cycle_days"] and t["maintenance_cycle_days"] > 0 for t in types)


def test_seed_chu_ky_bao_duong_dung_dac_ta(client, full, seeded):
    by_code = {t["code"]: t for t in client.get(f"{API}/equipment-types?limit=100", headers=full).json()["data"]}
    assert by_code["BCC_BOT"]["maintenance_cycle_days"] == 180   # bình chữa cháy
    assert by_code["MAY_BOM"]["maintenance_cycle_days"] == 90    # máy bơm
    assert by_code["SPRINKLER"]["maintenance_cycle_days"] == 365  # sprinkler


def test_seed_co_10_dieu_kien_an_toan(client, full, seeded):
    r = client.get(f"{API}/safety-conditions?limit=100", headers=full)
    assert r.json()["meta"]["total"] == 10
    assert sorted(c["code"] for c in r.json()["data"]) == sorted(f"DK{n:02d}" for n in range(1, 11))


def test_chay_seed_hai_lan_khong_bi_trung(client, full, seeded, app):
    raw = app.state.engine.raw_connection()
    try:
        raw.driver_connection.executescript(SEED_SQL)
        raw.commit()
    finally:
        raw.close()
    assert client.get(f"{API}/equipment-types?limit=100", headers=full).json()["meta"]["total"] == 16

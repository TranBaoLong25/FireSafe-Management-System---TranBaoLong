# FireSafe – Backend (Python FastAPI)

5 service, mỗi service 1 CSDL PostgreSQL riêng:

| Service | Cổng API | Cổng CSDL | CSDL |
|---|---|---|---|
| pccc-service-auth | 3001 | 5433 | pccc_auth |
| pccc-service-facility | 3002 | 5434 | pccc_facility |
| pccc-service-equipment | 3003 | 5435 | pccc_equipment |
| pccc-service-inspection | 3004 | 5436 | pccc_inspection |
| pccc-service-incident-gis | 3005 | 5437 | pccc_incident_gis (có PostGIS) |

## Chạy bằng Docker

```powershell
cd firesafe-boilerplate
copy .env.example .env        # rồi sửa DB_PASSWORD, JWT_SECRET
docker compose up -d --build
docker compose ps
```

Mở **http://localhost:8088**: giao diện web và mọi API (`/api/v1/...`) đi qua cổng vào chung (gateway nginx, file `gateway/nginx.conf`).
Tài liệu API của từng service: `http://localhost:8088/docs/auth/` (thay `auth` bằng `facility`, `equipment`, `inspection`, `incident-gis`).
Tạo tài khoản admin đầu tiên: `docker compose exec auth python scripts/seed_admin.py`. Giao diện web nằm riêng ở thư mục `frontend/` ngoài cùng repo (cạnh `firesafe-boilerplate`), hướng dẫn: `frontend/README.md`.

Bảng CSDL tạo từ `pccc-service-x/db/init/*.sql` khi CSDL được tạo lần đầu. Sửa file SQL thì phải tạo lại:
`docker compose down -v` (xóa dữ liệu) rồi `up` lại.

CSDL auth đã có dữ liệu thì nâng cấp tuần 9 không cần xóa (chạy lại cũng không sao):

```powershell
docker compose up -d --build auth
docker compose exec auth-db psql -U postgres -d pccc_auth -f /docker-entrypoint-initdb.d/03_tuan9.sql
docker compose restart gateway
```

Chạy xong, mọi người đăng xuất rồi đăng nhập lại để nhận quyền mới.

## Code dùng chung: `packages/firesafe_common`

Cài 1 lần (máy cần Python 3.10+):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -e packages/firesafe_common[test]
```

Có sẵn cho mọi service:

- `crud_router(...)`: sinh 5 API thêm / xem / sửa / xóa cho 1 bảng, có phân trang `?page=&limit=` (tối đa 100), lọc `?cot=giatri`, route lồng (`/violations/{violation_id}/penalties`)
- Phản hồi thống nhất: `{"data": ...}`, danh sách thêm `"meta": {"page", "limit", "total"}`; lỗi `{"error": {"code", "message", "details"}}`
- Mã lỗi: 400 dữ liệu sai, 401 chưa đăng nhập, 403 không có quyền, 404 không thấy, 409 trùng / dữ liệu liên quan không tồn tại, 500 lỗi hệ thống
- `Auth`: đọc JWT (`sub`, `username`, `roles`, `permissions`), `auth.require("violation:write")`; vai trò ADMIN được làm mọi việc
- `create_app(...)`: tạo app, gắn API dưới `/api/v1`, `GET /health`, Swagger ở `/docs`
- `firesafe_common.testing.reset_db`: tạo lại CSDL test từ `db/init/*.sql`

Ví dụ một service dùng gói chung: `pccc-service-incident-gis`.

Test gói chung (không cần Docker): `pytest packages/firesafe_common`

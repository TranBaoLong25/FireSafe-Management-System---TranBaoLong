# pccc-service-equipment – bảng dữ liệu và API (bản 1.1)

Task **T4-06** · Người làm: Phạm Ngọc Dưỡng (TV3) · Checklist 1.1: **#8** (thiết kế CSDL)
Phạm vi: **UC04** Quản lý điều kiện an toàn PCCC – thiết bị, bảo dưỡng, kiểm định, điều kiện an toàn, nguồn nước.

| | |
|---|---|
| Cổng service | 3003 (qua gateway: `http://localhost:8088/api/v1/...`) |
| CSDL | `pccc_equipment`, PostgreSQL 16 (cổng máy 5435) |
| Khởi tạo CSDL | `db/init/01_schema.sql` → `02_seed.sql` (bản 1.1 thêm `05_runtime.sql`, `09_demo.sql`, migration `001_soft_delete.sql`) |
| Liên kết service khác | `facility_id` trỏ sang facility, `assessed_by` sang auth: **chỉ lưu ID, không khóa ngoại** |

## 1. Cách chạy thử

```bash
cd firesafe-boilerplate
cp .env.example .env
docker compose up -d --build
docker compose exec equipment-db psql -U postgres -d pccc_equipment -c '\dt'
docker compose exec equipment-db psql -U postgres -d pccc_equipment -c 'SELECT code, name, maintenance_cycle_days FROM equipment_types'
```

Mã khung tuần 4 mới có **CSDL**, chưa có API của equipment (API làm ở tuần 5–6). Muốn thử API bản 1.1 thì chạy bản FULL.

## 2. Bảng dữ liệu (7 bảng)

### Thiết bị PCCC

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `equipment_types` | Loại thiết bị | `code` (duy nhất), `name`, `category`, `maintenance_cycle_days` (> 0), `standard_ref` (TCVN) | | |
| `equipment` | Thiết bị của cơ sở | `code` (duy nhất), `facility_id`, `equipment_type_id`, `name`, `manufacturer`, `model`, `serial_number`, `location_description`, `latitude`, `longitude`, `install_date`, `manufacture_date`, `warranty_expiry_date`, `next_maintenance_date`, `qr_code` (duy nhất) | `equipment_type_id` → `equipment_types` (không xóa loại đang dùng) | `status`: HOẠT_ĐỘNG, HỎNG, ĐANG_BẢO_DƯỠNG, THANH_LÝ |
| `equipment_maintenances` | Lần bảo dưỡng | `maintenance_date`, `maintenance_type`, `performed_by`, `result`, `cost` ≥ 0, `next_due_date`, `attachment_url` | → `equipment` (xóa theo) | `maintenance_type`: ĐỊNH_KỲ, SỬA_CHỮA, KIỂM_ĐỊNH, THAY_THẾ · `result`: ĐẠT, KHÔNG_ĐẠT |
| `equipment_certificates` | Giấy kiểm định | `certificate_no`, `issued_date`, `expiry_date`, `issuing_body`, `file_url` | → `equipment` | `expiry_date` ≥ `issued_date` |

### Điều kiện an toàn, nguồn nước

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `safety_conditions` | Danh mục điều kiện an toàn PCCC | `code` (duy nhất), `name`, `category`, `description`, `legal_basis`, `applicable_facility_types` | | |
| `facility_safety_conditions` | Đánh giá cơ sở theo từng điều kiện | `facility_id`, `safety_condition_id`, `compliance_status`, `assessed_at`, `assessed_by`, `note`, `evidence_url` | → `safety_conditions`; không trùng (cơ sở, điều kiện) | `compliance_status`: CHƯA_ĐÁNH_GIÁ, ĐẠT, KHÔNG_ĐẠT |
| `water_sources` | Nguồn nước chữa cháy | `facility_id` (trống = nguồn công cộng), `source_type`, `capacity` (m³), `flow_rate` (l/s), `latitude`, `longitude` | | `source_type`: TRỤ_NƯỚC, BỂ_NƯỚC, HỒ_AO, SÔNG_SUỐI, KHÁC · `status`: SỬ_DỤNG_ĐƯỢC, HẠN_CHẾ, HỎNG |

Bản 1.1 thêm bảng `audit_logs` (nhật ký) và cột `deleted_at`, `deleted_by` (xóa mềm) cho `equipment`.

```
equipment_types 1───n equipment 1───n equipment_maintenances
                                1───n equipment_certificates
safety_conditions 1───n facility_safety_conditions        water_sources (độc lập)
```

### Dữ liệu có sẵn (`02_seed.sql`)

- **16 loại thiết bị**, chia nhóm: bình chữa cháy (bột, CO2, bọt – 180 ngày), báo cháy (tủ trung tâm, đầu báo khói, nhiệt, nút ấn, chuông đèn – 180 ngày), chữa cháy tự động (sprinkler – 365 ngày), chữa cháy bằng nước (hộp vòi, trụ nước – 180 ngày; máy bơm – 90 ngày), thoát nạn (đèn sự cố, đèn EXIT), cứu nạn (mặt nạ, dụng cụ phá dỡ – 365 ngày).
- **10 điều kiện an toàn** theo Luật PCCC và CNCH 2024, NĐ 105/2025: nội quy – biển báo, phân công nhiệm vụ, hệ thống điện, đội PCCC cơ sở, phương án chữa cháy, lối thoát nạn – nguồn nước, phương tiện PCCC, hồ sơ quản lý, thẩm duyệt – nghiệm thu, bảo hiểm cháy nổ.

## 3. API (`/api/v1`, cần token)

Mã khung tuần 4 **chưa có route** cho equipment. Dưới đây là API của bản 1.1, kèm task sẽ làm lại.

| Method | Đường dẫn | Quyền | Việc | Task |
|---|---|---|---|---|
| CRUD | `/equipment-types` | equipment | loại thiết bị; lọc: category | T5-08 |
| CRUD | `/equipment` | equipment | thiết bị; lọc: facility_id, loại, status, qr_code | T5-08 |
| GET, PUT, DELETE | `/equipment/:id/maintenances` | equipment | lịch sử bảo dưỡng | T5-08 |
| POST | `/equipment/:id/maintenances` | equipment:write | ghi lần bảo dưỡng **và tự tính ngày bảo dưỡng tiếp theo** (cùng transaction) | T5-08 |
| CRUD | `/equipment/:id/certificates` | equipment | giấy kiểm định | T5-08 |
| GET | `/equipment/maintenance-due?before=YYYY-MM-DD&facility_id=` | equipment:read | thiết bị tới hạn bảo dưỡng (bỏ qua thiết bị thanh lý) | T6-07 |
| POST | `/equipment/:id/restore` · GET `/equipment/:id/history` | equipment | khôi phục thiết bị đã xóa, xem lịch sử sửa | T6-18 |
| CRUD | `/safety-conditions` | safety | danh mục điều kiện an toàn | T6-07 |
| CRUD | `/facility-safety-conditions` | safety | đánh giá đạt / không đạt từng điều kiện | T6-07 |
| CRUD | `/water-sources` | safety | nguồn nước; nguồn công cộng ai cũng xem, chỉ sửa được của mình | T6-07 |
| — | tác vụ mỗi 60 phút | | thiết bị tới hạn bảo dưỡng (7 ngày), giấy kiểm định sắp hết hạn → gửi cảnh báo; đồng bộ nguồn nước lên bản đồ | T6-08 |

Cách tính ngày bảo dưỡng tiếp theo khi ghi một lần bảo dưỡng: dùng `next_due_date` nếu người dùng nhập; không thì lấy `maintenance_date` + `maintenance_cycle_days` của loại thiết bị; không có cả hai thì giữ nguyên.

Chủ cơ sở (FACILITY_OWNER) chỉ thấy thiết bị, bảo dưỡng, kiểm định, đánh giá của cơ sở mình.

## 4. Nhận xét khi đọc bảng kế hoạch

- Nguồn nước có tọa độ thì tự gửi sang incident-gis để vẽ lên bản đồ (lớp HYDRANT).
- Trạng thái thiết bị trong bảng kế hoạch 1.1 có 4 giá trị (HOẠT_ĐỘNG, HỎNG, ĐANG_BẢO_DƯỠNG, THANH_LÝ); đặc tả Confluence chỉ có 3: **Đang hoạt động / Hỏng / Cần thay thế** → T5-18.
- Hạng mục chưa chia theo **6 nhóm** của đặc tả (phương tiện chữa cháy, báo cháy, chữa cháy, nguồn nước, lối thoát nạn, hệ thống điện) → T5-18.
- Lần bảo dưỡng đang **sửa / xóa được**; đặc tả yêu cầu lịch sử bảo dưỡng không sửa, không xóa; chưa lưu lịch sử mỗi lần đổi tình trạng → T6-18.
- Chi tiết luồng và câu hỏi: `docs/dac-ta-equipment.md`.

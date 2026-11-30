# pccc-service-facility – bảng dữ liệu và API (bản 1.1)

Task **T4-04** · Người làm: Huỳnh Trần Duy (TV2) · Checklist 1.1: **#8** (thiết kế CSDL)
Phạm vi: **UC02** Quản lý danh mục và hồ sơ cơ sở · **UC03** Quản lý hồ sơ và tài liệu PCCC.

| | |
|---|---|
| Cổng service | 3002 (qua gateway: `http://localhost:8088/api/v1/...`) |
| CSDL | `pccc_facility`, PostgreSQL 16 (cổng máy 5434) |
| Khởi tạo CSDL | `db/init/01_schema.sql` → `02_seed.sql` (bản 1.1 thêm `05_runtime.sql`, `09_demo.sql`, migration `001_documents_file_id.sql`, `002_soft_delete.sql`) |
| Liên kết service khác | `management_unit_id`, `owner_user_id`, `created_by`... trỏ sang auth: **chỉ lưu ID, không khóa ngoại**. Các service equipment, inspection, incident-gis lưu `facility_id` của service này |

## 1. Cách chạy thử

```bash
cd firesafe-boilerplate
cp .env.example .env
docker compose up -d --build
docker compose exec facility-db psql -U postgres -d pccc_facility -c '\dt'
docker compose exec facility-db psql -U postgres -d pccc_facility -c 'SELECT code, name, default_risk_level FROM facility_types'
```

Mã khung tuần 4 mới có **CSDL**, chưa có API của facility (API làm ở tuần 5–6). Muốn thử API bản 1.1 thì chạy bản FULL.

## 2. Bảng dữ liệu (10 bảng; bản 1.1 thêm 2)

### UC02 – Cơ sở

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `facility_types` | Loại hình cơ sở | `code` (duy nhất), `name`, `facility_group`, `default_risk_level` | | `default_risk_level`: THẤP, TRUNG_BÌNH, CAO |
| `facilities` | Cơ sở thuộc diện quản lý PCCC | `code` (duy nhất), `name`, `facility_type_id`, `management_unit_id`, `risk_level`, `is_fire_safety_managed`, `address`, `province_code` / `district_code` / `ward_code`, `latitude`, `longitude`, `total_area`, `building_area`, `floors`, `height`, `employee_count`, `operation_start_date`, `business_line` | `facility_type_id` → `facility_types` (không xóa được loại hình đang dùng) | `risk_level`: THẤP, TRUNG_BÌNH, CAO · `status`: HOẠT_ĐỘNG, TẠM_DỪNG, NGỪNG_HOẠT_ĐỘNG |
| `organizations` | Tổ chức chủ quản / doanh nghiệp | `name`, `tax_code` (duy nhất), `business_license_no`, `legal_representative`, `phone`, `email`, `address` | | |
| `facility_owners` | Chủ sở hữu, người đại diện theo thời gian | `facility_id`, `organization_id`, `owner_user_id`, `role`, `from_date`, `to_date` | → `facilities` (xóa theo), → `organizations` | `to_date` ≥ `from_date` |
| `facility_contacts` | Người liên hệ | `full_name`, `position`, `phone`, `email`, `is_primary` | → `facilities` | mỗi cơ sở chỉ 1 người liên hệ chính |
| `fire_fighting_plans` | Phương án chữa cháy | `plan_type`, `document_id`, `approved_date`, `approved_by`, `drill_frequency`, `last_drill_date` | → `facilities`, → `documents` | |

### UC03 – Hồ sơ, tài liệu PCCC

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `fire_safety_dossiers` | Hồ sơ PCCC của cơ sở | `dossier_no` (duy nhất), `facility_id`, `completeness_percent` (0–100), `last_reviewed_at` | → `facilities` | `status`: CHƯA_ĐẦY_ĐỦ, ĐẦY_ĐỦ, CẦN_BỔ_SUNG |
| `document_types` | Loại tài liệu | `code`, `name`, `is_required`, `has_expiry`, `applicable_facility_types` (mảng loại hình) | | |
| `documents` | Tài liệu trong hồ sơ | `title`, `document_no`, `issue_date`, `expiry_date`, `issuing_authority`, `file_url`, `file_name`, `file_size`, `mime_type`, `version`, `uploaded_by` | → `fire_safety_dossiers`, → `document_types` | `status`: HIỆU_LỰC, SẮP_HẾT_HẠN, HẾT_HẠN, THU_HỒI · `expiry_date` ≥ `issue_date` |
| `document_versions` | Các phiên bản file của tài liệu | `version_no`, `file_url`, `uploaded_by`, `change_note` | → `documents`; không trùng (tài liệu, số phiên bản) | |
| `files` *(1.1)* | File đã tải lên | `original_name`, `mime_type`, `size_bytes`, `sha256`, `storage_name`, `facility_id` | → `facilities` | |
| `audit_logs` *(1.1)* | Nhật ký thao tác | như auth | | |

Bản 1.1 thêm cột `deleted_at`, `deleted_by` (xóa mềm) cho `facilities`, `fire_safety_dossiers`, `documents` và `documents.file_id`.

```
facility_types 1───n facilities 1───n facility_owners n───1 organizations
                       │      1───n facility_contacts
                       │      1───n fire_fighting_plans n───1 documents
                       └──1───n fire_safety_dossiers 1───n documents 1───n document_versions
                                                     document_types 1───n documents
```

### Dữ liệu có sẵn (`02_seed.sql`, theo Luật PCCC và CNCH 2024, NĐ 105/2025)

- **14 loại hình cơ sở**: chung cư, nhà ở kết hợp kinh doanh, nhà trọ, trường học, bệnh viện, chợ / TTTM, khách sạn, karaoke / vũ trường, nhà hàng, văn phòng, nhà xưởng, kho hàng, cây xăng, bãi xe.
- **12 loại tài liệu**, trong đó 5 loại **bắt buộc**: nội quy PCCC, quyết định phân công, phương án chữa cháy (PC06), biên bản tự kiểm tra, sổ theo dõi. 3 loại **có hạn**: chứng nhận huấn luyện, bảo hiểm cháy nổ, kiểm định phương tiện. Thẩm duyệt và nghiệm thu chỉ áp dụng cho loại hình nguy cơ CAO.

## 3. API (`/api/v1`, cần token)

Mã khung tuần 4 **chưa có route** cho facility. Dưới đây là API của bản 1.1, kèm task sẽ làm lại.

| Method | Đường dẫn | Quyền | Việc | Task |
|---|---|---|---|---|
| CRUD | `/facility-types` | facility | loại hình cơ sở | T5-05 |
| CRUD | `/organizations` | facility | tổ chức chủ quản; lọc: tax_code | T5-05 |
| CRUD | `/facilities` | facility | cơ sở; lọc: loại hình, đơn vị, mức nguy cơ, trạng thái, tỉnh / huyện / xã | T5-05 |
| CRUD | `/facilities/:id/owners` · `/contacts` · `/fire-fighting-plans` | facility | chủ sở hữu, người liên hệ, phương án | T5-05 |
| POST | `/facilities/:id/restore` · GET `/facilities/:id/history` | facility | khôi phục cơ sở đã xóa, xem ai sửa gì | T6-05 |
| CRUD | `/document-types` | dossier | loại tài liệu | T6-04 |
| CRUD | `/dossiers` | dossier | hồ sơ PCCC; lọc: facility_id, status | T6-04 |
| GET, POST | `/dossiers/:id/documents`, `/documents` | dossier | tài liệu; tạo kèm file thì tự lưu phiên bản 1 | T6-04 |
| POST | `/documents/:id/versions` | dossier | thay file → phiên bản mới (+1), không ghi đè | T6-04 |
| GET | `/documents/:id/versions` | dossier | lịch sử phiên bản | T6-04 |
| POST | `/files` (gửi thẳng nội dung file) | dossier:write | upload PDF, ảnh, Word, Excel ≤ 20 MB, kiểm tra chữ ký file | T6-04 |
| GET | `/files/:id/content` | dossier:read | xem / tải file | T6-04 |
| — | tác vụ mỗi 60 phút | | tài liệu quá hạn → HẾT_HẠN, còn ≤ 30 ngày → SẮP_HẾT_HẠN, gửi cảnh báo; đồng bộ điểm cơ sở lên bản đồ | T6-17 |

Chủ cơ sở (FACILITY_OWNER) chỉ thấy cơ sở, hồ sơ, tài liệu, file của mình (T6-05).

## 4. Nhận xét khi đọc bảng kế hoạch 

- Cơ sở có tọa độ thì tự gửi sang incident-gis để vẽ lên bản đồ (lớp FACILITY).
- `completeness_percent` và `status` của hồ sơ đang **nhập tay**; đặc tả yêu cầu tự tính theo loại tài liệu bắt buộc → T6-17.
- Upload chưa nhận **DWG** (bản vẽ) như đặc tả UC03 → T6-17.
- Chưa có bước **tiếp nhận hồ sơ** trước khi tạo cơ sở (UC02.01) → T5-17.
- Chi tiết luồng và câu hỏi: `docs/dac-ta-facility.md`.

# pccc-service-inspection – bảng dữ liệu và API (bản 1.1)

Task **T?-??** · Người làm: [điền tên] · Checklist 1.1: **#8** (thiết kế CSDL)
Phạm vi: **UC05** Tự kiểm tra của cơ sở và **UC06** Kiểm tra của Công an – mẫu checklist, phiếu tự kiểm tra, kế hoạch, cuộc kiểm tra, đoàn kiểm tra, kết quả từng hạng mục, biên bản.

> Các mục đánh dấu **(xác nhận)** là suy ra từ mẫu auth và ERD đã thiết kế, cần đối chiếu lại với `docker-compose.yml`, `db/init/` và Swagger trước khi nộp.

| | |
|---|---|
| Cổng service | 3004 **(xác nhận)** (qua gateway: `http://localhost:8088/api/v1/...`) |
| CSDL | `pccc_inspection`, PostgreSQL 16 (cổng máy 5436 **(xác nhận)**) |
| Khởi tạo CSDL | `db/init/01_schema.sql` → `02_seed.sql` (bản 1.1: migration `NNN_*.sql`, `09_demo.sql`) |
| Vai trò với service khác | Kiểm tra chữ ký JWT bằng `JWT_SECRET` dùng chung, không gọi auth mỗi request; gọi `incident-gis` (HTTP nội bộ + token SERVICE) để gửi cảnh báo và chuyển phát hiện sang vi phạm |
| Tham chiếu service khác | Chỉ lưu ID (`facility_id`, `facility_type_id`, `unit_id`, `*_user_id`), không có khóa ngoại vật lý |

## 1. Cách chạy thử

```bash
cd firesafe-boilerplate
cp .env.example .env
docker compose up -d --build
# đăng nhập bằng tài khoản cán bộ (INSPECTOR) trong 09_demo.sql
curl -X POST localhost:8088/api/v1/auth/login -H 'Content-Type: application/json' \
     -d '{"username":"<tai-khoan-demo>","password":"<mat-khau>"}'
# danh sách phiếu tự kiểm tra (thay <TOKEN> bằng accessToken vừa nhận)
curl "localhost:8088/api/v1/self-inspections?page=1&limit=10" -H 'Authorization: Bearer <TOKEN>'
# xem bảng
docker compose exec inspection-db psql -U postgres -d pccc_inspection -c '\dt'
```

Thử luồng đầy đủ (qua Swagger `http://localhost:8088/docs/` hoặc Postman):

1. Chủ cơ sở: tạo phiếu tự kiểm tra → ghi kết quả → **gửi**.
2. Cán bộ: **tiếp nhận** phiếu.
3. Cán bộ: tạo kế hoạch → thêm cơ sở → **duyệt** (Manager) → tạo cuộc kiểm tra → phân công đoàn → **bắt đầu** → ghi kết quả → **hoàn thành** → lập biên bản → **ký** → **gửi**.

Thử phạm vi dữ liệu: đăng nhập bằng chủ cơ sở rồi gọi phiếu của cơ sở khác → **404/403**.

## 2. Bảng dữ liệu (10 bảng)

Cột chung của mọi bảng: `id` (UUID, khóa chính), `created_at`, `updated_at`, `created_by`, `deleted_at` (xóa mềm).

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Ràng buộc |
|---|---|---|---|---|
| `inspection_templates` | Mẫu / checklist kiểm tra | `code` (duy nhất), `name`, `inspection_kind`, `facility_type_id`, `version`, `is_active` | `facility_type_id` → facility (chỉ ID) | `inspection_kind`: TỰ_KIỂM_TRA, CÔNG_AN_KIỂM_TRA |
| `inspection_template_items` | Hạng mục của mẫu | `template_id`, `order_no`, `content`, `group_name`, `legal_basis`, `is_critical`, `answer_type` | `template_id` → `inspection_templates` (xóa theo) | `answer_type`: ĐẠT/KHÔNG ĐẠT, số, văn bản; (`template_id`, `order_no`) duy nhất |
| `inspections` | Bảng cha: thông tin chung mọi lần kiểm tra | `inspection_kind`, `facility_id`, `inspection_date`, `overall_result`, `status` | `facility_id` → facility (chỉ ID) | `inspection_kind`: SELF, OFFICIAL |
| `self_inspections` | Phiếu tự kiểm tra của cơ sở (UC05) | `code` (duy nhất), `inspection_id`, `template_id`, `inspector_user_id`, `period`, `note`, `submitted_at` | `inspection_id` → `inspections` (duy nhất, 1–1); `template_id` → `inspection_templates` | trạng thái: NHÁP, ĐÃ_GỬI, ĐÃ_TIẾP_NHẬN; kết quả: ĐẠT, KHÔNG_ĐẠT, ĐẠT_CÓ_ĐIỀU_KIỆN |
| `inspection_plans` | Kế hoạch kiểm tra của Công an | `code` (duy nhất), `name`, `year`, `quarter`, `unit_id`, `approved_by`, `approved_at` | `unit_id`, `approved_by` → auth (chỉ ID) | trạng thái: NHÁP, ĐÃ_DUYỆT, ĐANG_THỰC_HIỆN, HOÀN_THÀNH; `quarter` 1–4 |
| `inspection_plan_facilities` | Cơ sở nằm trong kế hoạch | `plan_id`, `facility_id`, `scheduled_date`, `status` | `plan_id` → `inspection_plans` (xóa theo) | trạng thái: CHƯA_THỰC_HIỆN, ĐÃ_PHÂN_CÔNG, ĐÃ_KIỂM_TRA, HỦY; không trùng (`plan_id`, `facility_id`) |
| `official_inspections` | Cuộc kiểm tra của Công an (UC06) | `code` (duy nhất), `inspection_id`, `plan_id` (có thể rỗng), `inspection_type`, `decision_no`, `decision_date`, `scheduled_date`, `start_time`, `end_time`, `lead_inspector_id`, `management_unit_id`, `overall_result` | `inspection_id` → `inspections` (duy nhất, 1–1); `plan_id` → `inspection_plans` | `inspection_type`: ĐỊNH_KỲ, ĐỘT_XUẤT, THEO_KẾ_HOẠCH, SAU_SỰ_CỐ; trạng thái: LẬP_KẾ_HOẠCH, ĐANG_KIỂM_TRA, HOÀN_THÀNH, HỦY; `end_time` ≥ `start_time` |
| `inspection_team_members` | Thành viên đoàn kiểm tra | `official_inspection_id`, `user_id`, `role` | `official_inspection_id` → `official_inspections` (xóa theo) | `role`: TRƯỞNG_ĐOÀN, THÀNH_VIÊN, THƯ_KÝ; không trùng (cuộc, người) |
| `inspection_result_items` | Kết quả từng hạng mục (dùng chung cho tự kiểm tra và kiểm tra Công an) | `inspection_id`, `template_item_id`, `result`, `finding`, `recommendation`, `evidence_file_ids` | `inspection_id` → `inspections`; `template_item_id` → `inspection_template_items` | `result`: ĐẠT, KHÔNG_ĐẠT, KHÔNG_ÁP_DỤNG; không trùng (`inspection_id`, `template_item_id`) |
| `inspection_reports` | Biên bản kiểm tra | `official_inspection_id`, `report_no` (duy nhất), `report_date`, `content`, `conclusion`, `facility_representative`, `signed_file_id` | `official_inspection_id` → `official_inspections`; `signed_file_id` → file upload | trạng thái: NHÁP, ĐÃ_KÝ, ĐÃ_GỬI |

```
inspection_templates 1───n inspection_template_items
inspection_templates 1───n self_inspections
inspections 1───1 self_inspections
inspections 1───1 official_inspections
inspections 1───n inspection_result_items n───1 inspection_template_items
inspection_plans 1───n inspection_plan_facilities
inspection_plans 1───n official_inspections   (plan_id có thể rỗng)
official_inspections 1───n inspection_team_members
official_inspections 1───n inspection_reports
```

Ghi chú thiết kế:

- Bảng cha `inspections` giúp `inspection_result_items` chỉ tham chiếu một bảng cha. `facility_id`, `inspection_date`, `overall_result`, `status` chỉ để ở bảng cha, không lặp ở bảng con.
- Bằng chứng và file biên bản đi qua `POST /files`, lưu bằng `file_id` (không lưu URL). `evidence_file_ids` có thể tách thành bảng liên kết nếu cần ràng buộc.
- Quyền liên quan đã có trong `02_seed.sql` của auth: `checklist:*`, `self_inspection:*`, `inspection:*`, `finding:*` và `inspection:approve`.

### Dữ liệu có sẵn (`02_seed.sql`, `09_demo.sql`) **(xác nhận)**

| Dữ liệu | Nội dung |
|---|---|
| Mẫu kiểm tra | ít nhất 1 mẫu TỰ_KIỂM_TRA và 1 mẫu CÔNG_AN_KIỂM_TRA, kèm hạng mục |
| Demo | phiếu tự kiểm tra, kế hoạch, cuộc kiểm tra, biên bản ở các trạng thái khác nhau |

## 3. API (`/api/v1`)

### Có sẵn trong mã khung (CRUD sinh từ CSDL, cho cả 10 bảng)

| Method | Đường dẫn | Quyền | Ghi chú |
|---|---|---|---|
| GET, POST | `/inspection-templates` | checklist:read / write | lọc: `inspection_kind`, `facility_type_id`, `is_active` |
| GET, PUT, DELETE | `/inspection-templates/:id` | checklist | |
| CRUD | `/inspection-template-items` | checklist | lọc: `template_id`, `is_critical` |
| CRUD | `/self-inspections` | self_inspection | lọc: `facility_id`, `status`, `period`; chủ cơ sở chỉ thấy cơ sở của mình |
| CRUD | `/inspection-plans` | inspection | lọc: `year`, `quarter`, `unit_id`, `status` |
| CRUD | `/inspection-plan-facilities` | inspection | lọc: `plan_id`, `facility_id`, `status` |
| CRUD | `/official-inspections` | inspection | lọc: `facility_id`, `plan_id`, `inspection_type`, `status` |
| CRUD | `/inspection-team-members` | inspection | lọc: `official_inspection_id`, `user_id` |
| CRUD | `/inspection-result-items` | finding | lọc: `inspection_id`, `result` |
| CRUD | `/inspection-reports` | inspection | lọc: `official_inspection_id`, `status` |
| GET | `/<bảng>/:id/history` | như đọc | lịch sử thay đổi |
| POST | `/<bảng>/:id/restore` | như ghi | khôi phục bản xóa mềm |
| GET | `/<bảng>?format=csv` | như đọc | xuất theo bộ lọc, tối đa 10.000 dòng |

Mọi API danh sách hỗ trợ `?page=&limit=`, `?q=`, `?<cột>_from/_to`, `?sort=a,-b`. Phản hồi `{ data, meta }` hoặc `{ error }`; lỗi 400, 401, 403, 404, 409, 423.

### Nghiệp vụ – chuyển trạng thái (đề xuất, cần đối chiếu Swagger)

| Method | Đường dẫn | Việc | Quyền | Task |
|---|---|---|---|---|
| POST | `/self-inspections/:id/submit` | NHÁP → ĐÃ_GỬI, ghi `submitted_at`; khóa sửa kết quả | self_inspection:write | T?-?? |
| POST | `/self-inspections/:id/receive` | ĐÃ_GỬI → ĐÃ_TIẾP_NHẬN | inspection:write | T?-?? |
| POST | `/inspection-plans/:id/approve` | NHÁP → ĐÃ_DUYỆT, ghi `approved_by`, `approved_at` | inspection:approve | T?-?? |
| POST | `/inspection-plans/:id/start`, `/complete` | ĐÃ_DUYỆT → ĐANG_THỰC_HIỆN → HOÀN_THÀNH | inspection:write | T?-?? |
| POST | `/official-inspections/:id/start` | LẬP_KẾ_HOẠCH → ĐANG_KIỂM_TRA, ghi `start_time` | inspection:write | T?-?? |
| POST | `/official-inspections/:id/complete` | → HOÀN_THÀNH, ghi `end_time`, cập nhật dòng kế hoạch thành ĐÃ_KIỂM_TRA | inspection:write | T?-?? |
| POST | `/official-inspections/:id/cancel` | → HỦY, bắt buộc có lý do | inspection:approve | T?-?? |
| PUT | `/inspections/:id/result-items` | ghi hàng loạt kết quả hạng mục trong một transaction | finding:write | T?-?? |
| POST | `/inspection-reports/:id/sign` | NHÁP → ĐÃ_KÝ (cần `signed_file_id`) | inspection:write | T?-?? |
| POST | `/inspection-reports/:id/send` | ĐÃ_KÝ → ĐÃ_GỬI | inspection:write | T?-?? |
| — | tác vụ định kỳ mỗi 60 phút | báo lịch kiểm tra sắp tới, phiếu tự kiểm tra tới kỳ mà chưa gửi, theo `alert_rules` | hệ thống | T?-?? |
| — | gọi `incident-gis` (HTTP nội bộ, token SERVICE) | gửi cảnh báo; chuyển hạng mục KHÔNG_ĐẠT thành tồn tại/kiến nghị/vi phạm | hệ thống | T?-?? |

Quy tắc kiểm tra dữ liệu: chỉ sửa kết quả khi phiếu còn NHÁP (hoặc cuộc kiểm tra còn ĐANG_KIỂM_TRA); không chuyển trạng thái nhảy bước (trả 409); cơ sở ngoài `scopes` của người dùng trả 404/403.

## 4. Nhận xét khi đọc code

- Các bước duyệt, nộp, ký **chưa ghi nhật ký** (checklist #39); cần bổ sung ghi `audit_logs` cho các API chuyển trạng thái.
- Xuất **PDF biên bản chưa làm** (checklist #25), hiện chỉ có CSV cho danh sách.
- Chưa có email/SMS (#45); cảnh báo chỉ gửi trong ứng dụng.
- Cần chốt cách chia bảng cha `inspections` với hai bảng con, tránh lặp cột (xem mục Câu hỏi trong `dac-ta-inspection.md`).
- Bảng kiểm tra cần chặn hai cuộc kiểm tra cùng mở trên một cơ sở nếu Mentor yêu cầu.
- Chi tiết luồng và câu hỏi: `docs/dac-ta-inspection.md`.

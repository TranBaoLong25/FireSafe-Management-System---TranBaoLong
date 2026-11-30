# pccc-service-inspection – bảng dữ liệu và API (bản 1.1)

Task **T4-08** · Người làm: Lê Văn Long (TV4) · Checklist 1.1: **#8** (thiết kế CSDL)
Phạm vi: **UC05** Quản lý hoạt động tự kiểm tra của cơ sở · **UC06** Quản lý hoạt động kiểm tra của cơ quan Công an.

| | |
|---|---|
| Cổng service | 3004 (qua gateway: `http://localhost:8088/api/v1/...`) |
| CSDL | `pccc_inspection`, PostgreSQL 16 (cổng máy 5436) |
| Khởi tạo CSDL | `db/init/01_schema.sql` → `02_seed.sql` (bản 1.1 thêm `05_runtime.sql`, `09_demo.sql`) |
| Liên kết service khác | `facility_id` trỏ sang facility; `unit_id`, `user_id`, `approved_by`... sang auth: **chỉ lưu ID, không khóa ngoại**. Tồn tại phát hiện khi kiểm tra được ghi bên incident-gis (`findings.source_id`) |

## 1. Cách chạy thử

```bash
cd firesafe-boilerplate
cp .env.example .env
docker compose up -d --build
docker compose exec inspection-db psql -U postgres -d pccc_inspection -c '\dt'
docker compose exec inspection-db psql -U postgres -d pccc_inspection -c 'SELECT code, name, inspection_kind FROM inspection_templates'
```

Mã khung tuần 4 mới có **CSDL**, chưa có API của inspection (API làm ở tuần 5–7). Muốn thử API bản 1.1 thì chạy bản FULL.

## 2. Bảng dữ liệu (10 bảng)

Thiết kế dùng **1 bảng cha `inspections`** chung cho cả tự kiểm tra và kiểm tra của Công an; kết quả từng mục lưu ở `inspection_result_items` gắn vào bảng cha. Bảng con `self_inspections` / `official_inspections` giữ phần riêng của từng loại.

### Mẫu phiếu và kết quả (dùng chung)

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `inspection_templates` | Mẫu phiếu kiểm tra | `code` (duy nhất), `name`, `inspection_kind`, `facility_type_id` (trống = mọi loại hình), `version`, `is_active` | | `inspection_kind`: SELF_INSPECTION, OFFICIAL_INSPECTION |
| `inspection_template_items` | Mục (tiêu chí) trong phiếu | `order_no`, `content`, `group_name`, `legal_basis`, `is_critical` (trọng yếu), `answer_type` | → `inspection_templates`; không trùng (phiếu, số thứ tự) | `answer_type`: ĐẠT_KHÔNG_ĐẠT, SỐ, VĂN_BẢN |
| `inspections` | Bảng cha của mọi lần kiểm tra | `inspection_kind`, `facility_id`, `inspection_date`, `overall_result` | | `overall_result`: ĐẠT, KHÔNG_ĐẠT, ĐẠT_CÓ_KIẾN_NGHỊ · `status`: NHÁP, ĐANG_THỰC_HIỆN, HOÀN_THÀNH, HỦY |
| `inspection_result_items` | Kết quả từng mục | `result`, `finding`, `recommendation`, `evidence_urls` | → `inspections`, → `inspection_template_items`; không trùng (lần kiểm tra, mục) | `result`: ĐẠT, KHÔNG_ĐẠT, KHÔNG_ÁP_DỤNG |

### UC05 – Tự kiểm tra

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `self_inspections` | Phiếu tự kiểm tra của cơ sở | `code` (duy nhất), `facility_id`, `template_id`, `inspection_date`, `inspector_user_id`, `period` (vd 2026-Q4), `overall_result`, `note`, `submitted_at` | → `inspections` (1–1), → `inspection_templates` | `status`: NHÁP, ĐÃ_NỘP, ĐÃ_TIẾP_NHẬN |

### UC06 – Kiểm tra của cơ quan Công an

| Bảng | Ý nghĩa | Cột chính | Khóa / liên kết | Giá trị cho phép |
|---|---|---|---|---|
| `inspection_plans` | Kế hoạch kiểm tra | `code` (duy nhất), `name`, `year`, `quarter` (1–4), `unit_id`, `approved_by`, `approved_at` | | `status`: NHÁP, CHỜ_DUYỆT, ĐÃ_DUYỆT, HỦY |
| `inspection_plan_facilities` | Cơ sở trong kế hoạch | `facility_id`, `scheduled_date` | → `inspection_plans`; không trùng (kế hoạch, cơ sở) | `status`: CHƯA_KIỂM_TRA, ĐÃ_KIỂM_TRA, HOÃN |
| `official_inspections` | Cuộc kiểm tra | `code` (duy nhất), `facility_id`, `plan_id` (trống = đột xuất), `inspection_type`, `decision_no`, `decision_date`, `scheduled_date`, `start_time`, `end_time`, `lead_inspector_id`, `management_unit_id`, `overall_result` | → `inspections` (1–1), → `inspection_plans` | `inspection_type`: ĐỊNH_KỲ, ĐỘT_XUẤT · `status`: CHỜ_KIỂM_TRA, ĐANG_KIỂM_TRA, HOÀN_THÀNH, HỦY |
| `inspection_team_members` | Thành viên đoàn | `user_id`, `role` | → `official_inspections`; không trùng | `role`: TRƯỞNG_ĐOÀN, THÀNH_VIÊN, THƯ_KÝ |
| `inspection_reports` | Biên bản kiểm tra | `report_no` (duy nhất), `report_date`, `content`, `conclusion`, `facility_representative`, `signed_file_url` | → `official_inspections` | `status`: NHÁP, ĐÃ_KÝ |

Bản 1.1 thêm bảng `audit_logs` (nhật ký thao tác).

```
inspection_templates 1───n inspection_template_items 1───n inspection_result_items n───1 inspections
inspections 1───1 self_inspections            inspections 1───1 official_inspections
inspection_plans 1───n inspection_plan_facilities
inspection_plans 1───n official_inspections 1───n inspection_team_members
                                            1───n inspection_reports
```

### Dữ liệu có sẵn (`02_seed.sql`)

- **2 mẫu phiếu**: `TKT_CO_BAN` – phiếu tự kiểm tra định kỳ của cơ sở (10 mục: quản lý, lực lượng, phương tiện, thoát nạn, điện, chất cháy) và `KT_CO_QUAN` – phiếu kiểm tra của cơ quan Công an (13 mục, có căn cứ pháp lý). Một số mục đánh dấu **trọng yếu**.

## 3. API (`/api/v1`, cần token)

Mã khung tuần 4 **chưa có route** cho inspection. Dưới đây là API của bản 1.1, kèm task sẽ làm lại.

### Mẫu phiếu và UC05

| Method | Đường dẫn | Quyền | Việc | Task |
|---|---|---|---|---|
| CRUD | `/templates`, `/templates/:id/items` | checklist | mẫu phiếu và các mục | T5-11 |
| GET | `/self-inspections`, `/self-inspections/:id` | self_inspection:read | danh sách, chi tiết phiếu kèm kết quả | T5-11 |
| POST | `/self-inspections` | self_inspection:write | tạo phiếu (NHÁP) theo mẫu loại SELF_INSPECTION | T5-11 |
| PUT | `/self-inspections/:id` | self_inspection:write | sửa ngày, kỳ, ghi chú (chỉ khi NHÁP) | T5-11 |
| PUT | `/self-inspections/:id/results` | self_inspection:write | đánh từng mục đạt / không đạt / không áp dụng | T5-11 |
| POST | `/self-inspections/:id/submit` | self_inspection:write | nộp: **tự tính kết quả chung**, NHÁP → ĐÃ_NỘP, khóa sửa | T6-10 |
| POST | `/self-inspections/:id/receive` | inspection:write | Công an tiếp nhận: ĐÃ_NỘP → ĐÃ_TIẾP_NHẬN | T6-10 |

**Cách tính kết quả chung:** còn mục chưa trả lời → báo lỗi; có mục **trọng yếu** không đạt → KHÔNG_ĐẠT; có mục thường không đạt → ĐẠT_CÓ_KIẾN_NGHỊ; còn lại → ĐẠT.

### UC06

| Method | Đường dẫn | Quyền | Việc | Task |
|---|---|---|---|---|
| CRUD | `/plans`, `/plans/:id/facilities` | inspection | kế hoạch và danh sách cơ sở trong kế hoạch | T6-10 |
| POST | `/plans/:id/submit` | inspection:write | trình duyệt: NHÁP → CHỜ_DUYỆT | T6-10 |
| POST | `/plans/:id/approve` | inspection:approve | lãnh đạo duyệt: → ĐÃ_DUYỆT | T6-10 |
| POST | `/plans/:id/cancel` | inspection:approve | hủy (khi NHÁP hoặc CHỜ_DUYỆT) | T6-10 |
| POST | `/official-inspections` | inspection:write | tạo cuộc kiểm tra; có kế hoạch thì kế hoạch phải ĐÃ_DUYỆT và có cơ sở đó | T6-11 |
| POST | `/official-inspections/:id/start` | inspection:write | CHỜ_KIỂM_TRA → ĐANG_KIỂM_TRA, ghi giờ bắt đầu | T6-11 |
| PUT | `/official-inspections/:id/results` | inspection:write | ghi kết quả từng mục (chỉ khi đang kiểm tra) | T6-11 |
| POST | `/official-inspections/:id/complete` | inspection:write | kết thúc → HOÀN_THÀNH, tự tính kết quả, cơ sở trong kế hoạch → ĐÃ_KIỂM_TRA | T6-11 |
| CRUD | `/official-inspections/:id/members` | inspection | thành viên đoàn | T6-11 |
| CRUD | `/official-inspections/:id/reports` | inspection | biên bản | T6-11 |
| POST | `/inspection-reports/:id/sign` | inspection:write | ký biên bản: NHÁP → ĐÃ_KÝ | T6-11 |
| — | tác vụ mỗi 60 phút | | cuộc kiểm tra sắp tới trong 7 ngày → nhắc lịch (cảnh báo KIEM_TRA_TOI_HAN) | T6-19 |

Mọi lần đổi trạng thái chỉ đi được từ trạng thái đúng (vd chỉ duyệt được kế hoạch CHỜ_DUYỆT); sai thì trả **409**.

## 4. Nhận xét khi đọc bảng kế hoạch

- Phiếu tự kiểm tra đã có **Không áp dụng**, nhưng chưa bắt buộc ghi chú + thời hạn khắc phục khi mục không đạt, chưa bắt buộc minh chứng, nộp xong chưa báo cho Manager → T5-19.
- Chưa có: **phân công cán bộ**, cán bộ xác nhận nhận nhiệm vụ, gửi thông báo lịch cho các bên → T6-19.
- Biên bản đang nhập tay; đặc tả yêu cầu **tự sinh dự thảo** từ kết quả, cơ sở ký hoặc **từ chối ký kèm lý do**, gửi bản sao → T7-13.
- Kiểm tra xong, mục không đạt chưa tự tạo **tồn tại** bên incident-gis (UC07).
- Chi tiết luồng và câu hỏi: `docs/dac-ta-inspection.md`.

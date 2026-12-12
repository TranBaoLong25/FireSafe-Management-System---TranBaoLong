# Thiết kế phần kiểm tra – pccc-service-inspection (UC05, UC06)

Phạm vi: **UC05** Quản lý hoạt động tự kiểm tra của cơ sở; **UC06** Quản lý hoạt động kiểm tra của cơ quan Công an.

Tài liệu này mô tả **code đã triển khai** trong service: danh sách API, sơ đồ luồng xử lý, ai có quyền gì. Mã trạng thái dùng đúng theo code (tiếng Anh). Dấu **?** nghĩa là suy ra từ `auth.md`, cần đối chiếu với `02_seed.sql` và Mentor (mục 8).

---

## 1. Hai luồng

| Luồng | Tóm tắt | UC | Nhánh / PR |
|---|---|---|---|
| **1. Luồng xử lý** | (a) Cơ sở nộp phiếu tự kiểm tra → Công an tiếp nhận. (b) Công an lập kế hoạch → trình → lãnh đạo duyệt hoặc hủy | UC05, UC06 | `feature/inspection-flow-plan` |
| **2. Luồng kiểm tra của Công an** | Lập cuộc kiểm tra → ghi thành viên đoàn → bắt đầu → ghi kết quả từng mục → kết thúc → lập biên bản → ký → gửi | UC06 | `feature/inspection-flow-official` |

Luồng 2 dùng kế hoạch đã duyệt ở luồng 1(b), nên PR của luồng 2 phải merge sau PR của luồng 1.

---

## 2. Vai trò và phân quyền

### 2.1 Quyền của từng vai trò (theo `auth.md`, bản seed 1.1)

| Vai trò | Quyền liên quan |
|---|---|
| ADMIN | Tất cả quyền |
| MANAGER (lãnh đạo) | Đọc tất cả; `inspection:approve` |
| INSPECTOR (cán bộ Công an) | Đọc tất cả; ghi kiểm tra (`inspection:write`, `finding:write` ?) |
| FACILITY_OWNER (chủ cơ sở) | `self_inspection:read`, `self_inspection:write`; chỉ thấy cơ sở của mình (`scopes`, **chưa làm**) |
| VIEWER | Chỉ đọc |

Quyền dùng trong code: `checklist:read/write`, `self_inspection:read/write`, `inspection:read/write/approve`, `finding:read/write`. Quyền được kiểm tra từ claim `permissions` trong JWT; người thực hiện lấy từ claim `sub`.

### 2.2 Ai được làm gì

✔ = được; – = không; ? = cần xác nhận.

| Chức năng | API | Quyền cần | ADMIN | MANAGER | INSPECTOR | FACILITY_OWNER | VIEWER |
|---|---|---|:-:|:-:|:-:|:-:|:-:|
| Lập phiếu tự kiểm tra, ghi kết quả tiêu chí của phiếu | CRUD `/self-inspections`, `/inspection-result-items` | `self_inspection:write`, `finding:write` (xem lưu ý 1) | ✔ | – | – | ? | – |
| **Nộp phiếu** | `POST /self-inspections/{id}/submit` | `self_inspection:write` | ✔ | – | – | ✔ | – |
| **Tiếp nhận phiếu** | `POST /self-inspections/{id}/receive` | `inspection:write` | ✔ | – | ✔ | – | – |
| Lập kế hoạch, thêm cơ sở | CRUD `/inspection-plans`, `/inspection-plan-facilities` | `inspection:write` | ✔ | – | ✔ | – | – |
| **Trình kế hoạch** | `POST /inspection-plans/{id}/submit` | `inspection:write` | ✔ | – | ✔ | – | – |
| **Duyệt kế hoạch** | `POST /inspection-plans/{id}/approve` | `inspection:approve` | ✔ | ✔ | – | – | – |
| **Hủy kế hoạch** | `POST /inspection-plans/{id}/cancel` | `inspection:approve` | ✔ | ✔ | – | – | – |
| Tạo cuộc kiểm tra, ghi thành viên đoàn | `/official-inspections`, `/inspection-team-members` | `inspection:write` | ✔ | – | ✔ | – | – |
| **Bắt đầu / kết thúc kiểm tra** | `POST /official-inspections/{id}/start`, `/complete` | `inspection:write` | ✔ | – | ✔ | – | – |
| Ghi kết quả từng mục của cuộc kiểm tra | `/inspection-result-items` | `finding:write` | ✔ | – | ✔ | – | – |
| **Hủy cuộc kiểm tra** | `POST /official-inspections/{id}/cancel` | `inspection:approve` | ✔ | ✔ | – | – | – |
| Lập biên bản | `POST /inspection-reports` | `inspection:write` | ✔ | – | ✔ | – | – |
| **Ký, gửi biên bản** | `POST /inspection-reports/{id}/sign`, `/send` | `inspection:write` | ✔ | – | ✔ | – | – |
| Xem mọi dữ liệu kiểm tra | các API GET | `*:read` | ✔ | ✔ | ✔ | chỉ phiếu cơ sở mình ? | ✔ |

Lưu ý:

1. **Ghi kết quả tiêu chí của phiếu tự kiểm tra** đang dùng quyền `finding:write`. Theo `auth.md` chủ cơ sở chỉ *xem* "tồn tại", nên có thể chủ cơ sở không ghi được kết quả. Đề xuất đổi quyền theo loại phiếu (câu hỏi 2, mục 8). **Chưa sửa.**
2. **Phạm vi dữ liệu** (chủ cơ sở chỉ thấy cơ sở của mình, cán bộ theo đơn vị) cần `scopes` trong JWT, **chưa làm**.

---

## 3. Sơ đồ luồng xử lý

### 3.1 Luồng 1(a) – Cơ sở nộp phiếu, Công an tiếp nhận (UC05)

```mermaid
sequenceDiagram
    participant CS as Chủ cơ sở
    participant API as Service inspection
    participant CA as Cán bộ Công an
    participant QL as Lãnh đạo Manager

    CS->>API: POST /inspections (kind SELF)
    CS->>API: POST /self-inspections
    API-->>CS: 201 phiếu DRAFT
    loop mỗi tiêu chí của mẫu
        CS->>API: POST /inspection-result-items
        API-->>CS: 201, hoặc 400 nếu thiếu ghi chú, hạn khắc phục hoặc ảnh
    end
    CS->>API: POST /self-inspections/:id/submit
    API-->>CS: 200 SUBMITTED, phiếu bị khóa
    API-->>QL: Thông báo SELF_INSPECTION_SUBMITTED
    CA->>API: POST /self-inspections/:id/receive
    API-->>CA: 200 RECEIVED, ghi received_by và received_at
    API-->>CS: Thông báo SELF_INSPECTION_RECEIVED
```

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SUBMITTED: Cơ sở nộp phiếu - khóa phiếu
    SUBMITTED --> RECEIVED: Công an tiếp nhận
    RECEIVED --> [*]
```

### 3.2 Luồng 1(b) – Lập kế hoạch, trình, duyệt hoặc hủy (UC06)

```mermaid
sequenceDiagram
    participant CA as Cán bộ Công an
    participant API as Service inspection
    participant LD as Lãnh đạo Manager

    CA->>API: POST /inspection-plans
    API-->>CA: 201 kế hoạch DRAFT
    loop mỗi cơ sở
        CA->>API: POST /inspection-plan-facilities
    end
    CA->>API: POST /inspection-plans/:id/submit
    API-->>CA: 200 PENDING_APPROVAL
    API-->>LD: Thông báo PLAN_SUBMITTED
    alt lãnh đạo duyệt
        LD->>API: POST /inspection-plans/:id/approve
        API-->>LD: 200 APPROVED, ghi approved_by và approved_at
        API-->>CA: Thông báo PLAN_APPROVED
    else lãnh đạo hủy
        LD->>API: POST /inspection-plans/:id/cancel kèm lý do
        API-->>LD: 200 CANCELLED, các cơ sở chuyển CANCELLED
        API-->>CA: Thông báo PLAN_CANCELLED
    end
```

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> PENDING_APPROVAL: Trình lãnh đạo
    DRAFT --> CANCELLED: Hủy bản nháp
    PENDING_APPROVAL --> APPROVED: Lãnh đạo duyệt
    PENDING_APPROVAL --> CANCELLED: Lãnh đạo hủy
    APPROVED --> IN_PROGRESS: Cuộc kiểm tra đầu tiên bắt đầu - tự động
    APPROVED --> CANCELLED: Hủy trước khi thực hiện
    IN_PROGRESS --> COMPLETED: Mọi cơ sở đã kiểm tra hoặc bị hủy - tự động
    COMPLETED --> [*]
    CANCELLED --> [*]
```

Trạng thái từng cơ sở trong kế hoạch (`inspection_plan_facilities`):

```mermaid
stateDiagram-v2
    [*] --> NOT_STARTED
    NOT_STARTED --> ASSIGNED: Tạo cuộc kiểm tra cho cơ sở
    ASSIGNED --> INSPECTED: Cuộc kiểm tra kết thúc
    NOT_STARTED --> CANCELLED: Kế hoạch bị hủy
    ASSIGNED --> CANCELLED: Cuộc kiểm tra hoặc kế hoạch bị hủy
```

### 3.3 Luồng 2 – Cuộc kiểm tra của Công an (UC06)

```mermaid
sequenceDiagram
    participant TD as Trưởng đoàn
    participant API as Service inspection
    participant TV as Thành viên và thư ký
    participant CS as Đại diện cơ sở

    TD->>API: POST /inspections (kind OFFICIAL)
    TD->>API: POST /official-inspections kèm plan_facility_id và template_id
    API-->>TD: 201, cha PLANNED, cơ sở trong kế hoạch ASSIGNED
    TD->>API: POST /inspection-team-members (1 trưởng đoàn, thành viên, thư ký)
    TD->>API: POST /official-inspections/:id/start
    API-->>TD: 200 IN_PROGRESS, ghi start_time
    loop mỗi mục của mẫu
        TV->>API: POST /inspection-result-items
        API-->>TV: 201 kết quả mục
    end
    TD->>API: POST /official-inspections/:id/complete kèm overall_result
    API-->>TD: 200 COMPLETED, ghi end_time, cơ sở INSPECTED
    API-->>TD: Thông báo INSPECTION_COMPLETED cho Manager
    TD->>API: POST /inspection-reports
    API-->>TD: 201 biên bản DRAFT
    CS-->>TD: Đại diện cơ sở xem và ký tay
    TD->>API: POST /inspection-reports/:id/sign kèm file đã ký
    API-->>TD: 200 SIGNED
    TD->>API: POST /inspection-reports/:id/send
    API-->>CS: 200 SENT, thông báo REPORT_SENT
```

```mermaid
stateDiagram-v2
    [*] --> PLANNED
    PLANNED --> IN_PROGRESS: Bắt đầu kiểm tra
    PLANNED --> CANCELLED: Hủy
    IN_PROGRESS --> COMPLETED: Kết thúc kiểm tra
    IN_PROGRESS --> CANCELLED: Hủy
    COMPLETED --> [*]
    CANCELLED --> [*]
```

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> SIGNED: Ký biên bản
    SIGNED --> SENT: Gửi cho cơ sở
    SENT --> [*]
```

Thành viên đoàn phải được ghi **trước khi bắt đầu** (cần đúng 1 trưởng đoàn). Sau khi kết thúc vẫn thêm được thành viên để ghi nhận người tham gia ký.

---

## 4. Danh sách API

Tiền tố `/api/v1`. Tổng cộng **70 API**: 60 API CRUD và 10 API nghiệp vụ. Swagger: `/docs`.

### 4.1 CRUD chuẩn (10 nhóm × 6 API)

Mỗi nhóm có: `GET /nhóm` (danh sách, hỗ trợ `page`, `limit`, `q`, `sort` và các bộ lọc), `GET /nhóm/{id}`, `POST /nhóm`, `PUT /nhóm/{id}`, `PATCH /nhóm/{id}`, `DELETE /nhóm/{id}`.

| Nhóm API | UC | Quyền đọc / ghi | Bộ lọc chính |
|---|---|---|---|
| `/inspection-templates` | 05, 06 | `checklist:read` / `checklist:write` | `inspection_kind`, `facility_type_id`, `is_active`, `code`, `version` |
| `/inspection-template-items` | 05, 06 | `checklist:read` / `checklist:write` | `template_id`, `group_name`, `is_critical`, `answer_type` |
| `/inspections` (bảng cha) | 05, 06 | `inspection:read` / `inspection:write` | `inspection_kind`, `facility_id`, `status`, `overall_result`, `inspection_date_from/to` |
| `/self-inspections` | 05 | `self_inspection:read` / `self_inspection:write` | `template_id`, `inspector_user_id`, `period` + bộ lọc bảng cha |
| `/inspection-plans` | 06 | `inspection:read` / `inspection:write` | `year`, `quarter`, `unit_id`, `status` |
| `/inspection-plan-facilities` | 06 | `inspection:read` / `inspection:write` | `plan_id`, `facility_id`, `status`, `scheduled_date_from/to` |
| `/official-inspections` | 06 | `inspection:read` / `inspection:write` | `inspection_type`, `plan_id`, `plan_facility_id`, `template_id`, `lead_inspector_id`, `management_unit_id`, ngày + bộ lọc bảng cha |
| `/inspection-team-members` | 06 | `inspection:read` / `inspection:write` | `official_inspection_id`, `user_id`, `role` |
| `/inspection-result-items` | 05, 06 | `finding:read` / `finding:write` | `inspection_id`, `template_item_id`, `result` |
| `/inspection-reports` | 06 | `inspection:read` / `inspection:write` | `official_inspection_id`, `status`, `report_no`, `report_date_from/to` |

Các trường do hệ thống ghi (`status` của kế hoạch, biên bản; `start_time`, `end_time`; `approved_by`; `signed_file_url`...) **không nhận từ body** của API tạo/sửa; gửi lên sẽ bị 400.

### 4.2 API nghiệp vụ (10 API)

| # | Method và đường dẫn | Việc | Quyền | Chuyển trạng thái | Body | Luồng |
|---|---|---|---|---|---|---|
| 1 | `POST /self-inspections/{id}/submit` | Cơ sở nộp phiếu, khóa phiếu, báo Manager | `self_inspection:write` | DRAFT → SUBMITTED | không | 1a |
| 2 | `POST /self-inspections/{id}/receive` | Công an tiếp nhận phiếu | `inspection:write` | SUBMITTED → RECEIVED | không | 1a |
| 3 | `POST /inspection-plans/{id}/submit` | Trình lãnh đạo | `inspection:write` | DRAFT → PENDING_APPROVAL | không | 1b |
| 4 | `POST /inspection-plans/{id}/approve` | Lãnh đạo duyệt | `inspection:approve` | PENDING_APPROVAL → APPROVED | không | 1b |
| 5 | `POST /inspection-plans/{id}/cancel` | Lãnh đạo hủy | `inspection:approve` | DRAFT, PENDING_APPROVAL, APPROVED → CANCELLED | `reason` (bắt buộc) | 1b |
| 6 | `POST /official-inspections/{id}/start` | Bắt đầu kiểm tra | `inspection:write` | PLANNED → IN_PROGRESS | không | 2 |
| 7 | `POST /official-inspections/{id}/complete` | Kết thúc kiểm tra | `inspection:write` | IN_PROGRESS → COMPLETED | `overall_result`: PASS, FAIL, CONDITIONAL_PASS | 2 |
| 8 | `POST /official-inspections/{id}/cancel` | Hủy cuộc kiểm tra | `inspection:approve` | PLANNED, IN_PROGRESS → CANCELLED | `reason` (bắt buộc) | 2 |
| 9 | `POST /inspection-reports/{id}/sign` | Ký biên bản | `inspection:write` | DRAFT → SIGNED | `signed_file_url` (bắt buộc), `facility_representative` | 2 |
| 10 | `POST /inspection-reports/{id}/send` | Gửi biên bản cho cơ sở | `inspection:write` | SIGNED → SENT | không | 2 |

Chuyển trạng thái tự động (không có API riêng):

| Sự kiện | Hệ quả |
|---|---|
| Tạo cuộc kiểm tra | Bản ghi cha → PLANNED; dòng kế hoạch (nếu có) NOT_STARTED → ASSIGNED |
| Cuộc kiểm tra đầu tiên của kế hoạch APPROVED bắt đầu | Kế hoạch APPROVED → IN_PROGRESS |
| Kết thúc cuộc kiểm tra | Dòng kế hoạch → INSPECTED |
| Hủy cuộc kiểm tra | Dòng kế hoạch → CANCELLED |
| Mọi dòng của kế hoạch IN_PROGRESS đều INSPECTED hoặc CANCELLED | Kế hoạch → COMPLETED |
| Hủy kế hoạch | Mọi dòng → CANCELLED; cuộc kiểm tra PLANNED của kế hoạch → CANCELLED |

---

## 5. Điều kiện chuyển trạng thái và mã lỗi

| API | Điều kiện để thành công | Nếu không thỏa |
|---|---|---|
| submit phiếu | Phiếu DRAFT; đã trả lời **đủ** mọi tiêu chí của mẫu; mục không đạt có ghi chú và hạn khắc phục; mục yêu cầu có ảnh minh chứng | 400 (kèm `missing_template_item_ids`); 409 `INSPECTION_LOCKED` nếu đã gửi |
| receive | Phiếu đang SUBMITTED | 409 `INVALID_TRANSITION` |
| submit kế hoạch | Kế hoạch DRAFT; có ít nhất 1 cơ sở (không tính cơ sở đã hủy); mọi cơ sở có `scheduled_date` | 400 (`facilities` hoặc `missing_scheduled_date_plan_facility_ids`); 409 |
| approve | Kế hoạch PENDING_APPROVAL. Ghi `approved_by` (từ token) và `approved_at` | 409 `INVALID_TRANSITION` |
| cancel kế hoạch | Có `reason`; kế hoạch DRAFT, PENDING_APPROVAL hoặc APPROVED; chưa có cuộc kiểm tra IN_PROGRESS hoặc COMPLETED | 400; 409 |
| Tạo cuộc kiểm tra | Cha là OFFICIAL và còn DRAFT; nếu có `plan_id` thì kế hoạch APPROVED hoặc IN_PROGRESS; `plan_facility_id` thuộc đúng kế hoạch, đúng cơ sở, đang NOT_STARTED; `template_id` (nếu có) là mẫu OFFICIAL | 400 |
| start | Cuộc kiểm tra PLANNED; có **đúng 1 trưởng đoàn**; nếu thuộc kế hoạch thì kế hoạch APPROVED hoặc IN_PROGRESS | 400 (`team_members`); 409 |
| Ghi kết quả (cuộc kiểm tra Công an) | Cuộc kiểm tra đang IN_PROGRESS; tiêu chí thuộc mẫu của cuộc kiểm tra | 409 `INSPECTION_LOCKED`; 400 |
| complete | Cuộc kiểm tra IN_PROGRESS; có `overall_result`; nếu có `template_id` thì đã ghi **đủ mọi mục** | 400 (kèm `missing_template_item_ids`); 409 |
| cancel cuộc kiểm tra | Có `reason`; cuộc kiểm tra PLANNED hoặc IN_PROGRESS | 400; 409 |
| Lập biên bản | Cuộc kiểm tra đã COMPLETED; mỗi cuộc kiểm tra tối đa 1 biên bản | 400; 409 `CONFLICT` |
| sign | Biên bản DRAFT; cuộc kiểm tra COMPLETED; có `signed_file_url`. Ghi `signed_by`, `signed_at` | 400; 409 |
| send | Biên bản SIGNED | 409 `INVALID_TRANSITION` |

Mã lỗi: `400 VALIDATION_ERROR`, `401 UNAUTHORIZED`, `403 FORBIDDEN`, `404 NOT_FOUND`, `409 CONFLICT` (trùng dữ liệu), `409 INSPECTION_LOCKED` (đã khóa, không được sửa), `409 INVALID_TRANSITION` (đi sai thứ tự trạng thái).

**Quy tắc khóa:**

- Phiếu tự kiểm tra đã nộp (SUBMITTED, RECEIVED): không sửa, không xóa phiếu hay kết quả.
- Kế hoạch ngoài DRAFT: không sửa, không xóa; không sửa danh sách cơ sở.
- Cuộc kiểm tra COMPLETED hoặc CANCELLED: không sửa; kết quả chỉ ghi được khi IN_PROGRESS.
- Biên bản đã ký: không sửa, không xóa.
- Mọi trạng thái chỉ đổi qua API nghiệp vụ; sửa `status` trực tiếp bị 400 hoặc 409.

---

## 6. Thông báo

| Sự kiện | Người nhận (vai trò) | Phát khi |
|---|---|---|
| `SELF_INSPECTION_SUBMITTED` | MANAGER | Cơ sở nộp phiếu |
| `SELF_INSPECTION_RECEIVED` | FACILITY_OWNER | Công an tiếp nhận phiếu |
| `PLAN_SUBMITTED` | MANAGER | Trình kế hoạch |
| `PLAN_APPROVED`, `PLAN_CANCELLED` | INSPECTOR | Lãnh đạo duyệt hoặc hủy |
| `INSPECTION_COMPLETED` | MANAGER | Kết thúc cuộc kiểm tra |
| `REPORT_SENT` | FACILITY_OWNER | Gửi biên bản |

Thông báo phát **sau khi đã lưu** nghiệp vụ; lỗi khi gửi không làm hỏng nghiệp vụ. Hiện `services/notifier.py` mới **ghi log**; gửi thật cần Mentor chốt API của `incident-gis` (câu hỏi 10).

---

## 7. Thay đổi dữ liệu so với bản trước

| Bảng | Thay đổi |
|---|---|
| `inspection_plans` | Thêm `submitted_at`, `cancel_reason`, `cancelled_by`, `cancelled_at`; trạng thái thêm `PENDING_APPROVAL`, `CANCELLED` |
| `self_inspections` | Thêm `received_by`, `received_at` |
| `official_inspections` | Thêm `template_id`, `cancel_reason`; `start_time`, `end_time` chỉ do hệ thống ghi |
| `inspection_reports` | Thêm `signed_by`, `signed_at`; `status`, `signed_file_url` chỉ do hệ thống ghi |

**Khi chạy trên CSDL đã có dữ liệu:** `create_all()` không sửa bảng cũ. Với SQLite phát triển thì xóa file `dev.db`; với PostgreSQL cần migration (thêm cột và thêm giá trị vào kiểu enum `inspection_plan_statuses`).

---

## 8. Chưa làm và câu hỏi cho Mentor

**Chưa làm**

1. Phạm vi dữ liệu theo `scopes` (chủ cơ sở chỉ thấy cơ sở mình, cán bộ theo đơn vị).
2. Gửi thông báo thật (hiện chỉ ghi log).
3. Ghi nhật ký (audit) cho các bước nộp, tiếp nhận, trình, duyệt, hủy, ký.
4. Quyền ghi kết quả tiêu chí theo loại phiếu (xem 2.2, lưu ý 1).
5. API ghi hàng loạt kết quả các mục trong một lần gọi (tùy chọn, cho giao diện thực địa).
6. Migration cho PostgreSQL.

**Câu hỏi cần Mentor xác nhận**

1. Bảng quyền ở 2.2 có đúng với `02_seed.sql` không? Đặc biệt: INSPECTOR có `checklist:write` không; chủ cơ sở có đọc được mẫu kiểm tra và biên bản của cơ sở mình không?
2. Ghi kết quả tiêu chí của phiếu tự kiểm tra dùng quyền nào (`self_inspection:write` hay `finding:write`)?
3. Kế hoạch có thêm bước **từ chối, trả lại** để sửa (khác với hủy) không? Hủy được phép từ DRAFT, PENDING_APPROVAL, APPROVED có đúng không, và hủy do ai?
4. Công an tiếp nhận phiếu có thể **trả lại** phiếu (không chấp nhận) không, hay chỉ có tiếp nhận?
5. Một cuộc kiểm tra gồm một hay nhiều cơ sở? Thiết kế hiện tại là một cơ sở mỗi cuộc.
6. Cuộc kiểm tra Công an có bắt buộc thuộc kế hoạch đã duyệt không? Hiện cho phép `plan_id` rỗng (đột xuất, sau sự cố).
7. Cuộc kiểm tra bắt buộc chọn mẫu checklist (`template_id`)? Hiện tùy chọn; không chọn thì `complete` không kiểm tra "đã ghi đủ mục".
8. Điều kiện kết thúc: bắt buộc ghi đủ mọi mục, hay cho kết thúc với mục còn trống?
9. **Ký biên bản** theo cách nào: tải lên file đã ký tay (như hiện tại), hay ký số trên hệ thống? Cơ sở từ chối ký thì xử lý ra sao?
10. Mục không đạt có tự động sinh **tồn tại, kiến nghị, vi phạm** ở `incident-gis` (UC07) không, và gọi đồng bộ hay bất đồng bộ? API thông báo của `incident-gis` là gì?
11. Kế hoạch tự chuyển IN_PROGRESS và COMPLETED (không có API riêng) có phù hợp không?
12. Mỗi cuộc kiểm tra chỉ có 1 biên bản. Có cần biên bản bổ sung không?

---

## 9. Kiểm thử

| Nhóm | Lệnh | File |
|---|---|---|
| Cũ: CRUD, quy tắc tự kiểm tra | `pytest -m "crud or rules"` | `test_self_inspection_crud.py`, `test_self_inspection_rules.py` |
| Luồng 1: tiếp nhận, kế hoạch | `pytest -m flow_plan -v` | `test_flow_self_plan.py` |
| Luồng 2: kiểm tra Công an | `pytest -m flow_official -v` | `test_flow_official.py` |
| Tất cả | `pytest -v` | |

Chạy lệnh trong thư mục `pccc-service-inspection`. Test chạy trên SQLite tạm, không cần Docker hay PostgreSQL.

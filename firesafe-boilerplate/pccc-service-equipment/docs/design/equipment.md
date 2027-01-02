# Thiết kế service Thiết bị PCCC (`pccc-service-equipment`)

| | |
|---|---|
| Chức năng | UC04 – Quản lý điều kiện an toàn PCCC (thiết bị, bảo dưỡng, kiểm định, điều kiện an toàn, nguồn nước); gửi cảnh báo cho UC10; Notification Service gửi email (UC10.09) |
| Công nghệ | Python 3.12, FastAPI, SQLAlchemy 2, PostgreSQL 16 (test dùng SQLite), JWT HS256 |
| Cổng / tiền tố | `3003` / `/api/v1` |
| Swagger | `http://localhost:3003/docs` |
| Phiên bản tài liệu | Tuần 8, ứng với service `1.3.0` |

Tài liệu này mô tả đúng theo code trong thư mục `firesafe-boilerplate/pccc-service-equipment`. Phần nào là đề xuất hoặc chưa xác nhận được ghi rõ ở mục 9.

---

## 1. Phạm vi và ranh giới

Service chịu trách nhiệm:

- Danh mục **loại thiết bị** thuộc 6 nhóm hạng mục, và **thiết bị** của từng cơ sở (tình trạng, vị trí, mã QR, ngày bảo dưỡng kế tiếp).
- **Lịch sử bảo dưỡng** (chỉ thêm, không sửa, không xóa) và **giấy kiểm định**.
- Danh mục **điều kiện an toàn PCCC** và **kết quả đánh giá đạt / không đạt** của từng cơ sở.
- **Nguồn nước chữa cháy** (của cơ sở hoặc công cộng).
- **Tác vụ định kỳ** quét thiết bị tới hạn bảo dưỡng và giấy kiểm định sắp hết hạn để cảnh báo.
- **Notification Service (UC10.09)**: gửi email qua SMTP, ghi trạng thái từng thư, lỗi thì thử gửi lại sau. Dùng chung cho cảnh báo, lịch kiểm tra, biên bản và quên mật khẩu (mục 10).

Service **không** chịu trách nhiệm (chỉ lưu ID tham chiếu, không kiểm tra tồn tại):

| Dữ liệu | Thuộc service | Cột lưu ID |
|---|---|---|
| Cơ sở | `pccc-service-facility` | `equipment.facility_id`, `facility_safety_conditions.facility_id`, `water_sources.facility_id` |
| Người dùng, vai trò, quyền | `pccc-service-auth` | `facility_safety_conditions.assessed_by`, claim `sub` và `permissions` của token |
| Gửi thông báo | UC10 (nơi nhận qua `NOTIFICATION_URL`) | – |

```mermaid
flowchart LR
    C["Client / Swagger"] -->|"Bearer JWT"| E["pccc-service-equipment :3003"]
    A["pccc-service-auth"] -. "cấp token, chung JWT_SECRET" .-> C
    E --> D[("PostgreSQL pccc_equipment")]
    E -. "ID cơ sở, ID người dùng" .-> F["pccc-service-facility"]
    J["Tác vụ định kỳ"] --> E
    J -->|"POST JSON cảnh báo"| N["UC10 – NOTIFICATION_URL"]
```

Service **không gọi** `pccc-service-auth` ở mỗi request: chỉ kiểm tra chữ ký token bằng `JWT_SECRET` dùng chung.

---

## 2. Mô hình dữ liệu (8 bảng)

```mermaid
erDiagram
    equipment_types ||--o{ equipment : "có nhiều"
    equipment ||--o{ equipment_maintenances : "có lịch sử"
    equipment ||--o{ equipment_certificates : "có giấy"
    safety_conditions ||--o{ facility_safety_conditions : "được đánh giá"

    equipment_types {
        int equipment_type_id PK
        string code UK
        string name
        enum category "6 nhóm"
        int maintenance_cycle_days "lớn hơn 0"
    }
    equipment {
        int equipment_id PK
        string code UK
        int facility_id
        int equipment_type_id FK
        enum status "ACTIVE BROKEN NEEDS_REPLACEMENT"
        date next_maintenance_date
        string qr_code UK
    }
    equipment_maintenances {
        int maintenance_id PK
        int equipment_id FK
        date maintenance_date
        enum maintenance_type
        enum result "PASS FAIL"
        date next_due_date
    }
    equipment_certificates {
        int certificate_id PK
        int equipment_id FK
        string certificate_no
        date issued_date
        date expiry_date
    }
    safety_conditions {
        int safety_condition_id PK
        string code UK
        string name
        string category
        json applicable_facility_types
    }
    facility_safety_conditions {
        int facility_safety_condition_id PK
        int facility_id
        int safety_condition_id FK
        enum compliance_status "NOT_ASSESSED PASS FAIL"
        datetime assessed_at
        int assessed_by
    }
    water_sources {
        int water_source_id PK
        int facility_id "NULL là nguồn công cộng"
        enum source_type
        enum status "USABLE LIMITED BROKEN"
    }
```

Ràng buộc đáng chú ý: `facility_safety_conditions` có khóa duy nhất `(facility_id, safety_condition_id)`; mọi khóa ngoại dùng `RESTRICT` nên không xóa được bản ghi đang được tham chiếu.

**6 nhóm thiết bị** (`equipment_types.category`): `FIRE_EXTINGUISHING_EQUIPMENT` (phương tiện chữa cháy), `FIRE_ALARM_SYSTEM` (báo cháy), `FIRE_FIGHTING_SYSTEM` (hệ thống chữa cháy), `WATER_SUPPLY` (nguồn nước), `EVACUATION_ROUTE` (lối thoát nạn), `ELECTRICAL_SYSTEM` (hệ thống điện liên quan PCCC).

---

## 3. Quy ước chung của API

- Mọi đường dẫn bên dưới có tiền tố `/api/v1`. Riêng `GET /health` nằm ngoài tiền tố và không cần token.
- Xác thực: header `Authorization: Bearer <JWT>`. Token phải ký HS256 bằng `JWT_SECRET` và có claim `permissions` (danh sách chuỗi).
- Thành công: `{"data": ...}`. Danh sách: `{"data": [...], "meta": {"page", "limit", "total", "total_pages"}}`.
- Tham số của mọi API danh sách: `page` (từ 1), `limit` (1–100, mặc định 20), `q` (tìm gần đúng), `sort` (ví dụ `-created_at,code`; cột không tồn tại thì 400).
- Lỗi: `{"error": {"code", "message", "details"}}`.

| Mã HTTP | `error.code` | Khi nào |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Sai kiểu, thiếu trường bắt buộc, trường lạ, giá trị ngoài danh sách, vi phạm quy tắc nghiệp vụ. **Không dùng 422.** |
| 401 | `UNAUTHORIZED` | Thiếu token, token sai hoặc hết hạn |
| 403 | `FORBIDDEN` | Token hợp lệ nhưng thiếu quyền |
| 404 | `NOT_FOUND` | Không có bản ghi, hoặc đường dẫn không tồn tại |
| 405 | `METHOD_NOT_ALLOWED` | Gọi PUT / PATCH / DELETE vào tài nguyên không cho phép (lịch sử bảo dưỡng, xóa thiết bị) |
| 409 | `CONFLICT`, `IMMUTABLE_RECORD` | Trùng mã, vi phạm ràng buộc, xóa bản ghi đang được dùng |
| 500 | `INTERNAL_ERROR` | Lỗi hệ thống |

---

## 4. Danh sách API

Cột "Quyền" là permission trong token (xem mục 5). Mọi bộ CRUD chuẩn gồm: `GET` danh sách, `GET /{id}`, `POST` (201), `PUT /{id}`, `PATCH /{id}` (cập nhật một phần), `DELETE /{id}`.

### 4.1 Loại thiết bị – `/equipment-types`

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/equipment-types` | Danh sách. Lọc: `category`, `code`. Tìm `q`: mã, tên | `equipment:read` |
| GET | `/equipment-types/{id}` | Chi tiết | `equipment:read` |
| POST | `/equipment-types` | Tạo | `equipment_type:write` |
| PUT, PATCH | `/equipment-types/{id}` | Sửa | `equipment_type:write` |
| DELETE | `/equipment-types/{id}` | Xóa (409 nếu còn thiết bị thuộc loại này) | `equipment_type:write` |

### 4.2 Thiết bị – `/equipment`

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/equipment` | Danh sách. Lọc: `facility_id`, `equipment_type_id`, `status`, `code`, `qr_code`, `next_maintenance_date_from`, `next_maintenance_date_to`. Tìm `q`: mã, tên, số seri, vị trí | `equipment:read` |
| GET | `/equipment/due-maintenance` | **Thiết bị quá hạn / sắp tới hạn bảo dưỡng.** Tham số: `days` (0–365, mặc định 30), `include_overdue` (mặc định true), `facility_id`, `status`, `page`, `limit`. Mỗi dòng có `days_left` (âm là đã quá hạn) và `state` (`OVERDUE` / `DUE_SOON`) | `equipment:read` |
| GET | `/equipment/{id}` | Chi tiết kèm loại thiết bị và các giấy kiểm định | `equipment:read` |
| POST | `/equipment` | Tạo (mặc định `ACTIVE`) | `equipment:write` |
| PUT, PATCH | `/equipment/{id}` | Sửa thông tin (không đổi được `code`, `facility_id`) | `equipment:write` |
| PATCH | `/equipment/{id}/status` | Chỉ đổi tình trạng: `ACTIVE`, `BROKEN`, `NEEDS_REPLACEMENT` (UC04.07) | `equipment:update_status` |
| DELETE | – | **Không có** (thiết bị có lịch sử bảo dưỡng không được xóa) | – |

### 4.3 Lịch sử bảo dưỡng – `/equipment-maintenances`

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/equipment-maintenances` | Danh sách. Lọc: `equipment_id`, `maintenance_type`, `result`, `maintenance_date_from`, `maintenance_date_to`. Mới nhất trước | `equipment:read` |
| GET | `/equipment-maintenances/{id}` | Chi tiết | `equipment:read` |
| POST | `/equipment-maintenances` | Ghi một lần bảo dưỡng **và tự cập nhật ngày bảo dưỡng kế tiếp** của thiết bị (mục 6.2) | `equipment:write` |
| PUT, PATCH, DELETE | – | **Không có** (trả 405). Lịch sử chỉ thêm, không sửa, không xóa | – |

### 4.4 Giấy kiểm định – `/equipment-certificates`

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/equipment-certificates` | Danh sách. Lọc: `equipment_id`, `certificate_no`, `expiry_date_from`, `expiry_date_to`. Tìm `q`: số giấy, cơ quan cấp | `equipment:read` |
| GET | `/equipment-certificates/{id}` | Chi tiết | `equipment:read` |
| POST, PUT, PATCH, DELETE | `/equipment-certificates[/{id}]` | Ghi (không đổi được `equipment_id`) | `equipment:write` |

### 4.5 Danh mục điều kiện an toàn – `/safety-conditions`

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/safety-conditions` | Danh sách. Lọc: `category`, `code`. Tìm `q`: mã, tên, mô tả | `safety:read` |
| GET | `/safety-conditions/{id}` | Chi tiết | `safety:read` |
| POST, PUT, PATCH | `/safety-conditions[/{id}]` | Ghi | `safety:write` |
| DELETE | `/safety-conditions/{id}` | Xóa (409 nếu đã dùng để đánh giá cơ sở) | `safety:write` |

### 4.6 Đánh giá điều kiện an toàn của cơ sở

CRUD thô – `/facility-safety-conditions` (một dòng cho mỗi cặp cơ sở + điều kiện):

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/facility-safety-conditions` | Danh sách. Lọc: `facility_id`, `safety_condition_id`, `compliance_status`, `assessed_by` | `safety:read` |
| GET | `/facility-safety-conditions/{id}` | Chi tiết | `safety:read` |
| POST, PUT, PATCH, DELETE | `/facility-safety-conditions[/{id}]` | Ghi (tạo trùng cặp thì 409) | `safety:write` |

Đánh giá theo cơ sở – `/safety-assessments` (nên dùng cho giao diện):

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/safety-assessments/{facility_id}` | **Bảng đánh giá của cơ sở:** mọi điều kiện kèm kết quả (chưa đánh giá là `NOT_ASSESSED`), số lượng đạt / không đạt / chưa đánh giá, và `overall_result`. Tham số `facility_type_id` để chỉ xét điều kiện áp dụng cho loại cơ sở đó | `safety:read` |
| PUT | `/safety-assessments/{facility_id}/conditions/{safety_condition_id}` | **Đánh giá `PASS` / `FAIL`** một điều kiện (tạo mới hoặc cập nhật). Body: `compliance_status`, `note`, `evidence_url`. Người đánh giá lấy từ token, thời điểm lấy theo giờ máy chủ | `safety:write` |

### 4.7 Nguồn nước chữa cháy – `/water-sources`

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| GET | `/water-sources` | Danh sách. Lọc: `facility_id`, `is_public`, `source_type`, `status` | `safety:read` |
| GET | `/water-sources/{id}` | Chi tiết | `safety:read` |
| POST, PUT, PATCH, DELETE | `/water-sources[/{id}]` | Ghi | `safety:write` |

### 4.8 Tác vụ định kỳ và hệ thống

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| POST | `/jobs/alerts/run` | Chạy ngay tác vụ cảnh báo (mục 7). `dry_run=true` (mặc định): chỉ liệt kê. `dry_run=false`: gửi tới `NOTIFICATION_URL` | `equipment:write` |
| GET | `/health` (ngoài `/api/v1`) | Kiểm tra service còn sống | không cần |

### 4.9 Thông báo email – `/notifications` (UC10.09)

| Method | Đường dẫn | Mô tả | Quyền |
|---|---|---|---|
| POST | `/notifications/email` | Gửi email tới 1–20 người nhận; mỗi người một dòng nhật ký. Trả 201 kèm trạng thái từng thư | `notification:send` |
| GET | `/notifications` | Nhật ký gửi. Lọc `status`, `purpose`, `recipient`, `source`, `reference`; tìm `q` (người nhận, tiêu đề) | `notification:read` |
| GET | `/notifications/{id}` | Chi tiết một dòng nhật ký (không trả nội dung thư) | `notification:read` |
| POST | `/notifications/{id}/retry` | Gửi lại tay một thư chưa gửi được (409 nếu đã gửi, chưa cấu hình SMTP hoặc nội dung đã bị xóa) | `notification:send` |
| POST | `/notifications/retry-due` | Gửi lại ngay các thư đã tới giờ hẹn | `notification:send` |

---

## 5. Phân quyền: ai được làm gì

Service chỉ kiểm tra **permission** trong claim `permissions` của token, không quan tâm tên vai trò. Việc vai trò nào có permission nào do `pccc-service-auth` quyết định.

### 5.1 Permission và việc được làm

| Permission | Cho phép |
|---|---|
| `equipment:read` | Xem loại thiết bị, thiết bị (kể cả `due-maintenance`), lịch sử bảo dưỡng, giấy kiểm định |
| `equipment:write` | Tạo và sửa thiết bị; **ghi bảo dưỡng**; ghi giấy kiểm định; chạy tay tác vụ cảnh báo |
| `equipment:update_status` | **Chỉ** đổi tình trạng thiết bị (`PATCH /equipment/{id}/status`) |
| `equipment_type:write` | Tạo, sửa, xóa loại thiết bị |
| `safety:read` | Xem danh mục điều kiện an toàn, kết quả đánh giá cơ sở, nguồn nước |
| `safety:write` | Ghi danh mục điều kiện, **đánh giá đạt / không đạt**, ghi nguồn nước |

### 5.2 Vai trò (tham khảo)

Chỉ hai vai trò sau có căn cứ trong code (chú thích trong router và test `test_inspector_chi_xem_va_doi_tinh_trang`). Các dòng còn lại là **đề xuất**, cần đối chiếu với dữ liệu khởi tạo của `pccc-service-auth`.

| Vai trò | `equipment:read` | `equipment:write` | `equipment:update_status` | `equipment_type:write` | `safety:read` | `safety:write` | Căn cứ |
|---|:-:|:-:|:-:|:-:|:-:|:-:|---|
| ADMIN | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | Chú thích trong code: chỉ ADMIN ghi loại thiết bị |
| INSPECTOR | ✓ | – | ✓ | – | – | – | Test: xem được, đổi được tình trạng, không sửa / tạo / ghi bảo dưỡng |
| Cán bộ quản lý thiết bị (đề xuất) | ✓ | ✓ | ✓ | – | – | – | Đề xuất |
| Cán bộ đánh giá an toàn (đề xuất) | ✓ | – | – | – | ✓ | ✓ | Đề xuất |

Lưu ý: theo test hiện có, INSPECTOR **không** có `safety:*` nên chưa đánh giá được điều kiện an toàn. Nếu nghiệp vụ muốn người kiểm tra tại cơ sở đánh giá luôn thì cần cấp `safety:read` và `safety:write` cho vai trò này ở `pccc-service-auth`.

---

## 6. Luồng xử lý

### 6.1 Một request bất kỳ

```mermaid
flowchart TD
    A["Request tới /api/v1/..."] --> B{"Có header Bearer token?"}
    B -- "Không" --> E1["401 UNAUTHORIZED"]
    B -- "Có" --> C{"Chữ ký đúng và chưa hết hạn?"}
    C -- "Không" --> E1
    C -- "Có" --> D{"permissions có quyền route yêu cầu?"}
    D -- "Không" --> E2["403 FORBIDDEN"]
    D -- "Có" --> F{"Body và tham số hợp lệ theo schema?"}
    F -- "Không" --> E3["400 VALIDATION_ERROR"]
    F -- "Có" --> G["Service kiểm tra khóa ngoại và quy tắc nghiệp vụ"]
    G -- "Sai quy tắc" --> E3
    G -- "Không tìm thấy" --> E4["404 NOT_FOUND"]
    G -- "Trùng hoặc vi phạm ràng buộc" --> E5["409 CONFLICT"]
    G -- "Hợp lệ" --> H["Ghi CSDL, trả data"]
```

### 6.2 Ghi bảo dưỡng và tự tính ngày bảo dưỡng kế tiếp

```mermaid
sequenceDiagram
    participant U as Người dùng (equipment:write)
    participant API as POST /equipment-maintenances
    participant DB as CSDL
    U->>API: equipment_id, maintenance_date, type, next_due_date (tùy chọn)
    API->>DB: Thiết bị có tồn tại không?
    API->>API: next_due_date không được trước maintenance_date
    alt Có next_due_date
        API->>DB: next_maintenance_date = next_due_date
    else Không có, loại thiết bị có chu kỳ
        API->>DB: next_maintenance_date = maintenance_date + maintenance_cycle_days
    else Không có cả hai
        API->>DB: Giữ nguyên next_maintenance_date
    end
    Note over API,DB: Ghi lịch sử và cập nhật thiết bị trong cùng một transaction
    API-->>U: 201, bản ghi bảo dưỡng
```

Thiết bị vừa được bảo dưỡng sẽ tự rời khỏi danh sách `due-maintenance`.

### 6.3 Đánh giá điều kiện an toàn của cơ sở

```mermaid
flowchart TD
    A["PUT /safety-assessments/{cơ sở}/conditions/{điều kiện}<br/>body: PASS hoặc FAIL"] --> B{"Điều kiện có trong danh mục?"}
    B -- "Không" --> E["404"]
    B -- "Có" --> C{"Cặp cơ sở + điều kiện đã có kết quả?"}
    C -- "Chưa" --> D1["Tạo bản ghi mới"]
    C -- "Rồi" --> D2["Cập nhật bản ghi cũ"]
    D1 --> F["Ghi người đánh giá từ token, thời điểm hiện tại, ghi chú, minh chứng"]
    D2 --> F
    F --> G["GET /safety-assessments/{cơ sở} tính lại kết luận chung"]
    G --> H{"Có điều kiện FAIL?"}
    H -- "Có" --> R1["overall_result = FAIL"]
    H -- "Không" --> I{"Tất cả điều kiện đều PASS?"}
    I -- "Có" --> R2["overall_result = PASS"]
    I -- "Không (còn chưa đánh giá)" --> R3["overall_result = INCOMPLETE"]
```

### 6.4 Tác vụ cảnh báo định kỳ

```mermaid
flowchart TD
    S["Kích hoạt: luồng nền, dòng lệnh cron, hoặc POST /jobs/alerts/run"] --> A["Đọc ngày hôm nay, số ngày cảnh báo, NOTIFICATION_URL"]
    A --> B["Tìm thiết bị ACTIVE có next_maintenance_date nhỏ hơn hoặc bằng hôm nay + N ngày"]
    A --> C["Tìm thiết bị ACTIVE có giấy kiểm định muộn nhất hết hạn nhỏ hơn hoặc bằng hôm nay + M ngày"]
    B --> D["Phân loại: OVERDUE hoặc DUE_SOON"]
    C --> E["Phân loại: EXPIRED hoặc EXPIRING"]
    D --> F["Gộp danh sách cảnh báo, ghi log từng dòng"]
    E --> F
    F --> G{"Chạy thử dry_run?"}
    G -- "Có" --> L["Ghi dòng tổng kết, delivery = DRY_RUN"]
    G -- "Không" --> H{"Có cảnh báo và có NOTIFICATION_URL?"}
    H -- "Không" --> L2["delivery = NOTHING_TO_SEND hoặc SKIPPED_NO_URL"]
    H -- "Có" --> I["POST JSON tới UC10"]
    I --> J{"Mã 2xx?"}
    J -- "Có" --> L3["delivery = SENT"]
    J -- "Không hoặc lỗi mạng" --> L4["Ghi log lỗi, delivery = FAILED, không dừng tác vụ"]
```

---

## 7. Tác vụ định kỳ chi tiết

**Quy tắc quét**

| Loại cảnh báo | Điều kiện | Mức |
|---|---|---|
| `MAINTENANCE_OVERDUE` | `next_maintenance_date` đã qua | HIGH |
| `MAINTENANCE_DUE_SOON` | còn từ 0 đến `ALERT_MAINTENANCE_DAYS` ngày (mặc định 30) | MEDIUM |
| `CERTIFICATE_EXPIRED` | giấy có hạn muộn nhất của thiết bị đã hết hạn | HIGH |
| `CERTIFICATE_EXPIRING` | còn từ 0 đến `ALERT_CERTIFICATE_DAYS` ngày (mặc định 60) | MEDIUM |

- Chỉ xét thiết bị `ACTIVE`.
- Mỗi thiết bị chỉ xét giấy kiểm định có **ngày hết hạn muộn nhất**: đã gia hạn (có giấy mới còn hạn) thì giấy cũ hết hạn không bị cảnh báo.
- Thiết bị chưa có ngày bảo dưỡng kế tiếp, hoặc chưa có giấy kiểm định nào, thì không bị cảnh báo.
- Tác vụ không lưu trạng thái "đã gửi": chạy lại thì thiết bị chưa xử lý được cảnh báo lại. Phù hợp chạy mỗi ngày một lần.

**Cách chạy**

| Cách | Lệnh | Ghi chú |
|---|---|---|
| Tự động trong service | đặt `ALERT_JOB_ENABLED=true` | Chạy ngay khi khởi động rồi lặp mỗi `ALERT_JOB_INTERVAL_HOURS` giờ (mặc định 24). Chỉ dùng khi chạy **một** worker |
| Dòng lệnh / cron | `python -m app.jobs.alerts [--dry-run] [--today YYYY-MM-DD]` | Tự đọc `.env`. Nên dùng khi triển khai nhiều worker |
| Gọi tay | `POST /api/v1/jobs/alerts/run?dry_run=true` | Cần `equipment:write` |

**Nội dung gửi tới UC10** (một request `POST`, `Content-Type: application/json`, có `Authorization: Bearer <NOTIFICATION_TOKEN>` nếu đặt token):

```json
{
  "source": "pccc-service-equipment",
  "generated_at": "2026-12-11T01:00:00+00:00",
  "alerts": [
    {
      "type": "MAINTENANCE_OVERDUE",
      "severity": "HIGH",
      "facility_id": 1,
      "equipment_id": 12,
      "equipment_code": "TB-012",
      "equipment_name": "Bình chữa cháy bột",
      "certificate_no": null,
      "due_date": "2026-12-08",
      "days_left": -3,
      "message": "Thiết bị TB-012 (Bình chữa cháy bột) đã quá hạn bảo dưỡng 3 ngày (hạn 2026-12-08)"
    }
  ]
}
```

**Định dạng log mỗi lần chạy** (ví dụ minh họa định dạng, không phải log chạy thật):

```text
2026-12-11 08:00:00,120 INFO pccc.alerts: [alerts] Bắt đầu: ngày=2026-12-11, cảnh báo bảo dưỡng trước 30 ngày, kiểm định trước 60 ngày
2026-12-11 08:00:00,150 INFO pccc.alerts: [alerts] MAINTENANCE_OVERDUE | TB-012 | Thiết bị TB-012 (Bình chữa cháy bột) đã quá hạn bảo dưỡng 3 ngày (hạn 2026-12-08)
2026-12-11 08:00:00,151 INFO pccc.alerts: [alerts] CERTIFICATE_EXPIRING | TB-020 | Giấy kiểm định GKD-9 của thiết bị TB-020 (Máy bơm) còn 25 ngày hết hạn (hạn 2027-01-05)
2026-12-11 08:00:00,160 INFO pccc.alerts: [alerts] Kết thúc: tổng=2 (bảo dưỡng quá hạn=1, bảo dưỡng sắp tới hạn=0, kiểm định hết hạn=0, kiểm định sắp hết hạn=1), gửi=SENT
```

---

## 8. Quy tắc nghiệp vụ chính

**Thiết bị**
- `code` và `qr_code` duy nhất (409 nếu trùng). `code` và `facility_id` không đổi được sau khi tạo.
- `install_date` không trước `manufacture_date`. Vĩ độ trong [-90, 90], kinh độ trong [-180, 180].
- Tình trạng chỉ gồm 3 giá trị; mặc định `ACTIVE`. Không có API xóa thiết bị.
- Loại thiết bị: `maintenance_cycle_days` phải lớn hơn 0; không xóa được loại đang có thiết bị.

**Bảo dưỡng và kiểm định**
- Lịch sử bảo dưỡng chỉ thêm mới; `cost` không âm; `next_due_date` không trước `maintenance_date`.
- Lỗi khi ghi bảo dưỡng thì ngày bảo dưỡng kế tiếp của thiết bị không bị đổi.
- Giấy kiểm định: `expiry_date` không trước `issued_date` (kiểm tra cả khi chỉ sửa một trong hai ngày); không đổi thiết bị của giấy.

**An toàn PCCC và nguồn nước**
- Mỗi cặp (cơ sở, điều kiện) chỉ có một kết quả đánh giá.
- Không xóa điều kiện đã dùng để đánh giá cơ sở.
- `applicable_facility_types` bỏ trống nghĩa là điều kiện áp dụng cho mọi loại cơ sở.
- Nguồn nước có `facility_id` trống là nguồn công cộng (`is_public=true`); phải nhập đủ cả vĩ độ và kinh độ hoặc bỏ trống cả hai.

---

## 9. Cấu hình, giả định và việc còn lại

**Biến môi trường chính** (đầy đủ trong `.env.example`)

| Biến | Ý nghĩa | Mặc định |
|---|---|---|
| `JWT_SECRET` | Phải trùng với `pccc-service-auth`, nếu không mọi request bị 401 | bắt buộc |
| `DATABASE_URL` hoặc `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` | Kết nối CSDL | – |
| `AUTO_CREATE_TABLES` | Tự tạo bảng khi khởi động (production đặt `false`) | `true` |
| `ALERT_JOB_ENABLED`, `ALERT_JOB_INTERVAL_HOURS` | Bật và chu kỳ chạy nền | `false`, `24` |
| `ALERT_MAINTENANCE_DAYS`, `ALERT_CERTIFICATE_DAYS` | Số ngày cảnh báo trước | `30`, `60` |
| `NOTIFICATION_URL`, `NOTIFICATION_TOKEN` | Nơi nhận cảnh báo (UC10) | trống = chỉ ghi log |
| `ALERT_EMAIL_TO` | Người nhận email tổng hợp cảnh báo (cách nhau bằng dấu phẩy) | trống = không gửi email |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_STARTTLS`, `SMTP_USE_SSL`, `SMTP_TIMEOUT` | Máy chủ SMTP (mục 10) | `SMTP_HOST` trống = chưa cấu hình |
| `NOTIFY_MAX_ATTEMPTS`, `NOTIFY_RETRY_BASE_MINUTES` | Số lần thử tối đa; phút chờ trước lần gửi lại đầu | `3`, `5` |
| `NOTIFY_RETRY_ENABLED`, `NOTIFY_RETRY_INTERVAL_SECONDS` | Bật luồng nền gửi lại và chu kỳ quét | `true`, `60` |

**Giả định cần xác nhận**
1. **Định dạng nhận cảnh báo của UC10** chưa có tài liệu; payload ở mục 7 là đề xuất. Cần người phụ trách UC10 xác nhận đường dẫn, xác thực và tên trường.
2. **Vai trò và permission** (mục 5.2): chỉ ADMIN và INSPECTOR có căn cứ; phần còn lại cần khớp với `pccc-service-auth`.
3. **Ngày "hôm nay"** lấy theo giờ của máy chủ. Container thường chạy giờ UTC nên khi triển khai nên đặt `TZ=Asia/Ho_Chi_Minh`.
4. **Chỉ cảnh báo thiết bị `ACTIVE`**: thiết bị hỏng hoặc cần thay thế đã có tình trạng riêng.
5. Service **không kiểm tra** `facility_id` và `assessed_by` có tồn tại ở service khác.

**Việc còn lại**
- Dữ liệu khởi tạo (`db/init/01_schema.sql`, `02_seed.sql`: 16 loại thiết bị, 10 điều kiện `DK01`–`DK10`) thuộc phần CSDL, chưa có; nhóm test `seed` đang chờ phần này.
- T6-18: lịch sử mỗi lần đổi tình trạng thiết bị (trước / sau, ai, khi nào) và xóa mềm thiết bị chưa làm.
- Chống gửi lặp cảnh báo (cần bảng lưu trạng thái đã gửi, thuộc phần CSDL) chưa làm. Email tổng hợp cũng gửi lại mỗi lần tác vụ chạy.
- Bảng `notification_logs` (mục 10) hiện do `AUTO_CREATE_TABLES=true` tự tạo; phần CSDL cần thêm vào `db/init/01_schema.sql` khi dùng migration.

---

## 10. Notification Service (UC10.09)

Gửi email qua SMTP, ghi lại trạng thái gửi và thử gửi lại khi lỗi. Dùng chung: nơi gọi chỉ cần truyền `purpose` (`ALERT` cảnh báo, `INSPECTION_SCHEDULE` lịch kiểm tra, `INSPECTION_MINUTES` biên bản, `PASSWORD_RESET` quên mật khẩu, `OTHER`), `source` (ai gọi) và `reference` (mã đối tượng liên quan).

**Bảng `notification_logs`** – mỗi dòng là một thư gửi tới một người nhận

| Cột | Ý nghĩa |
|---|---|
| `notification_id` | Khóa chính |
| `channel` | `EMAIL` |
| `purpose`, `source`, `reference` | Mục đích, nơi gọi, đối tượng liên quan |
| `recipient`, `subject`, `body` | Người nhận, tiêu đề, nội dung. Thư quên mật khẩu bị xóa `body` khi gửi xong hoặc khi lỗi hẳn |
| `status` | `PENDING` (chưa gửi hoặc đang chờ gửi lại), `SENT`, `FAILED` |
| `attempts`, `max_attempts` | Số lần đã thử và tối đa (`NOTIFY_MAX_ATTEMPTS`, mặc định 3) |
| `last_error` | Lý do lỗi gần nhất (không chứa mật khẩu SMTP) |
| `next_attempt_at` | Giờ hẹn gửi lại (UTC), chỉ có khi `PENDING` |
| `sent_at`, `created_at`, `updated_at` | Thời điểm |

**Luồng một thư**

```mermaid
flowchart TD
    A[POST /notifications/email] --> B[Ghi dòng PENDING]
    B --> C{Đã cấu hình SMTP_HOST?}
    C -- chưa --> F[FAILED, không tốn lượt thử]
    C -- rồi --> D[Thử gửi, attempts + 1]
    D -- thành công --> S[SENT]
    D -- lỗi vĩnh viễn --> F2[FAILED]
    D -- lỗi tạm --> E{attempts < max?}
    E -- còn --> P[PENDING, hẹn next_attempt_at]
    E -- hết --> F2
    P -. tới giờ: luồng nền hoặc /retry-due .-> D
```

**Phân loại lỗi SMTP**
- *Vĩnh viễn* (không thử lại): địa chỉ nhận bị từ chối (5xx), sai tài khoản SMTP (535), máy chủ không hỗ trợ STARTTLS, mã 5xx khác, tiêu đề hoặc địa chỉ có xuống dòng.
- *Tạm* (thử lại): không kết nối được, hết giờ, mất kết nối, mã 4xx.
- Chờ giữa các lần thử tăng gấp đôi: 5, 10, 20 phút... (`NOTIFY_RETRY_BASE_MINUTES`), tối đa 24 giờ.

**Gửi lại**: luồng nền (`app/jobs/notification_retry.py`) quét mỗi `NOTIFY_RETRY_INTERVAL_SECONDS` giây. Nếu chạy nhiều worker uvicorn thì tắt (`NOTIFY_RETRY_ENABLED=false`) và gọi `POST /notifications/retry-due` từ cron, nếu không thư có thể bị gửi trùng.

**Tích hợp cảnh báo**: khi đặt `ALERT_EMAIL_TO`, mỗi lần tác vụ cảnh báo chạy thật (`dry_run=false`) có cảnh báo thì gửi một email tổng hợp tới các địa chỉ đó (`purpose=ALERT`, `reference=alerts-<ngày>`). Kết quả nằm ở trường `email` của kết quả tác vụ: `SENT`, `PENDING` hoặc `FAILED`.

**Thử gửi thư ở máy dev**: chạy Mailpit (`docker run -p 1025:1025 -p 8025:8025 axllent/mailpit`), đặt `SMTP_HOST=localhost`, `SMTP_PORT=1025`, `SMTP_STARTTLS=false`, mở `http://localhost:8025` xem thư. Gmail: `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`, tài khoản và "mật khẩu ứng dụng".

**Giả định cần xác nhận**: tên permission `notification:send` và `notification:read` chưa có trong `pccc-service-auth`; cần thêm vào danh mục quyền và gán cho vai trò hoặc tài khoản dịch vụ của các service gọi tới. Các service khác gọi qua gateway tới `POST /api/v1/notifications/email` (cần gateway định tuyến `/api/v1/notifications` về service này).

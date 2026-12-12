# Thiết kế phần Cơ sở và Hồ sơ PCCC (pccc-service-facility)

## 1. Tổng quan

Phần này mở rộng pccc-service-facility (UC02, UC03) để đại diện cơ sở tự lập hồ sơ PCCC điện tử: thêm tài liệu, lưu mọi phiên bản, tải file PDF hoặc ảnh lên và tải về. Dữ liệu xóa nhầm khôi phục được, mọi thay đổi có nhật ký, và đại diện cơ sở chỉ nhìn thấy cơ sở của mình.

Các quyết định thiết kế chính:

- **Phiên bản tài liệu:** mỗi lần tải file là một phiên bản mới (1, 2, 3…), bản cũ giữ nguyên để tra cứu và tải về. Không ghi đè.
- **Lưu file:** file nằm trên ổ đĩa của service (thư mục `UPLOAD_DIR`), CSDL chỉ giữ khóa lưu trữ do server sinh. Chỉ nhận PDF, PNG, JPEG, tối đa 20 MB, kiểm tra cả đuôi file và nội dung (chữ ký đầu file), không tin Content-Type do client gửi.
- **Xóa mềm:** cơ sở, hồ sơ và tài liệu chỉ đánh dấu `deleted_at`, không xóa khỏi CSDL. Bản ghi con tự ẩn theo bản ghi cha và hiện lại khi khôi phục cha.
- **Nhật ký thay đổi:** mỗi lần tạo, sửa, xóa, khôi phục, tải file đều ghi một dòng vào `audit_logs` trong cùng giao dịch với thay đổi, nên không bao giờ có thay đổi mà thiếu nhật ký.
- **Phạm vi dữ liệu:** vai trò đại diện cơ sở chỉ thấy cơ sở có tên mình trong bảng chủ sở hữu (`facility_owners.owner_user_id` bằng `sub` của token). Mọi truy vấn đều lọc theo phạm vi này ở tầng service, không chỉ ở giao diện.

## 2. Phân quyền

Service không gọi pccc-service-auth ở mỗi request mà chỉ kiểm tra chữ ký token (HS256, chung `JWT_SECRET`). Ba claim được dùng: `sub` (id người dùng), `roles` và `permissions`. Một request phải qua hai lớp: quyền (có `permissions` tương ứng không, nếu thiếu trả 403) rồi phạm vi dữ liệu (được thấy bản ghi nào, bản ghi ngoài phạm vi trả 404 như không tồn tại).

### Chín quyền

| Quyền | Cho phép |
|---|---|
| `facility:read` | Xem cơ sở, loại hình, tổ chức, chủ sở hữu, người liên hệ |
| `facility:write` | Tạo và sửa các dữ liệu trên |
| `facility:delete` | Xóa cơ sở (xóa mềm); xóa cứng loại hình, tổ chức, chủ sở hữu, người liên hệ |
| `facility:restore` | Khôi phục cơ sở; xem thùng rác cơ sở |
| `dossier:read` | Xem hồ sơ PCCC, tài liệu, phiên bản, phương án chữa cháy; tải file về |
| `dossier:write` | Tạo và sửa các dữ liệu trên; tải file lên |
| `dossier:delete` | Xóa hồ sơ, tài liệu (xóa mềm); xóa cứng phiên bản, phương án, loại tài liệu |
| `dossier:restore` | Khôi phục hồ sơ, tài liệu; xem thùng rác của chúng |
| `audit:read` | Xem nhật ký thay đổi và lịch sử của một cơ sở |

### Vai trò và quyền

Ba vai trò theo tác nhân của UC02. Tên vai trò và danh sách quyền trong token do pccc-service-auth cấp nên cần xác nhận với nhóm auth; service chỉ đọc claim, không cố định vai trò (trừ vai trò bị giới hạn phạm vi, xem dưới).

| Quyền | Quản lý (MANAGER) | Cán bộ kiểm tra (INSPECTOR) | Đại diện cơ sở (REPRESENTATIVE) |
|---|---|---|---|
| `facility:read` | Có | Có | Có |
| `facility:write` | Có | Không | Không |
| `facility:delete`, `facility:restore` | Có | Không | Không |
| `dossier:read` | Có | Có | Có |
| `dossier:write` | Có | Không | Có |
| `dossier:delete`, `dossier:restore` | Có | Không | Không |
| `audit:read` | Có | Có | Có |
| Phạm vi dữ liệu | Tất cả | Tất cả | Chỉ cơ sở của mình |

### Phạm vi dữ liệu của đại diện cơ sở

- Người dùng bị giới hạn khi mọi vai trò của họ đều nằm trong `OWNER_ROLES` (mặc định `REPRESENTATIVE`). Có thêm một vai trò khác như MANAGER thì không bị giới hạn.
- Cơ sở của họ là cơ sở có dòng trong `facility_owners` với `owner_user_id` bằng `sub` của token, và còn hiệu lực hôm nay (`from_date` chưa tới hoặc để trống, `to_date` chưa qua hoặc để trống).
- Giới hạn áp dụng cho cơ sở, chủ sở hữu, người liên hệ, hồ sơ, tài liệu, phiên bản, phương án chữa cháy, nhật ký. Tổ chức chỉ hiện khi có liên kết với cơ sở của họ.
- Khi tạo hay sửa bản ghi con (hồ sơ, tài liệu, phiên bản, phương án), bản ghi cha phải nằm trong phạm vi. Nếu không, lỗi giống như bản ghi cha không tồn tại, để không lộ cơ sở của người khác có tồn tại hay không.
- Cơ sở đã xóa mềm biến mất khỏi mọi truy vấn của đại diện, kể cả lịch sử.

## 3. Danh sách API

Tiền tố `/api/v1`, mọi API cần header `Authorization: Bearer <token>`. Swagger ở `/docs`. Kiểm tra sống: `GET /health` (không cần token).

**Quy ước chung.** Thành công trả `{"data": ...}`; danh sách trả thêm `meta` (page, limit, total, total_pages) và nhận `page`, `limit` (tối đa 100), `q` (tìm gần đúng), `sort` (vd `-created_at,code`). Lỗi trả `{"error": {"code", "message", "details"}}`:

| Mã | Khi nào |
|---|---|
| 400 `VALIDATION_ERROR` | Dữ liệu sai, trường lạ, file sai loại hoặc rỗng |
| 401 `UNAUTHORIZED` | Thiếu, sai hoặc hết hạn token |
| 403 `FORBIDDEN` | Thiếu quyền |
| 404 `NOT_FOUND` | Không có, đã xóa mềm, hoặc ngoài phạm vi của người gọi |
| 409 `CONFLICT` | Trùng mã, hoặc đang được dùng nên không xóa được |
| 413 `FILE_TOO_LARGE` | File vượt `MAX_UPLOAD_MB` |

### Cơ sở

| Đường dẫn | Method | Quyền | Mô tả |
|---|---|---|---|
| `/facilities` | GET | `facility:read` | Danh sách, lọc theo loại hình, đơn vị quản lý, mức nguy cơ, địa bàn, trạng thái. `?only_deleted=true` xem thùng rác (cần `facility:restore`) |
| `/facilities` | POST | `facility:write` | Tạo cơ sở; không gửi `risk_level` thì lấy mức mặc định của loại hình |
| `/facilities/{id}` | GET | `facility:read` | Chi tiết kèm loại hình, chủ sở hữu, người liên hệ, hồ sơ, phương án chữa cháy |
| `/facilities/{id}` | PUT, PATCH | `facility:write` | Sửa (ghi nhật ký các trường đổi) |
| `/facilities/{id}` | DELETE | `facility:delete` | Xóa mềm |
| `/facilities/{id}/restore` | POST | `facility:restore` | Khôi phục từ thùng rác |
| `/facilities/{id}/history` | GET | `audit:read` | Lịch sử thay đổi của cơ sở và mọi thứ thuộc cơ sở; lọc `entity_type`, `action`, `actor_id` |
| `/facility-types`, `/organizations` | GET, POST, GET `/{id}`, PUT, PATCH, DELETE | `facility:read`, `write`, `delete` | Danh mục loại hình và tổ chức. Xóa là xóa cứng, bị chặn (409) khi đang được dùng |
| `/facility-owners`, `/facility-contacts` | GET, POST, GET `/{id}`, PUT, PATCH, DELETE | `facility:read`, `write`, `delete` | Chủ sở hữu và người liên hệ. Mỗi cơ sở tối đa một đầu mối chính |

### Hồ sơ PCCC và tài liệu

| Đường dẫn | Method | Quyền | Mô tả |
|---|---|---|---|
| `/dossiers` | GET | `dossier:read` | Danh sách hồ sơ, lọc theo cơ sở, trạng thái; `?only_deleted=true` cần `dossier:restore` |
| `/dossiers`, `/dossiers/{id}` | POST, GET, PUT, PATCH | `dossier:write` (GET: `dossier:read`) | Tạo, xem (kèm tài liệu), sửa hồ sơ |
| `/dossiers/{id}` | DELETE | `dossier:delete` | Xóa mềm; 409 nếu có tài liệu đang gắn vào phương án chữa cháy |
| `/dossiers/{id}/restore` | POST | `dossier:restore` | Khôi phục (cơ sở cha phải còn hiện) |
| `/documents` | GET | `dossier:read` | Danh sách tài liệu, lọc theo hồ sơ, loại, trạng thái, hạn (`expiry_date_from`, `expiry_date_to`); `?only_deleted=true` cần `dossier:restore` |
| `/documents`, `/documents/{id}` | POST, GET, PUT, PATCH | `dossier:write` (GET: `dossier:read`) | Tạo, xem (kèm các phiên bản), sửa thông tin tài liệu. Thông tin file không sửa trực tiếp được |
| `/documents/{id}` | DELETE | `dossier:delete` | Xóa mềm; 409 nếu đang gắn vào phương án chữa cháy |
| `/documents/{id}/restore` | POST | `dossier:restore` | Khôi phục (hồ sơ cha phải còn hiện) |
| `/documents/{id}/files` | POST | `dossier:write` | Tải file lên (multipart: `file`, `change_note`), PDF, PNG, JPG. Tạo phiên bản mới, giữ bản cũ |
| `/documents/{id}/file` | GET | `dossier:read` | Tải file của phiên bản hiện tại |
| `/documents/{id}/versions/{n}/file` | GET | `dossier:read` | Tải file của phiên bản số n |
| `/documents/{id}/versions` | POST | `dossier:write` | Ghi phiên bản mới từ liên kết file ngoài (`file_url`), không lưu file |
| `/document-versions` | GET, POST, GET `/{id}`, PATCH | `dossier:read`, `write` | Lịch sử phiên bản; sau khi tạo chỉ sửa được `change_note` |
| `/document-versions/{id}` | DELETE | `dossier:delete` | Xóa cứng; 409 nếu là phiên bản hiện tại. Không xóa file trên đĩa |
| `/document-types`, `/fire-fighting-plans` | GET, POST, GET `/{id}`, PUT, PATCH, DELETE | `dossier:read`, `write`, `delete` | Loại tài liệu và phương án chữa cháy. Phương án chỉ gắn tài liệu thuộc hồ sơ của chính cơ sở đó |

### Nhật ký

| Đường dẫn | Method | Quyền | Mô tả |
|---|---|---|---|
| `/audit-logs` | GET | `audit:read` | Nhật ký, lọc `entity_type`, `entity_id`, `facility_id`, `actor_id`, `action`, `created_at_from`, `created_at_to`. Chỉ đọc: không có POST, PUT, DELETE |
| `/audit-logs/{id}` | GET | `audit:read` | Một dòng nhật ký |

## 4. Sơ đồ luồng xử lý

### 4.1. Tải file lên và tạo phiên bản

```mermaid
flowchart TD
    A["1. Nhận file<br/>multipart, cần quyền dossier:write"] --> B["2. Tìm tài liệu trong phạm vi người gọi<br/>chưa xóa mềm, cơ sở cha còn hiện, đúng chủ cơ sở"]
    B -- "không thấy" --> E1["404 NOT_FOUND"]
    B --> C["3. Kiểm tra file<br/>đuôi PDF/PNG/JPG, chữ ký đầu file khớp, không quá lớn"]
    C -- "sai loại, rỗng" --> E2["400 VALIDATION_ERROR"]
    C -- "quá lớn" --> E3["413 FILE_TOO_LARGE"]
    C --> D["4. Lưu file vào kho<br/>tên do server sinh, không dùng tên người gửi"]
    D --> F["5. Ghi CSDL trong một giao dịch<br/>phiên bản n+1, cập nhật tài liệu, nhật ký UPLOAD"]
    F -- "lỗi CSDL" --> E4["Xóa file vừa lưu, không để file mồ côi"]
    F --> G["6. Trả tài liệu kèm các phiên bản<br/>bản cũ vẫn tải về được theo số phiên bản"]
```

File được lưu trước, rồi CSDL ghi phiên bản, cập nhật tài liệu và nhật ký trong một giao dịch. Nếu bước ghi CSDL lỗi thì file vừa lưu bị xóa, nên không có file mồ côi. Tải file mới không bao giờ ghi đè file cũ.

### 4.2. Xóa mềm và khôi phục

```mermaid
flowchart LR
    CS["Cơ sở<br/>xóa mềm riêng"] --> HS["Hồ sơ PCCC<br/>xóa mềm riêng"] --> TL["Tài liệu<br/>xóa mềm riêng"] --> PB["Phiên bản<br/>ẩn theo tài liệu"]
```

Cha bị xóa mềm thì mọi con tự ẩn, không đánh dấu từng dòng; khôi phục cha thì con hiện lại.

```mermaid
stateDiagram-v2
    direction LR
    [*] --> Hien
    Hien: Hiện (deleted_at để trống)
    Trash: Thùng rác (deleted_at, deleted_by đã ghi)
    Hien --> Trash: DELETE, cần quyền delete
    Trash --> Hien: POST restore, cần quyền restore
```

- Mỗi lần xóa hoặc khôi phục ghi một dòng nhật ký DELETE hoặc RESTORE.
- Xóa cứng chỉ dành cho dữ liệu phụ: người liên hệ, chủ sở hữu, phiên bản, phương án, danh mục.
- Khôi phục tài liệu khi hồ sơ cha còn trong thùng rác trả 404: phải khôi phục cha trước.
- Mã cơ sở và số hồ sơ vẫn bị giữ khi đã xóa mềm, nên tạo mới trùng mã trả 409.

### 4.3. Đường đi của một request

```mermaid
flowchart TD
    R1["1. Kiểm tra token<br/>chữ ký HS256 đúng với JWT_SECRET, chưa hết hạn"] -- "sai" --> X1["401 UNAUTHORIZED"]
    R1 --> R2["2. Kiểm tra quyền của route<br/>claim permissions có quyền tương ứng"]
    R2 -- "thiếu" --> X2["403 FORBIDDEN"]
    R2 --> R3["3. Lọc theo phạm vi dữ liệu<br/>ẩn bản ghi xóa mềm; đại diện chỉ thấy cơ sở của mình"]
    R3 -- "không thấy" --> X3["404 NOT_FOUND"]
    R3 --> R4["4. Thực hiện và ghi nhật ký<br/>thay đổi và audit_logs trong cùng một giao dịch"]
    R4 -- "trùng, đang được dùng" --> X4["409 CONFLICT"]
    R4 --> R5["5. Trả kết quả<br/>200 hoặc 201 kèm dữ liệu"]
```

Bước 3 dùng chung cho đọc và ghi. Khi tạo hoặc sửa bản ghi con, bản ghi cha cũng phải nằm trong phạm vi, nếu không lỗi trả về giống như cha không tồn tại.

## 5. Dữ liệu

### Cột và bảng mới

| Bảng | Thay đổi | Ý nghĩa |
|---|---|---|
| `facilities`, `fire_safety_dossiers`, `documents` | Thêm `deleted_at` (có chỉ mục), `deleted_by` | Xóa mềm: có giá trị là đang trong thùng rác, `deleted_by` là id người xóa |
| `document_versions` | Thêm `file_name`, `file_size`, `mime_type`, `storage_key` | Thông tin file của từng phiên bản. `storage_key` là khóa file trong kho, chỉ dùng nội bộ, không trả ra API |
| `audit_logs` (bảng mới) | `audit_log_id`, `entity_type`, `entity_id`, `facility_id`, `action`, `actor_id`, `changes` (JSON), `created_at` | Nhật ký thay đổi, chỉ thêm, không sửa hay xóa |

`action` nhận CREATE, UPDATE, DELETE, RESTORE, UPLOAD. `entity_type` là facility, facility_owner, facility_contact, fire_fighting_plan, dossier, document hoặc document_version. Danh mục (loại hình, tổ chức, loại tài liệu) chưa ghi nhật ký.

`changes` chứa: với UPDATE là `{"trường": [giá trị cũ, giá trị mới]}` chỉ cho trường thật sự đổi (sửa mà không đổi gì thì không ghi dòng nào); với CREATE là các trường đã lưu; với xóa cứng là ảnh chụp bản ghi trước khi xóa; với UPLOAD là số phiên bản, tên và cỡ file.

### Quy tắc nghiệp vụ

- **Phiên bản:** số phiên bản bắt đầu từ 1, mỗi lần tải file tăng 1. `documents.version` và thông tin file hiện tại luôn là của phiên bản mới nhất; không sửa trực tiếp được.
- **File:** chỉ PDF, PNG, JPG (JPEG), tối đa `MAX_UPLOAD_MB` (mặc định 20). Loại file xác định bằng đuôi và chữ ký đầu file, không theo Content-Type. Tên file người gửi chỉ để hiển thị, tên trên đĩa do server sinh.
- **Xóa mềm:** hồ sơ, tài liệu đang gắn vào phương án chữa cháy không xóa được (409). Mã cơ sở và số hồ sơ vẫn bị giữ khi bản ghi nằm trong thùng rác, nên tạo mới trùng mã trả 409; khôi phục bản ghi cũ thay vì tạo lại.
- **Bản ghi con:** tạo hay sửa chỉ được khi bản ghi cha còn hiện và nằm trong phạm vi của người gọi.
- **Xóa cứng:** vẫn dùng cho người liên hệ, chủ sở hữu, phiên bản, phương án, danh mục. Nhật ký giữ lại ảnh chụp bản ghi. Xóa phiên bản không xóa file trên đĩa, để giữ chứng cứ.
- **Nhật ký** ghi cùng giao dịch với thay đổi, nên thay đổi bị hủy thì dòng nhật ký cũng không có.

## 6. Lưu ý triển khai và việc còn lại

### Khi triển khai

- **Cột mới:** `AUTO_CREATE_TABLES` chỉ tạo bảng chưa có, không thêm cột vào bảng đã có. Máy dev xóa file CSDL cũ (vd `pccc_facility.db`) rồi chạy lại; môi trường thật cần migration (chưa có, thư mục `db/init` còn trống).
- **Thư viện:** thêm `python-multipart` (đã có trong `requirements.txt`), thiếu thì service không khởi động.
- **Kho file:** đặt `UPLOAD_DIR` và gắn volume vào đó trong `docker-compose.yml`, nếu không file mất khi container chạy lại. Sao lưu thư mục này cùng CSDL.
- **Biến môi trường mới:** `OWNER_ROLES`, `UPLOAD_DIR`, `MAX_UPLOAD_MB` (xem `.env.example`).

### Cần xác nhận với nhóm auth

- Tên claim (`roles`, `permissions`, `sub`) và tên vai trò đại diện cơ sở (đang giả định `REPRESENTATIVE`).
- Chín quyền mới có được cấp đúng cho ba vai trò theo bảng ở mục Phân quyền không.
- Đại diện cơ sở có được xóa hồ sơ và tài liệu của mình không. Hiện chưa cho (cần `dossier:delete`).

### Hạn chế đã biết

- Phạm vi dữ liệu chỉ nhận chủ là cá nhân (`owner_user_id`). Cơ sở thuộc về tổ chức (`organization_id`) chưa gắn được với người dùng, nên đại diện của tổ chức đó chưa thấy cơ sở.
- Chưa quét virus file; file đọc vào bộ nhớ trước khi lưu (tối đa `MAX_UPLOAD_MB`).
- Lượt tải file về chưa ghi nhật ký.

### Kiểm thử

Có thêm 39 test mới trong `tests/test_records.py` (xóa mềm, nhật ký, phạm vi chủ cơ sở, tải file, bảng quyền), cùng 50 test cũ. Cần chạy `pytest` trên máy và sửa nếu có test đỏ.
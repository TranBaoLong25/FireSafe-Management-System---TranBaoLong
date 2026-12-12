# Đặc tả nghiệp vụ – Tự kiểm tra và Kiểm tra của Công an (UC05, UC06)

Task **T?-??** · Người làm: [điền tên] · Checklist 1.1: **#63**
Đọc kèm: `docs/inspection.md` (bảng dữ liệu, API). Phần **[Lệch]** là chỗ code bản 1.1 khác đặc tả Confluence hoặc chưa làm, cần chốt với Mentor. Các điều khoản có chữ **(xác nhận)** là giả định cần Mentor xác nhận.

## Vai trò

| Vai trò | Ý nghĩa trong phân hệ kiểm tra |
|---|---|
| ADMIN | Quản trị mẫu checklist, xem tất cả |
| MANAGER | Lãnh đạo đơn vị: duyệt kế hoạch kiểm tra, hủy cuộc kiểm tra, lập báo cáo |
| INSPECTOR | Cán bộ kiểm tra: lập kế hoạch, đi kiểm tra, ghi kết quả, lập biên bản, tiếp nhận phiếu tự kiểm tra |
| FACILITY_OWNER | Chủ cơ sở / người phụ trách PCCC: lập và gửi phiếu tự kiểm tra, xem biên bản của cơ sở mình |
| VIEWER | Chỉ xem |

Quyền liên quan: `checklist:read/write`, `self_inspection:read/write`, `inspection:read/write`, `finding:read/write`, `inspection:approve`. Chủ cơ sở bị giới hạn theo cơ sở trong `scopes` của JWT.

## UC05.01 – Quản lý mẫu kiểm tra (checklist)

- Admin hoặc cán bộ có quyền tạo mẫu theo loại: **TỰ_KIỂM_TRA** hoặc **CÔNG_AN_KIỂM_TRA**, gắn với loại hình cơ sở.
- Mỗi mẫu gồm nhiều hạng mục: thứ tự, nội dung, nhóm, căn cứ pháp lý, có phải hạng mục **trọng yếu** hay không, kiểu trả lời (Đạt/Không đạt, số, văn bản).
- Mẫu có **phiên bản**; mẫu đang dùng (`is_active`) mới được chọn khi tạo phiếu.
- Mẫu đã có phiếu hoặc cuộc kiểm tra sử dụng thì chỉ **ngừng sử dụng** hoặc tạo phiên bản mới, không xóa; phiếu cũ giữ nguyên phiên bản mẫu lúc tạo.

**[Lệch]** Chưa rõ bài mẫu quản lý phiên bản mẫu thế nào; cần chốt (câu hỏi 9).

## UC05.02 – Cơ sở tự kiểm tra theo phiếu

1. Chủ cơ sở chọn cơ sở của mình, chọn mẫu `TỰ_KIỂM_TRA` phù hợp loại hình, chọn kỳ kiểm tra (tháng / quý / năm) và ngày kiểm tra.
2. Hệ thống tạo phiếu **NHÁP** và sinh sẵn các dòng kết quả từ hạng mục của mẫu.
3. Người kiểm tra ghi từng hạng mục: **ĐẠT / KHÔNG_ĐẠT / KHÔNG_ÁP_DỤNG**, mô tả phát hiện, kiến nghị, đính kèm ảnh hoặc tài liệu minh chứng (upload qua `/files`, tối đa 20 MB mỗi file).
4. Kết quả tổng thể: **ĐẠT / KHÔNG_ĐẠT / ĐẠT_CÓ_ĐIỀU_KIỆN**. Có hạng mục trọng yếu KHÔNG_ĐẠT thì không được kết luận ĐẠT **(xác nhận)**.
5. Phiếu NHÁP được sửa, xóa mềm và khôi phục.
6. Chủ cơ sở bấm **Gửi**: kiểm tra đủ hạng mục bắt buộc, chuyển **NHÁP → ĐÃ_GỬI**, ghi `submitted_at`; sau khi gửi không được sửa kết quả.
7. Cán bộ Công an **tiếp nhận**: **ĐÃ_GỬI → ĐÃ_TIẾP_NHẬN**.
8. Hạng mục KHÔNG_ĐẠT được chuyển sang `pccc-service-incident-gis` để tạo tồn tại / kiến nghị (UC07) và sinh thông báo cho cán bộ phụ trách địa bàn.
9. Tới kỳ kiểm tra mà chưa gửi phiếu → tác vụ định kỳ sinh cảnh báo cho chủ cơ sở theo `alert_rules`.

Ràng buộc: chủ cơ sở chỉ thấy và thao tác phiếu của cơ sở mình; cơ sở khác trả 404/403. Thiếu trường bắt buộc trả `400 VALIDATION_ERROR` kèm chi tiết từng trường. Chuyển trạng thái sai thứ tự trả `409`.

**[Lệch]** Bước nộp và tiếp nhận chưa ghi nhật ký (audit log). Bước 8 và 9 cần xác nhận cách gọi sang `incident-gis` (đồng bộ hay bất đồng bộ).

## UC06.01 – Lập kế hoạch kiểm tra

1. Cán bộ tạo kế hoạch cho đơn vị mình theo **năm / quý**, trạng thái **NHÁP**.
2. Thêm các cơ sở vào kế hoạch kèm **ngày dự kiến**. Gợi ý ưu tiên theo mức nguy hiểm cháy nổ, hồ sơ hết hạn, vi phạm tồn đọng, kết quả tự kiểm tra gần nhất **(xác nhận)**.
3. Lãnh đạo **duyệt**: NHÁP → ĐÃ_DUYỆT, ghi người duyệt và thời điểm; sau khi duyệt không sửa danh sách cơ sở nếu chưa có quy định điều chỉnh **(xác nhận)**.
4. Bắt đầu thực hiện: ĐÃ_DUYỆT → ĐANG_THỰC_HIỆN; khi mọi dòng đã kiểm tra hoặc hủy: → HOÀN_THÀNH.
5. Trạng thái dòng cơ sở: CHƯA_THỰC_HIỆN → ĐÃ_PHÂN_CÔNG → ĐÃ_KIỂM_TRA, hoặc HỦY.
6. Sắp tới ngày dự kiến → tác vụ định kỳ gửi thông báo cho cán bộ phụ trách và chủ cơ sở.

## UC06.02 – Thực hiện cuộc kiểm tra

1. Từ dòng kế hoạch, tạo **cuộc kiểm tra** với số và ngày quyết định kiểm tra; loại: ĐỊNH_KỲ, ĐỘT_XUẤT, THEO_KẾ_HOẠCH, SAU_SỰ_CỐ. Kiểm tra đột xuất hoặc sau sự cố có thể không thuộc kế hoạch nào (`plan_id` rỗng).
2. Phân công **đoàn kiểm tra**: trưởng đoàn, thành viên, thư ký. Một cuộc kiểm tra có đúng một trưởng đoàn.
3. Trưởng đoàn **bắt đầu**: LẬP_KẾ_HOẠCH → ĐANG_KIỂM_TRA, ghi `start_time`.
4. Đoàn ghi kết quả từng hạng mục theo mẫu `CÔNG_AN_KIỂM_TRA`, kèm phát hiện, kiến nghị, minh chứng. Dữ liệu cơ sở (hồ sơ, thiết bị, điều kiện an toàn) được tra cứu từ các service khác theo ID.
5. Kết thúc: ghi `end_time` (không sớm hơn `start_time`) và kết luận chung; ĐANG_KIỂM_TRA → HOÀN_THÀNH; dòng kế hoạch → ĐÃ_KIỂM_TRA.
6. Hủy cuộc kiểm tra chỉ do lãnh đạo, bắt buộc ghi lý do; dòng kế hoạch trở lại CHƯA_THỰC_HIỆN hoặc HỦY.
7. Hạng mục KHÔNG_ĐẠT chuyển sang UC07 để tạo vi phạm, đặt hạn khắc phục.

**[Lệch]** Cần chốt: một cuộc kiểm tra một cơ sở hay nhiều cơ sở, và có cho nhiều cuộc kiểm tra mở trên cùng một cơ sở không.

## UC06.03 – Lập biên bản kiểm tra

1. Sau khi cuộc kiểm tra HOÀN_THÀNH, hệ thống sinh biên bản **NHÁP** từ kết quả: số biên bản (duy nhất), ngày lập, nội dung, kết luận, đại diện cơ sở.
2. Trưởng đoàn và đại diện cơ sở ký; tải lên file biên bản đã ký; trạng thái **NHÁP → ĐÃ_KÝ**.
3. Gửi biên bản cho cơ sở: **ĐÃ_KÝ → ĐÃ_GỬI**; chủ cơ sở xem được biên bản của cơ sở mình.
4. Biên bản đã ký không được sửa nội dung; cần chỉnh sửa thì lập biên bản bổ sung **(xác nhận)**.
5. Cơ sở từ chối ký: ghi nhận lý do trong biên bản và vẫn gửi **(xác nhận)**.

**[Lệch]** Chưa có xuất PDF biên bản theo mẫu (checklist #25 chỉ có CSV); bước ký và gửi chưa ghi audit log.

## UC06.04 – Theo dõi và tra cứu

- Tra cứu phiếu, kế hoạch, cuộc kiểm tra, biên bản: phân trang, tìm gần đúng, lọc theo cơ sở / trạng thái / khoảng ngày, sắp xếp, xuất CSV.
- Xem lịch sử thay đổi của từng bản ghi (`/:id/history`).
- Cán bộ chỉ thấy dữ liệu trong phạm vi đơn vị / địa bàn được giao; chủ cơ sở chỉ thấy cơ sở mình.

## Quy tắc chung

- Mọi bảng dùng xóa mềm (`deleted_at`); xóa nhầm khôi phục bằng `POST /:id/restore`.
- Mọi thêm, sửa, xóa ghi `audit_logs`; các bước duyệt, nộp, ký cần ghi thêm.
- Chỉ lưu ID khi tham chiếu `facility`, `auth`, `incident-gis`; không khóa ngoại vật lý giữa các service.
- Trạng thái chỉ đi tiến theo luồng đã định; đi sai trả `409`.

## Câu hỏi cho Mentor

1. Tôi có được xem mã nguồn / Swagger / thư mục `db/` đầy đủ của phần kiểm tra trong bài mẫu để đối chiếu tên bảng và API không?
2. Phần kiểm tra trong bài mẫu gồm những bảng nào, có ERD chính thức không? Có được điều chỉnh thiết kế (vd bảng cha `inspections`) hay phải bám sát?
3. Cuộc kiểm tra và phiếu tự kiểm tra dùng **chung bảng cha** hay hai bảng độc lập? Nếu độc lập thì `inspection_result_items` tham chiếu thế nào?
4. Chu kỳ tự kiểm tra bắt buộc là bao lâu (tháng / quý / năm) và có phụ thuộc loại hình hay mức nguy hiểm cháy nổ không?
5. Kết quả tổng thể do hệ thống **tự tính** hay người dùng chọn? Quy tắc nào cho `ĐẠT_CÓ_ĐIỀU_KIỆN`? Hạng mục trọng yếu KHÔNG_ĐẠT có chặn kết luận ĐẠT không?
6. Sau khi gửi, chủ cơ sở có được **rút lại** hoặc bổ sung không? Cán bộ có quyền **trả lại** phiếu (trạng thái TRẢ_LẠI) không?
7. Hạng mục KHÔNG_ĐẠT có bắt buộc đính kèm ảnh / minh chứng không? Giới hạn số file mỗi hạng mục?
8. Kế hoạch kiểm tra do cấp nào lập, mấy cấp duyệt? Sau khi duyệt có được điều chỉnh danh sách cơ sở không?
9. Mẫu checklist do ai quản lý (Bộ, tỉnh, đơn vị)? Mỗi loại hình cơ sở có mẫu riêng không? Cách quản lý phiên bản mẫu?
10. Một cuộc kiểm tra gồm **một hay nhiều cơ sở**? Một cơ sở có thể có nhiều cuộc kiểm tra mở cùng lúc không?
11. Kiểm tra đột xuất / sau sự cố có cần số quyết định riêng và có tách luồng so với kiểm tra theo kế hoạch không?
12. Biên bản theo mẫu số nào của quy định hiện hành? Có cần xuất **PDF** theo mẫu không (bài mẫu mới có CSV)?
13. Chữ ký: ký tay rồi upload file scan, hay cần chữ ký số / ký điện tử trên hệ thống?
14. Cơ sở từ chối ký hoặc không đồng ý kết luận thì lưu trạng thái và thông tin gì?
15. Khi hạng mục KHÔNG_ĐẠT, `inspection` gọi `incident-gis` tạo vi phạm bằng HTTP **đồng bộ** hay bằng sự kiện? Nếu `incident-gis` lỗi thì phiếu / cuộc kiểm tra vẫn lưu được không (cần retry / outbox)?
16. Các bước duyệt, nộp, ký hiện chưa ghi audit (checklist #39): có thuộc phạm vi của tôi để bổ sung không?
17. Lịch kiểm tra sắp tới nhắc trước **bao nhiêu ngày**, gửi cho vai trò nào? Khi chưa có email / SMS (#45) thì chỉ cần thông báo trong ứng dụng đúng không?
18. Phạm vi dữ liệu của cán bộ Công an: theo **đơn vị quản lý** hay theo **từng cơ sở được giao**? `scopes` trong JWT có chứa cả hai không?
19. Quy ước đặt tên: mã trạng thái dùng tiếng Việt có dấu hay không dấu (`DA_GUI`)? Khóa chính UUID hay số tự tăng?
20. Phần tôi phụ trách cần đạt đến mức nào: chỉ CRUD + luồng trạng thái, hay gồm cả báo cáo, xuất file, test tích hợp? Ngưỡng độ phủ test (bài mẫu 70%) có áp dụng không?

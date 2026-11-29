# Đặc tả nghiệp vụ – hoạt động kiểm tra PCCC (UC05, UC06)

Task **T4-09** · Người làm: Lê Văn Long (TV4) · Checklist 1.1: **#63**
Đọc kèm: `docs/inspection.md`. Phần **[Lệch]** là chỗ code bản 1.1 khác đặc tả Confluence, cần chốt với Mentor.

## Vai trò

| Vai trò | Trong UC05, UC06 làm gì |
|---|---|
| ADMIN | quản lý mẫu phiếu kiểm tra |
| MANAGER (lãnh đạo) | duyệt / hủy kế hoạch kiểm tra, nhận thông báo khi cơ sở nộp phiếu tự kiểm tra |
| INSPECTOR (cán bộ) | lập kế hoạch, tiếp nhận phiếu tự kiểm tra, đi kiểm tra, lập biên bản |
| FACILITY_OWNER | lập và nộp phiếu tự kiểm tra, ký hoặc từ chối ký biên bản |

## UC05 – Tự kiểm tra của cơ sở

**Luồng chính**

1. Chủ cơ sở **tạo phiếu tự kiểm tra** theo mẫu phiếu áp dụng cho loại hình cơ sở của mình, chọn kỳ (tháng / quý), ngày kiểm tra.
2. Đánh **từng tiêu chí**: Đạt / Không đạt / Không áp dụng.
3. Tiêu chí **không đạt** → bắt buộc ghi chú và **thời hạn khắc phục**.
4. Tiêu chí yêu cầu minh chứng → bắt buộc **đính kèm ảnh**.
5. **Lưu nháp** được nhiều lần.
6. **Gửi** → hệ thống tự tính kết quả chung (mục trọng yếu không đạt → Không đạt; mục thường không đạt → Đạt có kiến nghị; còn lại → Đạt), **khóa sửa**, **báo cho Manager**.
7. Cán bộ **tiếp nhận** phiếu đã gửi.

**Trạng thái (code 1.1):** NHÁP → ĐÃ_NỘP → ĐÃ_TIẾP_NHẬN.

**[Lệch]** Code 1.1 chưa bắt buộc ghi chú + thời hạn khi không đạt, chưa bắt buộc minh chứng, gửi xong chưa báo Manager.

## UC06 – Kiểm tra của cơ quan Công an

**Luồng chính**

1. **Lập kế hoạch kiểm tra** theo năm / quý, đơn vị thực hiện, danh sách cơ sở và ngày dự kiến.
2. **Trình duyệt** → lãnh đạo **duyệt** hoặc **hủy**. Chỉ kế hoạch đã duyệt mới tạo cuộc kiểm tra được (trừ kiểm tra **đột xuất**).
3. **Phân công cán bộ** kiểm tra (trưởng đoàn, thành viên, thư ký); **gửi thông báo lịch** cho cán bộ và cơ sở; cán bộ **xác nhận nhận nhiệm vụ**.
4. Hệ thống **nhắc lịch** trước 7 ngày.
5. Ngày kiểm tra: **bắt đầu** → ghi kết quả từng tiêu chí theo phiếu, **đối chiếu với phiếu tự kiểm tra** gần nhất của cơ sở → **kết thúc** (tự tính kết quả chung; cơ sở trong kế hoạch chuyển "đã kiểm tra").
6. Hệ thống **tự tạo dự thảo biên bản** từ kết quả.
7. **Cán bộ và đại diện cơ sở cùng ký**; cơ sở **từ chối ký** thì ghi lý do và ảnh.
8. **Gửi bản sao** biên bản cho cơ sở và Manager.
9. Tiêu chí không đạt → chuyển sang **tồn tại, kiến nghị** (UC07).
10. **Tra cứu lịch sử kiểm tra** của một cơ sở.

**Trạng thái (code 1.1)**
- Kế hoạch: NHÁP → CHỜ_DUYỆT → ĐÃ_DUYỆT; HỦY.
- Cuộc kiểm tra: CHỜ_KIỂM_TRA → ĐANG_KIỂM_TRA → HOÀN_THÀNH; HỦY.
- Biên bản: NHÁP → ĐÃ_KÝ.

**[Lệch]** Code 1.1 chưa có xác nhận nhận nhiệm vụ, thông báo lịch, đối chiếu phiếu tự kiểm tra, biên bản tự sinh, ký 2 bên / từ chối ký, gửi bản sao.

## Câu hỏi cho Mentor

1. Mẫu phiếu tự kiểm tra có **khác nhau theo loại hình** cơ sở không, hay dùng 1 mẫu chung? Nội dung tiêu chí lấy theo biểu mẫu nào của ngành?
2. Cơ sở phải tự kiểm tra **bao lâu một lần** (tháng / quý / năm)? Quá kỳ chưa nộp có cảnh báo không?
3. Phiếu đã gửi mà phát hiện sai thì **mở lại** thế nào – cán bộ trả về hay cơ sở tạo phiếu mới?
4. Cán bộ tiếp nhận phiếu có bước **duyệt / không duyệt** không, hay chỉ ghi nhận đã xem?
5. Kế hoạch kiểm tra do **ai lập** (cán bộ hay đội trưởng) và **ai duyệt** (cấp nào)? Kế hoạch đã duyệt có được sửa danh sách cơ sở không?
6. Kiểm tra **đột xuất** có cần quyết định / phê duyệt riêng không?
7. Cán bộ **từ chối nhận nhiệm vụ** thì xử lý thế nào?
8. **Đối chiếu với phiếu tự kiểm tra** là hiển thị song song để cán bộ xem, hay hệ thống tự so và đánh dấu chỗ khác nhau?
9. Biên bản theo **mẫu cố định** nào? "Ký" trên hệ thống là xác nhận bằng tài khoản, hay tải lên bản giấy đã ký?
10. Tiêu chí không đạt có **tự tạo tồn tại** bên UC07 không, hay cán bộ chọn mục nào thành tồn tại?

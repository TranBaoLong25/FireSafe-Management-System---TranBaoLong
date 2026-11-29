# Đặc tả nghiệp vụ – cơ sở và hồ sơ PCCC (UC02, UC03)

Task **T4-05** · Người làm: Huỳnh Trần Duy (TV2) · Checklist 1.1: **#63**
Đọc kèm: `docs/facility.md`. Phần **[Lệch]** là chỗ code bản 1.1 khác đặc tả Confluence, cần chốt với Mentor.

## Vai trò

| Vai trò | Trong UC02, UC03 làm gì |
|---|---|
| ADMIN | quản lý danh mục loại hình cơ sở, loại tài liệu |
| MANAGER | xem toàn bộ cơ sở thuộc đơn vị, xem hồ sơ |
| INSPECTOR | tiếp nhận hồ sơ, tạo / cập nhật cơ sở, rà soát hồ sơ PCCC |
| FACILITY_OWNER | xem cơ sở của mình, nộp / cập nhật tài liệu trong hồ sơ |

## UC02 – Quản lý danh mục và hồ sơ cơ sở

**Luồng chính**

1. **Tiếp nhận hồ sơ cơ sở** (UC02.01): cán bộ nhận thông tin cơ sở mới thuộc diện quản lý PCCC, kiểm tra rồi mới tạo cơ sở và tạo hồ sơ PCCC đi kèm.
2. **Thông tin cơ sở**: mã, tên, loại hình (quyết định mức nguy cơ mặc định), địa chỉ, tỉnh / huyện / xã, tọa độ, diện tích, số tầng, chiều cao, số người làm việc, ngành nghề.
3. **Chủ sở hữu, tổ chức chủ quản**: tổ chức có mã số thuế **không trùng**; chủ sở hữu, người đại diện có thời gian hiệu lực (từ ngày – đến ngày).
4. **Người đại diện / liên hệ**: còn hiệu lực hoặc hết hiệu lực; mỗi cơ sở 1 người liên hệ chính.
5. **Địa bàn và đơn vị phụ trách**: mỗi cơ sở gắn với 1 đơn vị Công an quản lý.
6. **Đổi trạng thái hoạt động**: hoạt động → tạm dừng → ngừng hoạt động (ghi lý do, thời điểm).
7. **Phương án chữa cháy**: loại phương án, ngày phê duyệt, tần suất thực tập, lần thực tập gần nhất.
8. Cơ sở có tọa độ → **tự hiện trên bản đồ** (UC09).

**Quy tắc**
- Chủ cơ sở chỉ thấy cơ sở của mình.
- Xóa cơ sở / hồ sơ là **xóa mềm**, khôi phục được; xem được lịch sử ai sửa gì.
- Loại hình đang có cơ sở dùng thì không xóa được.

**[Lệch]** Code 1.1 tạo cơ sở trực tiếp, chưa có bước tiếp nhận; người đại diện chưa có trạng thái còn / hết hiệu lực; đổi trạng thái chưa ghi lý do.

## UC03 – Quản lý hồ sơ và tài liệu PCCC

**Luồng chính**

1. Mỗi cơ sở có **hồ sơ PCCC** gồm nhiều tài liệu theo **loại tài liệu** (nội quy, phân công, phương án PC06, biên bản tự kiểm tra, sổ theo dõi, thẩm duyệt, nghiệm thu, bảo hiểm, kiểm định...).
2. Loại tài liệu có cờ **bắt buộc** và **có hạn**; một số loại chỉ áp dụng cho loại hình nguy cơ cao.
3. Tải tài liệu lên: định dạng **PDF, DWG, JPG, PNG**, tối đa **20 MB**.
4. **Thay file = phiên bản mới**, không ghi đè; xem được lịch sử phiên bản.
5. **Tình trạng hồ sơ tự tính**: đủ hết loại tài liệu bắt buộc còn hiệu lực → đầy đủ; thiếu → chưa đầy đủ / cần bổ sung.
6. Tài liệu có hạn: còn ≤ 30 ngày → **sắp hết hạn**, quá hạn → **hết hạn**, hệ thống **gửi cảnh báo** cho chủ cơ sở.

**Trạng thái tài liệu (code 1.1):** HIỆU_LỰC → SẮP_HẾT_HẠN → HẾT_HẠN; THU_HỒI.
**Trạng thái hồ sơ (code 1.1):** CHƯA_ĐẦY_ĐỦ, ĐẦY_ĐỦ, CẦN_BỔ_SUNG.

**[Lệch]** Code 1.1 nhận PDF, ảnh, Word, Excel nhưng **chưa nhận DWG**; tình trạng hồ sơ và % đầy đủ đang **nhập tay**.

## Câu hỏi cho Mentor

1. UC02.01 **tiếp nhận hồ sơ cơ sở** gồm những bước nào: ai nộp (chủ cơ sở hay cán bộ nhập), có bước duyệt / từ chối không?
2. Cơ sở **ngừng hoạt động** thì dữ liệu cũ (hồ sơ, kiểm tra, vi phạm) xử lý ra sao – vẫn hiển thị hay ẩn?
3. Mức nguy cơ của cơ sở lấy theo **loại hình** hay cán bộ được tự chỉnh? Danh mục loại hình có cần đầy đủ theo Phụ lục NĐ 105/2025 không?
4. Một cơ sở có thể thuộc **nhiều tổ chức chủ quản** / nhiều chủ sở hữu cùng lúc không?
5. Mã số thuế **trùng** thì chặn hẳn hay chỉ cảnh báo (cùng doanh nghiệp có nhiều cơ sở)?
6. % đầy đủ của hồ sơ tính theo **số loại bắt buộc** hay có trọng số? Tài liệu hết hạn có tính là thiếu không?
7. Ai được **xác nhận** tài liệu chủ cơ sở tải lên là hợp lệ (cán bộ duyệt từng tài liệu hay không cần duyệt)?
8. File DWG có cần **xem trước** trên web không, hay chỉ tải về?
9. Tài liệu **thu hồi** thì giữ lại hay cho xóa?
10. Số ngày báo trước tài liệu sắp hết hạn: 30 ngày cho mọi loại tài liệu, hay mỗi loại một mốc?

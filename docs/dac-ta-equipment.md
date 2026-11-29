# Đặc tả nghiệp vụ – điều kiện an toàn PCCC (UC04)

Task **T4-07** · Người làm: Phạm Ngọc Dưỡng (TV3) · Checklist 1.1: **#63**
Đọc kèm: `docs/equipment.md`. Phần **[Lệch]** là chỗ code bản 1.1 khác đặc tả Confluence, cần chốt với Mentor.

## Vai trò

| Vai trò | Trong UC04 làm gì |
|---|---|
| ADMIN | quản lý danh mục loại thiết bị, điều kiện an toàn |
| MANAGER | xem toàn bộ |
| INSPECTOR | đánh giá điều kiện an toàn của cơ sở; **chỉ được cập nhật tình trạng** thiết bị |
| FACILITY_OWNER | khai báo thiết bị, ghi bảo dưỡng, kiểm định, nguồn nước của cơ sở mình |

## UC04.01–04.06 – Hạng mục và thiết bị PCCC

1. Hạng mục chia **6 nhóm**: phương tiện chữa cháy, hệ thống báo cháy, hệ thống chữa cháy, nguồn nước, lối thoát nạn, hệ thống điện.
2. Mỗi **loại thiết bị** có chu kỳ bảo dưỡng (ngày) và tiêu chuẩn áp dụng (TCVN), vd bình chữa cháy 180 ngày, máy bơm 90 ngày, sprinkler 365 ngày.
3. Chủ cơ sở **khai báo thiết bị**: mã, loại, tên, hãng, model, số seri, vị trí đặt (mô tả + tọa độ), ngày lắp, ngày sản xuất, hạn bảo hành, mã QR.
4. **Tình trạng thiết bị**: Đang hoạt động / Hỏng / Cần thay thế.

**[Lệch]** Code 1.1 dùng 4 trạng thái HOẠT_ĐỘNG / HỎNG / ĐANG_BẢO_DƯỠNG / THANH_LÝ và nhóm loại thiết bị khác 6 nhóm đặc tả (chưa tách lối thoát nạn, hệ thống điện).

## UC04.07–04.08 – Bảo dưỡng, kiểm định, lịch sử

1. **Ghi lần bảo dưỡng**: ngày, loại (định kỳ / sửa chữa / kiểm định / thay thế), người thực hiện, kết quả đạt / không đạt, chi phí, file đính kèm.
2. Ghi xong → hệ thống **tự tính ngày bảo dưỡng tiếp theo** = ngày bảo dưỡng + chu kỳ của loại thiết bị (hoặc ngày người dùng nhập).
3. **Giấy kiểm định**: số giấy, ngày cấp, ngày hết hạn, đơn vị kiểm định, file.
4. Mỗi lần **đổi tình trạng** thiết bị đều ghi lại (trước / sau, ai, khi nào).
5. **Lịch sử bảo dưỡng không được sửa, không được xóa** (chỉ thêm mới).
6. Hệ thống tự chạy định kỳ: thiết bị **sắp tới hạn bảo dưỡng** (trước 7 ngày), giấy kiểm định **sắp hết hạn** → gửi cảnh báo cho chủ cơ sở.
7. Danh sách thiết bị **tới hạn bảo dưỡng** trước một ngày bất kỳ (bỏ qua thiết bị đã thanh lý).

**[Lệch]** Code 1.1 cho sửa / xóa lần bảo dưỡng và chưa lưu lịch sử đổi tình trạng.

## UC04.09 – Điều kiện an toàn và nguồn nước

1. **Danh mục điều kiện an toàn** (10 điều kiện theo Luật PCCC và CNCH 2024, NĐ 105/2025): nội quy, phân công, điện, đội PCCC cơ sở, phương án, lối thoát nạn, phương tiện, hồ sơ, thẩm duyệt – nghiệm thu, bảo hiểm.
2. Cán bộ **đánh giá** cơ sở theo từng điều kiện: chưa đánh giá / đạt / không đạt, ghi chú, minh chứng.
3. **Tra cứu** điều kiện an toàn của một cơ sở: đạt bao nhiêu, thiếu gì.
4. **Nguồn nước chữa cháy**: trụ, bể, hồ ao, sông suối; dung tích, lưu lượng, tọa độ, tình trạng. Nguồn công cộng (không thuộc cơ sở nào) ai cũng xem; nguồn có tọa độ tự lên bản đồ.

## Câu hỏi cho Mentor

1. 6 nhóm hạng mục là **nhóm của loại thiết bị** hay một cấp danh mục riêng (nhóm → loại → thiết bị)?
2. Tình trạng **"Cần thay thế"** do ai đặt – cán bộ, chủ cơ sở, hay hệ thống tự đặt khi bảo dưỡng không đạt / hết hạn sử dụng?
3. Thiết bị **thanh lý / đã thay** thì xử lý thế nào khi chỉ có 3 tình trạng – xóa mềm hay thêm trạng thái?
4. Chu kỳ bảo dưỡng có **cố định theo loại** không, hay mỗi thiết bị một chu kỳ riêng theo nhà sản xuất?
5. Lần bảo dưỡng ghi sai thì sửa thế nào khi không được sửa / xóa – ghi một lần **điều chỉnh** mới?
6. Kiểm định và bảo dưỡng có tách 2 việc riêng không, hay kiểm định chỉ là một loại bảo dưỡng?
7. Bình chữa cháy có cần **quản lý từng bình** (mã QR từng cái) hay theo số lượng tại từng vị trí?
8. Điều kiện an toàn **không đạt** có tự tạo tồn tại / kiến nghị bên UC07 không?
9. Nguồn nước công cộng do **ai nhập và cập nhật** (Công an, công ty cấp nước)? Có cần ngày kiểm tra gần nhất không?
10. Cảnh báo tới hạn bảo dưỡng báo trước bao nhiêu ngày và gửi cho ai ngoài chủ cơ sở?

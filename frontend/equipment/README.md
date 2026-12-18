# FE service equipment – Phạm Ngọc Dưỡng

Việc: T7-06, T7-07 – danh sách thiết bị, lịch sử bảo dưỡng, giấy kiểm định; điều kiện an toàn, nguồn nước, thiết bị sắp tới hạn bảo dưỡng.

1. Tạo file `frontend/equipment/pages.js` (mẫu: `frontend/incident-gis/pages.js`). Đầu file import phần dùng chung:
   ```js
   import { api, can } from "../shared/js/api.js";
   import { page, go } from "../shared/js/router.js";
   import { h, dataTable, filterBar, formDialog, badge, toast } from "../shared/js/ui.js";
   ```
2. Khai báo từng màn hình bằng `page({ path, title, menu, group: "Thiết bị", perm, render(view) })`; gọi API qua gateway, ví dụ `api("/equipment", { query: { page: 1, limit: 20 } })`.
3. Bỏ dấu `//` ở dòng `import "./equipment/pages.js";` trong `frontend/modules.js`.
4. Xóa các dòng của mình trong `frontend/shared/js/coming-soon.js`.

CSS riêng (nếu cần) để trong thư mục này, thêm `<link>` vào `frontend/index.html`; ưu tiên dùng class có sẵn trong `shared/css/app.css`.

# FE service facility – Huỳnh Trần Duy

Việc: T7-04, T7-05 – danh sách cơ sở (tìm, lọc, xuất Excel), chi tiết, thêm / sửa cơ sở; hồ sơ PCCC, tài liệu, tải và xem file.

1. Tạo file `frontend/facility/pages.js` (mẫu: `frontend/incident-gis/pages.js`). Đầu file import phần dùng chung:
   ```js
   import { api, can } from "../shared/js/api.js";
   import { page, go } from "../shared/js/router.js";
   import { h, dataTable, filterBar, formDialog, badge, toast } from "../shared/js/ui.js";
   ```
2. Khai báo từng màn hình bằng `page({ path, title, menu, group: "Cơ sở", perm, render(view) })`; gọi API qua gateway, ví dụ `api("/facilities", { query: { page: 1, limit: 20 } })`.
3. Bỏ dấu `//` ở dòng `import "./facility/pages.js";` trong `frontend/modules.js`.
4. Xóa các dòng của mình trong `frontend/shared/js/coming-soon.js`.

CSS riêng (nếu cần) để trong thư mục này, thêm `<link>` vào `frontend/index.html`; ưu tiên dùng class có sẵn trong `shared/css/app.css`.

# FE service auth – Huỳnh Thúy Hằng

Việc: T6-03, T7-01, T7-02, T7-11 (sự cố), T7-12 – người dùng, đơn vị, vai trò – quyền, đổi mật khẩu, danh mục dùng chung, nhật ký, cấu hình; màn hình sự cố và lực lượng.

1. Tạo file `frontend/auth/pages.js` (mẫu: `frontend/incident-gis/pages.js`). Đầu file import phần dùng chung:
   ```js
   import { api, can } from "../shared/js/api.js";
   import { page, go } from "../shared/js/router.js";
   import { h, dataTable, filterBar, formDialog, badge, toast } from "../shared/js/ui.js";
   ```
2. Khai báo từng màn hình bằng `page({ path, title, menu, group: "Quản trị", perm, render(view) })`; gọi API qua gateway, ví dụ `api("/users", { query: { page: 1, limit: 20 } })`.
3. Bỏ dấu `//` ở dòng `import "./auth/pages.js";` trong `frontend/modules.js`.
4. Xóa các dòng của mình trong `frontend/shared/js/coming-soon.js`.

CSS riêng (nếu cần) để trong thư mục này, thêm `<link>` vào `frontend/index.html`; ưu tiên dùng class có sẵn trong `shared/css/app.css`.

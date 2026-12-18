# FE service inspection – Lê Văn Long

Việc: T7-08, T7-09 – mẫu phiếu, chủ cơ sở điền và nộp phiếu tự kiểm tra; kế hoạch kiểm tra: lập, trình, duyệt.

1. Tạo file `frontend/inspection/pages.js` (mẫu: `frontend/incident-gis/pages.js`). Đầu file import phần dùng chung:
   ```js
   import { api, can } from "../shared/js/api.js";
   import { page, go } from "../shared/js/router.js";
   import { h, dataTable, filterBar, formDialog, badge, toast } from "../shared/js/ui.js";
   ```
2. Khai báo từng màn hình bằng `page({ path, title, menu, group: "Kiểm tra", perm, render(view) })`; gọi API qua gateway, ví dụ `api("/inspection-plans", { query: { page: 1, limit: 20 } })`.
3. Bỏ dấu `//` ở dòng `import "./inspection/pages.js";` trong `frontend/modules.js`.
4. Xóa các dòng của mình trong `frontend/shared/js/coming-soon.js`.

CSS riêng (nếu cần) để trong thư mục này, thêm `<link>` vào `frontend/index.html`; ưu tiên dùng class có sẵn trong `shared/css/app.css`.

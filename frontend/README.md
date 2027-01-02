# Giao diện web FireSafe

HTML + CSS + JavaScript thuần (ES module), không framework, không build. Nằm riêng ngoài backend; mỗi service tự tạo thư mục FE của mình, cùng ghép vào 1 ứng dụng (1 trang đăng nhập, 1 menu).

```
frontend/
├── index.html, login.html   Khung trang, trang đăng nhập
├── modules.js               Ghép FE các service (mỗi service 1 dòng import)
├── shared/                  Phần dùng chung – nhóm trưởng
│   ├── css/app.css          Giao diện chung
│   └── js/api.js            Gọi API qua gateway, token, kiểm tra quyền can()
│       js/router.js         page() khai báo màn hình, go() chuyển trang, menu theo quyền
│       js/ui.js             h(), dataTable (phân trang, sắp xếp, xuất Excel), filterBar, formDialog, badge, toast…
│       js/xlsx.js          Tạo file .xlsx trên trình duyệt
│       js/app.js            Khởi động ứng dụng
│       js/home.js           Trang chủ
└── incident-gis/            FE incident-gis (pages.js làm mẫu)
```

## Thêm FE cho service của mình

1. Tạo `frontend/<service>/pages.js` (ví dụ `frontend/facility/pages.js`):

```js
import { api, can } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, dataTable, filterBar, formDialog, badge, toast } from "../shared/js/ui.js";

page({
  path: "/facilities", title: "Danh sách cơ sở", menu: "Danh sách cơ sở", group: "Cơ sở", perm: "facility:read",
  kpi: { label: "Cơ sở đang quản lý", path: "/facilities" },          // không bắt buộc: ô số liệu trên trang chủ
  render(view) {
    const table = dataTable({
      columns: [{ title: "Mã", key: "code" }, { title: "Tên cơ sở", key: "name" }],
      load: (p, limit = 20) => api("/facilities", { query: { page: p, limit } }),   // phải truyền limit: sắp xếp, xuất Excel tải 100 dòng / lượt
      onRow: (r) => go("/facilities/" + r.facility_id),
    });
    view.replaceChildren(h("div", { class: "card" }, h("h2", {}, "Danh sách cơ sở"), table));
  },
});
```

2. Thêm `import "./facility/pages.js";` vào `frontend/modules.js`.

Màn hình mới tự hiện trên menu (đúng nhóm, đúng quyền) và trên trang chủ (mục "Chức năng", ô "Số liệu nhanh" nếu có `kpi`). Nhóm menu: `Quản trị`, `Cơ sở`, `Thiết bị`, `Kiểm tra`, `Tồn tại – vi phạm – sự cố`. Mẫu đầy đủ: `incident-gis/pages.js`.

## Chạy

Trong `firesafe-boilerplate`: `docker compose up -d --build`, mở **http://localhost:8088** (gateway nginx phục vụ thư mục này và chuyển `/api/v1/...` tới đúng service). Tài khoản đầu tiên: `docker compose exec auth python scripts/seed_admin.py`. Sửa file FE xong chỉ cần tải lại trang.

Quy ước: mỗi người chỉ sửa thư mục service của mình và 1 dòng trong `modules.js`; muốn sửa `shared/` thì báo nhóm trưởng.

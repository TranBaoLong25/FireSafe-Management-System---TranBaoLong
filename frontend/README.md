# Giao diện web FireSafe

HTML + CSS + JavaScript thuần (ES module), không framework, không build. Nằm riêng ngoài backend; mỗi service có 1 thư mục FE riêng, cùng ghép vào 1 ứng dụng (1 trang đăng nhập, 1 menu).

```
frontend/
├── index.html, login.html   Khung trang, trang đăng nhập
├── modules.js               Ghép FE các service (mỗi service 1 dòng import)
├── shared/                  Dùng chung – Trần Bảo Long
│   ├── css/app.css          Giao diện chung
│   └── js/api.js            Gọi API qua gateway, token, kiểm tra quyền can()
│       js/router.js         page() khai báo màn hình, go() chuyển trang, menu theo quyền
│       js/ui.js             h(), dataTable, filterBar, formDialog, badge, toast…
│       js/home.js           Trang chủ
├── auth/                    FE auth – Huỳnh Thúy Hằng
├── facility/                FE facility – Huỳnh Trần Duy
├── equipment/               FE equipment – Phạm Ngọc Dưỡng
├── inspection/              FE inspection – Lê Văn Long
└── incident-gis/            FE incident-gis – Trần Bảo Long (pages.js làm mẫu)
```

Mỗi thư mục service có `README.md` ghi việc cần làm và cách gắn vào ứng dụng.

**Chạy:** trong `firesafe-boilerplate`, `docker compose up -d --build`, mở **http://localhost:8088**. Gateway nginx phục vụ thư mục `frontend/` này và chuyển `/api/v1/...` tới đúng service. Sửa file FE xong chỉ cần tải lại trang.
**Tài khoản đầu tiên:** `docker compose exec auth python scripts/seed_admin.py` (lấy `ADMIN_USERNAME`, `ADMIN_PASSWORD` trong `.env`).

Quy ước: mỗi người chỉ sửa thư mục service của mình và 1 dòng trong `modules.js`; muốn sửa `shared/` thì báo cả nhóm.

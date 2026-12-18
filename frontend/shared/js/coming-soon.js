// Chỗ giữ menu cho các phần đang làm giao diện. Ai làm xong trang thật thì xóa dòng của mình ở đây.
import { page } from "./router.js";
import { h } from "./ui.js";

const SOON = [
  ["Quản trị", "/users", "Người dùng", "user:read", "Huỳnh Thúy Hằng", "T7-02"],
  ["Quản trị", "/roles", "Vai trò – quyền", "role:read", "Huỳnh Thúy Hằng", "T7-02"],
  ["Quản trị", "/catalogs", "Danh mục dùng chung", "catalog:read", "Huỳnh Thúy Hằng", "T7-12"],
  ["Quản trị", "/audit-logs", "Nhật ký hoạt động", "audit:read", "Huỳnh Thúy Hằng", "T7-12"],
  ["Cơ sở", "/facilities", "Danh sách cơ sở", "facility:read", "Huỳnh Trần Duy", "T7-04"],
  ["Cơ sở", "/dossiers", "Hồ sơ PCCC", "dossier:read", "Huỳnh Trần Duy", "T7-05"],
  ["Thiết bị", "/equipment", "Thiết bị, bảo dưỡng", "equipment:read", "Phạm Ngọc Dưỡng", "T7-06"],
  ["Thiết bị", "/safety", "Điều kiện an toàn, nguồn nước", "safety:read", "Phạm Ngọc Dưỡng", "T7-07"],
  ["Kiểm tra", "/self-inspections", "Phiếu tự kiểm tra", "self_inspection:read", "Lê Văn Long", "T7-08"],
  ["Kiểm tra", "/inspection-plans", "Kế hoạch kiểm tra", "inspection:read", "Lê Văn Long", "T7-09"],
  ["Tồn tại – vi phạm – sự cố", "/incidents", "Sự cố cháy, nổ", "incident:read", "Huỳnh Thúy Hằng", "T7-11"],
];

for (const [group, path, name, perm, owner, task] of SOON) {
  page({ path, title: name, menu: name, group, perm, soon: true,
    render: (view) => view.replaceChildren(h("div", { class: "card" }, h("h2", {}, name),
      h("p", {}, `Màn hình đang được xây dựng – phụ trách: ${owner} (${task}).`))) });
}

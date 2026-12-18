// Trang chủ cho mọi vai trò: lời chào, số liệu nhanh theo quyền, lối tắt, tình trạng hệ thống (Admin).
import { api, can, session } from "./api.js";
import { page } from "./router.js";
import { h, fmtDate } from "./ui.js";

const KPIS = [
  { label: "Cơ sở đang quản lý", perm: "facility:read", path: "/facilities", href: "/facilities" },
  { label: "Thiết bị quá hạn / sắp tới hạn bảo dưỡng", perm: "equipment:read", path: "/equipment/due-maintenance", href: "/equipment" },
  { label: "Kế hoạch kiểm tra", perm: "inspection:read", path: "/inspection-plans", href: "/inspection-plans" },
  { label: "Tồn tại mới ghi nhận", perm: "finding:read", path: "/findings", query: { status: "MỚI" }, href: "/findings" },
  { label: "Kiến nghị quá hạn khắc phục", perm: "finding:read", path: "/recommendations", query: { status: "QUÁ_HẠN" }, href: "/recommendations" },
  { label: "Vi phạm đang xử lý", perm: "violation:read", path: "/violations", query: { status: "ĐANG_XỬ_LÝ" }, href: "/violations" },
  { label: "Sự cố đang xử lý", perm: "incident:read", path: "/incidents", query: { status: "ĐANG_XỬ_LÝ" }, href: "/incidents" },
];
const SERVICES = [["auth", "Đăng nhập, người dùng"], ["facility", "Cơ sở, hồ sơ"], ["equipment", "Thiết bị, an toàn"],
  ["inspection", "Kiểm tra"], ["incident-gis", "Vi phạm, sự cố, bản đồ"]];

page({
  path: "/", title: "Trang chủ", menu: "Trang chủ",
  async render(view) {
    const u = session.user || {};
    const kpis = KPIS.filter((k) => can(k.perm));
    const tiles = kpis.map((k) => {
      const n = h("div", { class: "n" }, "…");
      api(k.path, { query: { ...k.query, page: 1, limit: 1 } })
        .then((r) => { n.textContent = r.meta?.total ?? r.data?.length ?? 0; })
        .catch(() => { n.textContent = "—"; n.title = "Service chưa phản hồi"; });
      return h("a", { class: "kpi", href: "#" + k.href }, h("div", { class: "l" }, k.label), n);
    });
    view.replaceChildren(
      h("div", { class: "card" }, h("h2", {}, `Xin chào, ${u.full_name || u.username}`),
        h("div", { class: "row" }, h("span", {}, "Vai trò: ", (u.roles || []).join(", ") || "—"), h("span", { class: "sp" }),
          h("span", { class: "badge info" }, "Hôm nay " + fmtDate(new Date())))),
      kpis.length ? h("div", { class: "card" }, h("h2", {}, "Số liệu nhanh"), h("div", { class: "grid" }, tiles))
        : h("div", { class: "card" }, "Tài khoản chưa được gán quyền xem dữ liệu nào. Liên hệ quản trị viên."),
      can("audit:read") ? healthCard() : null,
    );
  },
});

function healthCard() {
  const rows = SERVICES.map(([svc, desc]) => {
    const st = h("span", { class: "badge" }, "đang kiểm tra");
    fetch("/health/" + svc).then((r) => { st.className = "badge " + (r.ok ? "ok" : "bad"); st.textContent = r.ok ? "đang chạy" : "lỗi " + r.status; })
      .catch(() => { st.className = "badge bad"; st.textContent = "không kết nối"; });
    return h("tr", {}, h("td", {}, h("b", {}, svc)), h("td", {}, desc), h("td", {}, st),
      h("td", {}, h("a", { href: `/docs/${svc}/`, target: "_blank", rel: "noopener" }, "Tài liệu API")));
  });
  return h("div", { class: "card" }, h("h2", {}, "Tình trạng hệ thống"),
    h("div", { class: "tbox" }, h("table", { class: "t" },
      h("thead", {}, h("tr", {}, ["Service", "Chức năng", "Trạng thái", ""].map((t) => h("th", { scope: "col" }, t)))), h("tbody", {}, rows))));
}

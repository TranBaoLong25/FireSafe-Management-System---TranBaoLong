// Trang chủ dùng chung. Không ghi cứng chức năng của service nào: lối tắt và số liệu nhanh
// tự lấy từ các trang mà từng service đã khai báo bằng page({...}).
import { api, session } from "./api.js";
import { page, visiblePages } from "./router.js";
import { h, fmtDate } from "./ui.js";

const SERVICES = [["auth", "Đăng nhập, người dùng"], ["facility", "Cơ sở, hồ sơ"], ["equipment", "Thiết bị, an toàn"],
  ["inspection", "Kiểm tra"], ["incident-gis", "Vi phạm, sự cố, bản đồ"]];

page({
  path: "/", title: "Trang chủ", menu: "Trang chủ",
  render(view) {
    const u = session.user || {};
    const pages = visiblePages().filter((p) => p.path !== "/");
    const kpis = pages.filter((p) => p.kpi).map((p) => {
      const n = h("div", { class: "n" }, "…");
      api(p.kpi.path, { query: { ...p.kpi.query, page: 1, limit: 1 } })
        .then((r) => { n.textContent = r.meta?.total ?? r.data?.length ?? 0; })
        .catch(() => { n.textContent = "—"; n.title = "Service chưa phản hồi"; });
      return h("a", { class: "kpi", href: "#" + p.path }, h("div", { class: "l" }, p.kpi.label), n);
    });
    const links = pages.map((p) => h("a", { class: "kpi", href: "#" + p.path }, h("div", { class: "l" }, p.group || "Chức năng"), h("b", {}, p.menu)));
    const isAdmin = (u.roles || []).includes("ADMIN");
    view.replaceChildren(...[
      h("div", { class: "card" }, h("h2", {}, `Xin chào, ${u.full_name || u.username}`),
        h("div", { class: "row" }, h("span", {}, "Vai trò: ", (u.roles || []).join(", ") || "—"), h("span", { class: "sp" }),
          h("span", { class: "badge info" }, "Hôm nay " + fmtDate(new Date())))),
      kpis.length ? h("div", { class: "card" }, h("h2", {}, "Số liệu nhanh"), h("div", { class: "grid" }, kpis)) : null,
      h("div", { class: "card" }, h("h2", {}, "Chức năng"),
        links.length ? h("div", { class: "grid" }, links) : h("div", { class: "empty" }, "Tài khoản chưa có quyền dùng chức năng nào. Liên hệ quản trị viên.")),
      isAdmin ? healthCard() : null,
    ].filter(Boolean)); // replaceChildren() in chữ "null" nếu để phần tử null
  },
});

// Tình trạng 5 service qua gateway (chỉ hiện cho Admin)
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

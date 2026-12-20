// FE service auth – Huỳnh Thúy Hằng (T6-03, T7-02, T7-12): người dùng, đơn vị, vai trò – quyền, danh mục dùng chung, nhật ký, đổi mật khẩu.
import { api, can, logout } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, badge, dataTable, filterBar, formDialog, fmtDateTime, toast, errorText } from "../shared/js/ui.js";

const G = "Quản trị";
const USER_ST = [["ACTIVE", "Đang hoạt động"], ["INACTIVE", "Ngừng hoạt động"], ["LOCKED", "Bị khóa"]];
const CAT_TYPES = [["LOAI_SU_CO", "Loại sự cố"], ["MUC_DO_SU_CO", "Mức độ sự cố"], ["DIA_BAN", "Địa bàn"],
  ["LOAI_CO_SO", "Loại cơ sở"], ["LOAI_TAI_LIEU", "Loại tài liệu"]];
const SCOPE = [["UNIT", "Theo đơn vị"], ["FACILITY", "Theo cơ sở"]];
const LEVELS = [["BO", "Bộ"], ["TINH", "Tỉnh / thành phố"], ["HUYEN", "Quận / huyện"], ["XA", "Phường / xã"]];
const catName = (t) => (CAT_TYPES.find(([v]) => v === t) || [, t])[1];

const head = (title, ...right) => h("div", { class: "row", style: "margin-bottom:12px" }, h("h2", { style: "margin:0" }, title), h("span", { class: "sp" }), ...right);
const kv = (pairs) => h("dl", { class: "kv" }, pairs.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v ?? "—")]));
const btn = (text, onclick, cls = "btn") => h("button", { class: cls, type: "button", onclick }, text);

// Lấy hết các trang của 1 danh sách (API giới hạn 100 dòng / trang) – dùng cho ô chọn
async function fetchAll(path, query = {}) {
  const out = [];
  for (let p = 1; ; p++) {
    const r = await api(path, { query: { ...query, page: p, limit: 100 } });
    out.push(...r.data);
    if (out.length >= (r.meta?.total ?? 0) || !r.data.length) return out;
  }
}
async function unitOptions() {
  if (!can("unit:read")) return null;
  try { return (await fetchAll("/units")).map((u) => [u.unit_id, `${u.code} – ${u.name}`]); } catch { return null; }
}
const optName = (opts, id) => (id ? (opts?.find(([v]) => v === id)?.[1] ?? id) : "—");

// Tên người dùng trong nhật ký (không có quyền user:read thì hiện mã)
const userCache = new Map();
function userName(id) {
  const el = h("span", {}, id ? id.slice(0, 8) + "…" : "Hệ thống / không rõ");
  if (!id || !can("user:read")) return el;
  if (!userCache.has(id)) userCache.set(id, api("/users/" + id).then((r) => r.data.username).catch(() => null));
  userCache.get(id).then((n) => { if (n) el.textContent = n; });
  return el;
}

// ================= NGƯỜI DÙNG =================
const userFields = (units, u = {}) => [
  { name: "full_name", label: "Họ tên", required: true, value: u.full_name },
  { name: "email", label: "Email", type: "email", value: u.email },
  { name: "phone", label: "Số điện thoại", value: u.phone },
  { name: "id_number", label: "Số CCCD", value: u.id_number },
  units ? { name: "unit_id", label: "Đơn vị", options: units, empty: "— Không thuộc đơn vị —", value: u.unit_id }
    : { name: "unit_id", label: "Mã đơn vị (UUID)", value: u.unit_id },
  { name: "status", label: "Trạng thái", options: USER_ST, required: true, value: u.status ?? "ACTIVE" },
];

page({
  path: "/users", title: "Người dùng", menu: "Người dùng", group: G, perm: "user:read",
  kpi: { label: "Tài khoản bị khóa", path: "/users", query: { status: "LOCKED" } },
  async render(view) {
    const units = await unitOptions();
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Tên đăng nhập", key: "username" },
        { title: "Họ tên", key: "full_name" },
        { title: "Email", key: "email" },
        { title: "Đơn vị", render: (r) => optName(units, r.unit_id) },
        { title: "Đăng nhập gần nhất", render: (r) => fmtDateTime(r.last_login_at) },
        { title: "Trạng thái", render: (r) => badge(r.status) },
      ],
      load: (p) => api("/users", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/users/" + r.user_id),
    });
    const add = () => formDialog("Thêm người dùng", [
      { name: "username", label: "Tên đăng nhập", required: true, placeholder: "chữ, số, . _ -" },
      { name: "password", label: "Mật khẩu ban đầu", type: "password", required: true, placeholder: "ít nhất 8 ký tự" },
      ...userFields(units)],
    async (v) => { const r = await api("/users", { method: "POST", body: v }); toast("Đã thêm người dùng"); go("/users/" + r.data.user_id); });
    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách người dùng", can("user:write") ? btn("+ Thêm người dùng", add, "btn pri") : null),
      filterBar([{ name: "username", label: "Tên đăng nhập" }, { name: "status", label: "Trạng thái", options: USER_ST },
        units ? { name: "unit_id", label: "Đơn vị", options: units } : null].filter(Boolean), (v) => { filters = v; table.reload(1); }),
      table));
  },
});

page({
  path: "/users/:id", title: "Chi tiết người dùng", perm: "user:read",
  async render(view, { id }) {
    const [u, units] = [(await api("/users/" + id)).data, await unitOptions()];
    const locked = u.status === "LOCKED" || (u.locked_until && new Date(u.locked_until) > new Date()) || u.failed_login_count > 0;
    const edit = () => formDialog("Sửa người dùng " + u.username, userFields(units, u),
      async (v) => { await api("/users/" + id, { method: "PUT", body: v }); toast("Đã lưu"); this.render(view, { id }); });
    const unlock = async () => {
      try { await api(`/users/${id}/unlock`, { method: "POST" }); toast("Đã mở khóa tài khoản"); this.render(view, { id }); }
      catch (e) { toast(errorText(e), true); }
    };

    // Vai trò của người dùng
    const roleBox = h("div");
    const loadRoles = async () => {
      const rs = (await api(`/users/${id}/roles`)).data;
      roleBox.replaceChildren(rs.length ? h("div", { class: "tbox" }, h("table", { class: "t" },
        h("thead", {}, h("tr", {}, ["Mã", "Vai trò", "Phạm vi", "Ngày gán", ""].map((t) => h("th", { scope: "col" }, t)))),
        h("tbody", {}, rs.map((r) => h("tr", {}, h("td", {}, r.code), h("td", {}, r.name),
          h("td", {}, r.scope_type ? `${SCOPE.find(([v]) => v === r.scope_type)?.[1]}: ${r.scope_id}` : "Toàn hệ thống"),
          h("td", {}, fmtDateTime(r.assigned_at)),
          h("td", {}, can("role:write") ? btn("Bỏ", async () => {
            if (!confirm(`Bỏ vai trò ${r.code} của ${u.username}?`)) return;
            try { await api(`/users/${id}/roles/${r.user_role_id}`, { method: "DELETE" }); toast("Đã bỏ vai trò"); loadRoles(); }
            catch (e) { toast(errorText(e), true); }
          }, "btn sm") : null)))))) : h("div", { class: "empty" }, "Chưa có vai trò – người này đăng nhập được nhưng không thấy chức năng nào."));
    };
    const assign = async () => {
      const roles = (await fetchAll("/roles")).map((r) => [r.code, `${r.code} – ${r.name}`]);
      formDialog("Gán vai trò cho " + u.username, [
        { name: "role_code", label: "Vai trò", options: roles, required: true },
        { name: "scope_type", label: "Giới hạn phạm vi", options: SCOPE, empty: "— Toàn hệ thống —" },
        { name: "scope_id", label: "Mã đơn vị / cơ sở (UUID)", placeholder: "bỏ trống nếu toàn hệ thống" }],
      async (v) => { await api(`/users/${id}/roles`, { method: "POST", body: v }); toast("Đã gán vai trò"); loadRoles(); }, "Gán");
    };

    view.replaceChildren(
      h("div", { class: "card" },
        head(`${u.full_name} (${u.username})`, badge(u.status),
          can("user:write") && locked ? btn("Mở khóa", unlock) : null,
          can("user:write") ? btn("Sửa", edit, "btn pri") : null),
        kv([["Email", u.email], ["Số điện thoại", u.phone], ["Số CCCD", u.id_number], ["Đơn vị", optName(units, u.unit_id)],
          ["Đăng nhập gần nhất", fmtDateTime(u.last_login_at)], ["Số lần nhập sai", String(u.failed_login_count)],
          ["Khóa đến", fmtDateTime(u.locked_until)], ["Ngày tạo", fmtDateTime(u.created_at)]])),
      h("div", { class: "card" }, head("Vai trò", can("role:write") ? btn("+ Gán vai trò", assign, "btn pri") : null), roleBox),
      h("div", {}, btn("‹ Danh sách người dùng", () => go("/users"))));
    await loadRoles();
  },
});

// ================= ĐƠN VỊ =================
page({
  path: "/units", title: "Đơn vị", menu: "Đơn vị", group: G, perm: "unit:read",
  async render(view) {
    const units = await unitOptions() || [];
    const form = (u = {}) => [
      { name: "code", label: "Mã đơn vị", required: true, value: u.code },
      { name: "name", label: "Tên đơn vị", required: true, value: u.name },
      { name: "parent_id", label: "Đơn vị cấp trên", options: units.filter(([v]) => v !== u.unit_id), empty: "— Không có —", value: u.parent_id },
      { name: "level", label: "Cấp", options: LEVELS, empty: "—", value: u.level },
      { name: "province_code", label: "Mã tỉnh", value: u.province_code },
      { name: "district_code", label: "Mã huyện", value: u.district_code },
      { name: "ward_code", label: "Mã xã", value: u.ward_code },
    ];
    const reload = () => this.render(view);
    const write = can("unit:write");
    const table = dataTable({
      columns: [{ title: "Mã", key: "code" }, { title: "Tên đơn vị", key: "name" },
        { title: "Cấp trên", render: (r) => optName(units, r.parent_id) }, { title: "Cấp", render: (r) => optName(LEVELS, r.level) },
        { title: "Mã tỉnh / huyện / xã", render: (r) => [r.province_code, r.district_code, r.ward_code].filter(Boolean).join(" / ") || "—" }],
      load: (p) => api("/units", { query: { page: p, limit: 20 } }),
      onRow: write ? (r) => formDialog("Sửa đơn vị " + r.code, form(r),
        async (v) => { await api("/units/" + r.unit_id, { method: "PUT", body: v }); toast("Đã lưu"); reload(); }) : null,
    });
    const add = () => formDialog("Thêm đơn vị", form(), async (v) => { await api("/units", { method: "POST", body: v }); toast("Đã thêm đơn vị"); reload(); });
    view.replaceChildren(h("div", { class: "card" }, head("Danh sách đơn vị", write ? btn("+ Thêm đơn vị", add, "btn pri") : null),
      write ? h("p", { class: "empty", style: "text-align:left;padding:0 0 8px" }, "Bấm vào 1 dòng để sửa.") : null, table));
  },
});

// ================= VAI TRÒ – QUYỀN =================
page({
  path: "/roles", title: "Vai trò – quyền", menu: "Vai trò – quyền", group: G, perm: "role:read",
  render(view) {
    const table = dataTable({
      columns: [{ title: "Mã", key: "code" }, { title: "Tên vai trò", key: "name" }, { title: "Mô tả", key: "description" },
        { title: "Loại", render: (r) => (r.is_system ? "Có sẵn" : "Tự tạo") }],
      load: (p) => api("/roles", { query: { page: p, limit: 20 } }),
      onRow: (r) => go("/roles/" + r.role_id),
    });
    const add = () => formDialog("Thêm vai trò", [
      { name: "code", label: "Mã (CHỮ_IN_HOA)", required: true, placeholder: "VD: CAN_BO_XA" },
      { name: "name", label: "Tên vai trò", required: true },
      { name: "description", label: "Mô tả", type: "textarea", wide: true }],
    async (v) => { const r = await api("/roles", { method: "POST", body: v }); toast("Đã thêm vai trò"); go("/roles/" + r.data.role_id); });
    view.replaceChildren(h("div", { class: "card" }, head("Danh sách vai trò", can("role:write") ? btn("+ Thêm vai trò", add, "btn pri") : null), table));
  },
});

page({
  path: "/roles/:id", title: "Quyền của vai trò", perm: "role:read",
  async render(view, { id }) {
    const [role, own, all] = [(await api("/roles/" + id)).data, (await api(`/roles/${id}/permissions`)).data,
      can("permission:read") ? await fetchAll("/permissions") : null];
    const write = can("role:write");
    const edit = () => formDialog("Sửa vai trò " + role.code, [
      { name: "name", label: "Tên vai trò", required: true, value: role.name },
      { name: "description", label: "Mô tả", type: "textarea", wide: true, value: role.description }],
    async (v) => { await api("/roles/" + id, { method: "PUT", body: v }); toast("Đã lưu"); this.render(view, { id }); });

    let body;
    if (!all) body = h("p", {}, own.join(", ") || "Chưa có quyền nào.");
    else {
      const has = new Set(own);
      const byModule = Object.groupBy ? Object.groupBy(all, (p) => p.module) : all.reduce((m, p) => ((m[p.module] ||= []).push(p), m), {});
      const boxes = Object.entries(byModule).map(([mod, ps]) => h("fieldset", { style: "border:1px solid #e4e7ec;border-radius:8px;padding:8px 12px;margin:0 0 8px" },
        h("legend", { style: "font-weight:600;padding:0 4px" }, mod),
        ps.map((p) => h("label", { style: "display:inline-flex;gap:6px;align-items:center;margin:4px 16px 4px 0" },
          h("input", { type: "checkbox", value: p.code, checked: has.has(p.code), disabled: !write }), h("span", { title: p.name }, p.code)))));
      const save = async (ev) => {
        const codes = [...view.querySelectorAll("fieldset input:checked")].map((i) => i.value);
        ev.target.disabled = true;
        try { await api(`/roles/${id}/permissions`, { method: "PUT", body: { permission_codes: codes } }); toast(`Đã lưu ${codes.length} quyền. Người dùng phải đăng nhập lại để nhận quyền mới.`); }
        catch (e) { toast(errorText(e), true); }
        finally { ev.target.disabled = false; }
      };
      body = h("div", {}, boxes, write ? h("div", { class: "row" }, h("span", { class: "sp" }), btn("Lưu quyền", save, "btn pri")) : null);
    }
    view.replaceChildren(
      h("div", { class: "card" }, head(`${role.code} – ${role.name}`, write ? btn("Sửa", edit) : null), h("p", {}, role.description || "")),
      h("div", { class: "card" }, head(`Quyền (${own.length})`), body),
      h("div", {}, btn("‹ Danh sách vai trò", () => go("/roles"))));
  },
});

// ================= DANH MỤC DÙNG CHUNG =================
page({
  path: "/catalogs", title: "Danh mục dùng chung", menu: "Danh mục dùng chung", group: G, perm: "catalog:read",
  render(view) {
    let filters = {};
    const write = can("catalog:write");
    const form = (c = {}) => [
      { name: "catalog_type", label: "Loại danh mục", options: CAT_TYPES, required: true, value: c.catalog_type ?? filters.catalog_type },
      { name: "code", label: "Mã", required: true, value: c.code },
      { name: "name", label: "Tên", required: true, value: c.name },
      { name: "sort_order", label: "Thứ tự", type: "number", min: 0, value: c.sort_order ?? 0 },
    ];
    const toggle = async (c) => {
      try { await api(`/catalogs/${c.catalog_id}/${c.is_active ? "deactivate" : "activate"}`, { method: "POST" }); toast(c.is_active ? "Đã ngừng sử dụng" : "Đã dùng lại"); table.reload(); }
      catch (e) { toast(errorText(e), true); }
    };
    const table = dataTable({
      columns: [{ title: "Loại", render: (r) => catName(r.catalog_type) }, { title: "Mã", key: "code" }, { title: "Tên", key: "name" },
        { title: "Thứ tự", key: "sort_order" },
        { title: "Tình trạng", render: (r) => h("span", { class: "badge " + (r.is_active ? "ok" : "") }, r.is_active ? "Đang dùng" : "Ngừng dùng") },
        ...(write ? [{ title: "", render: (r) => h("span", { class: "row" },
          btn("Sửa", () => formDialog("Sửa danh mục " + r.code, form(r),
            async (v) => { await api("/catalogs/" + r.catalog_id, { method: "PUT", body: v }); toast("Đã lưu"); table.reload(); }), "btn sm"),
          btn(r.is_active ? "Ngừng dùng" : "Dùng lại", () => toggle(r), "btn sm")) }] : [])],
      load: (p) => api("/catalogs", { query: { ...filters, page: p, limit: 20 } }),
    });
    const add = () => formDialog("Thêm danh mục", form(), async (v) => { await api("/catalogs", { method: "POST", body: v }); toast("Đã thêm"); table.reload(); });
    view.replaceChildren(h("div", { class: "card" },
      head("Danh mục dùng chung", write ? btn("+ Thêm danh mục", add, "btn pri") : null),
      filterBar([{ name: "catalog_type", label: "Loại danh mục", options: CAT_TYPES },
        { name: "is_active", label: "Tình trạng", options: [["true", "Đang dùng"], ["false", "Ngừng dùng"]] }], (v) => { filters = v; table.reload(1); }),
      h("p", { class: "empty", style: "text-align:left;padding:0 0 8px" }, "Danh mục không xóa được, chỉ ngừng sử dụng để dữ liệu cũ vẫn tra cứu được."),
      table));
  },
});

// ================= NHẬT KÝ HOẠT ĐỘNG =================
const ACTIONS = ["LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT", "PASSWORD_CHANGE", "USER_CREATE", "USER_UNLOCK", "ROLE_ASSIGN", "ROLE_REVOKE", "ROLE_PERMISSIONS_SET"];
const ACTION_VI = { LOGIN_SUCCESS: "Đăng nhập", LOGIN_FAILED: "Đăng nhập sai", LOGOUT: "Đăng xuất", PASSWORD_CHANGE: "Đổi mật khẩu",
  USER_CREATE: "Thêm người dùng", USER_UNLOCK: "Mở khóa tài khoản", ROLE_ASSIGN: "Gán vai trò", ROLE_REVOKE: "Bỏ vai trò", ROLE_PERMISSIONS_SET: "Đặt quyền vai trò" };

page({
  path: "/audit-logs", title: "Nhật ký hoạt động", menu: "Nhật ký hoạt động", group: G, perm: "audit:read",
  render(view) {
    let filters = {};
    const table = dataTable({
      columns: [{ title: "Thời gian", render: (r) => fmtDateTime(r.performed_at) }, { title: "Người thực hiện", render: (r) => userName(r.user_id) },
        { title: "Hành động", render: (r) => h("span", { class: "badge " + (r.action === "LOGIN_FAILED" ? "bad" : "") }, ACTION_VI[r.action] || r.action) },
        { title: "Đối tượng", render: (r) => [r.resource_type, r.resource_id].filter(Boolean).join(": ") || "—" },
        { title: "Địa chỉ IP", key: "ip_address" }],
      load: (p) => api("/audit-logs", { query: { ...filters, page: p, limit: 20 } }),
    });
    view.replaceChildren(h("div", { class: "card" }, head("Nhật ký hoạt động"),
      filterBar([{ name: "action", label: "Hành động", options: ACTIONS.map((a) => [a, ACTION_VI[a]]) },
        { name: "resource_type", label: "Loại đối tượng", options: [["auth", "Đăng nhập"], ["user", "Người dùng"], ["role", "Vai trò"]] }],
      (v) => { filters = v; table.reload(1); }), table));
  },
});

// ================= ĐỔI MẬT KHẨU (mọi người dùng) =================
page({
  path: "/change-password", title: "Đổi mật khẩu", menu: "Đổi mật khẩu",
  render(view) {
    const err = h("div", { class: "err", role: "alert" });
    const ok = h("button", { class: "btn pri", type: "submit" }, "Đổi mật khẩu");
    const pw = (name, text, ac) => h("label", { class: "f" }, text + " *", h("input", { name, type: "password", required: true, autocomplete: ac, minlength: name === "old_password" ? null : 8 }));
    const form = h("form", { class: "form", style: "grid-template-columns:1fr;max-width:380px" },
      pw("old_password", "Mật khẩu hiện tại", "current-password"), pw("new_password", "Mật khẩu mới (ít nhất 8 ký tự)", "new-password"),
      pw("confirm", "Nhập lại mật khẩu mới", "new-password"), ok);
    form.addEventListener("submit", async (e) => {
      e.preventDefault(); err.textContent = "";
      const { old_password, new_password, confirm } = Object.fromEntries(new FormData(form));
      if (new_password !== confirm) { err.textContent = "Mật khẩu nhập lại không khớp"; return; }
      ok.disabled = true;
      try {
        await api("/auth/change-password", { method: "POST", body: { old_password, new_password } });
        logout("Đã đổi mật khẩu, vui lòng đăng nhập lại bằng mật khẩu mới");
      } catch (x) { err.textContent = errorText(x); ok.disabled = false; }
    });
    view.replaceChildren(h("div", { class: "card" }, h("h2", {}, "Đổi mật khẩu"),
      h("p", {}, "Sau khi đổi, mọi phiên đăng nhập (kể cả máy khác) sẽ bị đăng xuất."), form, err));
  },
});

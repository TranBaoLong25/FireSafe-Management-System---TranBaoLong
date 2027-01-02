// FE service auth – Huỳnh Thúy Hằng (T6-03, T7-02, T7-12, T9-04, T9-06): người dùng, đơn vị, vai trò – quyền, danh mục dùng chung, nhật ký, cấu hình hệ thống, đổi mật khẩu.
import { api, can, logout } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, badge, head, kv, backLink, staticTable, field, values, dataTable, filterBar, formDialog, fmtDateTime, toast, errorText } from "../shared/js/ui.js";
import { fetchAll, unitOptions, userName, facilityOptions, facilityName } from "../shared/js/lookup.js";

const G = "Quản trị";
const USER_ST = [["ACTIVE", "Đang hoạt động"], ["INACTIVE", "Ngừng hoạt động"], ["LOCKED", "Bị khóa"]];
const CAT_TYPES = [["LOAI_SU_CO", "Loại sự cố"], ["MUC_DO_SU_CO", "Mức độ sự cố"], ["DIA_BAN", "Địa bàn"],
  ["LOAI_CO_SO", "Loại cơ sở"], ["LOAI_TAI_LIEU", "Loại tài liệu"]];
const LEVELS = [["BO", "Bộ"], ["TINH", "Tỉnh / thành phố"], ["HUYEN", "Quận / huyện"], ["XA", "Phường / xã"]];
const catName = (t) => (CAT_TYPES.find(([v]) => v === t) || [, t])[1];

const btn = (text, onclick, cls = "btn") => h("button", { class: cls, type: "button", onclick }, text);

const optName = (opts, id) => (id ? (opts?.find(([v]) => v === id)?.[1] ?? id) : "—");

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
        { title: "Trạng thái", render: (r) => badge(r.status, USER_ST) },
      ],
      load: (p, limit = 20) => api("/users", { query: { ...filters, page: p, limit } }),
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
      roleBox.replaceChildren(rs.length ? staticTable(["Mã", "Vai trò", "Phạm vi", "Ngày gán", ""], rs.map((r) => h("tr", {}, h("td", {}, r.code), h("td", {}, r.name),
          h("td", {}, r.scope_type === "FACILITY" ? ["Cơ sở: ", facilityName(r.scope_id)] : r.scope_type ? "Đơn vị: " + optName(units, r.scope_id) : "Toàn hệ thống"),
          h("td", {}, fmtDateTime(r.assigned_at)),
          h("td", {}, can("role:write") ? btn("Bỏ", async () => {
            if (!confirm(`Bỏ vai trò ${r.code} của ${u.username}?`)) return;
            try { await api(`/users/${id}/roles/${r.user_role_id}`, { method: "DELETE" }); toast("Đã bỏ vai trò"); loadRoles(); }
            catch (e) { toast(errorText(e), true); }
          }, "btn sm") : null)))) : h("div", { class: "empty" }, "Chưa có vai trò – người này đăng nhập được nhưng không thấy chức năng nào."));
    };
    const assign = async () => {
      const [roles, facs] = await Promise.all([fetchAll("/roles"), facilityOptions()]);
      if (!facs) toast("Chưa tải được danh sách cơ sở nên chưa gán được vai trò chủ cơ sở", true);
      formDialog("Gán vai trò cho " + u.username, [
        { name: "role_code", label: "Vai trò", options: roles.map((r) => [r.code, `${r.code} – ${r.name}`]), required: true },
        { name: "scope", label: "Phạm vi (chủ cơ sở: chọn cơ sở)", wide: true, empty: "— Toàn hệ thống —", options: [
          ...(facs || []).map(([v, t]) => ["FACILITY:" + v, "Cơ sở: " + t]), ...(units || []).map(([v, t]) => ["UNIT:" + v, "Đơn vị: " + t])] }],
      async ({ role_code, scope }) => {
        if (role_code === "FACILITY_OWNER" && !scope?.startsWith("FACILITY:")) throw new Error("Vai trò chủ cơ sở: hãy chọn cơ sở ở ô Phạm vi");
        const [scope_type, scope_id] = scope?.split(":") ?? [];
        await api(`/users/${id}/roles`, { method: "POST", body: { role_code, scope_type, scope_id } }); toast("Đã gán vai trò"); loadRoles(); }, "Gán");
    };

    view.replaceChildren(backLink("#/users", "Danh sách người dùng"),
      h("div", { class: "card" },
        head(`${u.full_name} (${u.username})`, badge(u.status, USER_ST),
          can("user:write") && locked ? btn("Mở khóa", unlock) : null,
          can("user:write") ? btn("Sửa", edit) : null),
        kv([["Email", u.email], ["Số điện thoại", u.phone], ["Số CCCD", u.id_number], ["Đơn vị", optName(units, u.unit_id)],
          ["Đăng nhập gần nhất", fmtDateTime(u.last_login_at)], ["Số lần nhập sai", String(u.failed_login_count)],
          ["Khóa đến", fmtDateTime(u.locked_until)], ["Ngày tạo", fmtDateTime(u.created_at)]])),
      h("div", { class: "card" }, head("Vai trò", can("role:write") ? btn("+ Gán vai trò", assign, "btn pri") : null), roleBox));
    await loadRoles();
  },
});

// Tên nhóm quyền, tên quyền bằng tiếng Việt (mã quyền vẫn hiện khi rê chuột)
const MODULE_VI = { unit: "Đơn vị", user: "Người dùng", role: "Vai trò", permission: "Danh sách quyền", catalog: "Danh mục dùng chung", audit: "Nhật ký hoạt động",
  resource: "Tài nguyên hệ thống", facility: "Cơ sở", dossier: "Hồ sơ, tài liệu PCCC", equipment: "Thiết bị PCCC", equipment_type: "Loại thiết bị", safety: "Điều kiện an toàn, nguồn nước",
  checklist: "Mẫu phiếu kiểm tra", self_inspection: "Phiếu tự kiểm tra", inspection: "Kế hoạch, đợt kiểm tra", finding: "Tồn tại PCCC", remediation: "Kiến nghị khắc phục",
  violation: "Vi phạm", penalty: "Quyết định xử phạt", incident: "Sự cố cháy nổ, CNCH", gis: "Bản đồ GIS", report: "Báo cáo, thống kê", alert_rule: "Quy tắc cảnh báo",
  notification: "Thông báo", system_config: "Cấu hình hệ thống" };
const ACTION_NAME = { read: "Xem", write: "Thêm, sửa", update_status: "Đổi tình trạng" };
const permName = (p) => ACTION_NAME[p.action] || p.name || p.code;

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
      load: (p, limit = 20) => api("/units", { query: { page: p, limit } }),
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
      load: (p, limit = 20) => api("/roles", { query: { page: p, limit } }),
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
    if (!all) body = h("p", {}, own.join(", ") || "Chưa có quyền nào."); // không có quyền permission:read: chỉ có mã quyền
    else {
      const has = new Set(own);
      const byModule = Object.groupBy ? Object.groupBy(all, (p) => p.module) : all.reduce((m, p) => ((m[p.module] ||= []).push(p), m), {});
      const boxes = Object.entries(byModule).map(([mod, ps]) => h("fieldset", { style: "border:1px solid #e4e7ec;border-radius:8px;padding:8px 12px;margin:0 0 8px" },
        h("legend", { style: "font-weight:600;padding:0 4px" }, MODULE_VI[mod] || mod),
        ps.map((p) => h("label", { style: "display:inline-flex;gap:6px;align-items:center;margin:4px 16px 4px 0", title: p.code },
          h("input", { type: "checkbox", value: p.code, checked: has.has(p.code), disabled: !write }), h("span", {}, permName(p))))));
      const save = async (ev) => {
        const codes = [...view.querySelectorAll("fieldset input:checked")].map((i) => i.value);
        ev.target.disabled = true;
        try { await api(`/roles/${id}/permissions`, { method: "PUT", body: { permission_codes: codes } }); toast(`Đã lưu ${codes.length} quyền. Người dùng phải đăng nhập lại để nhận quyền mới.`); }
        catch (e) { toast(errorText(e), true); }
        finally { ev.target.disabled = false; }
      };
      body = h("div", {}, boxes, write ? h("div", { class: "row" }, h("span", { class: "sp" }), btn("Lưu quyền", save, "btn pri")) : null);
    }
    view.replaceChildren(backLink("#/roles", "Danh sách vai trò"),
      h("div", { class: "card" }, head(`${role.code} – ${role.name}`, write ? btn("Sửa", edit) : null), h("p", {}, role.description || "")),
      h("div", { class: "card" }, head(`Quyền (${own.length})`), body));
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
      load: (p, limit = 20) => api("/catalogs", { query: { ...filters, page: p, limit } }),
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
const RESOURCE_VI = { auth: "Đăng nhập", user: "Người dùng", role: "Vai trò", system_config: "Cấu hình" };
const ACTIONS = ["LOGIN_SUCCESS", "LOGIN_FAILED", "LOGOUT", "PASSWORD_CHANGE", "USER_CREATE", "USER_UNLOCK", "ROLE_ASSIGN", "ROLE_REVOKE", "ROLE_PERMISSIONS_SET", "CONFIG_UPDATE"];
const ACTION_VI = { LOGIN_SUCCESS: "Đăng nhập", LOGIN_FAILED: "Đăng nhập sai", LOGOUT: "Đăng xuất", PASSWORD_CHANGE: "Đổi mật khẩu",
  USER_CREATE: "Thêm người dùng", USER_UNLOCK: "Mở khóa tài khoản", ROLE_ASSIGN: "Gán vai trò", ROLE_REVOKE: "Bỏ vai trò", ROLE_PERMISSIONS_SET: "Đặt quyền vai trò", CONFIG_UPDATE: "Sửa cấu hình" };
const CONFIG_VI = { max_failed_logins: "số lần nhập sai", lock_minutes: "phút khóa tài khoản", idle_minutes: "phút tự đăng xuất" };
const configChange = (r) => Object.keys(r.new_value || {}).map((k) => `${CONFIG_VI[k] || k} ${r.old_value?.[k]} → ${r.new_value[k]}`).join("; ");

page({
  path: "/audit-logs", title: "Nhật ký hoạt động", menu: "Nhật ký hoạt động", group: G, perm: "audit:read",
  render(view) {
    let filters = {};
    const table = dataTable({
      columns: [{ title: "Thời gian", render: (r) => fmtDateTime(r.performed_at) }, { title: "Người thực hiện", render: (r) => userName(r.user_id) },
        { title: "Hành động", render: (r) => h("span", { class: "badge " + (r.action === "LOGIN_FAILED" ? "bad" : "") }, ACTION_VI[r.action] || r.action) },
        { title: "Đối tượng", render: (r) => (r.resource_type === "user" && r.resource_id ? ["Người dùng: ", userName(r.resource_id)]
          : r.action === "CONFIG_UPDATE" ? "Cấu hình: " + configChange(r)
          : [RESOURCE_VI[r.resource_type] || r.resource_type, r.resource_id].filter(Boolean).join(": ") || "—") },
        { title: "Địa chỉ IP", key: "ip_address" }],
      load: (p, limit = 20) => api("/audit-logs", { query: { ...filters, page: p, limit } }),
    });
    view.replaceChildren(h("div", { class: "card" }, head("Nhật ký hoạt động"),
      filterBar([{ name: "action", label: "Hành động", options: ACTIONS.map((a) => [a, ACTION_VI[a]]) },
        { name: "resource_type", label: "Loại đối tượng", options: [["auth", "Đăng nhập"], ["user", "Người dùng"], ["role", "Vai trò"], ["system_config", "Cấu hình"]] }],
      (v) => { filters = v; table.reload(1); }), table));
  },
});

// ================= CẤU HÌNH HỆ THỐNG =================
page({
  path: "/system-config", title: "Cấu hình hệ thống", menu: "Cấu hình hệ thống", group: G, perm: "system_config:write",
  async render(view) {
    const c = (await api("/system-config")).data;
    const err = h("div", { class: "err", role: "alert" });
    const ok = h("button", { class: "btn pri", type: "submit" }, "Lưu cấu hình");
    const num = (name, text, min, max) => {
      const f = field({ name, label: `${text} (${min}–${max})`, type: "number", min, required: true, value: c[name] });
      f.querySelector("input").max = max;
      return f;
    };
    const form = h("form", { class: "form", style: "grid-template-columns:1fr;max-width:420px" },
      num("max_failed_logins", "Số lần nhập sai mật khẩu tối đa", 3, 20), num("lock_minutes", "Thời gian khóa tài khoản, phút", 1, 1440),
      num("idle_minutes", "Tự đăng xuất khi không thao tác, phút", 1, 480), ok);
    form.addEventListener("submit", async (e) => {
      e.preventDefault(); err.textContent = ""; ok.disabled = true;
      try { await api("/system-config", { method: "PUT", body: values(form) }); toast("Đã lưu cấu hình"); }
      catch (x) { err.textContent = errorText(x); } finally { ok.disabled = false; }
    });
    view.replaceChildren(h("div", { class: "card" }, head("Cấu hình hệ thống"),
      h("p", {}, "Áp dụng ngay cho lần đăng nhập tiếp theo; các máy đang mở nhận thời gian tự đăng xuất mới trong vòng 1 phút. Tài khoản đang bị khóa giữ nguyên giờ mở khóa cũ."), form, err));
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

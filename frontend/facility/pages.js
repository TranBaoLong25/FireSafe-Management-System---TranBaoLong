// FE service facility – Huỳnh Trần Duy (T7-04, T7-05): cơ sở, hồ sơ PCCC, tài liệu.
import { api, can } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, dataTable, filterBar, field, toast, fmtDate } from "../shared/js/ui.js";
import { buildXlsx } from "../shared/js/xlsx.js";
import { RISK, FACILITY_STATUS, DOSSIER_STATUS, DOC_STATUS, OWNER_ROLE, PLAN_TYPE, ACTION, ENTITY, FIELD, pill, optionsOf, yesNo, num, fmtNum,
  fmtDateTime, daysUntil, errMsg, head, kv, tbl, empty, facilityTypes, facilityName, saveBlob } from "./common.js";
import { currentTarget, hasStoredFile, canOpen, viewFile, downloadFile, openDocumentForm, openUploadVersion, openVersions } from "./documents.js";

const G = "Cơ sở";
const SORTS = [["-updated_at", "Sửa gần đây"], ["name", "Tên A→Z"], ["code", "Mã A→Z"]];
const confirmBox = (msg) => window.confirm(msg);
const run = (fn) => async () => { try { await fn(); } catch (e) { toast(errMsg(e), true); } };

// ============================ DANH SÁCH CƠ SỞ ============================
page({
  path: "/facilities", title: "Danh sách cơ sở", menu: "Danh sách cơ sở", group: G, perm: "facility:read",
  kpi: { label: "Cơ sở đang quản lý", path: "/facilities" },
  async render(view) {
    const types = await facilityTypes();
    const typeName = Object.fromEntries(types.map((t) => [t.facility_type_id, t.name]));
    let filters = {};
    const holder = h("div");

    const params = () => ({ ...filters });
    const trash = () => filters.only_deleted === "true";

    function buildTable() {
      const cols = [
        { title: "Mã", key: "code" },
        { title: "Tên cơ sở", key: "name" },
        { title: "Loại hình", render: (r) => typeName[r.facility_type_id] || "—" },
        { title: "Địa chỉ", render: (r) => [r.address, r.ward_code, r.district_code, r.province_code].filter(Boolean).join(", ") || "—" },
        { title: "Mức nguy cơ", sort: (r) => ["low", "medium", "high"].indexOf(r.risk_level), render: (r) => pill("risk", r.risk_level) },
        { title: "Trạng thái", render: (r) => pill("facility", r.status) },
      ];
      if (trash()) cols.push({ title: "Đã xóa lúc", render: (r) => fmtDateTime(r.deleted_at) }, { title: "", render: (r) => h("button", { class: "btn sm", type: "button", onclick: run(async () => {
        if (!confirmBox(`Khôi phục "${r.name}" từ thùng rác?`)) return;
        await api(`/facilities/${r.facility_id}/restore`, { method: "POST" }); toast("Đã khôi phục cơ sở"); holder.replaceChildren(buildTable());
      }) }, "Khôi phục") });
      return dataTable({ columns: cols, excel: false, // trang này có nút xuất riêng, nhiều cột hơn
        load: (p, limit = 20) => api("/facilities", { query: { ...params(), page: p, limit } }),
        onRow: trash() ? undefined : (r) => go("/facilities/" + r.facility_id), empty: trash() ? "Thùng rác trống" : "Không có cơ sở nào phù hợp" });
    }
    holder.replaceChildren(buildTable());

    // Xuất Excel: đọc hết các trang của bộ lọc hiện tại (API giới hạn 100 dòng/trang)
    async function exportExcel(ev) {
      const btn = ev.currentTarget; btn.disabled = true;
      try {
        const all = [];
        for (let p = 1; ; p++) {
          const r = await api("/facilities", { query: { ...params(), page: p, limit: 100 } });
          all.push(...r.data);
          if (p >= Math.max(1, Math.ceil((r.meta?.total ?? 0) / 100))) break;
        }
        if (!all.length) { toast("Không có dữ liệu để xuất", true); return; }
        const headers = ["Mã", "Tên", "Loại hình", "Địa chỉ", "Tỉnh", "Quận/Huyện", "Phường/Xã", "Mức nguy cơ", "Trạng thái", "Quản lý PCCC", "Diện tích",
          "Số tầng", "Số lao động", "Ngày bắt đầu hoạt động", "Ngành nghề"];
        const rows = all.map((f) => [f.code, f.name, typeName[f.facility_type_id] || "", f.address || "", f.province_code || "", f.district_code || "", f.ward_code || "",
          RISK[f.risk_level] || "", FACILITY_STATUS[f.status] || "", yesNo(f.is_fire_safety_managed), num(f.total_area), num(f.floors), num(f.employee_count),
          f.operation_start_date ? fmtDate(f.operation_start_date) : "", f.business_line || ""]);
        saveBlob(buildXlsx("Cơ sở", headers, rows), `co-so-pccc-${new Date().toISOString().slice(0, 10)}.xlsx`);
        toast(`Đã xuất ${all.length} cơ sở`);
      } catch (e) { toast(errMsg(e), true); } finally { btn.disabled = false; }
    }

    const fields = [
      { name: "q", label: "Tìm kiếm", placeholder: "Mã, tên, địa chỉ..." },
      { name: "facility_type_id", label: "Loại hình", options: types.map((t) => [t.facility_type_id, t.name]) },
      { name: "risk_level", label: "Mức nguy cơ", options: optionsOf(RISK) },
      { name: "status", label: "Trạng thái", options: optionsOf(FACILITY_STATUS) },
      { name: "is_fire_safety_managed", label: "Quản lý PCCC", options: [["true", "Có"], ["false", "Chưa"]] },
      { name: "sort", label: "Sắp xếp", options: SORTS, empty: "Mới nhất" },
      can("facility:restore") ? { name: "only_deleted", label: "Hiển thị", options: [["true", "Thùng rác"]], empty: "Đang hoạt động" } : null,
    ].filter(Boolean);

    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách cơ sở", h("button", { class: "btn", type: "button", onclick: exportExcel }, "Xuất Excel"),
        can("facility:write") ? h("a", { class: "btn pri", href: "#/facilities/new" }, "+ Thêm cơ sở") : null),
      filterBar(fields, (v) => { filters = v; holder.replaceChildren(buildTable()); }), holder));
  },
});

// ============================ THÊM / SỬA CƠ SỞ ============================
const FORM_FIELDS = [
  { name: "code", label: "Mã cơ sở", required: true }, { name: "name", label: "Tên cơ sở", required: true },
  { name: "facility_type_id", label: "Loại hình", required: true, kind: "type" },
  { name: "risk_level", label: "Mức nguy cơ (trống = theo loại hình)", options: optionsOf(RISK), empty: "(Mặc định theo loại hình)" },
  { name: "status", label: "Trạng thái", options: optionsOf(FACILITY_STATUS), kind: "status" },
  { name: "is_fire_safety_managed", label: "Thuộc diện quản lý PCCC", options: [["true", "Có"], ["false", "Không"]], kind: "bool" },
  { name: "address", label: "Địa chỉ", wide: true },
  { name: "province_code", label: "Mã tỉnh/thành" }, { name: "district_code", label: "Mã quận/huyện" }, { name: "ward_code", label: "Mã phường/xã" },
  { name: "latitude", label: "Vĩ độ (-90..90)", type: "number", step: "any", min: -90, kind: "num" },
  { name: "longitude", label: "Kinh độ (-180..180)", type: "number", step: "any", min: -180, kind: "num" },
  { name: "total_area", label: "Tổng diện tích (m²)", type: "number", step: "any", min: 0, kind: "num" },
  { name: "building_area", label: "Diện tích xây dựng (m²)", type: "number", step: "any", min: 0, kind: "num" },
  { name: "floors", label: "Số tầng", type: "number", step: 1, min: 0, kind: "num" },
  { name: "height", label: "Chiều cao (m)", type: "number", step: "any", min: 0, kind: "num" },
  { name: "employee_count", label: "Số lao động", type: "number", step: 1, min: 0, kind: "num" },
  { name: "operation_start_date", label: "Ngày bắt đầu hoạt động", type: "date" },
  { name: "business_line", label: "Ngành nghề", wide: true },
];

async function facilityForm(view, original) {
  const editing = Boolean(original);
  const types = await facilityTypes();
  const form = h("form", { class: "form", novalidate: true }, FORM_FIELDS.map((f) => {
    let value = original ? original[f.name] : undefined;
    if (f.kind === "bool") value = value === undefined ? "true" : String(Boolean(value));
    if (f.kind === "status") value ??= "active";
    return field({ ...f, value, options: f.kind === "type" ? types.map((t) => [t.facility_type_id, t.name]) : f.options, empty: f.empty });
  }));
  const err = h("div", { class: "err", role: "alert" });

  // Đọc ô nhập: trống -> null; số -> Number; chọn đúng/sai -> boolean
  const read = (f) => {
    const raw = form.elements[f.name].value.trim();
    if (f.kind === "bool") return raw === "true";
    if (raw === "") return null;
    return f.kind === "num" || f.kind === "type" ? Number(raw) : raw;
  };

  async function submit(ev) {
    const btn = ev.currentTarget; err.textContent = "";
    const body = {};
    for (const f of FORM_FIELDS) {
      const v = read(f);
      if (editing) {
        const before = original[f.name] ?? (f.kind === "bool" ? false : null);
        if (!(v === before || (f.kind === "num" && v !== null && before !== null && Number(before) === v))) body[f.name] = v;   // chỉ gửi trường đã đổi
      } else if (v !== null) body[f.name] = v;
    }
    if (editing && !Object.keys(body).length) { toast("Không có thay đổi nào"); return; }
    const missing = editing ? [] : FORM_FIELDS.filter((f) => f.required && body[f.name] === undefined).map((f) => f.label);
    if (missing.length) { err.textContent = "Bắt buộc nhập: " + missing.join(", "); return; }
    btn.disabled = true;
    try {
      const r = editing ? await api("/facilities/" + original.facility_id, { method: "PATCH", body }) : await api("/facilities", { method: "POST", body });
      toast(editing ? "Đã lưu thay đổi" : "Đã thêm cơ sở");
      go("/facilities/" + r.data.facility_id);
    } catch (e) { err.textContent = errMsg(e); } finally { btn.disabled = false; }
  }

  const back = editing ? "#/facilities/" + original.facility_id : "#/facilities";
  view.replaceChildren(
    h("div", { class: "row fac-bar" }, h("a", { class: "btn sm", href: back }, editing ? "‹ Chi tiết cơ sở" : "‹ Danh sách cơ sở")),
    h("div", { class: "card" }, h("h2", {}, editing ? "Sửa cơ sở: " + original.name : "Thêm cơ sở"), form, err,
      h("div", { class: "row fac-actions" }, h("a", { class: "btn", href: back }, "Hủy"),
        h("button", { class: "btn pri", type: "button", onclick: submit }, editing ? "Lưu thay đổi" : "Thêm cơ sở"))));
}

page({ path: "/facilities/new", title: "Thêm cơ sở", perm: "facility:write", render: (view) => facilityForm(view, null) });
page({ path: "/facilities/:id/edit", title: "Sửa cơ sở", perm: "facility:write", async render(view, { id }) { await facilityForm(view, (await api("/facilities/" + id)).data); } });

// ============================ CHI TIẾT CƠ SỞ ============================
page({
  path: "/facilities/:id", title: "Chi tiết cơ sở", perm: "facility:read",
  async render(view, { id }) {
    const f = (await api("/facilities/" + id)).data;
    const type = f.facility_type;

    const remove = run(async () => {
      if (!confirmBox(`Xóa "${f.name}"? Cơ sở được chuyển vào thùng rác và có thể khôi phục.`)) return;
      await api("/facilities/" + id, { method: "DELETE" }); toast("Đã chuyển cơ sở vào thùng rác"); go("/facilities");
    });

    // Hồ sơ PCCC
    const dossierBox = h("div"), trashBox = h("div");
    const showDossiers = () => dossierBox.replaceChildren(f.dossiers.length ? tbl(["Số hồ sơ", "Trạng thái", "Mức đầy đủ", ""], f.dossiers.map((d) => h("tr", {},
      h("td", {}, d.dossier_no || "Hồ sơ #" + d.dossier_id), h("td", {}, pill("dossier", d.status)), h("td", {}, `${d.completeness_percent ?? 0}%`),
      h("td", {}, h("a", { class: "btn sm", href: "#/dossiers/" + d.dossier_id }, "Mở hồ sơ"))))) : empty("Cơ sở chưa có hồ sơ PCCC."));
    showDossiers();
    const createDossier = () => {
      const no = field({ name: "dossier_no", label: "Số hồ sơ (không bắt buộc)", wide: true });
      const dlg = document.createElement("dialog");
      dlg.append(h("div", { class: "dh" }, "Tạo hồ sơ PCCC"), h("div", { class: "db" }, h("div", { class: "form" }, no)),
        h("div", { class: "df" }, h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Hủy"),
          h("button", { class: "btn pri", type: "button", onclick: run(async () => {
            const body = { facility_id: Number(id) }; const v = no.querySelector("input").value.trim(); if (v) body.dossier_no = v;
            const r = await api("/dossiers", { method: "POST", body }); dlg.close(); toast("Đã tạo hồ sơ"); go("/dossiers/" + r.data.dossier_id);
          }) }, "Tạo hồ sơ")));
      dlg.addEventListener("close", () => dlg.remove()); document.body.append(dlg); dlg.showModal();
    };
    const loadTrash = run(async () => {
      const rows = (await api("/dossiers", { query: { facility_id: id, only_deleted: "true", limit: 100 } })).data;
      trashBox.replaceChildren(rows.length ? tbl(["Hồ sơ", "Đã xóa lúc", ""], rows.map((d) => h("tr", {}, h("td", {}, d.dossier_no || "Hồ sơ #" + d.dossier_id),
        h("td", {}, fmtDateTime(d.deleted_at)), h("td", {}, h("button", { class: "btn sm", type: "button", onclick: run(async () => {
          await api(`/dossiers/${d.dossier_id}/restore`, { method: "POST" }); toast("Đã khôi phục hồ sơ"); location.reload();
        }) }, "Khôi phục"))))) : empty("Không có hồ sơ đã xóa."));
    });

    // Chủ sở hữu (tên tổ chức tra riêng, lỗi thì hiện mã)
    const ownerBox = h("div", {}, empty("Đang tải…"));
    (async () => {
      let orgs = {};
      try { orgs = Object.fromEntries((await api("/organizations", { query: { limit: 100 } })).data.map((o) => [o.organization_id, o.name])); } catch { /* bỏ qua */ }
      ownerBox.replaceChildren(f.owners.length ? tbl(["Chủ sở hữu", "Vai trò", "Từ ngày", "Đến ngày"], f.owners.map((o) => h("tr", {},
        h("td", {}, o.organization_id ? orgs[o.organization_id] || "Tổ chức #" + o.organization_id : "Người dùng #" + o.owner_user_id),
        h("td", {}, OWNER_ROLE[o.role] || o.role), h("td", {}, fmtDate(o.from_date)), h("td", {}, fmtDate(o.to_date))))) : empty("Chưa có chủ sở hữu."));
    })();

    // Lịch sử thay đổi
    const historyBox = h("div");
    const show = (v) => (v === null || v === undefined || v === "" ? "(trống)" : String(RISK[v] || FACILITY_STATUS[v] || DOSSIER_STATUS[v] || v));
    if (can("audit:read")) {
      api(`/facilities/${id}/history`, { query: { limit: 50 } }).then((r) => historyBox.replaceChildren(r.data.length ? h("div", {}, r.data.map((x) => h("div", { class: "fac-hist" },
        h("b", {}, `${ACTION[x.action] || x.action} ${(ENTITY[x.entity_type] || x.entity_type).toLowerCase()} #${x.entity_id}`),
        h("span", { class: "fac-mut" }, ` · ${fmtDateTime(x.created_at)} · người dùng #${x.actor_id ?? "?"}`),
        x.changes && typeof x.changes === "object" && !Array.isArray(x.changes) ? h("div", { class: "fac-diff" },
          Object.entries(x.changes).map(([k, v]) => `${FIELD[k] || k}: ${show(v[0])} → ${show(v[1])}`).join(" · ")) : null))) : empty("Chưa có lịch sử.")))
        .catch((e) => historyBox.replaceChildren(h("div", { class: "err" }, errMsg(e))));
    }

    view.replaceChildren(
      h("div", { class: "row fac-bar" }, h("a", { class: "btn sm", href: "#/facilities" }, "‹ Danh sách cơ sở")),
      h("div", { class: "card" }, head(f.name, pill("risk", f.risk_level), pill("facility", f.status),
        can("facility:write") ? h("a", { class: "btn", href: `#/facilities/${id}/edit` }, "Sửa") : null,
        can("facility:delete") ? h("button", { class: "btn", type: "button", onclick: remove }, "Xóa") : null),
      kv([["Mã cơ sở", f.code], ["Loại hình", type?.name], ["Thuộc diện quản lý PCCC", yesNo(f.is_fire_safety_managed)],
        ["Địa chỉ", [f.address, f.ward_code, f.district_code, f.province_code].filter(Boolean).join(", ")],
        ["Vĩ độ / Kinh độ", f.latitude != null && f.longitude != null ? `${f.latitude}, ${f.longitude}` : null],
        ["Tổng diện tích", f.total_area != null ? fmtNum(f.total_area, " m²") : null], ["Diện tích xây dựng", f.building_area != null ? fmtNum(f.building_area, " m²") : null],
        ["Số tầng", f.floors], ["Chiều cao", f.height != null ? fmtNum(f.height, " m") : null], ["Số lao động", f.employee_count],
        ["Ngày bắt đầu hoạt động", fmtDate(f.operation_start_date)], ["Ngành nghề", f.business_line], ["Cập nhật lần cuối", fmtDateTime(f.updated_at)]])),
      h("div", { class: "card" }, head("Hồ sơ PCCC", can("dossier:write") ? h("button", { class: "btn pri", type: "button", onclick: createDossier }, "+ Tạo hồ sơ") : null),
        dossierBox, can("dossier:restore") ? h("div", { class: "fac-mt" }, h("button", { class: "btn sm", type: "button", onclick: loadTrash }, "Xem hồ sơ đã xóa"), trashBox) : null),
      h("div", { class: "card" }, head("Chủ sở hữu"), ownerBox),
      h("div", { class: "card" }, head("Người liên hệ"), f.contacts.length ? tbl(["Họ tên", "Chức vụ", "Điện thoại", "Email", ""], f.contacts.map((c) => h("tr", {},
        h("td", {}, c.full_name), h("td", {}, c.position || "—"), h("td", {}, c.phone || "—"), h("td", {}, c.email || "—"),
        h("td", {}, c.is_primary ? h("span", { class: "badge info" }, "Đầu mối chính") : "")))) : empty("Chưa có người liên hệ.")),
      h("div", { class: "card" }, head("Phương án chữa cháy"), f.fire_fighting_plans.length ? tbl(["Loại phương án", "Ngày phê duyệt", "Tần suất diễn tập", "Diễn tập gần nhất"],
        f.fire_fighting_plans.map((p) => h("tr", {}, h("td", {}, PLAN_TYPE[p.plan_type] || p.plan_type), h("td", {}, fmtDate(p.approved_date)),
          h("td", {}, p.drill_frequency || "—"), h("td", {}, fmtDate(p.last_drill_date))))) : empty("Chưa có phương án chữa cháy.")),
      can("audit:read") ? h("div", { class: "card" }, head("Lịch sử thay đổi"), historyBox) : null);
  },
});

// ============================ DANH SÁCH HỒ SƠ PCCC ============================
page({
  path: "/dossiers", title: "Hồ sơ PCCC", menu: "Hồ sơ PCCC", group: G, perm: "dossier:read",
  render(view) {
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Số hồ sơ", render: (r) => r.dossier_no || "Hồ sơ #" + r.dossier_id },
        { title: "Cơ sở", render: (r) => facilityName(r.facility_id) },
        { title: "Trạng thái", render: (r) => pill("dossier", r.status) },
        { title: "Mức đầy đủ", render: (r) => `${r.completeness_percent ?? 0}%` },
        { title: "Rà soát gần nhất", render: (r) => fmtDateTime(r.last_reviewed_at) },
      ],
      load: (p, limit = 20) => api("/dossiers", { query: { ...filters, page: p, limit } }),
      onRow: (r) => go("/dossiers/" + r.dossier_id), empty: "Chưa có hồ sơ nào",
    });
    view.replaceChildren(h("div", { class: "card" }, head("Hồ sơ PCCC của các cơ sở"),
      filterBar([{ name: "status", label: "Trạng thái", options: optionsOf(DOSSIER_STATUS) }], (v) => { filters = v; table.reload(1); }), table));
  },
});

// ============================ HỒ SƠ PCCC + TÀI LIỆU ============================
page({
  path: "/dossiers/:id", title: "Hồ sơ PCCC", perm: "dossier:read",
  async render(view, { id }) {
    const dossier = (await api("/dossiers/" + id)).data;
    const types = (await api("/document-types", { query: { limit: 100 } })).data;
    const typeName = Object.fromEntries(types.map((t) => [t.document_type_id, t.name]));
    const canWrite = can("dossier:write");
    let filters = {};
    const holder = h("div");
    const info = h("div");
    const trash = () => filters.only_deleted === "true";

    const showInfo = () => info.replaceChildren(kv([["Trạng thái", pill("dossier", dossier.status)],
      ["Mức đầy đủ", h("span", {}, `${dossier.completeness_percent ?? 0}%`, h("div", { class: "fac-progress" },
        h("div", { style: `width:${Math.min(Number(dossier.completeness_percent) || 0, 100)}%` })))],
      ["Rà soát gần nhất", fmtDateTime(dossier.last_reviewed_at)]]));
    showInfo();

    const reload = () => holder.replaceChildren(buildTable());

    function expiryCell(d) {
      if (!d.expiry_date) return "—";
      const left = daysUntil(d.expiry_date);
      return h("span", {}, fmtDate(d.expiry_date), " ", left < 0 ? h("span", { class: "badge bad" }, "Đã hết hạn") : left <= 30 ? h("span", { class: "badge warn" }, `Còn ${left} ngày`) : null);
    }
    function actions(d) {
      const t = currentTarget(d), b = (label, fn) => h("button", { class: "btn sm", type: "button", onclick: run(fn) }, label);
      if (trash()) return can("dossier:restore") ? b("Khôi phục", async () => { await api(`/documents/${d.document_id}/restore`, { method: "POST" }); toast("Đã khôi phục tài liệu"); reload(); }) : "";
      return h("div", { class: "row" }, canOpen(t) ? b("Xem", () => viewFile(t)) : null, hasStoredFile(d.file_url) ? b("Tải xuống", () => downloadFile(t)) : null,
        canWrite ? b("Tải bản mới", () => openUploadVersion({ doc: d, onDone: reload })) : null, b("Phiên bản", () => openVersions({ doc: d })),
        canWrite ? b("Sửa", () => openDocumentForm({ dossierId: Number(id), doc: d, types, onDone: reload })) : null,
        can("dossier:delete") ? b("Xóa", async () => {
          if (!confirmBox(`Xóa "${d.title}"? Tài liệu vào thùng rác và có thể khôi phục.`)) return;
          await api("/documents/" + d.document_id, { method: "DELETE" }); toast("Đã chuyển tài liệu vào thùng rác"); reload();
        }) : null);
    }
    function buildTable() {
      return dataTable({
        name: "Tài liệu PCCC",
        columns: [
          { title: "Tiêu đề", key: "title" }, { title: "Loại", render: (r) => typeName[r.document_type_id] || "—" }, { title: "Số hiệu", key: "document_no" },
          { title: "Ngày cấp", render: (r) => fmtDate(r.issue_date) }, { title: "Hết hạn", render: expiryCell }, { title: "Trạng thái", render: (r) => pill("doc", r.status) },
          { title: "Bản", sort: (r) => r.version, render: (r) => (r.file_url ? "v" + r.version : "—") },
          { title: "File", render: (r) => (r.file_name ? h("span", {}, r.file_name, h("br"), h("small", { class: "fac-mut" }, r.file_size ? `${(r.file_size / 1024).toFixed(1)} KB` : "")) : r.file_url ? "Liên kết ngoài" : "Chưa có file") },
          { title: "", render: actions }],
        load: (p, limit = 20) => api("/documents", { query: { ...filters, dossier_id: id, page: p, limit, sort: "-document_id" } }),
        empty: trash() ? "Thùng rác trống" : "Chưa có tài liệu nào" });
    }
    reload();

    const editDossier = () => {
      const f = [field({ name: "dossier_no", label: "Số hồ sơ", value: dossier.dossier_no }), field({ name: "status", label: "Trạng thái", required: true, options: optionsOf(DOSSIER_STATUS), value: dossier.status }),
        field({ name: "completeness_percent", label: "Mức đầy đủ (%)", type: "number", min: 0, step: "any", value: dossier.completeness_percent ?? 0 })];
      const form = h("form", { class: "form" }, f), err = h("div", { class: "err", role: "alert" });
      const dlg = document.createElement("dialog");
      dlg.append(h("div", { class: "dh" }, "Sửa hồ sơ"), h("div", { class: "db" }, form, err), h("div", { class: "df" },
        h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Hủy"),
        h("button", { class: "btn pri", type: "button", onclick: async (ev) => {
          ev.currentTarget.disabled = true; err.textContent = "";
          try {
            const pct = form.elements.completeness_percent.value;
            const r = await api("/dossiers/" + id, { method: "PATCH", body: { dossier_no: form.elements.dossier_no.value.trim() || null, status: form.elements.status.value, completeness_percent: pct === "" ? 0 : Number(pct) } });
            Object.assign(dossier, r.data); showInfo(); dlg.close(); toast("Đã lưu hồ sơ");
          } catch (e) { err.textContent = errMsg(e); } finally { ev.currentTarget.disabled = false; }
        } }, "Lưu")));
      dlg.addEventListener("close", () => dlg.remove()); document.body.append(dlg); dlg.showModal();
    };
    const deleteDossier = run(async () => {
      if (!confirmBox("Xóa hồ sơ này? Hồ sơ và tài liệu bên trong vào thùng rác, có thể khôi phục.")) return;
      await api("/dossiers/" + id, { method: "DELETE" }); toast("Đã xóa hồ sơ"); go("/facilities/" + dossier.facility_id);
    });

    view.replaceChildren(
      h("div", { class: "row fac-bar" }, h("a", { class: "btn sm", href: "#/facilities/" + dossier.facility_id }, "‹ Về cơ sở"),
        h("span", { class: "fac-mut" }, "Cơ sở: "), facilityName(dossier.facility_id)),
      h("div", { class: "card" }, head(dossier.dossier_no || "Hồ sơ #" + id, canWrite ? h("button", { class: "btn", type: "button", onclick: editDossier }, "Sửa hồ sơ") : null,
        can("dossier:delete") ? h("button", { class: "btn", type: "button", onclick: deleteDossier }, "Xóa hồ sơ") : null), info),
      h("div", { class: "card" }, head("Tài liệu", canWrite ? h("button", { class: "btn pri", type: "button", onclick: () => openDocumentForm({ dossierId: Number(id), types, onDone: reload }) }, "+ Thêm tài liệu") : null),
        filterBar([{ name: "q", label: "Tìm kiếm", placeholder: "Tiêu đề, số hiệu..." }, { name: "document_type_id", label: "Loại", options: types.map((t) => [t.document_type_id, t.name]) },
          { name: "status", label: "Trạng thái", options: optionsOf(DOC_STATUS) },
          can("dossier:restore") ? { name: "only_deleted", label: "Hiển thị", options: [["true", "Thùng rác"]], empty: "Đang hoạt động" } : null].filter(Boolean),
        (v) => { filters = v; reload(); }), holder));
  },
});

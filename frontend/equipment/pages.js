// FE service equipment – T7-06, T7-07 (Phạm Ngọc Dưỡng): UC04 Quản lý điều kiện an toàn PCCC.
//   /equipment : Thiết bị | Lịch sử bảo dưỡng | Giấy kiểm định
//   /safety    : Điều kiện an toàn (đánh giá đạt / không đạt) | Nguồn nước | Sắp tới hạn bảo dưỡng
// Tuần 8: thanh cảnh báo bảo dưỡng ở đầu hai trang, nhãn "Quá hạn / Còn N ngày" trong bảng thiết bị,
//         ô số liệu trên trang chủ; sửa lỗi khi ghép giao diện (danh sách cơ sở trống hoặc quá 100 cơ sở).
import { api, can } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, dataTable, filterBar, formDialog, fmtDate, fmtMoney, toast, errorText } from "../shared/js/ui.js";

const G = "Thiết bị";

/* ---------- Nhãn tiếng Việt (giá trị enum của backend) ---------- */
const L = {
  status: { ACTIVE: "Đang hoạt động", BROKEN: "Hỏng", NEEDS_REPLACEMENT: "Cần thay thế" },
  mtype: { PERIODIC: "Định kỳ", REPAIR: "Sửa chữa", INSPECTION: "Kiểm tra", REPLACEMENT: "Thay thế" },
  mresult: { PASS: "Đạt", FAIL: "Không đạt" },
  wtype: { HYDRANT: "Trụ nước", TANK: "Bể chứa", POND: "Ao hồ", RIVER_STREAM: "Sông suối", OTHER: "Khác" },
  wstatus: { USABLE: "Dùng được", LIMITED: "Hạn chế", BROKEN: "Hỏng" },
  comp: { NOT_ASSESSED: "Chưa đánh giá", PASS: "Đạt", FAIL: "Không đạt" },
  overall: { PASS: "Đạt", FAIL: "Không đạt", INCOMPLETE: "Chưa đủ để kết luận" },
  due: { OVERDUE: "Quá hạn", DUE_SOON: "Sắp tới hạn" },
};
const GROUPS = { FIRE_EXTINGUISHING_EQUIPMENT: "Phương tiện chữa cháy", FIRE_ALARM_SYSTEM: "Hệ thống báo cháy", FIRE_FIGHTING_SYSTEM: "Hệ thống chữa cháy",
  WATER_SUPPLY: "Nguồn nước chữa cháy", EVACUATION_ROUTE: "Lối thoát nạn", ELECTRICAL_SYSTEM: "Hệ thống điện liên quan PCCC" };
const opts = (map) => Object.entries(map);
// Màu theo class có sẵn trong app.css: ok / warn / bad / info (không màu = xám)
const TONE = {
  ACTIVE: "ok", USABLE: "ok", PASS: "ok", BROKEN: "bad", FAIL: "bad", OVERDUE: "bad",
  NEEDS_REPLACEMENT: "warn", LIMITED: "warn", DUE_SOON: "warn", INCOMPLETE: "warn",
};
const tag = (text, tone = "") => h("span", { class: "badge " + tone }, text);
const stTag = (code, labels) => tag(labels[code] || code, TONE[code]);
const link = (url, text) => (url && /^https?:\/\//i.test(url) ? h("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, text) : url || "—");

/* ---------- Dùng chung trong file ---------- */
const head = (title, ...right) => h("div", { class: "row", style: "margin-bottom:12px" }, h("h2", { style: "margin:0" }, title), h("span", { class: "sp" }), ...right);
const kv = (pairs) => h("dl", { class: "kv" }, pairs.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v ?? "—")]));
const addBtn = (text, onclick) => h("button", { class: "btn pri", type: "button", onclick }, text);
const smBtn = (text, onclick) => h("button", { class: "btn sm", type: "button", onclick }, text);
const intFields = (v, keys) => { for (const k of keys) if (v[k] !== undefined && v[k] !== null) v[k] = Number(v[k]); return v; };
// formDialog bỏ qua ô trống; khi SỬA, ô tùy chọn bị xóa trắng thì gửi null để xóa giá trị cũ
const withClears = (v, fields, init) => { for (const f of fields) if (!f.required && init[f.name] != null && v[f.name] === undefined) v[f.name] = null; return v; };
const utcDateTime = (s) => { // backend lưu giờ UTC không kèm múi giờ
  if (!s) return "—";
  const d = new Date(/[zZ]$|[+-]\d\d:?\d\d$/.test(s) ? s : s + "Z");
  return isNaN(d) ? String(s) : d.toLocaleString("vi-VN");
};
function daysUntil(dateStr) {
  if (!dateStr) return null;
  const [y, m, d] = String(dateStr).slice(0, 10).split("-").map(Number);
  const t = new Date(); t.setHours(0, 0, 0, 0);
  return Math.round((new Date(y, m - 1, d) - t) / 86400000);
}
const daysText = (n) => (n === null ? "" : n < 0 ? `quá ${-n} ngày` : n === 0 ? "hôm nay" : `còn ${n} ngày`);
const emptyPage = (limit) => ({ data: [], meta: { page: 1, limit, total: 0 } });

function simpleTable(columns, rows, empty) {
  if (!rows.length) return h("div", { class: "empty" }, empty);
  return h("div", { class: "tbox" }, h("table", { class: "t" },
    h("thead", {}, h("tr", {}, columns.map((c) => h("th", { scope: "col" }, c.title)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, columns.map((c) => h("td", {}, c.render(r))))))));
}

function infoDialog(title, ...content) {
  const dlg = h("dialog", { "aria-label": title }, h("div", { class: "dh" }, title), h("div", { class: "db" }, content),
    h("div", { class: "df" }, h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Đóng")));
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

// Nhóm nút chuyển nội dung trong một trang
function tabs(defs, initial) {
  const list = defs.filter((d) => d.show !== false);
  if (!list.length) return h("div", { class: "empty" }, "Bạn không có quyền xem nội dung này.");
  const body = h("div"), btns = list.map((d) => h("button", { class: "btn", type: "button", onclick: () => open(d) }, d.label));
  const open = (d) => { btns.forEach((b, i) => { b.className = list[i] === d ? "btn pri" : "btn"; }); body.replaceChildren(d.build()); };
  open(list.find((d) => d.label === initial) || list[0]);
  const el = h("div", {}, h("div", { class: "row", style: "margin-bottom:14px" }, btns), body);
  el.show = (label) => { const d = list.find((x) => x.label === label); if (d) open(d); };
  return el;
}

/* ---------- Tra cứu: cơ sở (service facility), loại thiết bị, mã thiết bị ---------- */
let FAC = null;                 // danh sách chọn cơ sở, null nếu không có quyền facility:read
const facCache = new Map();
async function facilityOptions() {
  if (!can("facility:read")) return null;
  try {
    const rows = [];
    for (let p = 1; p <= 20; p++) { // API cơ sở giới hạn 100 dòng mỗi trang: đọc hết các trang
      const r = await api("/facilities", { query: { page: p, limit: 100 } });
      rows.push(...r.data);
      if (!r.data.length || rows.length >= (r.meta?.total ?? 0)) break;
    }
    // Chưa có cơ sở nào: dùng ô nhập mã cơ sở thay vì ô chọn trống (không thể tạo thiết bị)
    return rows.length ? rows.map((f) => [f.facility_id, `${f.code} – ${f.name}`]) : null;
  } catch { return null; }
}
function facilityName(id) {
  const el = h("span", {}, "Cơ sở #" + id);
  if (id == null || !can("facility:read")) return el;
  if (!facCache.has(id)) facCache.set(id, api("/facilities/" + id).then((r) => r.data.name).catch(() => null));
  facCache.get(id).then((n) => { if (n) el.textContent = n; });
  return el;
}
const facField = (extra = {}) => (FAC ? { name: "facility_id", label: "Cơ sở", options: FAC, ...extra }
  : { name: "facility_id", label: "Mã cơ sở (ID)", type: "number", min: 1, ...extra });

let TYPES = [];
const typeName = (id) => (TYPES.find((t) => t.equipment_type_id === id) || {}).name || "#" + id;
const typeOptions = () => TYPES.map((t) => [t.equipment_type_id, `${t.code} – ${t.name}`]);
async function loadTypes() {
  try { TYPES = (await api("/equipment-types", { query: { limit: 100 } })).data; } catch { TYPES = []; }
}

const eqCache = new Map();      // equipment_id -> thiết bị, để hiện mã thay vì #id
async function loadEquipment(ids) {
  const miss = [...new Set(ids)].filter((i) => i != null && !eqCache.has(i));
  await Promise.all(miss.map(async (i) => { try { eqCache.set(i, (await api("/equipment/" + i)).data); } catch { eqCache.set(i, null); } }));
}
const eqCode = (id) => (eqCache.get(id) ? eqCache.get(id).code : "#" + id);
async function idByCode(code) {
  const row = (await api("/equipment", { query: { code: code.trim(), limit: 1 } })).data[0];
  return row ? row.equipment_id : null;
}
// Lọc / nhập theo MÃ thiết bị (backend cần equipment_id): đổi mã -> id
async function withEquipmentId(filters, limit) {
  const { equipment_code, ...rest } = filters;
  if (!equipment_code) return rest;
  const id = await idByCode(equipment_code);
  return id == null ? null : { ...rest, equipment_id: id };
}

/* ---------- Cảnh báo bảo dưỡng (UC04): thiết bị quá hạn hoặc sắp tới hạn ---------- */
const WARN_DAYS = 30; // cùng số ngày mặc định ALERT_MAINTENANCE_DAYS của backend
let refreshAlert = () => {}; // gọi sau khi đổi dữ liệu thiết bị để thanh cảnh báo đếm lại
let wantDueTab = false;      // bấm "Xem danh sách" ở /equipment thì /safety mở sẵn tab Sắp tới hạn

// Nhãn cạnh ngày bảo dưỡng kế tiếp. Chỉ thiết bị đang hoạt động (giống tác vụ cảnh báo của backend).
function dueBadge(dateStr, status) {
  const n = status === "ACTIVE" ? daysUntil(dateStr) : null;
  if (n === null || n > WARN_DAYS) return null;
  return n < 0 ? tag(`Quá hạn ${-n} ngày`, "bad") : tag(n === 0 ? "Đến hạn hôm nay" : `Còn ${n} ngày`, "warn");
}

async function loadAlert(box, onView) {
  if (!can("equipment:read")) { box.replaceChildren(); return; }
  try {
    const r = await api("/equipment/due-maintenance", { query: { days: WARN_DAYS, status: "ACTIVE", page: 1, limit: 100 } });
    const rows = r.data, total = r.meta?.total ?? rows.length;
    const over = rows.filter((x) => x.state === "OVERDUE").length;
    const capped = over === rows.length && total > rows.length; // quá 100 thiết bị quá hạn: chỉ đếm được tới 100
    const soon = capped ? 0 : Math.max(total - over, 0);
    const parts = [];
    if (over) parts.push(`${over}${capped ? "+" : ""} thiết bị đã quá hạn bảo dưỡng`);
    if (soon) parts.push(`${soon} thiết bị sắp tới hạn trong ${WARN_DAYS} ngày tới`);
    const tone = over ? "bad" : soon ? "warn" : "ok";
    box.replaceChildren(h("div", { class: "row", role: over ? "alert" : "status",
      style: `margin-bottom:14px;padding:10px 14px;border-radius:10px;font-weight:600;background:var(--${tone}-bg);color:var(--${tone})` },
    h("span", {}, (parts.length ? "⚠ " : "✓ ") + (parts.join(" · ") || `Không có thiết bị nào tới hạn bảo dưỡng trong ${WARN_DAYS} ngày tới`)),
    h("span", { class: "sp" }), parts.length && onView ? h("button", { class: "btn sm", type: "button", onclick: onView }, "Xem danh sách") : null));
  } catch { box.replaceChildren(); } // không tải được cảnh báo thì ẩn, không chặn phần còn lại của trang
}

function alertBanner(onView) {
  const box = h("div");
  refreshAlert = () => loadAlert(box, onView);
  refreshAlert();
  return box;
}

/* ======================= TRANG 1: /equipment ======================= */
const equipmentFields = (editing, init = {}) => [
  ...(editing ? [] : [{ name: "code", label: "Mã thiết bị", required: true }, facField({ required: true, value: init.facility_id })]),
  { name: "name", label: "Tên thiết bị", required: true, value: init.name },
  { name: "equipment_type_id", label: "Loại thiết bị", options: typeOptions(), required: true, value: init.equipment_type_id },
  { name: "status", label: "Tình trạng", options: opts(L.status), required: true, value: init.status || "ACTIVE" },
  { name: "manufacturer", label: "Hãng sản xuất", value: init.manufacturer },
  { name: "model", label: "Model", value: init.model },
  { name: "serial_number", label: "Số seri", value: init.serial_number },
  { name: "location_description", label: "Vị trí lắp đặt", value: init.location_description, wide: true },
  { name: "latitude", label: "Vĩ độ", type: "number", step: "any", value: init.latitude },
  { name: "longitude", label: "Kinh độ", type: "number", step: "any", value: init.longitude },
  { name: "manufacture_date", label: "Ngày sản xuất", type: "date", value: init.manufacture_date },
  { name: "install_date", label: "Ngày lắp đặt", type: "date", value: init.install_date },
  { name: "warranty_expiry_date", label: "Hết hạn bảo hành", type: "date", value: init.warranty_expiry_date },
  { name: "next_maintenance_date", label: "Ngày bảo dưỡng kế tiếp", type: "date", value: init.next_maintenance_date },
  { name: "qr_code", label: "Mã QR", value: init.qr_code },
];

function showEquipment(row) {
  api("/equipment/" + row.equipment_id).then((r) => {
    const e = r.data, certs = e.certificates || [];
    infoDialog("Chi tiết thiết bị " + e.code, kv([
      ["Tên", e.name], ["Loại", e.equipment_type ? e.equipment_type.name : typeName(e.equipment_type_id)],
      ["Cơ sở", facilityName(e.facility_id)], ["Tình trạng", stTag(e.status, L.status)],
      ["Hãng / model", [e.manufacturer, e.model].filter(Boolean).join(" / ") || null], ["Số seri", e.serial_number],
      ["Vị trí", e.location_description], ["Tọa độ", e.latitude != null && e.longitude != null ? `${e.latitude}, ${e.longitude}` : null],
      ["Ngày sản xuất", e.manufacture_date && fmtDate(e.manufacture_date)], ["Ngày lắp đặt", e.install_date && fmtDate(e.install_date)],
      ["Hết hạn bảo hành", e.warranty_expiry_date && fmtDate(e.warranty_expiry_date)],
      ["Bảo dưỡng kế tiếp", e.next_maintenance_date && fmtDate(e.next_maintenance_date)], ["Mã QR", e.qr_code]]),
    h("h3", { style: "margin:16px 0 8px" }, "Giấy kiểm định"),
    simpleTable([{ title: "Số giấy", render: (c) => c.certificate_no }, { title: "Ngày cấp", render: (c) => (c.issued_date ? fmtDate(c.issued_date) : "—") },
      { title: "Hết hạn", render: (c) => (c.expiry_date ? fmtDate(c.expiry_date) : "—") }, { title: "Cơ quan cấp", render: (c) => c.issuing_body || "—" }],
    certs, "Chưa có giấy kiểm định."));
  }).catch((e) => toast(errorText(e), true));
}

function equipmentTab() {
  let filters = {}, table;
  const add = () => formDialog("Thêm thiết bị", equipmentFields(false), async (v) => {
    await api("/equipment", { method: "POST", body: intFields(v, ["equipment_type_id", "facility_id"]) });
    toast("Đã thêm thiết bị"); table.reload(); refreshAlert();
  });
  const addType = () => formDialog("Thêm loại thiết bị", [
    { name: "code", label: "Mã loại", required: true }, { name: "category", label: "Nhóm hạng mục", options: opts(GROUPS), required: true },
    { name: "name", label: "Tên loại thiết bị", required: true, wide: true },
    { name: "maintenance_cycle_days", label: "Chu kỳ bảo dưỡng (ngày)", type: "number", min: 1 }, { name: "standard_ref", label: "Tiêu chuẩn tham chiếu" }],
  async (v) => { await api("/equipment-types", { method: "POST", body: v }); await loadTypes(); toast("Đã thêm loại thiết bị"); });
  const edit = (r) => { const fs = equipmentFields(true, r);
    formDialog("Sửa thiết bị " + r.code, fs, async (v) => {
      await api("/equipment/" + r.equipment_id, { method: "PATCH", body: intFields(withClears(v, fs, r), ["equipment_type_id"]) });
      toast("Đã cập nhật thiết bị"); table.reload(); refreshAlert();
    }); };
  const status = (r) => formDialog("Tình trạng của " + r.code, [{ name: "status", label: "Tình trạng", options: opts(L.status), required: true, value: r.status }],
    async (v) => { await api(`/equipment/${r.equipment_id}/status`, { method: "PATCH", body: { status: v.status } }); toast("Đã đổi tình trạng"); table.reload(); refreshAlert(); }, "Cập nhật");
  table = dataTable({
    columns: [
      { title: "Mã", render: (r) => h("b", { style: "white-space:nowrap" }, r.code) }, { title: "Tên thiết bị", key: "name" },
      { title: "Loại", render: (r) => typeName(r.equipment_type_id) }, { title: "Cơ sở", render: (r) => facilityName(r.facility_id) },
      { title: "Vị trí", render: (r) => r.location_description || "—" }, { title: "Tình trạng", render: (r) => stTag(r.status, L.status) },
      { title: "Bảo dưỡng kế tiếp", render: (r) => (r.next_maintenance_date
        ? h("div", { style: "display:flex;gap:6px;align-items:center;flex-wrap:wrap" }, h("span", { style: "white-space:nowrap" }, fmtDate(r.next_maintenance_date)), dueBadge(r.next_maintenance_date, r.status))
        : "—") },
      { title: "", render: (r) => h("div", { class: "row", style: "flex-wrap:nowrap" }, smBtn("Chi tiết", () => showEquipment(r)),
        can("equipment:write") ? smBtn("Sửa", () => edit(r)) : null,
        can("equipment:update_status") ? smBtn("Đổi tình trạng", () => status(r)) : null) },
    ],
    load: (p) => api("/equipment", { query: { ...filters, page: p, limit: 20 } }),
    empty: "Chưa có thiết bị nào",
  });
  return h("div", {},
    h("div", { class: "row", style: "margin-bottom:12px" }, h("span", { class: "sp" }),
      can("equipment_type:write") ? h("button", { class: "btn", type: "button", onclick: addType }, "+ Loại thiết bị") : null,
      can("equipment:write") ? addBtn("+ Thêm thiết bị", add) : null),
    filterBar([{ name: "q", label: "Tìm kiếm (mã, tên, seri, vị trí)" }, facField({ required: false, empty: "— Tất cả —" }),
      { name: "equipment_type_id", label: "Loại", options: typeOptions() }, { name: "status", label: "Tình trạng", options: opts(L.status) }],
    (v) => { filters = v; table.reload(1); }), table);
}

function maintenanceTab() {
  let filters = {}, table;
  const add = () => formDialog("Ghi một lần bảo dưỡng", [
    { name: "equipment_code", label: "Mã thiết bị", required: true },
    { name: "maintenance_date", label: "Ngày bảo dưỡng", type: "date", required: true },
    { name: "maintenance_type", label: "Loại bảo dưỡng", options: opts(L.mtype), required: true },
    { name: "performed_by", label: "Người / đơn vị thực hiện" },
    { name: "result", label: "Kết quả", options: opts(L.mresult), empty: "— chưa ghi —" },
    { name: "cost", label: "Chi phí (đồng)", type: "number", min: 0, step: "any" },
    { name: "next_due_date", label: "Bảo dưỡng kế tiếp (trống = cộng chu kỳ của loại thiết bị)", type: "date", wide: true },
    { name: "attachment_url", label: "Đường dẫn biên bản / ảnh", wide: true }],
  async (v) => {
    const id = await idByCode(v.equipment_code);
    if (id == null) throw new Error(`Không tìm thấy thiết bị có mã "${v.equipment_code}"`);
    delete v.equipment_code;
    await api("/equipment-maintenances", { method: "POST", body: { equipment_id: id, ...v } });
    toast("Đã ghi bảo dưỡng, ngày bảo dưỡng kế tiếp được cập nhật"); table.reload(); refreshAlert();
  });
  table = dataTable({
    columns: [
      { title: "Ngày", render: (r) => fmtDate(r.maintenance_date) }, { title: "Thiết bị", render: (r) => h("b", {}, eqCode(r.equipment_id)) },
      { title: "Loại", render: (r) => L.mtype[r.maintenance_type] || r.maintenance_type }, { title: "Thực hiện bởi", render: (r) => r.performed_by || "—" },
      { title: "Kết quả", render: (r) => (r.result ? stTag(r.result, L.mresult) : "—") }, { title: "Chi phí", render: (r) => fmtMoney(r.cost) },
      { title: "Bảo dưỡng kế tiếp", render: (r) => (r.next_due_date ? fmtDate(r.next_due_date) : "—") }, { title: "Tài liệu", render: (r) => link(r.attachment_url, "Mở") },
    ],
    load: async (p) => {
      const q = await withEquipmentId(filters);
      if (!q) return emptyPage(20);
      const r = await api("/equipment-maintenances", { query: { ...q, page: p, limit: 20 } });
      await loadEquipment(r.data.map((x) => x.equipment_id));
      return r;
    },
    empty: "Chưa có lịch sử bảo dưỡng. Lịch sử chỉ được thêm mới, không sửa hoặc xóa.",
  });
  return h("div", {},
    h("div", { class: "row", style: "margin-bottom:12px" }, h("span", { class: "sp" }), can("equipment:write") ? addBtn("+ Ghi bảo dưỡng", add) : null),
    filterBar([{ name: "equipment_code", label: "Mã thiết bị" }, { name: "maintenance_type", label: "Loại", options: opts(L.mtype) },
      { name: "result", label: "Kết quả", options: opts(L.mresult) }, { name: "maintenance_date_from", label: "Từ ngày", type: "date" },
      { name: "maintenance_date_to", label: "Đến ngày", type: "date" }], (v) => { filters = v; table.reload(1); }), table);
}

const certFields = (editing, init = {}) => [
  ...(editing ? [] : [{ name: "equipment_code", label: "Mã thiết bị", required: true }]),
  { name: "certificate_no", label: "Số giấy kiểm định", required: true, value: init.certificate_no },
  { name: "issued_date", label: "Ngày cấp", type: "date", value: init.issued_date },
  { name: "expiry_date", label: "Ngày hết hạn", type: "date", value: init.expiry_date },
  { name: "issuing_body", label: "Cơ quan cấp", value: init.issuing_body },
  { name: "file_url", label: "Đường dẫn file giấy", value: init.file_url, wide: true },
];
function certState(expiry) {
  const n = daysUntil(expiry);
  if (n === null) return "—";
  if (n < 0) return tag(`Hết hạn (${daysText(n)})`, "bad");
  if (n <= 60) return tag(`Sắp hết hạn (${daysText(n)})`, "warn");
  return tag("Còn hạn", "ok");
}
function certificateTab() {
  let filters = {}, table;
  const add = () => formDialog("Thêm giấy kiểm định", certFields(false), async (v) => {
    const id = await idByCode(v.equipment_code);
    if (id == null) throw new Error(`Không tìm thấy thiết bị có mã "${v.equipment_code}"`);
    delete v.equipment_code;
    await api("/equipment-certificates", { method: "POST", body: { equipment_id: id, ...v } });
    toast("Đã thêm giấy kiểm định"); table.reload();
  });
  const edit = (r) => { const fs = certFields(true, r);
    formDialog("Sửa giấy " + r.certificate_no, fs, async (v) => {
      await api("/equipment-certificates/" + r.certificate_id, { method: "PATCH", body: withClears(v, fs, r) });
      toast("Đã cập nhật giấy kiểm định"); table.reload();
    }); };
  const del = async (r) => {
    if (!confirm(`Xóa giấy kiểm định ${r.certificate_no}?`)) return;
    try { await api("/equipment-certificates/" + r.certificate_id, { method: "DELETE" }); toast("Đã xóa giấy kiểm định"); table.reload(); }
    catch (e) { toast(errorText(e), true); }
  };
  table = dataTable({
    columns: [
      { title: "Số giấy", render: (r) => h("b", {}, r.certificate_no) }, { title: "Thiết bị", render: (r) => eqCode(r.equipment_id) },
      { title: "Ngày cấp", render: (r) => (r.issued_date ? fmtDate(r.issued_date) : "—") }, { title: "Ngày hết hạn", render: (r) => (r.expiry_date ? fmtDate(r.expiry_date) : "—") },
      { title: "Hiệu lực", render: (r) => certState(r.expiry_date) }, { title: "Cơ quan cấp", render: (r) => r.issuing_body || "—" },
      { title: "File", render: (r) => link(r.file_url, "Mở") },
      { title: "", render: (r) => (can("equipment:write") ? h("div", { class: "row", style: "flex-wrap:nowrap" }, smBtn("Sửa", () => edit(r)), smBtn("Xóa", () => del(r))) : "") },
    ],
    load: async (p) => {
      const q = await withEquipmentId(filters);
      if (!q) return emptyPage(20);
      const r = await api("/equipment-certificates", { query: { ...q, page: p, limit: 20 } });
      await loadEquipment(r.data.map((x) => x.equipment_id));
      return r;
    },
    empty: "Chưa có giấy kiểm định nào",
  });
  return h("div", {},
    h("div", { class: "row", style: "margin-bottom:12px" }, h("span", { class: "sp" }), can("equipment:write") ? addBtn("+ Thêm giấy kiểm định", add) : null),
    filterBar([{ name: "equipment_code", label: "Mã thiết bị" }, { name: "certificate_no", label: "Số giấy" },
      { name: "expiry_date_from", label: "Hết hạn từ", type: "date" }, { name: "expiry_date_to", label: "Hết hạn đến", type: "date" }],
    (v) => { filters = v; table.reload(1); }), table);
}

page({
  path: "/equipment", title: "Thiết bị, bảo dưỡng", menu: "Thiết bị, bảo dưỡng", group: G, perm: "equipment:read",
  kpi: { label: "Thiết bị quá hạn / sắp tới hạn bảo dưỡng", path: "/equipment/due-maintenance", query: { days: WARN_DAYS, status: "ACTIVE" } },
  async render(view) {
    [FAC] = await Promise.all([facilityOptions(), loadTypes()]);
    view.replaceChildren(h("div", { class: "card" }, head("Thiết bị PCCC"),
      alertBanner(() => { wantDueTab = true; go("/safety"); }),
      tabs([{ label: "Thiết bị", build: equipmentTab }, { label: "Lịch sử bảo dưỡng", build: maintenanceTab }, { label: "Giấy kiểm định", build: certificateTab }])));
  },
});

/* ======================= TRANG 2: /safety ======================= */
function assessmentTab() {
  const out = h("div", {}, h("div", { class: "empty" }, "Chọn cơ sở rồi bấm Lọc để xem kết quả đánh giá."));
  let cur = null;

  async function load() {
    out.replaceChildren(h("div", { class: "empty" }, "Đang tải…"));
    try {
      const d = (await api("/safety-assessments/" + cur.facility_id, { query: { facility_type_id: cur.facility_type_id } })).data, c = d.counts;
      out.replaceChildren(
        h("div", { class: "row", style: "margin-bottom:12px" }, h("b", {}, "Kết luận chung:"), stTag(d.overall_result, L.overall),
          h("span", { class: "sp" }), h("span", {}, `Đạt ${c.passed} · Không đạt ${c.failed} · Chưa đánh giá ${c.not_assessed} · Tổng ${c.total}`)),
        simpleTable([
          { title: "Mã", render: (i) => h("b", { style: "white-space:nowrap" }, i.code) }, { title: "Điều kiện an toàn", render: (i) => i.name }, { title: "Nhóm", render: (i) => i.category },
          { title: "Kết quả", render: (i) => stTag(i.compliance_status, L.comp) }, { title: "Đánh giá lúc", render: (i) => utcDateTime(i.assessed_at) },
          { title: "Ghi chú", render: (i) => i.note || "—" }, { title: "Minh chứng", render: (i) => link(i.evidence_url, "Mở") },
          { title: "", render: (i) => (can("safety:write") ? h("div", { class: "row", style: "flex-wrap:nowrap" },
            smBtn("Đạt", () => assess(i, "PASS")), smBtn("Không đạt", () => assess(i, "FAIL"))) : "") },
        ], d.items, "Danh mục chưa có điều kiện nào (hoặc không điều kiện nào áp dụng cho loại cơ sở này)."));
    } catch (e) { out.replaceChildren(h("div", { class: "empty err" }, errorText(e))); }
  }

  function assess(item, status) {
    const fs = [{ name: "note", label: "Ghi chú", type: "textarea", wide: true, value: item.note },
      { name: "evidence_url", label: "Đường dẫn minh chứng", wide: true, value: item.evidence_url }];
    formDialog(`${status === "PASS" ? "Đánh giá ĐẠT" : "Đánh giá KHÔNG ĐẠT"}: ${item.code} – ${item.name}`, fs, async (v) => {
      withClears(v, fs, item);
      await api(`/safety-assessments/${cur.facility_id}/conditions/${item.safety_condition_id}`,
        { method: "PUT", body: { compliance_status: status, note: v.note ?? null, evidence_url: v.evidence_url ?? null } });
      toast("Đã lưu đánh giá"); load();
    }, "Lưu đánh giá");
  }

  const addCondition = () => formDialog("Thêm điều kiện an toàn vào danh mục (áp dụng mọi loại cơ sở)", [
    { name: "code", label: "Mã điều kiện", required: true }, { name: "category", label: "Nhóm", required: true },
    { name: "name", label: "Tên điều kiện", required: true, wide: true },
    { name: "description", label: "Mô tả", type: "textarea", wide: true }, { name: "legal_basis", label: "Căn cứ pháp lý", type: "textarea", wide: true }],
  async (v) => { await api("/safety-conditions", { method: "POST", body: v }); toast("Đã thêm điều kiện"); if (cur) load(); });

  return h("div", {},
    h("div", { class: "row", style: "margin-bottom:12px" }, h("span", { class: "sp" }), can("safety:write") ? addBtn("+ Thêm điều kiện vào danh mục", addCondition) : null),
    filterBar([facField({ required: false, empty: "— Chọn cơ sở —" }), { name: "facility_type_id", label: "Loại cơ sở (tuỳ chọn, ID)", type: "number", min: 1 }], (v) => {
      if (!v.facility_id) { cur = null; out.replaceChildren(h("div", { class: "empty" }, "Chọn cơ sở rồi bấm Lọc để xem kết quả đánh giá.")); return; }
      cur = { facility_id: Number(v.facility_id), facility_type_id: v.facility_type_id }; load();
    }), out);
}

const waterFields = (init = {}) => [
  { name: "source_type", label: "Loại nguồn nước", options: opts(L.wtype), required: true, value: init.source_type || "HYDRANT" },
  { name: "status", label: "Tình trạng", options: opts(L.wstatus), required: true, value: init.status || "USABLE" },
  facField({ label: FAC ? "Cơ sở (trống = nguồn nước công cộng)" : "Mã cơ sở (trống = nguồn nước công cộng)", required: false, empty: "— Công cộng —", value: init.facility_id, wide: true }),
  { name: "capacity", label: "Dung tích (m³)", type: "number", min: 0, step: "any", value: init.capacity },
  { name: "flow_rate", label: "Lưu lượng (l/s)", type: "number", min: 0, step: "any", value: init.flow_rate },
  { name: "latitude", label: "Vĩ độ (nhập cả vĩ độ và kinh độ, hoặc để trống cả hai)", type: "number", step: "any", value: init.latitude },
  { name: "longitude", label: "Kinh độ", type: "number", step: "any", value: init.longitude },
];
function waterTab() {
  let filters = {}, table;
  const add = () => formDialog("Thêm nguồn nước chữa cháy", waterFields(), async (v) => {
    await api("/water-sources", { method: "POST", body: intFields(v, ["facility_id"]) }); toast("Đã thêm nguồn nước"); table.reload();
  });
  const edit = (r) => { const fs = waterFields(r);
    formDialog(`Sửa nguồn nước #${r.water_source_id}`, fs, async (v) => {
      await api("/water-sources/" + r.water_source_id, { method: "PATCH", body: intFields(withClears(v, fs, r), ["facility_id"]) });
      toast("Đã cập nhật nguồn nước"); table.reload();
    }); };
  const del = async (r) => {
    if (!confirm(`Xóa nguồn nước #${r.water_source_id}?`)) return;
    try { await api("/water-sources/" + r.water_source_id, { method: "DELETE" }); toast("Đã xóa nguồn nước"); table.reload(); }
    catch (e) { toast(errorText(e), true); }
  };
  table = dataTable({
    columns: [
      { title: "Mã", render: (r) => "#" + r.water_source_id }, { title: "Loại", render: (r) => L.wtype[r.source_type] || r.source_type },
      { title: "Thuộc", render: (r) => (r.facility_id == null ? tag("Công cộng", "info") : facilityName(r.facility_id)) },
      { title: "Dung tích (m³)", render: (r) => r.capacity ?? "—" }, { title: "Lưu lượng (l/s)", render: (r) => r.flow_rate ?? "—" },
      { title: "Tọa độ", render: (r) => (r.latitude != null && r.longitude != null ? `${r.latitude}, ${r.longitude}` : "—") },
      { title: "Tình trạng", render: (r) => stTag(r.status, L.wstatus) },
      { title: "", render: (r) => (can("safety:write") ? h("div", { class: "row", style: "flex-wrap:nowrap" }, smBtn("Sửa", () => edit(r)), smBtn("Xóa", () => del(r))) : "") },
    ],
    load: (p) => api("/water-sources", { query: { ...filters, page: p, limit: 20 } }),
    empty: "Chưa có nguồn nước nào",
  });
  return h("div", {},
    h("div", { class: "row", style: "margin-bottom:12px" }, h("span", { class: "sp" }), can("safety:write") ? addBtn("+ Thêm nguồn nước", add) : null),
    filterBar([facField({ required: false, empty: "— Tất cả —" }), { name: "is_public", label: "Phạm vi", options: [["true", "Công cộng"], ["false", "Của cơ sở"]] },
      { name: "source_type", label: "Loại", options: opts(L.wtype) }, { name: "status", label: "Tình trạng", options: opts(L.wstatus) }],
    (v) => { filters = v; table.reload(1); }), table);
}

function dueTab() {
  let filters = { days: WARN_DAYS, status: "ACTIVE" }, table; // mặc định như thanh cảnh báo: chỉ thiết bị đang hoạt động
  table = dataTable({
    columns: [
      { title: "Mã", render: (r) => h("b", { style: "white-space:nowrap" }, r.code) }, { title: "Tên thiết bị", key: "name" },
      { title: "Loại", render: (r) => r.equipment_type_name || typeName(r.equipment_type_id) }, { title: "Cơ sở", render: (r) => facilityName(r.facility_id) },
      { title: "Vị trí", render: (r) => r.location_description || "—" }, { title: "Hạn bảo dưỡng", render: (r) => fmtDate(r.next_maintenance_date) },
      { title: "Còn lại", render: (r) => daysText(r.days_left) }, { title: "Trạng thái", render: (r) => stTag(r.state, L.due) },
    ],
    load: (p) => api("/equipment/due-maintenance", { query: { ...filters, page: p, limit: 20 } }),
    empty: "Không có thiết bị nào quá hạn hoặc sắp tới hạn bảo dưỡng",
  });
  return h("div", {},
    filterBar([{ name: "days", label: "Xem trước (ngày)", type: "number", min: 0, value: 30 },
      { name: "include_overdue", label: "Thiết bị đã quá hạn", options: [["true", "Có"], ["false", "Không"]], empty: "Có (mặc định)" },
      facField({ required: false, empty: "— Tất cả —" }), { name: "status", label: "Tình trạng", options: opts(L.status), value: "ACTIVE", empty: "— Tất cả —" }],
    // "Xóa lọc" gửi {} và đưa các ô về mặc định (Đang hoạt động): bộ lọc phải theo mặc định đó
    (v) => { filters = Object.keys(v).length ? { days: WARN_DAYS, ...v } : { days: WARN_DAYS, status: "ACTIVE" }; table.reload(1); }), table);
}

page({
  path: "/safety", title: "Điều kiện an toàn, nguồn nước", menu: "Điều kiện an toàn, nguồn nước", group: G, perm: ["safety:read", "equipment:read"],
  async render(view) {
    [FAC] = await Promise.all([facilityOptions(), loadTypes()]);
    const DUE = "Sắp tới hạn bảo dưỡng";
    const t = tabs([{ label: "Điều kiện an toàn", build: assessmentTab, show: can("safety:read") }, { label: "Nguồn nước", build: waterTab, show: can("safety:read") },
      { label: DUE, build: dueTab, show: can("equipment:read") }], wantDueTab ? DUE : undefined);
    wantDueTab = false;
    view.replaceChildren(h("div", { class: "card" }, head("An toàn PCCC và nguồn nước"), alertBanner(() => t.show(DUE)), t));
  },
});

// Dùng chung trong FE facility: nhãn tiếng Việt, huy hiệu, định dạng, hộp thoại và tải file có token.
import { api, session } from "../shared/js/api.js";
import { h, fmtDate } from "../shared/js/ui.js";

export const RISK = { low: "Thấp", medium: "Trung bình", high: "Cao" };
export const FACILITY_STATUS = { active: "Hoạt động", suspended: "Tạm ngừng", closed: "Đã đóng" };
export const DOSSIER_STATUS = { complete: "Đầy đủ", incomplete: "Chưa đầy đủ", needs_review: "Cần rà soát" };
export const DOC_STATUS = { valid: "Còn hiệu lực", expired: "Hết hạn", revoked: "Thu hồi" };
export const OWNER_ROLE = { owner: "Chủ cơ sở", manager: "Người quản lý", fire_safety_officer: "Cán bộ PCCC" };
export const PLAN_TYPE = { facility: "Cấp cơ sở", police: "Cơ quan Công an", rescue: "Cứu nạn, cứu hộ" };
export const ACTION = { CREATE: "Tạo", UPDATE: "Sửa", DELETE: "Xóa", RESTORE: "Khôi phục", UPLOAD: "Tải file lên" };
export const ENTITY = { facility: "Cơ sở", dossier: "Hồ sơ", document: "Tài liệu", document_version: "Phiên bản", facility_owner: "Chủ sở hữu",
  facility_contact: "Người liên hệ", fire_fighting_plan: "Phương án chữa cháy" };
export const FIELD = {
  code: "Mã", name: "Tên", facility_type_id: "Loại hình", risk_level: "Mức nguy cơ", is_fire_safety_managed: "Quản lý PCCC",
  address: "Địa chỉ", province_code: "Mã tỉnh", district_code: "Mã quận huyện", ward_code: "Mã phường xã", latitude: "Vĩ độ", longitude: "Kinh độ",
  total_area: "Tổng diện tích", building_area: "Diện tích xây dựng", floors: "Số tầng", height: "Chiều cao", employee_count: "Số lao động",
  operation_start_date: "Ngày bắt đầu hoạt động", business_line: "Ngành nghề", status: "Trạng thái", dossier_no: "Số hồ sơ",
  completeness_percent: "Mức đầy đủ (%)", title: "Tiêu đề", document_type_id: "Loại tài liệu", document_no: "Số hiệu", issue_date: "Ngày cấp",
  expiry_date: "Ngày hết hạn", issuing_authority: "Nơi cấp", file_name: "Tên file", change_note: "Ghi chú",
};

const TONE = {
  risk: { low: "ok", medium: "warn", high: "bad" },
  facility: { active: "ok", suspended: "warn" },
  dossier: { complete: "ok", incomplete: "warn", needs_review: "info" },
  doc: { valid: "ok", expired: "bad" },
};
const LABELS = { risk: RISK, facility: FACILITY_STATUS, dossier: DOSSIER_STATUS, doc: DOC_STATUS };

/** Huy hiệu theo loại: pill("risk", "high"). Dùng class .badge của giao diện chung. */
export function pill(kind, value) {
  if (!value) return "—";
  return h("span", { class: "badge " + (TONE[kind][value] || "") }, LABELS[kind][value] || value);
}

export const optionsOf = (map) => Object.entries(map);
export const yesNo = (v) => (v ? "Có" : "Không");
export const num = (v) => (v === null || v === undefined || v === "" ? null : Number(v));
export const fmtNum = (v, unit = "") => (v == null || v === "" ? "—" : Number(v).toLocaleString("vi-VN") + unit);
export const fmtSize = (b) => (b == null ? "—" : b < 1024 ? b + " B" : b < 1048576 ? (b / 1024).toFixed(1) + " KB" : (b / 1048576).toFixed(1) + " MB");

/** Giờ từ server là UTC nhưng không có chữ Z, thêm vào để trình duyệt đổi đúng sang giờ máy. */
export function fmtDateTime(v) {
  if (!v) return "—";
  const text = /[zZ]|[+-]\d\d:?\d\d$/.test(v) ? v : v + "Z";
  return new Date(text).toLocaleString("vi-VN");
}

export function daysUntil(dateText) {
  const [y, m, d] = dateText.split("-").map(Number);
  const now = new Date();
  return Math.round((Date.UTC(y, m - 1, d) - Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())) / 86400000);
}

/** Lỗi API -> chuỗi. Server trả details dạng {trường: lỗi}; có nhãn tiếng Việt cho từng trường. */
export function errMsg(e) {
  const d = e.details;
  if (d && typeof d === "object" && !Array.isArray(d)) {
    return (e.message || "Có lỗi xảy ra") + "\n" + Object.entries(d).map(([k, v]) => `• ${FIELD[k] || k}: ${[].concat(v).join("; ")}`).join("\n");
  }
  if (Array.isArray(d)) return (e.message || "Có lỗi xảy ra") + "\n" + d.map((x) => `• ${x.field || ""}: ${x.message}`).join("\n");
  return e.message || "Có lỗi xảy ra";
}

/** Tiêu đề + nút bên phải (giống mẫu incident-gis). */
export const head = (title, ...right) => h("div", { class: "row fac-bar" }, h("h2", { class: "fac-title" }, title), h("span", { class: "sp" }), ...right);
export const kv = (pairs) => h("dl", { class: "kv" }, pairs.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v === null || v === undefined || v === "" ? "—" : v)]));
export const tbl = (headers, rows) => h("div", { class: "tbox" }, h("table", { class: "t" },
  h("thead", {}, h("tr", {}, headers.map((t) => h("th", { scope: "col" }, t)))), h("tbody", {}, rows)));
export const empty = (text) => h("div", { class: "empty" }, text);

/** Hộp thoại tự dựng (cho xem file, danh sách phiên bản...): footer là các nút. */
export function openDialog(title, body, footer = [], { wide = false, onClose } = {}) {
  const dlg = h("dialog", { "aria-label": title, class: wide ? "fac-wide" : null },
    h("div", { class: "dh" }, title), h("div", { class: "db" }, body), h("div", { class: "df" }, footer));
  dlg.addEventListener("close", () => { dlg.remove(); if (onClose) onClose(); });
  document.body.append(dlg);
  dlg.showModal();
  return dlg;
}

// ---- Tải file: api() chung chỉ đọc JSON nên file (PDF/ảnh) tải riêng, vẫn gắn token ----
export async function fetchBlob(path) {
  const get = () => fetch("/api/v1" + path, { headers: { Authorization: "Bearer " + session.access } });
  let res = await get();
  if (res.status === 401) {                       // hết hạn token: gọi 1 API nhẹ để api() tự làm mới rồi thử lại
    await api("/facility-types", { query: { limit: 1 } });
    res = await get();
  }
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw Object.assign(new Error(data?.error?.message || `Lỗi ${res.status}`), { status: res.status });
  }
  return res.blob();
}

export function saveBlob(blob, fileName) {
  const url = URL.createObjectURL(blob);
  const a = Object.assign(document.createElement("a"), { href: url, download: fileName });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 10000);
}

export { fmtDate };

// ---- Tên theo mã (nhớ lại để khỏi gọi lặp) ----
let typeCache;
export const facilityTypes = () => (typeCache ??= api("/facility-types", { query: { limit: 100 } }).then((r) => r.data).catch((e) => { typeCache = undefined; throw e; }));
const facilityNames = new Map();
export function facilityName(id) {
  const el = h("span", {}, "Cơ sở #" + id);
  if (id == null) return el;
  if (!facilityNames.has(id)) facilityNames.set(id, api("/facilities/" + id).then((r) => r.data.name).catch(() => null));
  facilityNames.get(id).then((n) => { if (n) el.textContent = n; });
  return el;
}

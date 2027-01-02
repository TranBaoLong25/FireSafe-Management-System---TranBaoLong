// Tra cứu dùng chung giữa các service: tên cơ sở (facility), tên người dùng, đơn vị (auth). Có nhớ đệm, không có quyền thì hiện mã.
import { api, can } from "./api.js";
import { h } from "./ui.js";

// Đọc hết các trang của 1 danh sách (API giới hạn 100 dòng / trang)
export async function fetchAll(path, query = {}) {
  const out = [];
  for (let p = 1; p <= 50; p++) {
    const r = await api(path, { query: { ...query, page: p, limit: 100 } });
    out.push(...r.data);
    if (!r.data.length || out.length >= (r.meta?.total ?? 0)) break;
  }
  return out;
}

// .ready: bảng chờ có tên rồi mới sắp xếp / xuất Excel.
// Gán tên vào 1 thẻ span khi có kết quả: lazyName(cache, id, "Cơ sở #", () => promise)
function lazyName(cache, id, fallback, load) {
  const el = h("span", {}, fallback);
  if (id == null) return el;
  if (!cache.has(id)) cache.set(id, load().catch(() => null));
  el.ready = cache.get(id).then((n) => { if (n) el.textContent = n; });
  return el;
}

// ---- Cơ sở ----
const facNames = new Map();
// Danh sách chọn cơ sở [[id, "mã – tên"]]; null nếu không có quyền hoặc chưa có cơ sở nào (khi đó dùng ô nhập mã)
export async function facilityOptions() {
  if (!can("facility:read")) return null;
  try {
    const rows = await fetchAll("/facilities");
    for (const f of rows) facNames.set(f.facility_id, Promise.resolve(f.name));
    return rows.length ? rows.map((f) => [f.facility_id, `${f.code} – ${f.name}`]) : null;
  } catch { return null; }
}
export const facilityName = (id) => (can("facility:read")
  ? lazyName(facNames, id, "Cơ sở #" + id, () => api("/facilities/" + id).then((r) => r.data.name)) : h("span", {}, "Cơ sở #" + id));
// Ô chọn cơ sở cho formDialog / filterBar
export const facilityField = (opts, extra = {}) => (opts ? { name: "facility_id", label: "Cơ sở", options: opts, ...extra }
  : { name: "facility_id", label: "Mã cơ sở (ID)", type: "number", min: 1, ...extra });
// Loại hình cơ sở [[id, "mã – tên"]]
export async function facilityTypeOptions() {
  if (!can("facility:read")) return null;
  try { return (await fetchAll("/facility-types")).map((t) => [t.facility_type_id, `${t.code} – ${t.name}`]); } catch { return null; }
}

// ---- Người dùng, đơn vị (auth, mã UUID) ----
const userNames = new Map();
export const userName = (id) => (id && can("user:read")
  ? lazyName(userNames, id, String(id).slice(0, 8) + "…", () => api("/users/" + id).then((r) => r.data.full_name || r.data.username))
  : h("span", {}, id ? String(id).slice(0, 8) + "…" : "—"));
export async function unitOptions() {
  if (!can("unit:read")) return null;
  try { return (await fetchAll("/units")).map((u) => [u.unit_id, `${u.code} – ${u.name}`]); } catch { return null; }
}

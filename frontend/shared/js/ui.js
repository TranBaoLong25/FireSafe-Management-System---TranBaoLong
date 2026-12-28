// Bộ thành phần giao diện dùng chung (T7-01 sẽ mở rộng thêm: sắp xếp, xuất Excel...).

// replaceChildren()/append() của trình duyệt in chữ "null" khi truyền vào null/false (vd: can("x") ? nút : null).
// Bỏ qua các giá trị đó cho mọi màn hình, giống cách h() đang làm.
for (const name of ["replaceChildren", "append"]) {
  const orig = Element.prototype[name];
  Element.prototype[name] = function (...nodes) { return orig.apply(this, nodes.filter((n) => n != null && n !== false)); };
}
export function h(tag, attrs = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k === "class") el.className = v;
    else if (k === "html") el.innerHTML = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const c of kids.flat()) if (c != null && c !== false) el.append(c instanceof Node ? c : String(c));
  return el;
}

// Ngày giờ hiển thị thống nhất: dd/mm/yyyy và dd/mm/yyyy HH:mm theo giờ Việt Nam.
// Giờ server trả về không kèm múi giờ (vd "2026-12-27T14:18:50") là giờ UTC.
const VN = { timeZone: "Asia/Ho_Chi_Minh" };
const asDate = (v) => (v instanceof Date ? v : new Date(/[zZ]$|[+-]\d\d:?\d\d$/.test(v) ? v : v + "Z"));
const pad = (n) => String(n).padStart(2, "0");
export const fmtDate = (v) => {
  if (!v) return "—";
  const m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(v);                    // ngày thuần (DATE) – không đổi múi giờ
  if (m) return `${m[3]}/${m[2]}/${m[1]}`;
  const d = asDate(v);
  return isNaN(d) ? String(v) : d.toLocaleDateString("en-GB", VN);
};
export const fmtDateTime = (v) => {
  if (!v) return "—";
  const d = asDate(v);
  if (isNaN(d)) return String(v);
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { ...VN, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23" })
    .formatToParts(d).map((x) => [x.type, x.value]));
  return `${p.day}/${p.month}/${p.year} ${pad(p.hour)}:${p.minute}`;
};
export const fmtMoney = (v) => (v == null ? "—" : Number(v).toLocaleString("vi-VN") + " đ");
export const today = () => new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10); // ngày theo giờ Việt Nam
export const label = (s) => (s || "—").replaceAll("_", " ").toLowerCase().replace(/^./, (c) => c.toUpperCase());

// Màu nhãn trạng thái dùng chung cho cả 5 service: ok (xanh) / warn (vàng) / bad (đỏ) / info (xanh dương), còn lại xám.
const TONE = { ok: ["ĐÃ_KHẮC_PHỤC", "ĐÃ_XỬ_LÝ", "ĐÃ_NỘP", "APPROVED", "ĐÃ_DẬP_TẮT", "ĐÃ_KẾT_LUẬN", "ACTIVE", "PASS", "USABLE", "RECEIVED", "COMPLETED", "SIGNED", "valid", "active", "complete", "low"],
  warn: ["CHỜ_KHẮC_PHỤC", "CHỜ_XÁC_MINH", "ĐANG_XỬ_LÝ", "TRUNG_BÌNH", "CHƯA_NỘP", "PENDING_APPROVAL", "TIẾP_NHẬN", "SUBMITTED", "IN_PROGRESS",
    "NEEDS_REPLACEMENT", "LIMITED", "DUE_SOON", "INCOMPLETE", "MAINTENANCE", "suspended", "incomplete", "medium"],
  bad: ["QUÁ_HẠN", "NGHIÊM_TRỌNG", "CHUYỂN_XỬ_LÝ_VI_PHẠM", "LOCKED", "FAIL", "ĐÌNH_CHỈ", "BROKEN", "OVERDUE", "CANCELLED", "REJECTED", "expired", "high"],
  info: ["MỚI", "MỚI_GHI_NHẬN", "NHẸ", "DRAFT", "needs_review"] };
// badge(mã, nhãn?, màu?): nhãn là object {MÃ: "Tên"} hoặc mảng [[MÃ, "Tên"]]; không truyền thì tự đổi mã thành chữ.
export function badge(v, labels, tone) {
  if (v == null || v === "") return "—";
  const map = Array.isArray(labels) ? Object.fromEntries(labels) : labels || {};
  const t = tone ?? (Object.keys(TONE).find((k) => TONE[k].includes(v)) || "");
  return h("span", { class: "badge " + t }, map[v] ?? label(v));
}

// Tiêu đề khối + các nút bên phải
export const head = (title, ...right) => h("div", { class: "row", style: "margin-bottom:12px" }, h("h2", { style: "margin:0" }, title), h("span", { class: "sp" }), ...right);
// Bảng 2 cột "nhãn – giá trị" của trang chi tiết
export const kv = (pairs) => h("dl", { class: "kv" }, pairs.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v === null || v === undefined || v === "" ? "—" : v)]));
// Nút quay lại, luôn đặt ở đầu trang: backLink("#/users", "Danh sách người dùng")
export const backLink = (href, text) => h("div", { class: "row", style: "margin-bottom:12px" }, h("a", { class: "btn sm", href }, "‹ " + text));
// Bảng không phân trang. cols = [["Tiêu đề", (dòng) => nội dung], ...] hoặc [{ title, render }, ...]
export function simpleTable(columns, rows, empty = "Chưa có dữ liệu") {
  if (!rows.length) return h("div", { class: "empty" }, empty);
  const cols = columns.map((c) => (Array.isArray(c) ? c : [c.title, c.render]));
  return h("div", { class: "tbox" }, h("table", { class: "t" },
    h("thead", {}, h("tr", {}, cols.map(([t]) => h("th", { scope: "col" }, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, cols.map(([, f]) => h("td", {}, f(r) ?? "—")))))));
}
// Nhóm nút thao tác trong 1 ô của bảng: luôn nằm trên 1 hàng
export const actions = (...btns) => h("div", { class: "row", style: "flex-wrap:nowrap;gap:6px", onclick: (e) => e.stopPropagation() }, ...btns); // bấm nút không mở chi tiết dòng

export function toast(msg, bad = false) {
  let box = document.getElementById("toast");
  if (!box) document.body.append((box = h("div", { id: "toast", role: "status", "aria-live": "polite" })));
  const m = h("div", { class: bad ? "bad" : "" }, msg);
  box.append(m);
  setTimeout(() => m.remove(), 4000);
}

// Lỗi API -> chữ. details có thể là mảng [{field, message}] hoặc object {trường: lỗi}; fieldLabels đổi tên trường sang tiếng Việt.
export function errorText(e, fieldLabels = {}) {
  const d = e.details, name = (k) => fieldLabels[k] || k || "";
  const lines = Array.isArray(d) ? d.map((x) => `• ${name(x.field)}: ${x.message}`)
    : d && typeof d === "object" ? Object.entries(d).map(([k, v]) => `• ${name(k)}: ${[].concat(v).join("; ")}`) : [];
  return (e.message || "Có lỗi xảy ra") + (lines.length ? "\n" + lines.join("\n") : "");
}

// Ô nhập. f = {name, label, type?, options?, required?, value?, min?, wide?, placeholder?}
export function field(f) {
  const common = { name: f.name, required: f.required, id: "f_" + f.name };
  let input;
  if (f.options) {
    const blank = f.required ? h("option", { value: "", disabled: true, selected: f.value == null }, "— Chọn —")
      : h("option", { value: "" }, f.empty ?? "— Tất cả —");
    input = h("select", common, blank,
      f.options.map((o) => { const [v, t] = Array.isArray(o) ? o : [o, label(o)]; return h("option", { value: v, selected: String(f.value ?? "") === String(v) }, t); }));
  } else if (f.type === "textarea") {
    input = h("textarea", common, f.value ?? "");
  } else {
    input = h("input", { ...common, type: f.type || "text", value: f.value ?? "", min: f.min, step: f.step, placeholder: f.placeholder });
  }
  return h("label", { class: "f" + (f.wide ? " wide" : ""), for: common.id }, f.label + (f.required ? " *" : ""), input);
}

export function values(form) {
  const out = {};
  for (const el of form.querySelectorAll("[name]")) {
    if (el.value === "") continue;
    out[el.name] = el.type === "number" ? Number(el.value) : el.value;
  }
  return out;
}

// Hộp thoại có form. onSubmit(values) trả Promise; lỗi API hiện ngay trong hộp thoại.
export function formDialog(title, fields, onSubmit, okText = "Lưu") {
  const err = h("div", { class: "err", role: "alert" });
  const form = h("form", { class: "form", method: "dialog" }, fields.map(field));
  const ok = h("button", { class: "btn pri", type: "submit" }, okText);
  const dlg = h("dialog", { "aria-label": title }, h("div", { class: "dh" }, title),
    h("div", { class: "db" }, form, err),
    h("div", { class: "df" }, h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Hủy"), ok));
  ok.setAttribute("form", (form.id = "dlg" + Date.now()));
  form.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    ok.disabled = true; err.textContent = "";
    try { await onSubmit(values(form)); dlg.close(); }
    catch (e) { err.textContent = errorText(e); }
    finally { ok.disabled = false; }
  });
  dlg.addEventListener("close", () => dlg.remove());
  document.body.append(dlg);
  dlg.showModal();
}

// Bảng có phân trang. load(page) -> {data, meta:{page,limit,total}}
export function dataTable({ columns, load, onRow, empty = "Chưa có dữ liệu" }) {
  const body = h("tbody");
  const info = h("span");
  const prev = h("button", { class: "btn sm", type: "button" }, "‹ Trước");
  const next = h("button", { class: "btn sm", type: "button" }, "Sau ›");
  const wrap = h("div", {}, h("div", { class: "tbox" }, h("table", { class: "t" },
    h("thead", {}, h("tr", {}, columns.map((c) => h("th", { scope: "col" }, c.title)))), body)),
    h("div", { class: "pager" }, info, prev, next));
  let page = 1;
  async function render() {
    body.replaceChildren(h("tr", {}, h("td", { colspan: columns.length, class: "empty" }, "Đang tải…")));
    try {
      const r = await load(page);
      const rows = r.data || [];
      const total = r.meta?.total ?? rows.length, limit = r.meta?.limit || rows.length || 1;
      body.replaceChildren(...(rows.length ? rows.map((row) => h("tr", onRow ? { class: "click", tabindex: 0, onclick: () => onRow(row), onkeydown: (e) => e.key === "Enter" && onRow(row) } : {},
        columns.map((c) => h("td", {}, c.render ? c.render(row) : row[c.key] ?? "—")))) : [h("tr", {}, h("td", { colspan: columns.length, class: "empty" }, empty))]));
      const pages = Math.max(1, Math.ceil(total / limit));
      info.textContent = `Trang ${page}/${pages} · ${total} dòng`;
      prev.disabled = page <= 1; next.disabled = page >= pages;
    } catch (e) {
      body.replaceChildren(h("tr", {}, h("td", { colspan: columns.length, class: "empty err" }, errorText(e))));
    }
  }
  prev.onclick = () => { page--; render(); };
  next.onclick = () => { page++; render(); };
  render();
  return Object.assign(wrap, { reload: (p) => { if (p) page = p; render(); } });
}

// Thanh lọc: fields -> các ô lọc; onChange(values) khi bấm Lọc
export function filterBar(fields, onChange) {
  const form = h("form", { class: "filters" }, fields.map((f) => field({ ...f, required: false })),
    h("button", { class: "btn", type: "submit" }, "Lọc"),
    h("button", { class: "btn", type: "reset" }, "Xóa lọc"));
  form.addEventListener("submit", (e) => { e.preventDefault(); onChange(values(form)); });
  form.addEventListener("reset", () => setTimeout(() => onChange({})));
  return form;
}

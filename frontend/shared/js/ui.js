// Bộ thành phần giao diện dùng chung. Mọi bảng bấm tên cột để sắp xếp; dataTable có thêm nút "Xuất Excel" (T9-05).
import { buildXlsx, downloadBlob } from "./xlsx.js";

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
// ---- Sắp xếp bảng (T9-05): so theo đúng chữ đang hiện trong ô, nên cột tên cơ sở, đơn vị lấy từ service khác cũng sắp được ----
// Chữ trong 1 ô. Tên tra từ service khác hiện trễ: phần tử đó gắn .ready = promise để chờ (xem lazyName ở lookup.js).
async function cellText(node) {
  for (const seen = new Set(); ;) {
    const wait = [...node.querySelectorAll("*")].filter((e) => e.ready && !seen.has(e));
    if (!wait.length) break;
    wait.forEach((e) => seen.add(e));
    await Promise.all(wait.map((e) => e.ready));
  }
  const parts = [], walk = document.createTreeWalker(node, NodeFilter.SHOW_TEXT);
  while (walk.nextNode()) parts.push(walk.currentNode.data);
  const t = parts.join(" ").replace(/\s+/g, " ").trim();
  return t === "—" ? "" : t;
}
// "1.500.000 đ" -> 1500000; "80%" -> 80; "12.5" -> 12.5; không phải số -> null
function toNumber(v) {
  if (typeof v === "number") return v;
  if (/^-?[\d.]+(,\d+)? đ$/.test(v)) return Number(v.slice(0, -2).replaceAll(".", "").replace(",", "."));
  return /^-?\d{1,15}(\.\d+)?%?$/.test(v) ? parseFloat(v) : null;
}
const collator = new Intl.Collator("vi", { numeric: true });
// Thứ tự mới của các dòng (mảng chỉ số). Ô trống luôn nằm cuối.
function sortedIndex(vals, dir) {
  const key = vals.map((v) => {
    const m = /^(\d\d)\/(\d\d)\/(\d{4})(?: (\d\d):(\d\d))?/.exec(v);    // dd/mm/yyyy HH:mm
    return m ? Number(m[3] + m[2] + m[1] + (m[4] || "00") + (m[5] || "00")) : toNumber(v);
  });
  const isEmpty = (v) => v == null || v === "";
  const numeric = vals.every((v, i) => isEmpty(v) || key[i] != null);
  return vals.map((_, i) => i).sort((a, b) => (isEmpty(vals[a]) - isEmpty(vals[b]))
    || dir * (numeric ? key[a] - key[b] : collator.compare(vals[a], vals[b])) || a - b);
}
// Hàng tiêu đề: bấm lần 1 tăng dần, lần 2 giảm dần, lần 3 về thứ tự ban đầu. onSort(cột, 1 | -1 | 0)
function sortHead(titles, onSort) {
  const ths = titles.map((t, i) => h("th", { scope: "col" }, t ? h("button", { class: "sort", type: "button", title: "Bấm để sắp xếp", onclick: () => {
    const dir = { ascending: -1, descending: 0 }[ths[i].getAttribute("aria-sort")] ?? 1;
    ths.forEach((x) => x.removeAttribute("aria-sort"));
    if (dir) ths[i].setAttribute("aria-sort", dir > 0 ? "ascending" : "descending");
    onSort(i, dir);
  } }, t) : null));
  return h("thead", {}, h("tr", {}, ths));
}
// Bảng có sẵn đủ các dòng (không phân trang). rows = các <tr>
export function staticTable(titles, rows) {
  const body = h("tbody", {}, rows);
  let turn = 0;
  return h("div", { class: "tbox" }, h("table", { class: "t" }, sortHead(titles, async (i, dir) => {
    const mine = ++turn;
    const order = dir ? sortedIndex(await Promise.all(rows.map((r) => cellText(r.cells[i]))), dir) : rows.keys();
    if (mine === turn) body.replaceChildren(...[...order].map((k) => rows[k]));
  }), body));
}
// Bảng không phân trang. cols = [["Tiêu đề", (dòng) => nội dung], ...] hoặc [{ title, render }, ...]
export function simpleTable(columns, rows, empty = "Chưa có dữ liệu") {
  if (!rows.length) return h("div", { class: "empty" }, empty);
  const cols = columns.map((c) => (Array.isArray(c) ? c : [c.title, c.render]));
  return staticTable(cols.map(([t]) => t), rows.map((r) => h("tr", {}, cols.map(([, f]) => h("td", {}, f(r) ?? "—")))));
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

// Bảng có phân trang. load(page, limit) -> {data, meta:{page,limit,total}}; limit để trống là 20.
//   columns: [{ title, key | render(dòng), sort?(dòng) }] – sort chỉ cần khi thứ tự đúng khác với chữ đang hiện (vd mức độ nhẹ → nặng)
//   name: tên file Excel (mặc định lấy tiêu đề trang); excel: false nếu trang đã có nút xuất riêng
// shortcut: sắp xếp / xuất Excel tải cả danh sách đang lọc về trình duyệt, tối đa MAX_ROWS dòng; dữ liệu lớn hơn thì chuyển sang sắp xếp ở API.
const PAGE = 20, MAX_ROWS = 5000;
export function dataTable({ columns, load, onRow, empty = "Chưa có dữ liệu", name, excel = true }) {
  const body = h("tbody");
  const info = h("span");
  const prev = h("button", { class: "btn sm", type: "button" }, "‹ Trước");
  const next = h("button", { class: "btn sm", type: "button" }, "Sau ›");
  const xls = excel ? h("button", { class: "btn sm", type: "button", style: "margin-right:auto" }, "Xuất Excel") : null;
  let page = 1, sort = null, sorted = null, turn = 0; // sorted: cả danh sách đã sắp xếp, null thì phải tải lại
  const cellOf = (c, row) => (c.render ? c.render(row) : row[c.key]) ?? "—";
  const note = (text, cls = "") => body.replaceChildren(h("tr", {}, h("td", { colspan: columns.length, class: "empty " + cls }, text)));

  async function loadAll() {
    const rows = [];
    for (let p = 1; ; p++) {
      const r = await load(p, 100);
      rows.push(...r.data);
      if (!r.data.length || rows.length >= (r.meta?.total ?? 0)) return rows;
      if (rows.length >= MAX_ROWS) { toast(`Danh sách có ${r.meta.total} dòng, chỉ lấy ${rows.length} dòng đầu. Hãy lọc bớt.`, true); return rows; }
    }
  }
  // Giá trị 1 cột của mọi dòng; làm từng nhóm 20 dòng để không dồn quá nhiều lượt tra tên lên gateway
  async function columnValues(c, rows) {
    if (c.sort) return rows.map(c.sort);
    const out = [];
    for (let i = 0; i < rows.length; i += PAGE)
      out.push(...await Promise.all(rows.slice(i, i + PAGE).map((r) => { const v = cellOf(c, r); return typeof v === "number" ? v : cellText(h("td", {}, v)); })));
    return out;
  }
  async function sortRows(rows) {
    return sortedIndex(await columnValues(columns[sort.i], rows), sort.dir).map((i) => rows[i]);
  }

  async function render() {
    const mine = ++turn;
    note("Đang tải…");
    try {
      let rows, total, limit;
      if (sort) {
        const all = sorted ?? await sortRows(await loadAll());
        if (mine !== turn) return; // đã bấm cột khác / lọc lại trong lúc chờ
        sorted = all; total = all.length; limit = PAGE;
        rows = all.slice((page - 1) * PAGE, page * PAGE);
      } else {
        const r = await load(page);
        if (mine !== turn) return;
        rows = r.data || []; total = r.meta?.total ?? rows.length; limit = r.meta?.limit || rows.length || 1;
      }
      if (rows.length) body.replaceChildren(...rows.map((row) => h("tr", onRow ? { class: "click", tabindex: 0, onclick: () => onRow(row), onkeydown: (e) => e.key === "Enter" && onRow(row) } : {},
        columns.map((c) => h("td", {}, cellOf(c, row))))));
      else note(empty);
      const pages = Math.max(1, Math.ceil(total / limit));
      info.textContent = `Trang ${page}/${pages} · ${total} dòng`;
      prev.disabled = page <= 1; next.disabled = page >= pages;
    } catch (e) {
      if (mine === turn) note(errorText(e), "err");
    }
  }
  async function exportExcel() {
    xls.disabled = true; xls.textContent = "Đang xuất…";
    try {
      const rows = sort ? sorted ?? await sortRows(await loadAll()) : await loadAll();
      if (!rows.length) { toast("Không có dữ liệu để xuất", true); return; }
      const cols = columns.filter((c) => c.title); // bỏ cột nút thao tác
      const vals = [];
      for (const c of cols) vals.push(await columnValues({ ...c, sort: null }, rows));
      // Số giữ là số để cộng được trong Excel; mã có số 0 ở đầu (vd "001") phải giữ là chữ
      const out = rows.map((_, r) => vals.map((v) => (/^-?0\d/.test(v[r]) || /%$/.test(v[r]) ? v[r] : toNumber(v[r]) ?? v[r])));
      const title = name || document.title.replace(" – FireSafe", "");
      downloadBlob(buildXlsx(title, cols.map((c) => c.title), out), `${title.replace(/[\\/:*?"<>|]/g, "-")} ${today()}.xlsx`);
      toast(`Đã xuất ${rows.length} dòng`);
    } catch (e) { toast(errorText(e), true); } finally { xls.disabled = false; xls.textContent = "Xuất Excel"; }
  }

  const wrap = h("div", {}, h("div", { class: "tbox" }, h("table", { class: "t" },
    sortHead(columns.map((c) => c.title), (i, dir) => { sort = dir ? { i, dir } : null; sorted = null; page = 1; render(); }), body)),
    h("div", { class: "pager" }, xls, info, prev, next));
  if (xls) xls.onclick = exportExcel;
  prev.onclick = () => { page--; render(); };
  next.onclick = () => { page++; render(); };
  render();
  return Object.assign(wrap, { reload: (p) => { if (p) page = p; sorted = null; render(); } });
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

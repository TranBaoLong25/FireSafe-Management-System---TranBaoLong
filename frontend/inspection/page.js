// FE service inspection – T7-08, T7-09 (Lê Văn Long)
//   UC05: mẫu phiếu; chủ cơ sở lập, điền, nộp phiếu tự kiểm tra; Công an tiếp nhận.
//   UC06: kế hoạch kiểm tra – lập, trình, lãnh đạo duyệt hoặc hủy.
// Làm theo mẫu incident-gis/pages.js. API: /api/v1/... của pccc-service-inspection (docs: /docs/inspection/).
import { api, can, session } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, dataTable, filterBar, formDialog, fmtDate, fmtDateTime, label, today, toast } from "../shared/js/ui.js";

const G = "Kiểm tra";

// ---- Nhãn tiếng Việt và màu cho trạng thái, kết quả ----
const STATUS = {
  DRAFT: ["Nháp", "info"], SUBMITTED: ["Đã nộp", "warn"], RECEIVED: ["Đã tiếp nhận", "ok"],
  PENDING_APPROVAL: ["Chờ duyệt", "warn"], APPROVED: ["Đã duyệt", "ok"], IN_PROGRESS: ["Đang thực hiện", "info"],
  COMPLETED: ["Hoàn thành", "ok"], CANCELLED: ["Đã hủy", "bad"], PLANNED: ["Đã lập", "info"],
  NOT_STARTED: ["Chưa thực hiện", ""], ASSIGNED: ["Đã phân công", "info"], INSPECTED: ["Đã kiểm tra", "ok"],
};
const RESULT = { PASS: ["Đạt", "ok"], FAIL: ["Không đạt", "bad"], NOT_APPLICABLE: ["Không áp dụng", ""], CONDITIONAL_PASS: ["Đạt có điều kiện", "warn"] };
const KIND = { SELF: "Tự kiểm tra", OFFICIAL: "Công an kiểm tra" };
const chip = (map, v) => { if (!v) return "—"; const [t, c] = map[v] || [label(v), ""]; return h("span", { class: "badge " + c }, t); };
const options = (map, keys = Object.keys(map)) => keys.map((k) => [k, Array.isArray(map[k]) ? map[k][0] : map[k]]);
const SELF_STATUS = ["DRAFT", "SUBMITTED", "RECEIVED"];
const PLAN_STATUS = ["DRAFT", "PENDING_APPROVAL", "APPROVED", "IN_PROGRESS", "COMPLETED", "CANCELLED"];
const RESULT_CHOICES = ["PASS", "FAIL", "NOT_APPLICABLE"].map((k) => [k, RESULT[k][0]]);
const QUARTERS = [1, 2, 3, 4].map((q) => [q, "Quý " + q]);

// Tên trường trong thông báo lỗi chi tiết của API
const FIELD = {
  finding: "Ghi chú", remediation_deadline: "Hạn khắc phục", evidence_urls: "Ảnh minh chứng", facilities: "Cơ sở trong kế hoạch",
  missing_scheduled_date_plan_facility_ids: "Cơ sở chưa có ngày dự kiến (mã dòng)", missing_template_item_ids: "Tiêu chí chưa trả lời (mã)",
  reason: "Lý do", code: "Mã", name: "Tên", year: "Năm", quarter: "Quý", unit_id: "Đơn vị", template_id: "Mẫu phiếu",
  inspection_id: "Phiếu", facility_id: "Cơ sở", scheduled_date: "Ngày dự kiến", status: "Trạng thái", plan_id: "Kế hoạch",
};

// Gộp message và details của ApiError (details là đối tượng {trường: lỗi}) thành chữ dễ đọc
function explain(e, sep = "\n") {
  let m = e?.message || "Có lỗi xảy ra";
  const d = e?.details;
  if (d && typeof d === "object" && !Array.isArray(d)) {
    const lines = Object.entries(d).map(([k, v]) => `• ${FIELD[k] ?? k}: ${Array.isArray(v) ? v.join(", ") : v}`);
    if (lines.length) m += sep + lines.join(sep);
  }
  return m;
}
const guard = (fn) => async (...a) => { try { return await fn(...a); } catch (e) { throw new Error(explain(e)); } };
const run = (fn) => async () => { try { await fn(); } catch (e) { toast(explain(e, "; "), true); } };

// ---- Tiện ích nhỏ ----
const head = (title, ...right) => h("div", { class: "row", style: "margin-bottom:12px" }, h("h2", { style: "margin:0" }, title), h("span", { class: "sp" }), ...right);
const kv = (pairs) => h("dl", { class: "kv" }, pairs.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v ?? "—")]));
const day = (v) => (v ? String(v).slice(0, 10) : "");
const btn = (text, onclick, kind = "") => h("button", { class: "btn sm " + kind, type: "button", onclick }, text);
const lbl = (text, input, wide) => h("label", { class: "f" + (wide ? " wide" : "") }, text, input);
const parseUrls = (t) => t.split(/\r?\n/).map((s) => s.trim()).filter(Boolean);

function link(url, text = "Xem file") {
  try {
    const u = new URL(url, location.href);
    return /^https?:$/.test(u.protocol) ? h("a", { href: u.href, target: "_blank", rel: "noopener" }, text) : "—";
  } catch { return "—"; }
}
function simpleTable(cols, rows, empty) {
  if (!rows.length) return h("div", { class: "empty" }, empty);
  return h("div", { class: "tbox" }, h("table", { class: "t" },
    h("thead", {}, h("tr", {}, cols.map(([t]) => h("th", { scope: "col" }, t)))),
    h("tbody", {}, rows.map((r) => h("tr", {}, cols.map(([, f]) => h("td", {}, f(r) ?? "—")))))));
}

// ---- Dữ liệu tham chiếu: cơ sở (service facility), mẫu phiếu ----
const facCache = new Map();
async function facilityOptions() {
  if (!can("facility:read")) return null;
  try { return (await api("/facilities", { query: { limit: 100 } })).data.map((f) => [f.facility_id, `${f.code} – ${f.name}`]); }
  catch { return null; }
}
function facilityName(id) {
  const el = h("span", {}, "Cơ sở #" + id);
  if (id == null || !can("facility:read")) return el;
  if (!facCache.has(id)) facCache.set(id, api("/facilities/" + id).then((r) => r.data.name).catch(() => null));
  facCache.get(id).then((n) => { if (n) el.textContent = n; });
  return el;
}
const facilityField = (opts, value) => (opts ? { name: "facility_id", label: "Cơ sở", options: opts, required: true, value }
  : { name: "facility_id", label: "Mã cơ sở (ID)", type: "number", min: 1, required: true, value });
async function templateOptions(kind) {
  try {
    const rows = (await api("/inspection-templates", { query: { inspection_kind: kind, is_active: "true", limit: 100 } })).data;
    return rows.map((t) => [t.template_id, `${t.name} (v${t.version})`]);
  } catch { return null; }
}
const templateField = (opts) => (opts ? { name: "template_id", label: "Mẫu phiếu", options: opts, required: true }
  : { name: "template_id", label: "Mã mẫu phiếu (ID)", type: "number", min: 1, required: true });

// =====================================================================
// UC05 – MẪU PHIẾU
// =====================================================================
page({
  path: "/inspection-templates", title: "Mẫu phiếu kiểm tra", menu: "Mẫu phiếu", group: G, perm: "checklist:read",
  async render(view) {
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Mã", render: (r) => h("b", {}, r.code) }, { title: "Tên mẫu", key: "name" },
        { title: "Loại", render: (r) => KIND[r.inspection_kind] || r.inspection_kind },
        { title: "Phiên bản", key: "version" },
        { title: "Trạng thái", render: (r) => h("span", { class: "badge " + (r.is_active ? "ok" : "") }, r.is_active ? "Đang dùng" : "Ngừng dùng") },
      ],
      load: (p) => api("/inspection-templates", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/inspection-templates/" + r.template_id),
      empty: "Chưa có mẫu phiếu nào.",
    });
    const add = () => formDialog("Thêm mẫu phiếu", [
      { name: "code", label: "Mã mẫu", required: true }, { name: "name", label: "Tên mẫu", required: true },
      { name: "inspection_kind", label: "Loại", options: options(KIND), required: true },
      { name: "version", label: "Phiên bản", type: "number", min: 1, value: 1 },
      { name: "facility_type_id", label: "Loại hình cơ sở (ID, nếu có)", type: "number", min: 1 }],
    guard(async (v) => {
      const body = { ...v, version: v.version ?? 1 };
      const r = await api("/inspection-templates", { method: "POST", body });
      toast("Đã thêm mẫu phiếu");
      go("/inspection-templates/" + r.data.template_id);
    }));
    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách mẫu phiếu", can("checklist:write") ? h("button", { class: "btn pri", onclick: add }, "+ Thêm mẫu phiếu") : null),
      filterBar([{ name: "q", label: "Tìm theo mã, tên" }, { name: "inspection_kind", label: "Loại", options: options(KIND) },
        { name: "is_active", label: "Trạng thái", options: [["true", "Đang dùng"], ["false", "Ngừng dùng"]] }],
      (v) => { filters = v; table.reload(1); }), table));
  },
});

page({
  path: "/inspection-templates/:id", title: "Chi tiết mẫu phiếu", perm: "checklist:read",
  async render(view, { id }) {
    const reload = () => this.render(view, { id });
    const t = (await api("/inspection-templates/" + id)).data;
    const items = [...(t.items || [])].sort((a, b) => a.order_no - b.order_no);
    const write = can("checklist:write");
    const addItem = () => formDialog("Thêm tiêu chí", [
      { name: "order_no", label: "Thứ tự", type: "number", min: 1, required: true, value: (items.at(-1)?.order_no ?? 0) + 1 },
      { name: "item_code", label: "Mã tiêu chí (để đối chiếu với mẫu của Công an)" },
      { name: "content", label: "Nội dung cần kiểm tra", type: "textarea", required: true, wide: true },
      { name: "group_name", label: "Nhóm" }, { name: "legal_basis", label: "Căn cứ pháp lý" },
      { name: "is_critical", label: "Tiêu chí trọng yếu", options: [["false", "Không"], ["true", "Có"]], required: true, value: "false" },
      { name: "require_evidence", label: "Bắt buộc ảnh minh chứng", options: [["false", "Không"], ["true", "Có"]], required: true, value: "false" }],
    guard(async (v) => {
      await api("/inspection-template-items", { method: "POST",
        body: { ...v, template_id: t.template_id, is_critical: v.is_critical === "true", require_evidence: v.require_evidence === "true" } });
      toast("Đã thêm tiêu chí");
      reload();
    }));
    view.replaceChildren(
      h("div", { class: "row", style: "margin-bottom:12px" }, h("a", { class: "btn sm", href: "#/inspection-templates" }, "‹ Danh sách mẫu phiếu")),
      h("div", { class: "card" }, head(`${t.code} – ${t.name}`), kv([
        ["Loại", KIND[t.inspection_kind] || t.inspection_kind], ["Phiên bản", t.version],
        ["Trạng thái", h("span", { class: "badge " + (t.is_active ? "ok" : "") }, t.is_active ? "Đang dùng" : "Ngừng dùng")],
        ["Số tiêu chí", items.length]])),
      h("div", { class: "card" }, head("Tiêu chí của mẫu", write ? h("button", { class: "btn pri", onclick: addItem }, "+ Thêm tiêu chí") : null),
        simpleTable([
          ["#", (r) => r.order_no], ["Mã", (r) => r.item_code], ["Nội dung", (r) => h("div", {}, r.content, r.legal_basis ? h("div", { class: "kv" }, h("small", {}, "Căn cứ: " + r.legal_basis)) : null)],
          ["Nhóm", (r) => r.group_name], ["Trọng yếu", (r) => (r.is_critical ? h("span", { class: "badge bad" }, "Trọng yếu") : "—")],
          ["Ảnh minh chứng", (r) => (r.require_evidence ? h("span", { class: "badge warn" }, "Bắt buộc") : "—")]], items, "Mẫu chưa có tiêu chí nào.")));
  },
});

// =====================================================================
// UC05 – PHIẾU TỰ KIỂM TRA
// =====================================================================
// Danh sách chỉ trả về dữ liệu của phiếu; trạng thái và cơ sở nằm ở bản ghi cha nên lấy qua chi tiết phiếu
const selfCache = new Map();
const selfInfo = (id) => {
  const k = String(id);
  if (!selfCache.has(k)) selfCache.set(k, api("/self-inspections/" + id).then((r) => r.data).catch(() => null));
  return selfCache.get(k);
};
const lazy = (id, fn) => { const el = h("span", {}, "…"); selfInfo(id).then((d) => el.replaceChildren(d ? fn(d.inspection) : "—")); return el; };

page({
  path: "/self-inspections", title: "Phiếu tự kiểm tra", menu: "Phiếu tự kiểm tra", group: G, perm: "self_inspection:read",
  async render(view) {
    const [opts, tpls] = await Promise.all([facilityOptions(), templateOptions("SELF")]);
    const uid = session.user?.id;
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Mã phiếu", render: (r) => h("b", {}, r.code) },
        { title: "Cơ sở", render: (r) => lazy(r.inspection_id, (i) => facilityName(i.facility_id)) },
        { title: "Kỳ", render: (r) => r.period || "—" },
        { title: "Ngày kiểm tra", render: (r) => lazy(r.inspection_id, (i) => fmtDate(i.inspection_date)) },
        { title: "Trạng thái", render: (r) => lazy(r.inspection_id, (i) => chip(STATUS, i.status)) },
        { title: "Nộp lúc", render: (r) => fmtDateTime(r.submitted_at) },
        { title: "Tiếp nhận lúc", render: (r) => fmtDateTime(r.received_at) },
      ],
      load: (p) => api("/self-inspections", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/self-inspections/" + r.inspection_id),
      empty: "Chưa có phiếu tự kiểm tra nào.",
    });
    const d = new Date();
    const create = () => formDialog("Lập phiếu tự kiểm tra", [
      facilityField(opts), templateField(tpls),
      { name: "inspection_date", label: "Ngày kiểm tra", type: "date", value: today(), required: true },
      { name: "period", label: "Kỳ kiểm tra", value: `${d.getFullYear()}-Q${Math.floor(d.getMonth() / 3) + 1}` },
      ...(uid ? [] : [{ name: "inspector_user_id", label: "Mã người kiểm tra (ID)", type: "number", min: 1, required: true }])],
    guard(async (v) => {
      // Backend tách làm 2 bước: bản ghi cha rồi phiếu; bước 2 lỗi thì xóa bản ghi cha để không để rác
      const parent = (await api("/inspections", { method: "POST",
        body: { inspection_kind: "SELF", facility_id: Number(v.facility_id), inspection_date: v.inspection_date } })).data;
      const code = `TKT-${v.facility_id}-${v.inspection_date.replaceAll("-", "")}-${Math.random().toString(36).slice(2, 6).toUpperCase()}`;
      try {
        await api("/self-inspections", { method: "POST", body: {
          inspection_id: parent.inspection_id, code, template_id: Number(v.template_id),
          inspector_user_id: uid ?? Number(v.inspector_user_id), ...(v.period ? { period: v.period } : {}) } });
      } catch (e) {
        await api("/inspections/" + parent.inspection_id, { method: "DELETE" }).catch(() => {});
        throw e;
      }
      toast("Đã lập phiếu, hãy điền kết quả từng tiêu chí rồi nộp phiếu");
      go("/self-inspections/" + parent.inspection_id);
    }));
    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách phiếu tự kiểm tra", can("self_inspection:write") ? h("button", { class: "btn pri", onclick: create }, "+ Lập phiếu") : null),
      filterBar([{ name: "q", label: "Tìm theo mã, kỳ, ghi chú" }, { name: "status", label: "Trạng thái", options: options(STATUS, SELF_STATUS) },
        opts ? { name: "facility_id", label: "Cơ sở", options: opts } : null].filter(Boolean), (v) => { filters = v; table.reload(1); }),
      table));
  },
});

// Ô điền kết quả cho một tiêu chí. Luật khớp backend: không đạt thì cần ghi chú và hạn khắc phục;
// tiêu chí bắt buộc ảnh thì cần ít nhất 1 đường dẫn (trừ khi chọn "Không áp dụng").
function itemEditor(item, existing, inspectionId) {
  let cur = existing || null;
  const stateOf = (r) => ({ result: r?.result || "", finding: r?.finding || "", remediation_deadline: day(r?.remediation_deadline),
    answer_value: r?.answer_value == null ? "" : String(r.answer_value), evidence_urls: r?.evidence_urls || [] });
  const norm = (s) => JSON.stringify({ ...s, finding: s.result === "FAIL" ? s.finding : "", remediation_deadline: s.result === "FAIL" ? s.remediation_deadline : "" });
  let initial = norm(stateOf(cur));

  const sel = h("select", { "aria-label": "Kết quả: " + item.content, onchange: () => sync() },
    h("option", { value: "" }, "— Chọn kết quả —"), RESULT_CHOICES.map(([v, t]) => h("option", { value: v }, t)));
  const init = stateOf(cur);
  sel.value = init.result;
  const finding = h("textarea", { rows: 2 }); finding.value = init.finding;
  const deadline = h("input", { type: "date" }); deadline.value = init.remediation_deadline;
  const evidence = h("textarea", { rows: 2, placeholder: "Mỗi dòng một đường dẫn ảnh hoặc tài liệu" }); evidence.value = init.evidence_urls.join("\n");
  const numeric = item.answer_type === "NUMBER";
  const value = ["NUMBER", "TEXT"].includes(item.answer_type) ? h("input", { type: numeric ? "number" : "text", step: numeric ? "any" : null }) : null;
  if (value) value.value = init.answer_value;
  const err = h("div", { class: "err", role: "alert" });

  const failBox = h("div", { class: "form" }, lbl("Ghi chú, phát hiện (bắt buộc khi không đạt) *", finding, true), lbl("Hạn khắc phục *", deadline));
  const evBox = h("div", { class: "form" }, lbl("Ảnh minh chứng" + (item.require_evidence ? " (bắt buộc) *" : ""), evidence, true));
  const valBox = value ? h("div", { class: "form" }, lbl("Giá trị", value)) : null;
  function sync() {
    failBox.hidden = sel.value !== "FAIL";
    evBox.hidden = !(sel.value && sel.value !== "NOT_APPLICABLE" && (item.require_evidence || sel.value === "FAIL" || evidence.value.trim()));
  }
  sync();

  const state = () => ({ result: sel.value, finding: finding.value.trim(), remediation_deadline: deadline.value,
    answer_value: value ? String(value.value).trim() : "", evidence_urls: parseUrls(evidence.value) });
  const validate = () => {
    const s = state();
    if (!s.result) return null;
    const miss = [];
    if (s.result === "FAIL") { if (!s.finding) miss.push("ghi chú"); if (!s.remediation_deadline) miss.push("hạn khắc phục"); }
    if (item.require_evidence && s.result !== "NOT_APPLICABLE" && !s.evidence_urls.length) miss.push("ảnh minh chứng");
    return miss.length ? "Còn thiếu: " + miss.join(", ") : null;
  };
  const fail = (s) => s.result === "FAIL";
  const post = (s) => ({ inspection_id: inspectionId, template_item_id: item.template_item_id, result: s.result,
    ...(fail(s) ? { finding: s.finding, remediation_deadline: s.remediation_deadline } : {}),
    ...(s.answer_value ? { answer_value: s.answer_value } : {}), ...(s.evidence_urls.length ? { evidence_urls: s.evidence_urls } : {}) });
  const put = (s) => ({ result: s.result, finding: fail(s) ? s.finding : null, remediation_deadline: fail(s) ? s.remediation_deadline : null,
    answer_value: s.answer_value || null, evidence_urls: s.evidence_urls.length ? s.evidence_urls : null });

  const el = h("div", { class: "card", style: "margin-bottom:12px" },
    h("div", { class: "row" }, h("b", {}, `${item.order_no}. ${item.content}`),
      item.is_critical ? h("span", { class: "badge bad" }, "Trọng yếu") : null,
      item.require_evidence ? h("span", { class: "badge warn" }, "Cần ảnh") : null, h("span", { class: "sp" }), sel),
    item.group_name || item.legal_basis ? h("div", { style: "color:var(--mut);font-size:13px;margin:4px 0 8px" },
      [item.group_name, item.legal_basis && "Căn cứ: " + item.legal_basis].filter(Boolean).join(" · ")) : null,
    valBox, failBox, evBox, err);

  return {
    el, item, state, validate,
    answered: () => !!sel.value,
    dirty: () => !!sel.value && norm(state()) !== initial,
    setError: (m) => { err.textContent = m || ""; },
    async save() {
      const s = state();
      if (cur?.result_item_id) await api("/inspection-result-items/" + cur.result_item_id, { method: "PUT", body: put(s) });
      else cur = (await api("/inspection-result-items", { method: "POST", body: post(s) })).data;
      initial = norm(s);
    },
  };
}

// Xem kết quả của một tiêu chí (phiếu đã nộp hoặc không có quyền sửa)
function itemView(item, r) {
  return h("div", { class: "card", style: "margin-bottom:12px" },
    h("div", { class: "row" }, h("b", {}, `${item.order_no}. ${item.content}`),
      item.is_critical ? h("span", { class: "badge bad" }, "Trọng yếu") : null, h("span", { class: "sp" }), r ? chip(RESULT, r.result) : h("span", { class: "badge" }, "Chưa trả lời")),
    r?.answer_value ? h("div", {}, "Giá trị: ", r.answer_value) : null,
    r?.finding ? h("div", {}, "Ghi chú: ", r.finding) : null,
    r?.remediation_deadline ? h("div", {}, "Hạn khắc phục: ", fmtDate(r.remediation_deadline)) : null,
    r?.evidence_urls?.length ? h("div", {}, "Minh chứng: ", r.evidence_urls.flatMap((u, i) => [i ? ", " : "", link(u, "Ảnh " + (i + 1))])) : null);
}

page({
  path: "/self-inspections/:id", title: "Phiếu tự kiểm tra", perm: "self_inspection:read",
  async render(view, { id }) {
    selfCache.delete(String(id));
    const reload = () => this.render(view, { id });
    const s = (await api("/self-inspections/" + id)).data, p = s.inspection;
    const [tpl, results] = await Promise.all([
      api("/inspection-templates/" + s.template_id).then((r) => r.data).catch(() => null),
      api("/inspection-result-items", { query: { inspection_id: id, limit: 100 } }).then((r) => r.data).catch(() => []),
    ]);
    const back = h("div", { class: "row", style: "margin-bottom:12px" }, h("a", { class: "btn sm", href: "#/self-inspections" }, "‹ Danh sách phiếu"));
    if (!tpl) {
      view.replaceChildren(back, h("div", { class: "card" }, head("Phiếu " + s.code),
        h("p", {}, "Không tải được mẫu phiếu. Tài khoản cần quyền xem mẫu phiếu (checklist:read) để điền phiếu.")));
      return;
    }
    const items = [...tpl.items].sort((a, b) => a.order_no - b.order_no);
    const byItem = new Map(results.map((r) => [r.template_item_id, r]));
    const editable = p.status === "DRAFT" && can("self_inspection:write");
    const editors = editable ? items.map((it) => itemEditor(it, byItem.get(it.template_item_id), s.inspection_id)) : [];
    const answeredCount = editable ? editors.filter((e) => e.answered()).length : results.length;

    const saveAll = async () => {
      editors.forEach((e) => e.setError(""));
      const bad = editors.map((e) => [e, e.validate()]).filter(([, m]) => m);
      bad.forEach(([e, m]) => e.setError(m));
      if (bad.length) throw new Error(`Có ${bad.length} tiêu chí chưa hợp lệ, xem thông báo màu đỏ ở từng tiêu chí.`);
      let n = 0;
      for (const e of editors.filter((x) => x.dirty())) { await e.save(); n++; }
      return n;
    };
    const save = run(async () => { const n = await saveAll(); toast(n ? `Đã lưu ${n} tiêu chí` : "Không có thay đổi để lưu"); await reload(); });
    const submit = run(async () => {
      await saveAll();
      const open = editors.filter((e) => !e.answered());
      if (open.length) throw new Error("Chưa trả lời: " + open.map((e) => e.item.order_no).join(", ") + " (số thứ tự tiêu chí)");
      if (!confirm("Nộp phiếu tự kiểm tra? Sau khi nộp sẽ không sửa được và Manager sẽ nhận thông báo.")) return;
      await api(`/self-inspections/${id}/submit`, { method: "POST" });
      toast("Đã nộp phiếu");
      await reload();
    });
    const receive = run(async () => {
      if (!confirm("Xác nhận đã tiếp nhận phiếu tự kiểm tra này?")) return;
      await api(`/self-inspections/${id}/receive`, { method: "POST" });
      toast("Đã tiếp nhận phiếu");
      await reload();
    });

    view.replaceChildren(back,
      h("div", { class: "card" }, head(`Phiếu ${s.code}`, chip(STATUS, p.status),
        editable ? btn("Lưu tất cả", save) : null, editable ? btn("Nộp phiếu", submit, "pri") : null,
        p.status === "SUBMITTED" && can("inspection:write") ? btn("Tiếp nhận phiếu", receive, "pri") : null),
      kv([["Cơ sở", facilityName(p.facility_id)], ["Mẫu phiếu", `${tpl.name} (v${tpl.version})`], ["Kỳ kiểm tra", s.period],
        ["Ngày kiểm tra", fmtDate(p.inspection_date)], ["Đã trả lời", `${answeredCount}/${items.length} tiêu chí`],
        ["Nộp lúc", fmtDateTime(s.submitted_at)], ["Tiếp nhận lúc", fmtDateTime(s.received_at)]]),
      editable ? h("p", { style: "color:var(--mut);margin:10px 0 0" }, "Chọn kết quả cho từng tiêu chí rồi bấm Lưu tất cả. Chỉ khi đã trả lời hết mới nộp được phiếu.") : null),
      ...(editable ? editors.map((e) => e.el) : items.map((it) => itemView(it, byItem.get(it.template_item_id)))));
  },
});

// =====================================================================
// UC06 – KẾ HOẠCH KIỂM TRA: lập, trình, duyệt hoặc hủy
// =====================================================================
const planFields = (p = {}) => {
  const uid = session.user?.unit_id;
  return [
    { name: "code", label: "Mã kế hoạch", required: true, value: p.code }, { name: "name", label: "Tên kế hoạch", required: true, value: p.name },
    { name: "year", label: "Năm", type: "number", min: 2000, required: true, value: p.year ?? new Date().getFullYear() },
    { name: "quarter", label: "Quý", options: QUARTERS, value: p.quarter },
    { name: "unit_id", label: "Đơn vị lập kế hoạch (ID)", type: "number", min: 1, required: true, value: p.unit_id ?? uid }];
};
const planBody = (v) => ({ ...v, ...(v.quarter ? { quarter: Number(v.quarter) } : {}) });

page({
  path: "/inspection-plans", title: "Kế hoạch kiểm tra", menu: "Kế hoạch kiểm tra", group: G, perm: "inspection:read",
  async render(view) {
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Mã", render: (r) => h("b", {}, r.code) }, { title: "Tên kế hoạch", key: "name" },
        { title: "Kỳ", render: (r) => (r.quarter ? `Quý ${r.quarter}/${r.year}` : r.year) },
        { title: "Đơn vị", render: (r) => "Đơn vị #" + r.unit_id },
        { title: "Trạng thái", render: (r) => chip(STATUS, r.status) },
        { title: "Trình lúc", render: (r) => fmtDateTime(r.submitted_at) }, { title: "Duyệt lúc", render: (r) => fmtDateTime(r.approved_at) },
      ],
      load: (p) => api("/inspection-plans", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/inspection-plans/" + r.plan_id),
      empty: "Chưa có kế hoạch kiểm tra nào.",
    });
    const create = () => formDialog("Lập kế hoạch kiểm tra", planFields(), guard(async (v) => {
      const r = await api("/inspection-plans", { method: "POST", body: planBody(v) });
      toast("Đã lập kế hoạch, hãy thêm cơ sở rồi trình duyệt");
      go("/inspection-plans/" + r.data.plan_id);
    }));
    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách kế hoạch", can("inspection:write") ? h("button", { class: "btn pri", onclick: create }, "+ Lập kế hoạch") : null),
      filterBar([{ name: "q", label: "Tìm theo mã, tên" }, { name: "year", label: "Năm", type: "number", min: 2000 },
        { name: "quarter", label: "Quý", options: QUARTERS }, { name: "status", label: "Trạng thái", options: options(STATUS, PLAN_STATUS) }],
      (v) => { filters = v; table.reload(1); }), table));
  },
});

page({
  path: "/inspection-plans/:id", title: "Chi tiết kế hoạch kiểm tra", perm: "inspection:read",
  async render(view, { id }) {
    const reload = () => this.render(view, { id });
    const [p, opts] = await Promise.all([api("/inspection-plans/" + id).then((r) => r.data), facilityOptions()]);
    const draft = p.status === "DRAFT", w = can("inspection:write"), approver = can("inspection:approve");
    const facilities = p.facilities || [];

    const confirmRun = (msg, fn) => run(async () => { if (!confirm(msg)) return; await fn(); await reload(); });
    const edit = () => formDialog("Sửa kế hoạch", planFields(p), guard(async (v) => {
      await api("/inspection-plans/" + id, { method: "PUT", body: planBody(v) }); toast("Đã cập nhật kế hoạch"); reload();
    }));
    const addFacility = () => formDialog("Thêm cơ sở vào kế hoạch", [facilityField(opts),
      { name: "scheduled_date", label: "Ngày dự kiến kiểm tra", type: "date", required: true, min: today() }],
    guard(async (v) => {
      await api("/inspection-plan-facilities", { method: "POST", body: { plan_id: Number(id), facility_id: Number(v.facility_id), scheduled_date: v.scheduled_date } });
      toast("Đã thêm cơ sở"); reload();
    }));
    const removeFacility = (r) => confirmRun("Xóa cơ sở này khỏi kế hoạch?", async () => {
      await api("/inspection-plan-facilities/" + r.plan_facility_id, { method: "DELETE" }); toast("Đã xóa cơ sở");
    });
    const submit = confirmRun("Trình kế hoạch lên lãnh đạo? Sau khi trình sẽ không sửa được.", async () => {
      await api(`/inspection-plans/${id}/submit`, { method: "POST" }); toast("Đã trình kế hoạch, Manager sẽ nhận thông báo");
    });
    const approve = confirmRun("Duyệt kế hoạch kiểm tra này?", async () => {
      await api(`/inspection-plans/${id}/approve`, { method: "POST" }); toast("Đã duyệt kế hoạch");
    });
    const cancel = () => formDialog("Hủy kế hoạch kiểm tra", [{ name: "reason", label: "Lý do hủy", type: "textarea", required: true, wide: true }],
      guard(async (v) => { await api(`/inspection-plans/${id}/cancel`, { method: "POST", body: { reason: v.reason } }); toast("Đã hủy kế hoạch"); reload(); }), "Hủy kế hoạch");
    const remove = confirmRun("Xóa kế hoạch nháp này?", async () => {
      await api("/inspection-plans/" + id, { method: "DELETE" }); toast("Đã xóa kế hoạch"); go("/inspection-plans");
    });

    const actions = [
      draft && w ? btn("Sửa", edit) : null, draft && w ? btn("Trình duyệt", submit, "pri") : null,
      p.status === "PENDING_APPROVAL" && approver ? btn("Duyệt", approve, "pri") : null,
      ["DRAFT", "PENDING_APPROVAL", "APPROVED"].includes(p.status) && approver ? btn("Hủy kế hoạch", cancel) : null,
      draft && w ? btn("Xóa", remove) : null,
    ];
    const hint = { DRAFT: "Bản nháp: thêm cơ sở và ngày dự kiến, rồi trình lãnh đạo duyệt.",
      PENDING_APPROVAL: approver ? "Kế hoạch đang chờ bạn duyệt hoặc hủy." : "Kế hoạch đang chờ lãnh đạo duyệt.",
      APPROVED: "Kế hoạch đã được duyệt, có thể tiến hành các cuộc kiểm tra." }[p.status];

    view.replaceChildren(
      h("div", { class: "row", style: "margin-bottom:12px" }, h("a", { class: "btn sm", href: "#/inspection-plans" }, "‹ Danh sách kế hoạch")),
      h("div", { class: "card" }, head(`${p.code} – ${p.name}`, chip(STATUS, p.status), ...actions),
        hint ? h("p", { style: "color:var(--mut);margin:0 0 12px" }, hint) : null,
        kv([["Kỳ", p.quarter ? `Quý ${p.quarter}/${p.year}` : p.year], ["Đơn vị lập", "Đơn vị #" + p.unit_id],
          ["Trình lúc", fmtDateTime(p.submitted_at)], ["Duyệt lúc", p.approved_at ? `${fmtDateTime(p.approved_at)} (người dùng #${p.approved_by ?? "—"})` : "—"],
          ...(p.status === "CANCELLED" ? [["Hủy lúc", `${fmtDateTime(p.cancelled_at)} (người dùng #${p.cancelled_by ?? "—"})`], ["Lý do hủy", p.cancel_reason]] : [])])),
      h("div", { class: "card" }, head("Cơ sở trong kế hoạch", draft && w ? h("button", { class: "btn pri", onclick: addFacility }, "+ Thêm cơ sở") : null),
        simpleTable([["Cơ sở", (r) => facilityName(r.facility_id)], ["Ngày dự kiến", (r) => (r.scheduled_date ? fmtDate(r.scheduled_date) : h("span", { class: "badge bad" }, "Chưa có ngày"))],
          ["Trạng thái", (r) => chip(STATUS, r.status)], ["", (r) => (draft && w ? btn("Xóa", removeFacility(r)) : null)]], facilities, "Chưa có cơ sở nào trong kế hoạch.")));
  },
});
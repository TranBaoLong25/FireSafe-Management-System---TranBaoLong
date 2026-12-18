// FE service incident-gis – T7-10 (Trần Bảo Long): tồn tại PCCC, kiến nghị khắc phục, vi phạm, quyết định xử phạt – service incident-gis.
import { api, can } from "../shared/js/api.js";
import { page, go } from "../shared/js/router.js";
import { h, badge, dataTable, filterBar, formDialog, fmtDate, fmtDateTime, fmtMoney, label, today, toast, errorText } from "../shared/js/ui.js";

const G = "Tồn tại – vi phạm – sự cố";
const SEV = ["NHẸ", "TRUNG_BÌNH", "NGHIÊM_TRỌNG"];
const FIND_ST = ["MỚI", "ĐANG_XỬ_LÝ", "ĐÃ_KHẮC_PHỤC", "QUÁ_HẠN"];
const REC_ST = ["MỚI_GHI_NHẬN", "CHỜ_KHẮC_PHỤC", "CHỜ_XÁC_MINH", "ĐÃ_KHẮC_PHỤC", "QUÁ_HẠN", "CHUYỂN_XỬ_LÝ_VI_PHẠM"];
const VIO_ST = ["MỚI", "ĐANG_XỬ_LÝ", "ĐÃ_XỬ_LÝ", "QUÁ_HẠN"];
const SOURCE = [["SELF_INSPECTION", "Cơ sở tự kiểm tra"], ["OFFICIAL_INSPECTION", "Công an kiểm tra"]];
const PEN_FORM = [["CẢNH_CÁO", "Cảnh cáo"], ["PHẠT_TIỀN", "Phạt tiền"], ["ĐÌNH_CHỈ", "Đình chỉ"]];
const PAY = [["CHƯA_NỘP", "Chưa nộp"], ["ĐÃ_NỘP", "Đã nộp"], ["QUÁ_HẠN", "Quá hạn"]];

// ---- Tên cơ sở lấy từ service facility (không có quyền thì hiện mã) ----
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
const head = (title, ...right) => h("div", { class: "row", style: "margin-bottom:12px" }, h("h2", { style: "margin:0" }, title), h("span", { class: "sp" }), ...right);
const kv = (pairs) => h("dl", { class: "kv" }, pairs.flatMap(([k, v]) => [h("dt", {}, k), h("dd", {}, v ?? "—")]));

// ================= TỒN TẠI =================
page({
  path: "/findings", title: "Tồn tại PCCC", menu: "Tồn tại PCCC", group: G, perm: "finding:read",
  kpi: { label: "Tồn tại mới ghi nhận", path: "/findings", query: { status: "MỚI" } },
  async render(view) {
    const opts = await facilityOptions();
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Phát hiện", render: (r) => fmtDate(r.detected_at) },
        { title: "Cơ sở", render: (r) => facilityName(r.facility_id) },
        { title: "Nội dung", key: "description" },
        { title: "Nguồn", render: (r) => (r.source_type === "SELF_INSPECTION" ? "Tự kiểm tra" : "Công an kiểm tra") },
        { title: "Mức độ", render: (r) => badge(r.severity) },
        { title: "Trạng thái", render: (r) => badge(r.status) },
      ],
      load: (p) => api("/findings", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/findings/" + r.finding_id),
    });
    const add = () => formDialog("Ghi nhận tồn tại PCCC", [facilityField(opts),
      { name: "source_type", label: "Nguồn phát hiện", options: SOURCE, required: true },
      { name: "severity", label: "Mức độ", options: SEV, required: true },
      { name: "description", label: "Nội dung tồn tại", type: "textarea", required: true, wide: true },
      { name: "recommendation", label: "Đề xuất khắc phục", type: "textarea", wide: true }],
    async (v) => { const r = await api("/findings", { method: "POST", body: v }); toast("Đã ghi nhận tồn tại"); go("/findings/" + r.data.finding_id); });
    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách tồn tại", can("finding:write") ? h("button", { class: "btn pri", onclick: add }, "+ Ghi nhận tồn tại") : null),
      filterBar([{ name: "status", label: "Trạng thái", options: FIND_ST }, { name: "severity", label: "Mức độ", options: SEV },
        opts ? { name: "facility_id", label: "Cơ sở", options: opts } : null].filter(Boolean), (v) => { filters = v; table.reload(1); }),
      table));
  },
});

page({
  path: "/findings/:id", title: "Chi tiết tồn tại", perm: "finding:read",
  async render(view, { id }) {
    const f = (await api("/findings/" + id)).data;
    const recBox = h("div");
    const loadRecs = async () => {
      const r = await api(`/findings/${id}/recommendations`, { query: { limit: 100 } });
      recBox.replaceChildren(...(r.data.length ? r.data.map((x) => recCard(x, loadRecs)) : [h("div", { class: "empty" }, "Chưa có kiến nghị nào.")]));
    };
    const addRec = () => formDialog("Lập kiến nghị khắc phục", [
      { name: "content", label: "Nội dung kiến nghị", type: "textarea", required: true, wide: true },
      { name: "deadline", label: "Thời hạn khắc phục (không trước hôm nay)", type: "date", min: today(), required: true }],
    async (v) => { await api(`/findings/${id}/recommendations`, { method: "POST", body: v }); toast("Đã lập kiến nghị"); loadRecs(); });
    view.replaceChildren(
      h("div", { class: "row", style: "margin-bottom:12px" }, h("a", { class: "btn sm", href: "#/findings" }, "‹ Danh sách tồn tại")),
      h("div", { class: "card" }, head("Thông tin tồn tại", badge(f.status)), kv([
        ["Cơ sở", facilityName(f.facility_id)], ["Nguồn phát hiện", f.source_type === "SELF_INSPECTION" ? "Cơ sở tự kiểm tra" : "Công an kiểm tra"],
        ["Mức độ", badge(f.severity)], ["Phát hiện lúc", fmtDateTime(f.detected_at)], ["Nội dung", f.description], ["Đề xuất", f.recommendation]])),
      h("div", { class: "card" }, head("Kiến nghị khắc phục", can("finding:write") ? h("button", { class: "btn pri", onclick: addRec }, "+ Lập kiến nghị") : null), recBox));
    await loadRecs();
  },
});

// Một kiến nghị + các nút theo trạng thái (đúng luồng 6 trạng thái UC07.01–07.03)
function recCard(r, reload) {
  const st = r.status, write = can("finding:write");
  const post = (action, body, msg) => api(`/recommendations/${r.recommendation_id}/${action}`, { method: "POST", body }).then(() => { toast(msg); reload(); });
  const run = (fn) => async () => { try { await fn(); } catch (e) { toast(errorText(e), true); } };
  const btns = [];
  if (write && st === "MỚI_GHI_NHẬN") btns.push(h("button", { class: "btn sm pri", onclick: run(() => post("send", undefined, "Đã gửi kiến nghị cho cơ sở")) }, "Gửi cơ sở"));
  if (can("finding:write", "remediation:write") && ["CHỜ_KHẮC_PHỤC", "QUÁ_HẠN"].includes(st))
    btns.push(h("button", { class: "btn sm", onclick: () => formDialog("Báo đã khắc phục", [
      { name: "result_note", label: "Kết quả khắc phục", type: "textarea", required: true, wide: true },
      { name: "evidence_urls", label: "Đường dẫn ảnh minh chứng (cách nhau bằng dấu phẩy)", wide: true }],
    (v) => post("report-done", { result_note: v.result_note, evidence_urls: (v.evidence_urls || "").split(",").map((s) => s.trim()).filter(Boolean) }, "Đã báo khắc phục, chờ xác minh")) }, "Báo đã khắc phục"));
  if (write && st === "CHỜ_XÁC_MINH") {
    btns.push(h("button", { class: "btn sm pri", onclick: run(() => confirm("Xác nhận cơ sở ĐÃ khắc phục đạt yêu cầu?") && post("verify", { passed: true }, "Đã xác nhận khắc phục")) }, "Xác minh: đạt"));
    btns.push(h("button", { class: "btn sm", onclick: run(() => confirm("Khắc phục CHƯA đạt, trả lại cho cơ sở?") && post("verify", { passed: false }, "Đã trả lại cho cơ sở")) }, "Chưa đạt"));
  }
  if (write && ["MỚI_GHI_NHẬN", "CHỜ_KHẮC_PHỤC", "QUÁ_HẠN"].includes(st))
    btns.push(h("button", { class: "btn sm", onclick: () => formDialog("Gia hạn khắc phục", [
      { name: "new_deadline", label: `Hạn mới (hạn hiện tại ${fmtDate(r.deadline)})`, type: "date", min: today(), required: true },
      { name: "reason", label: "Lý do gia hạn", type: "textarea", required: true, wide: true }],
    (v) => post("extend", v, "Đã gia hạn")) }, "Gia hạn"));
  if (write && ["CHỜ_KHẮC_PHỤC", "QUÁ_HẠN"].includes(st))
    btns.push(h("button", { class: "btn sm", onclick: () => formDialog("Chuyển xử lý vi phạm", [
      { name: "violation_code", label: "Số / mã vi phạm", required: true },
      { name: "violation_type", label: "Loại vi phạm", required: true },
      { name: "legal_basis", label: "Căn cứ pháp lý", type: "textarea", wide: true }],
    (v) => post("escalate", v, "Đã chuyển xử lý vi phạm"), "Chuyển xử lý") }, "Chuyển xử lý vi phạm"));
  const hist = h("div");
  btns.push(h("button", { class: "btn sm", onclick: run(async () => {
    if (hist.childElementCount) return hist.replaceChildren();
    const ex = (await api(`/recommendations/${r.recommendation_id}/extensions`)).data;
    hist.replaceChildren(ex.length ? h("table", { class: "t" }, h("thead", {}, h("tr", {}, ["Ngày gia hạn", "Hạn cũ", "Hạn mới", "Lý do"].map((t) => h("th", { scope: "col" }, t)))),
      h("tbody", {}, ex.map((x) => h("tr", {}, h("td", {}, fmtDateTime(x.extended_at)), h("td", {}, fmtDate(x.old_deadline)), h("td", {}, fmtDate(x.new_deadline)), h("td", {}, x.reason)))))
      : h("div", { class: "empty" }, "Chưa gia hạn lần nào."));
  }) }, "Lịch sử gia hạn"));
  return h("div", { class: "card", style: "background:#fafbfc" },
    h("div", { class: "row" }, badge(st), h("b", {}, "Hạn: " + fmtDate(r.deadline)), h("span", { class: "sp" }),
      r.violation_id ? h("a", { href: "#/violations/" + r.violation_id }, "Xem vi phạm đã lập") : null),
    h("p", {}, r.content),
    r.result_note ? h("p", { style: "color:#5b6474" }, "Cơ sở báo: " + r.result_note) : null,
    h("div", { class: "row" }, btns), hist);
}

page({
  path: "/recommendations", title: "Kiến nghị khắc phục", menu: "Kiến nghị khắc phục", group: G, perm: "finding:read",
  kpi: { label: "Kiến nghị quá hạn khắc phục", path: "/recommendations", query: { status: "QUÁ_HẠN" } },
  render(view) {
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Thời hạn", render: (r) => fmtDate(r.deadline) },
        { title: "Nội dung", key: "content" },
        { title: "Trạng thái", render: (r) => badge(r.status) },
        { title: "Lập lúc", render: (r) => fmtDate(r.created_at) },
      ],
      load: (p) => api("/recommendations", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/findings/" + r.finding_id),
      empty: "Không có kiến nghị nào.",
    });
    view.replaceChildren(h("div", { class: "card" }, head("Kiến nghị khắc phục (sắp theo thời hạn)"),
      filterBar([{ name: "status", label: "Trạng thái", options: REC_ST }], (v) => { filters = v; table.reload(1); }), table));
  },
});

// ================= VI PHẠM – XỬ PHẠT =================
page({
  path: "/violations", title: "Vi phạm và xử phạt", menu: "Vi phạm, xử phạt", group: G, perm: "violation:read",
  kpi: { label: "Vi phạm đang xử lý", path: "/violations", query: { status: "ĐANG_XỬ_LÝ" } },
  async render(view) {
    const opts = await facilityOptions();
    let filters = {};
    const table = dataTable({
      columns: [
        { title: "Mã", render: (r) => h("b", {}, r.code) },
        { title: "Cơ sở", render: (r) => facilityName(r.facility_id) },
        { title: "Loại vi phạm", key: "violation_type" },
        { title: "Mức độ", render: (r) => badge(r.severity) },
        { title: "Ngày phát hiện", render: (r) => fmtDate(r.detected_date) },
        { title: "Trạng thái", render: (r) => badge(r.status) },
      ],
      load: (p) => api("/violations", { query: { ...filters, page: p, limit: 20 } }),
      onRow: (r) => go("/violations/" + r.violation_id),
    });
    const add = () => formDialog("Lập vi phạm", [
      { name: "code", label: "Số / mã vi phạm", required: true }, facilityField(opts),
      { name: "violation_type", label: "Loại vi phạm", required: true }, { name: "severity", label: "Mức độ", options: SEV, required: true },
      { name: "detected_date", label: "Ngày phát hiện", type: "date", value: today() },
      { name: "legal_basis", label: "Căn cứ pháp lý", type: "textarea", wide: true },
      { name: "description", label: "Mô tả", type: "textarea", wide: true }],
    async (v) => { const r = await api("/violations", { method: "POST", body: v }); toast("Đã lập vi phạm"); go("/violations/" + r.data.violation_id); });
    view.replaceChildren(h("div", { class: "card" },
      head("Danh sách vi phạm", can("violation:write") ? h("button", { class: "btn pri", onclick: add }, "+ Lập vi phạm") : null),
      filterBar([{ name: "status", label: "Trạng thái", options: VIO_ST }, { name: "severity", label: "Mức độ", options: SEV },
        opts ? { name: "facility_id", label: "Cơ sở", options: opts } : null].filter(Boolean), (v) => { filters = v; table.reload(1); }),
      table));
  },
});

page({
  path: "/violations/:id", title: "Chi tiết vi phạm", perm: "violation:read",
  async render(view, { id }) {
    const reload = () => this.render(view, { id });
    const v = (await api("/violations/" + id)).data;
    const pens = can("penalty:read") ? (await api(`/violations/${id}/penalties`, { query: { limit: 100 } })).data : null;
    const changeStatus = () => formDialog("Cập nhật trạng thái vi phạm", [{ name: "status", label: "Trạng thái", options: VIO_ST, required: true, value: v.status }],
      async (x) => { await api("/violations/" + id, { method: "PUT", body: x }); toast("Đã cập nhật"); reload(); });
    const addPen = () => formDialog("Lập quyết định xử phạt", [
      { name: "decision_no", label: "Số quyết định", required: true }, { name: "decision_date", label: "Ngày quyết định", type: "date", value: today(), required: true },
      { name: "penalty_form", label: "Hình thức", options: PEN_FORM, required: true }, { name: "fine_amount", label: "Số tiền phạt (đồng)", type: "number", min: 0, value: 0 },
      { name: "payment_status", label: "Tình trạng nộp phạt", options: PAY, required: true, value: "CHƯA_NỘP" }, { name: "file_url", label: "Đường dẫn file quyết định" }],
    async (x) => { await api(`/violations/${id}/penalties`, { method: "POST", body: x }); toast("Đã lập quyết định xử phạt"); reload(); });
    view.replaceChildren(
      h("div", { class: "row", style: "margin-bottom:12px" }, h("a", { class: "btn sm", href: "#/violations" }, "‹ Danh sách vi phạm")),
      h("div", { class: "card" }, head("Vi phạm " + v.code, badge(v.status),
        can("violation:write") ? h("button", { class: "btn sm", onclick: changeStatus }, "Đổi trạng thái") : null), kv([
        ["Cơ sở", facilityName(v.facility_id)], ["Loại vi phạm", v.violation_type], ["Mức độ", badge(v.severity)],
        ["Ngày phát hiện", fmtDate(v.detected_date)], ["Căn cứ pháp lý", v.legal_basis], ["Mô tả", v.description],
        ["Từ tồn tại", v.finding_id ? h("a", { href: "#/findings/" + v.finding_id }, "Xem tồn tại gốc") : null]])),
      pens && h("div", { class: "card" }, head("Quyết định xử phạt", can("penalty:write") ? h("button", { class: "btn pri", onclick: addPen }, "+ Lập quyết định") : null),
        pens.length ? h("div", { class: "tbox" }, h("table", { class: "t" },
          h("thead", {}, h("tr", {}, ["Số quyết định", "Ngày", "Hình thức", "Số tiền", "Nộp phạt"].map((t) => h("th", { scope: "col" }, t)))),
          h("tbody", {}, pens.map((p) => h("tr", {}, h("td", {}, h("b", {}, p.decision_no)), h("td", {}, fmtDate(p.decision_date)),
            h("td", {}, label(p.penalty_form)), h("td", {}, fmtMoney(p.fine_amount)), h("td", {}, badge(p.payment_status)))))))
          : h("div", { class: "empty" }, "Chưa có quyết định xử phạt.")));
  },
});

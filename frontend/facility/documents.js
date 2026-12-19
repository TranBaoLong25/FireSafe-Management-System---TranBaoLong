// Hộp thoại tài liệu: xem file, tải xuống, thêm/sửa tài liệu, tải bản mới, danh sách phiên bản.
import { api } from "../shared/js/api.js";
import { h, field, toast, fmtDate } from "../shared/js/ui.js";
import { DOC_STATUS, optionsOf, errMsg, fmtDateTime, fmtSize, openDialog, fetchBlob, saveBlob, tbl, empty, pill } from "./common.js";

export const MAX_MB = 20;
const ACCEPT = ".pdf,.png,.jpg,.jpeg";
const STORED = "/api/v1/documents/";                      // file lưu trên server; còn lại là liên kết ngoài
export const hasStoredFile = (url) => Boolean(url) && url.startsWith(STORED);
const isHttp = (url) => /^https?:\/\//i.test(url || "");

/** Mô tả file hiện tại của tài liệu để Xem/Tải. */
export const currentTarget = (doc) => ({ title: doc.title, fileName: doc.file_name, mime: doc.mime_type, url: doc.file_url,
  path: hasStoredFile(doc.file_url) ? `/documents/${doc.document_id}/file` : null });
const versionTarget = (doc, v) => ({ title: `${doc.title} (v${v.version_no})`, fileName: v.file_name, mime: v.mime_type, url: v.file_url,
  path: hasStoredFile(v.file_url) ? `/documents/${doc.document_id}/versions/${v.version_no}/file` : null });
export const canOpen = (t) => Boolean(t.path) || isHttp(t.url);

export async function viewFile(t) {
  if (!t.path) {                                          // liên kết ngoài: chỉ mở http(s)
    if (isHttp(t.url)) window.open(t.url, "_blank", "noopener,noreferrer"); else toast("Không có file để xem", true);
    return;
  }
  let blob;
  try { blob = await fetchBlob(t.path); } catch (e) { toast(e.message, true); return; }
  const type = blob.type || t.mime || "";
  const url = URL.createObjectURL(blob);
  const body = type.startsWith("image/") ? h("img", { src: url, alt: t.title, class: "fac-img" })
    : type === "application/pdf" ? h("iframe", { src: url, title: t.title, class: "fac-pdf" })
      : h("p", {}, "Không xem trực tiếp được loại file này, hãy tải xuống.");
  const dlg = openDialog(t.title, body, [
    h("button", { class: "btn", type: "button", onclick: () => saveBlob(blob, t.fileName || "tai-lieu") }, "Tải xuống"),
    h("button", { class: "btn pri", type: "button", onclick: () => dlg.close() }, "Đóng")], { wide: true, onClose: () => URL.revokeObjectURL(url) });
}

export async function downloadFile(t) {
  if (!t.path) return viewFile(t);
  try { saveBlob(await fetchBlob(t.path), t.fileName || "tai-lieu"); } catch (e) { toast(e.message, true); }
}

const checkFile = (f) => (!f ? "Hãy chọn file" : !/\.(pdf|png|jpe?g)$/i.test(f.name) ? "Chỉ nhận file PDF, PNG hoặc JPG"
  : f.size > MAX_MB * 1024 * 1024 ? `File lớn hơn ${MAX_MB} MB` : null);

const fileInput = () => h("input", { type: "file", accept: ACCEPT, "aria-label": "File" });
const wrapFile = (input, label) => h("label", { class: "f wide" }, label, input, h("span", { class: "fac-file-hint" }, `PDF, PNG, JPG, tối đa ${MAX_MB} MB`));

/** Thêm (doc = null) hoặc sửa tài liệu. */
export function openDocumentForm({ dossierId, doc, types, onDone }) {
  const editing = Boolean(doc);
  const form = h("form", { class: "form" },
    field({ name: "title", label: "Tiêu đề", required: true, value: doc?.title, wide: true }),
    field({ name: "document_type_id", label: "Loại tài liệu", required: true, value: doc?.document_type_id, options: types.map((t) => [t.document_type_id, t.name]) }),
    field({ name: "document_no", label: "Số hiệu", value: doc?.document_no }),
    field({ name: "issue_date", label: "Ngày cấp", type: "date", value: doc?.issue_date }),
    field({ name: "expiry_date", label: "Ngày hết hạn (bắt buộc nếu loại có thời hạn)", type: "date", value: doc?.expiry_date }),
    field({ name: "issuing_authority", label: "Nơi cấp", value: doc?.issuing_authority, wide: true }),
    editing ? field({ name: "status", label: "Trạng thái", options: optionsOf(DOC_STATUS), required: true, value: doc.status }) : null);
  const file = fileInput();
  if (!editing) form.append(wrapFile(file, "File đính kèm (không bắt buộc)"));
  const err = h("div", { class: "err", role: "alert" });
  const val = (n) => form.elements[n].value.trim();

  async function save(ev) {
    const btn = ev.currentTarget; err.textContent = "";
    const typeInfo = types.find((t) => String(t.document_type_id) === form.elements.document_type_id.value);
    const bad = !val("title") ? "Bắt buộc nhập tiêu đề" : !form.elements.document_type_id.value ? "Bắt buộc chọn loại tài liệu"
      : typeInfo?.has_expiry && !val("expiry_date") ? "Loại tài liệu này phải có ngày hết hạn"
        : val("issue_date") && val("expiry_date") && val("expiry_date") < val("issue_date") ? "Ngày hết hạn không được trước ngày cấp"
          : !editing && file.files[0] && checkFile(file.files[0]);
    if (bad) { err.textContent = bad; return; }
    const body = { title: val("title"), document_type_id: Number(val("document_type_id")), document_no: val("document_no") || null,
      issue_date: val("issue_date") || null, expiry_date: val("expiry_date") || null, issuing_authority: val("issuing_authority") || null };
    btn.disabled = true;
    try {
      if (editing) {
        const changed = {};
        for (const [k, v] of Object.entries({ ...body, status: val("status") })) if ((doc[k] ?? null) !== v) changed[k] = v;
        if (Object.keys(changed).length) await api("/documents/" + doc.document_id, { method: "PATCH", body: changed });
        else toast("Không có thay đổi nào");
      } else {
        const created = (await api("/documents", { method: "POST", body: { ...body, dossier_id: dossierId } })).data;
        if (file.files[0]) {
          const fd = new FormData(); fd.append("file", file.files[0]);
          try { await api(`/documents/${created.document_id}/files`, { method: "POST", body: fd }); }
          catch (e) { toast(`Đã tạo tài liệu nhưng tải file thất bại: ${e.message}. Hãy dùng "Tải bản mới".`, true); }
        }
      }
      dlg.close(); toast(editing ? "Đã lưu tài liệu" : "Đã thêm tài liệu"); onDone();
    } catch (e) { err.textContent = errMsg(e); } finally { btn.disabled = false; }
  }
  const dlg = openDialog(editing ? "Sửa tài liệu" : "Thêm tài liệu", [form, err], [
    h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Hủy"),
    h("button", { class: "btn pri", type: "button", onclick: save }, "Lưu")]);
}

/** Tải lên phiên bản mới. */
export function openUploadVersion({ doc, onDone }) {
  const file = fileInput();
  const note = field({ name: "change_note", label: "Ghi chú thay đổi (không bắt buộc)", type: "textarea", wide: true });
  const err = h("div", { class: "err", role: "alert" });
  async function send(ev) {
    const btn = ev.currentTarget; err.textContent = "";
    const bad = checkFile(file.files[0]);
    if (bad) { err.textContent = bad; return; }
    const fd = new FormData(); fd.append("file", file.files[0]);
    const text = note.querySelector("textarea").value.trim();
    if (text) fd.append("change_note", text);
    btn.disabled = true;
    try { await api(`/documents/${doc.document_id}/files`, { method: "POST", body: fd }); dlg.close(); toast(`Đã tải lên phiên bản mới của "${doc.title}"`); onDone(); }
    catch (e) { err.textContent = errMsg(e); } finally { btn.disabled = false; }
  }
  const dlg = openDialog("Tải bản mới: " + doc.title, [
    h("p", { class: "fac-note" }, `Hiện là phiên bản ${doc.version}. Bản cũ vẫn được giữ trong lịch sử.`),
    h("div", { class: "form" }, wrapFile(file, "File *"), note), err], [
    h("button", { class: "btn", type: "button", onclick: () => dlg.close() }, "Hủy"),
    h("button", { class: "btn pri", type: "button", onclick: send }, "Tải lên")]);
}

/** Danh sách phiên bản, mới nhất trước. */
export async function openVersions({ doc }) {
  let detail;
  try { detail = (await api("/documents/" + doc.document_id)).data; } catch (e) { toast(e.message, true); return; }
  const versions = [...(detail.versions || [])].sort((a, b) => b.version_no - a.version_no);
  const rows = versions.map((v) => {
    const t = versionTarget(detail, v);
    return h("tr", {}, h("td", {}, `v${v.version_no} `, v.version_no === detail.version ? h("span", { class: "badge ok" }, "Hiện tại") : null),
      h("td", {}, v.file_name || (isHttp(v.file_url) ? "Liên kết ngoài" : "—")), h("td", {}, v.file_size ? fmtSize(v.file_size) : "—"),
      h("td", {}, fmtDateTime(v.uploaded_at)), h("td", {}, v.change_note || "—"),
      h("td", {}, canOpen(t) ? h("div", { class: "row" }, h("button", { class: "btn sm", type: "button", onclick: () => viewFile(t) }, "Xem"),
        t.path ? h("button", { class: "btn sm", type: "button", onclick: () => downloadFile(t) }, "Tải") : null) : ""));
  });
  const dlg = openDialog("Phiên bản: " + detail.title, rows.length ? tbl(["Bản", "File", "Dung lượng", "Tải lên lúc", "Ghi chú", ""], rows) : empty("Tài liệu chưa có file nào."),
    [h("button", { class: "btn pri", type: "button", onclick: () => dlg.close() }, "Đóng")], { wide: true });
}

export { pill, fmtDate };

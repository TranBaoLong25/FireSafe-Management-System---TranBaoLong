// Định tuyến bằng #/duong-dan. Mỗi trang: page({path, title, group, menu, perm, kpi, render(view, params)})
//   kpi (không bắt buộc): {label, path, query} – ô số liệu nhanh trên trang chủ, đếm bằng meta.total của API
import { can } from "./api.js";
import { h, errorText } from "./ui.js";

const pages = [];
export const page = (def) => pages.push(def);
// Trang có quyền xem và có trên menu (trang chủ dùng để tự hiện lối tắt, số liệu nhanh)
export const visiblePages = () => pages.filter((p) => p.menu && (!p.perm || can(...[].concat(p.perm))));
export const go = (path) => { location.hash = "#" + path; };

function match(path) {
  for (const p of pages) {
    const keys = [];
    const re = new RegExp("^" + p.path.replace(/:(\w+)/g, (_, k) => (keys.push(k), "([^/]+)")) + "$");
    const m = path.match(re);
    if (m) return { p, params: Object.fromEntries(keys.map((k, i) => [k, decodeURIComponent(m[i + 1])])) };
  }
  return null;
}

const GROUPS = ["", "Quản trị", "Cơ sở", "Thiết bị", "Kiểm tra", "Tồn tại – vi phạm – sự cố"];

export function buildMenu(nav) {
  const groups = Object.fromEntries(GROUPS.map((g) => [g, []]));
  for (const p of visiblePages()) (groups[p.group || ""] ||= []).push(p);
  nav.replaceChildren(...Object.entries(groups).filter(([, ps]) => ps.length).flatMap(([g, ps]) => [g ? h("h4", {}, g) : null,
    ...ps.map((p) => h("a", { href: "#" + p.path, "data-path": p.path }, p.menu))]).filter(Boolean));
}

export function start(view, titleEl, nav) {
  async function render() {
    const path = location.hash.slice(1) || "/";
    const found = match(path);
    nav.querySelectorAll("a").forEach((a) => a.classList.toggle("on", path === a.dataset.path || (a.dataset.path !== "/" && path.startsWith(a.dataset.path + "/"))));
    if (!found) { titleEl.textContent = "Không tìm thấy"; view.replaceChildren(h("div", { class: "card" }, "Trang không tồn tại.")); return; }
    const { p, params } = found;
    titleEl.textContent = p.title;
    document.title = p.title + " – FireSafe";
    if (p.perm && !can(...[].concat(p.perm))) { view.replaceChildren(h("div", { class: "card" }, "Bạn không có quyền xem trang này.")); return; }
    view.replaceChildren(h("div", { class: "empty" }, "Đang tải…"));
    try { await p.render(view, params); } catch (e) { view.replaceChildren(h("div", { class: "card err" }, errorText(e))); }
  }
  addEventListener("hashchange", render);
  render();
}

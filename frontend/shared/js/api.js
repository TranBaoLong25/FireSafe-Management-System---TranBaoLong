// Gọi API qua gateway (/api/v1), tự gắn token, tự làm mới token khi hết hạn, lỗi thì ném ApiError.
const BASE = "/api/v1";
const S = sessionStorage; // đóng trình duyệt là phải đăng nhập lại

export class ApiError extends Error {
  constructor(status, message, details) { super(message); this.status = status; this.details = details; }
}

export const session = {
  get access() { return S.getItem("fs.access"); },
  get refresh() { return S.getItem("fs.refresh"); },
  get user() { try { return JSON.parse(S.getItem("fs.user") || "null"); } catch { return null; } },
  save(tokens, user) {
    if (tokens) { S.setItem("fs.access", tokens.access_token); S.setItem("fs.refresh", tokens.refresh_token); }
    if (user) S.setItem("fs.user", JSON.stringify(user));
  },
  clear() { ["fs.access", "fs.refresh", "fs.user"].forEach((k) => S.removeItem(k)); },
};

export function can(...perms) {
  const u = session.user;
  if (!u) return false;
  if (!perms.length || u.roles?.includes("ADMIN")) return true;
  return perms.some((p) => u.permissions?.includes(p));
}

function toLogin(reason) {
  session.clear();
  location.href = "login.html" + (reason ? "?r=" + encodeURIComponent(reason) : "");
}

let refreshing = null;
async function refreshTokens() {
  refreshing ??= fetch(BASE + "/auth/refresh", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh_token: session.refresh }),
  }).then(async (r) => {
    if (!r.ok) return false;
    session.save((await r.json()).data);
    return true;
  }).finally(() => { refreshing = null; });
  return refreshing;
}

export async function api(path, { method = "GET", body, query } = {}, retried = false, waits = 0) {
  const q = query ? Object.entries(query).filter(([, v]) => v !== "" && v != null) : [];
  const url = BASE + path + (q.length ? "?" + new URLSearchParams(q) : "");
  const headers = {};
  if (session.access) headers.Authorization = "Bearer " + session.access;
  const isForm = body instanceof FormData;
  if (body !== undefined && !isForm) headers["Content-Type"] = "application/json";
  const res = await fetch(url, { method, headers, body: body === undefined || isForm ? body : JSON.stringify(body) });
  if (res.status === 401 && session.refresh && !retried && !path.startsWith("/auth/")) {
    if (await refreshTokens()) return api(path, { method, body, query }, true);
    toLogin("Phiên đăng nhập đã hết hạn");
  }
  if (res.status === 429 && waits < 5) { // gateway giới hạn số lượt gọi mỗi giây: chờ rồi gọi lại
    await new Promise((ok) => setTimeout(ok, 500 + Math.random() * 1000));
    return api(path, { method, body, query }, retried, waits + 1);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const e = data?.error || {};
    throw new ApiError(res.status, e.message || `Lỗi ${res.status}`, e.details);
  }
  return data;
}

export async function login(username, password) {
  const r = await api("/auth/login", { method: "POST", body: { username, password } });
  session.save(r.data, { username, roles: r.data.roles, permissions: r.data.permissions });
  try {
    const me = (await api("/auth/me")).data;
    session.save(null, { ...session.user, id: me.user_id, full_name: me.full_name, unit_id: me.unit_id });
  } catch { /* thiếu tên hiển thị không chặn đăng nhập */ }
}

export async function logout(reason) {
  try { await api("/auth/logout", { method: "POST", body: { refresh_token: session.refresh } }); } catch { /* đã hết phiên */ }
  toLogin(reason);
}

// Tự đăng xuất khi không thao tác quá số phút Admin đặt ở màn hình Cấu hình hệ thống (T9-06).
// Mỗi phút đọc lại cấu hình nên các máy đang mở cũng nhận giá trị mới, không phải đăng nhập lại.
export function watchIdle() {
  let minutes = 30, last = Date.now(); // 30: dùng tạm khi chưa đọc được cấu hình
  const load = () => api("/system-config").then((r) => { minutes = r.data.idle_minutes; }).catch(() => {});
  ["click", "keydown", "mousemove", "scroll"].forEach((e) => addEventListener(e, () => { last = Date.now(); }, { passive: true }));
  load();
  setInterval(load, 60000);
  const timer = setInterval(() => {
    if (Date.now() - last < minutes * 60000) return;
    clearInterval(timer);
    logout(`Hết phiên do không thao tác ${minutes} phút`);
  }, 5000);
}

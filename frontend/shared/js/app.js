import { session, logout, watchIdle } from "./api.js";
import { buildMenu, start } from "./router.js";
import "../../modules.js";

if (!session.access) location.href = "login.html";
else {
  const u = session.user || {};
  document.getElementById("who").innerHTML = "";
  document.getElementById("who").append(Object.assign(document.createElement("b"), { textContent: u.full_name || u.username }),
    " · " + (u.roles || []).join(", "));
  document.getElementById("logout").onclick = () => logout("Đã đăng xuất");
  const nav = document.getElementById("menu");
  buildMenu(nav);
  start(document.getElementById("view"), document.getElementById("title"), nav);
  watchIdle();
}

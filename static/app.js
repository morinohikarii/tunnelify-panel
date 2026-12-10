/* Tunnelify Panel — front-end (no build step, no CDN). */
"use strict";

const I18N = {
  fa: {
    brand: "پنل تانلیفای", brand_sub: "پنل رایگان و متن‌باز VLESS",
    demo_badge: "حالت دمو", real_badge: "متصل به سرور",
    login: "ورود", tab_dashboard: "داشبورد", tab_users: "کاربران",
    tab_scanner: "اسکنر آی‌پی تمیز", tab_settings: "تنظیمات",
    servers: "سرورها", create_user: "ساخت کاربر جدید",
    ph_email: "نام کاربر (مثل mori-1)", ph_gb: "حجم (گیگ، ۰ = نامحدود)",
    ph_days: "روز", create: "ساختن", users: "کاربران",
    ph_search: "جستجو…", th_user: "کاربر", th_status: "وضعیت",
    th_traffic: "مصرف", th_expiry: "انقضا", th_actions: "عملیات",
    scan_title: "اسکنر آی‌پی تمیز",
    scan_desc: "زمان اتصال TCP به آی‌پی‌های Cloudflare را اندازه می‌گیرد و سریع‌ترین‌ها را نشان می‌دهد. سریع‌ترین آی‌پی معمولاً تمیزترین مسیر را دارد.",
    scan_run: "اجرای اسکن", th_ping: "پینگ",
    add_server: "افزودن سرور 3x-ui",
    ph_srv_name: "نام سرور (مثل سنگاپور)", ph_srv_host: "هاست عمومی (مثل sg.example.com)",
    ph_srv_panel: "آدرس پنل (مثل http://127.0.0.1:28765/mori-panel)",
    ph_srv_user: "نام کاربری پنل", ph_srv_pass: "رمز پنل (اختیاری — یا pass_file در کانفیگ)",
    ph_srv_inbound: "inbound_id (۰ = خودکار، اولین VLESS)",
    add: "افزودن", about: "درباره",
    about_text: "پنل تانلیفای یک ابزار رایگان و متن‌باز (MIT) است که روی سرور خودت اجرا می‌شود و کاربرهای VLESS را روی پنل‌های 3x-ui مدیریت می‌کند. این پنل با ربات فروشگاهی @tunnelifybot فرق دارد — همان خانواده‌ی برند، ولی محصولی جداست: ربات فروشگاه اشتراک می‌فروشد، این پنل یک ابزار رایگان برای همه است.",
    version: "نسخه", copy_link: "کپی لینک", copy_qr: "کپی QR",
    extend: "تمدید", reset: "ریست مصرف", delete: "حذف",
    ph_admin_pass: "رمز ادمین",
    total_users: "کل کاربران", total_down: "دانلود کل", total_up: "آپلود کل",
    active: "فعال", inactive: "غیرفعال", expired: "منقضی",
    unlimited: "نامحدود", days_left: "روز مانده", copy: "کپی",
    enable: "فعال کردن", disable: "غیرفعال کردن",
    confirm_delete: "کاربر حذف شود؟", extend_days: "چند روز تمدید شود؟",
    copied: "کپی شد ✓", err: "خطا", need_login: "اول وارد شو",
    scan_running: "در حال اسکن…", scan_done: "اسکن تمام شد",
    user_created: "کاربر ساخته شد", user_deleted: "کاربر حذف شد",
    server_added: "سرور اضافه شد — حالت دمو را خاموش و پنل را ری‌استارت کن تا وصل شود",
    logged_in: "وارد شدی", wrong_pass: "رمز اشتباه است",
  },
  en: {
    brand: "Tunnelify Panel", brand_sub: "Free & open-source VLESS panel",
    demo_badge: "Demo mode", real_badge: "Connected to servers",
    login: "Login", tab_dashboard: "Dashboard", tab_users: "Users",
    tab_scanner: "Clean IP Scanner", tab_settings: "Settings",
    servers: "Servers", create_user: "Create user",
    ph_email: "Username (e.g. mori-1)", ph_gb: "Volume (GB, 0 = unlimited)",
    ph_days: "Days", create: "Create", users: "Users",
    ph_search: "Search…", th_user: "User", th_status: "Status",
    th_traffic: "Usage", th_expiry: "Expiry", th_actions: "Actions",
    scan_title: "Clean IP Scanner",
    scan_desc: "Measures TCP connect time to Cloudflare IPs and shows the fastest ones. The fastest IP usually has the cleanest route.",
    scan_run: "Run scan", th_ping: "Ping",
    add_server: "Add 3x-ui server",
    ph_srv_name: "Server name (e.g. Singapore)", ph_srv_host: "Public host (e.g. sg.example.com)",
    ph_srv_panel: "Panel URL (e.g. http://127.0.0.1:28765/mori-panel)",
    ph_srv_user: "Panel username", ph_srv_pass: "Panel password (optional — or pass_file in config)",
    ph_srv_inbound: "inbound_id (0 = auto, first VLESS)",
    add: "Add", about: "About",
    about_text: "Tunnelify Panel is a free and open-source (MIT) tool that runs on your own server and manages VLESS users on 3x-ui panels. It is different from the @tunnelifybot shop bot — same brand family, different product: the shop bot sells subscriptions, this panel is a free tool for everyone.",
    version: "Version", copy_link: "Copy link", copy_qr: "Copy QR",
    extend: "Extend", reset: "Reset usage", delete: "Delete",
    ph_admin_pass: "Admin password",
    total_users: "Total users", total_down: "Total download", total_up: "Total upload",
    active: "Active", inactive: "Disabled", expired: "Expired",
    unlimited: "Unlimited", days_left: "days left", copy: "Copy",
    enable: "Enable", disable: "Disable",
    confirm_delete: "Delete this user?", extend_days: "Extend by how many days?",
    copied: "Copied ✓", err: "Error", need_login: "Please log in first",
    scan_running: "Scanning…", scan_done: "Scan finished",
    user_created: "User created", user_deleted: "User deleted",
    server_added: "Server added — switch off demo mode and restart the panel to connect it",
    logged_in: "Logged in", wrong_pass: "Wrong password",
  },
};

let lang = localStorage.getItem("tp_lang") || "fa";
let token = localStorage.getItem("tp_token") || "";
let cfg = null;
let servers = [];
let usersByServer = {};
let currentServer = "";
let currentUser = null;
let scanResults = [];

const $ = (s) => document.querySelector(s);
const t = (k) => (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k;

function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  setTimeout(() => el.classList.add("hidden"), 2500);
}

function applyI18n() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "fa" ? "rtl" : "ltr";
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    el.placeholder = t(el.dataset.i18nPh);
  });
  $("#langBtn").textContent = lang === "fa" ? "EN" : "فارسی";
  document.title = lang === "fa" ? "پنل تانلیفای — Tunnelify Panel" : "Tunnelify Panel";
}

async function api(path, opts = {}) {
  const res = await fetch(path, {
    ...opts,
    headers: { "Content-Type": "application/json",
               ...(token ? { "X-Admin-Token": token } : {}),
               ...(opts.headers || {}) },
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || ("HTTP " + res.status));
  return data;
}

function fmtBytes(n) {
  if (!n) return "0 B";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++; }
  return n.toFixed(n < 10 ? 1 : 0) + " " + units[i];
}

function fmtDate(ms) {
  if (!ms) return "—";
  return new Date(ms).toLocaleDateString(lang === "fa" ? "fa-IR" : "en-GB");
}

function daysLeft(ms) {
  if (!ms) return "—";
  return Math.max(0, Math.ceil((ms - Date.now()) / 86400000));
}

function trafficPct(u) {
  if (!u.totalGB) return 0;
  return Math.min(100, ((u.up + u.down) / u.totalGB) * 100);
}

function qrSvg(text) {
  const qr = qrcodegen.QrCode.encodeText(text, qrcodegen.QrCode.Ecc.MEDIUM);
  const border = 4, size = qr.size;
  let parts = [];
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      if (qr.getModule(x, y)) parts.push(`M${x + border},${y + border}h1v1h-1z`);
    }
  }
  const total = size + border * 2;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${total} ${total}" shape-rendering="crispEdges"><rect width="100%" height="100%" fill="#fff"/><path d="${parts.join(" ")}" fill="#0a1128"/></svg>`;
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch (e) {
    const ta = document.createElement("textarea");
    ta.value = text; document.body.appendChild(ta);
    ta.select(); document.execCommand("copy"); ta.remove();
  }
  toast(t("copied"));
}

/* ---------- config / auth ---------- */

async function loadConfig() {
  cfg = await api("/api/config");
  servers = cfg.servers || [];
  $("#version").textContent = cfg.version || "—";
  const badge = $("#demoBadge");
  if (cfg.demo) {
    badge.textContent = t("demo_badge");
    badge.classList.remove("real");
  } else {
    badge.textContent = t("real_badge");
    badge.classList.add("real");
  }
  $("#loginBtn").style.display = cfg.auth_required ? "" : "none";
  const sel = $("#fServer");
  sel.innerHTML = servers.map((s) => `<option value="${s.id}">${s.name}</option>`).join("");
  currentServer = servers[0] ? servers[0].id : "";
  if (cfg.auth_required && !token) openLogin();
}

function openLogin() { $("#loginModal").classList.remove("hidden"); }
function closeLogin() { $("#loginModal").classList.add("hidden"); }

/* ---------- dashboard ---------- */

async function loadStatus() {
  try {
    const st = await api("/api/status");
    const totals = st.totals || {};
    $("#totals").innerHTML = `
      <div class="card"><div class="stat-num">${totals.users || 0}</div><div class="stat-label">${t("total_users")}</div></div>
      <div class="card"><div class="stat-num">${fmtBytes(totals.down || 0)}</div><div class="stat-label">${t("total_down")}</div></div>
      <div class="card"><div class="stat-num">${fmtBytes(totals.up || 0)}</div><div class="stat-label">${t("total_up")}</div></div>`;
    $("#serverCards").innerHTML = (st.servers || []).map((s) => `
      <div class="card">
        <div class="stat-num" style="font-size:1.15rem">${s.name}</div>
        <div class="muted">${s.host}</div>
        <div style="margin-top:10px">${t("total_users")}: <b>${s.users}</b> · ${fmtBytes((s.up || 0) + (s.down || 0))}</div>
        <div style="margin-top:6px"><span class="pill ${s.ready ? "on" : "off"}">${s.ready ? "●" : "○"} ${s.ready ? t("active") : t("inactive")}</span></div>
        ${s.error ? `<div class="muted" style="margin-top:6px">${s.error}</div>` : ""}
      </div>`).join("");
  } catch (e) {
    if (String(e.message).includes("401")) openLogin();
  }
}

/* ---------- users ---------- */

async function loadUsers() {
  if (!currentServer) { $("#usersBody").innerHTML = ""; return; }
  try {
    const data = await api("/api/users?server=" + encodeURIComponent(currentServer));
    usersByServer[currentServer] = data.users || [];
    renderUsers();
  } catch (e) {
    if (String(e.message).includes("401")) openLogin();
  }
}

function userStatus(u) {
  if (!u.enable) return `<span class="pill off">${t("inactive")}</span>`;
  if (u.expiryTime && u.expiryTime < Date.now()) return `<span class="pill off">${t("expired")}</span>`;
  return `<span class="pill on">${t("active")}</span>`;
}

function renderUsers() {
  const q = ($("#search").value || "").toLowerCase();
  const list = (usersByServer[currentServer] || []).filter((u) => u.email.toLowerCase().includes(q));
  $("#usersBody").innerHTML = list.map((u) => {
    const used = u.up + u.down;
    const cap = u.totalGB ? fmtBytes(u.totalGB) : t("unlimited");
    return `<tr>
      <td><b>${u.email}</b><br><span class="muted">${u.server || ""}</span></td>
      <td>${userStatus(u)}</td>
      <td><div class="bar"><div style="width:${trafficPct(u)}%"></div></div>
        <span class="muted">${fmtBytes(used)} / ${cap}</span></td>
      <td>${fmtDate(u.expiryTime)}<br><span class="muted">${daysLeft(u.expiryTime)} ${t("days_left")}</span></td>
      <td><button class="btn" data-open="${u.email}">${t("copy")}</button></td>
    </tr>`;
  }).join("");
  document.querySelectorAll("[data-open]").forEach((b) => {
    b.onclick = () => openUser(b.dataset.open);
  });
}

function findUser(email) {
  return (usersByServer[currentServer] || []).find((u) => u.email === email);
}

function openUser(email) {
  const u = findUser(email);
  if (!u) return;
  currentUser = u;
  $("#mEmail").textContent = u.email;
  $("#mLink").textContent = u.link || "—";
  $("#mQr").innerHTML = u.link ? qrSvg(u.link) : "";
  $("#mStats").innerHTML = `${t("th_traffic")}: ${fmtBytes(u.up + u.down)} / ${u.totalGB ? fmtBytes(u.totalGB) : t("unlimited")}<br>${t("th_expiry")}: ${fmtDate(u.expiryTime)} (${daysLeft(u.expiryTime)} ${t("days_left")})`;
  $("#mToggle").textContent = u.enable ? t("disable") : t("enable");
  $("#userModal").classList.remove("hidden");
}

async function userAction(action, extra = {}) {
  if (!currentUser) return;
  try {
    const data = await api(`/api/users/${encodeURIComponent(currentUser.email)}/${action}`, {
      method: "POST",
      body: JSON.stringify({ server: currentServer, ...extra }),
    });
    await loadUsers();
    if (data.user) openUser(data.user.email);
    else $("#userModal").classList.add("hidden");
  } catch (e) {
    toast(t("err") + ": " + e.message);
  }
}

/* ---------- scanner ---------- */

function showRadar(on) {
  const box = $("#radarBox");
  if (!box) return;
  box.classList.toggle("hidden", !on);
  const tx = $("#radarText");
  if (tx) tx.textContent = on ? t("scan_running") : "";
}

async function runScan() {
  $("#scanBtn").disabled = true;
  $("#scanStatus").textContent = t("scan_running");
  showRadar(true);
  try {
    const data = await api("/api/scan");
    scanResults = data.results || [];
    $("#scanBody").innerHTML = scanResults.map((r, i) => `
      <tr><td>${i + 1}</td><td style="direction:ltr">${r.ip}</td><td>${r.ms} ms</td>
      <td><button class="btn" data-copy-ip="${r.ip}">${t("copy")}</button></td></tr>`).join("");
    document.querySelectorAll("[data-copy-ip]").forEach((b) => {
      b.onclick = () => copyText(b.dataset.copyIp);
    });
    $("#scanStatus").textContent = t("scan_done") + (data.cached ? " (cached)" : "");
  } catch (e) {
    toast(t("err") + ": " + e.message);
  }
  showRadar(false);
  $("#scanBtn").disabled = false;
}

/* ---------- wiring ---------- */

document.querySelectorAll(".tab").forEach((b) => {
  b.onclick = () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.remove("active"));
    document.querySelectorAll(".page").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    $("#tab-" + b.dataset.tab).classList.add("active");
    if (b.dataset.tab === "users") loadUsers();
    if (b.dataset.tab === "dashboard") loadStatus();
  };
});

$("#langBtn").onclick = () => {
  lang = lang === "fa" ? "en" : "fa";
  localStorage.setItem("tp_lang", lang);
  applyI18n();
  loadStatus(); renderUsers();
};

$("#loginBtn").onclick = openLogin;
$("#loginClose").onclick = closeLogin;
$("#modalClose").onclick = () => $("#userModal").classList.add("hidden");
$("#loginForm").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const data = await api("/api/login", {
      method: "POST",
      body: JSON.stringify({ password: $("#loginPass").value }),
    });
    token = data.token;
    localStorage.setItem("tp_token", token);
    closeLogin();
    toast(t("logged_in"));
    loadStatus(); loadUsers();
  } catch (err) {
    toast(t("wrong_pass"));
  }
};

$("#fServer").onchange = (e) => { currentServer = e.target.value; loadUsers(); };
$("#search").oninput = renderUsers;

$("#createForm").onsubmit = async (e) => {
  e.preventDefault();
  try {
    const data = await api("/api/users", {
      method: "POST",
      body: JSON.stringify({
        server: $("#fServer").value,
        email: $("#fEmail").value.trim(),
        gb: Number($("#fGb").value),
        days: Number($("#fDays").value),
      }),
    });
    toast(t("user_created"));
    $("#fEmail").value = "";
    currentServer = $("#fServer").value;
    await loadUsers();
    openUser(data.user.email);
  } catch (err) {
    toast(t("err") + ": " + err.message);
  }
};

$("#mCopyLink").onclick = () => currentUser && copyText(currentUser.link || "");
$("#mCopyQr").onclick = () => currentUser && copyText(currentUser.link || "");
$("#mToggle").onclick = () => userAction("toggle");
$("#mReset").onclick = () => { if (confirm(t("reset"))) userAction("reset"); };
$("#mDelete").onclick = async () => {
  if (!currentUser || !confirm(t("confirm_delete"))) return;
  try {
    await api(`/api/users/${encodeURIComponent(currentUser.email)}?server=${encodeURIComponent(currentServer)}`, { method: "DELETE" });
    $("#userModal").classList.add("hidden");
    toast(t("user_deleted"));
    loadUsers();
  } catch (e) {
    toast(t("err") + ": " + e.message);
  }
};
$("#mExtend").onclick = () => {
  const days = Number(prompt(t("extend_days"), "30"));
  if (days > 0) userAction("extend", { days });
};

$("#scanBtn").onclick = runScan;

$("#serverForm").onsubmit = async (e) => {
  e.preventDefault();
  try {
    await api("/api/servers", {
      method: "POST",
      body: JSON.stringify({
        name: $("#sName").value.trim(),
        host: $("#sHost").value.trim(),
        panel: $("#sPanel").value.trim(),
        user: $("#sUser").value.trim(),
        password: $("#sPass").value,
        inbound_id: Number($("#sInbound").value || 0),
      }),
    });
    toast(t("server_added"));
    $("#serverNote").textContent = t("server_added");
    e.target.reset();
  } catch (err) {
    toast(t("err") + ": " + err.message);
  }
};

applyI18n();
loadConfig().then(() => { loadStatus(); loadUsers(); });

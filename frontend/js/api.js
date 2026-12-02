/* ============================================================
   Stayscape Alwar — api.js
   Single place where the frontend talks to the FastAPI backend.

   • adds the JWT automatically
   • normalises errors {success:false, error:{message}}
   • loading / offline handling
   Usage:
     const data = await api.get('/hotels?q=lake');
     const res  = await api.post('/auth/login', {email, password});
   ============================================================ */

const API_BASE = "/api";
const TOKEN_KEY = "stayscape_token";
const USER_KEY  = "stayscape_user";

const api = {
  /* ---- token / user storage ---- */
  getToken() { return localStorage.getItem(TOKEN_KEY) || ""; },
  setSession(token, user) {
    localStorage.setItem(TOKEN_KEY, token);
    localStorage.setItem(USER_KEY, JSON.stringify(user));
  },
  getUser() {
    try { return JSON.parse(localStorage.getItem(USER_KEY) || "null"); }
    catch { return null; }
  },
  clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  },
  isLoggedIn() { return !!this.getToken(); },
  isAdmin() { const u = this.getUser(); return u && u.role === "admin"; },

  /* ---- core request (with timeout so buttons never hang) ---- */
  async request(path, { method = "GET", body = null, auth = true, timeout = 10000 } = {}) {
    const headers = { "Content-Type": "application/json" };
    const token = this.getToken();
    if (auth && token) headers["Authorization"] = `Bearer ${token}`;

    // AbortController: kill the request after `timeout` ms so the UI
    // always recovers (spinner stops, button re-enables, toast shows).
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeout);

    let res;
    try {
      res = await fetch(API_BASE + path, {
        method,
        headers,
        body: body ? JSON.stringify(body) : undefined,
        signal: ctrl.signal,
      });
    } catch (e) {
      if (e && e.name === "AbortError") {
        throw { message: "Request timed out — check your connection and try again.", code: "timeout" };
      }
      throw { message: "Cannot reach the server. Check your connection and try again.", code: "network" };
    } finally {
      clearTimeout(timer);
    }

    let data = null;
    const text = await res.text();
    if (text) { try { data = JSON.parse(text); } catch { data = { raw: text }; } }

    if (!res.ok) {
      // session expired / invalid token → clear so UI shows "login"
      if (res.status === 401 && auth && token) this.clearSession();
      const errObj = (data && data.error) || {};
      throw {
        status: res.status,
        code: errObj.code || "error",
        message: errObj.message || `Request failed (${res.status})`,
        details: errObj.details || null,
      };
    }
    return data;
  },

  get(path, opts = {})      { return this.request(path, { ...opts, method: "GET" }); },
  post(path, body, opts = {}) { return this.request(path, { ...opts, method: "POST", body }); },
  patch(path, body, opts = {}) { return this.request(path, { ...opts, method: "PATCH", body }); },
  del(path, opts = {})      { return this.request(path, { ...opts, method: "DELETE" }); },
};

/* ---- tiny helpers shared by pages ---- */
const $  = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

function fmtINR(n) {
  return "₹" + Number(n || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 });
}
function fmtDate(d) {
  const dt = new Date(d);
  return dt.toLocaleDateString("en-IN", { day: "numeric", month: "short", year: "numeric" });
}
function stars(rating) {
  const r = Math.round(Number(rating) || 0);
  return "★".repeat(r) + "☆".repeat(5 - r);
}
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
}
function todayISO(offsetDays = 0) {
  const d = new Date(); d.setDate(d.getDate() + offsetDays);
  return d.toISOString().split("T")[0];
}

/* ---- toast notifications ---- */
function toast(message, type = "info") {
  let zone = $(".toast-zone");
  if (!zone) { zone = document.createElement("div"); zone.className = "toast-zone"; document.body.appendChild(zone); }
  const el = document.createElement("div");
  el.className = `toast ${type}`;
  el.textContent = message;
  zone.appendChild(el);
  setTimeout(() => { el.style.opacity = "0"; el.style.transform = "translateX(70px)"; }, 3200);
  setTimeout(() => el.remove(), 3700);
}

/* ---- button loading state ---- */
function setLoading(btn, on, label = "Please wait…") {
  if (!btn) return;
  if (on) {
    btn.dataset.html = btn.innerHTML;
    btn.classList.add("loading");
    btn.innerHTML = `<span class="spinner"></span> ${label}`;
    btn.disabled = true;
  } else {
    btn.classList.remove("loading");
    btn.innerHTML = btn.dataset.html || btn.innerHTML;
    btn.disabled = false;
  }
}

/* ---- gold confetti (used on demo booking success) ---- */
function confetti() {
  const colors = ["#C9A227", "#E8C766", "#0B1F3A", "#1B3E6B", "#FFFFFF"];
  for (let i = 0; i < 60; i++) {
    const p = document.createElement("i");
    p.className = "confetti-piece";
    p.style.left = Math.random() * 100 + "vw";
    p.style.top = -10 - Math.random() * 40 + "px";
    p.style.background = colors[i % colors.length];
    p.style.animationDelay = Math.random() * 0.5 + "s";
    p.style.animationDuration = 1.2 + Math.random() * 1.2 + "s";
    document.body.appendChild(p);
    setTimeout(() => p.remove(), 3000);
  }
}

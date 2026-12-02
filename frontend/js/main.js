/* ============================================================
   Stayscape Alwar — main.js
   Shared UI behaviour: theme toggle, navigation, auth-aware
   navbar, scroll-reveal animations, counters, tilt, spinner.
   Included by every page after api.js.
   ============================================================ */

/* ---------------- Dark / light theme ---------------- */
const Theme = {
  KEY: "stayscape_theme",
  get() { return localStorage.getItem(this.KEY) || "light"; },
  set(mode) {
    localStorage.setItem(this.KEY, mode);
    document.documentElement.setAttribute("data-theme", mode);
    const btn = $("#themeToggle");
    if (btn) btn.textContent = mode === "dark" ? "☀️" : "🌙";
  },
  toggle() { this.set(this.get() === "dark" ? "light" : "dark"); },
};

/* ---------------- Navbar (auth-aware + mobile) ---------------- */
function renderNav() {
  const slot = $("#navAuth");
  if (slot) {
    if (api.isLoggedIn()) {
      const user = api.getUser() || {};
      const initial = (user.full_name || "?").trim().charAt(0).toUpperCase();
      slot.innerHTML = `
        ${api.isAdmin() ? `<a href="/pages/admin.html" class="btn btn-ghost btn-sm">🛠 Admin</a>` : ""}
        <a href="/pages/dashboard.html" class="btn btn-ghost btn-sm" title="My account">👤 ${esc(initial)}</a>
        <button class="icon-btn" id="logoutBtn" title="Log out">⎋</button>`;
      const out = $("#logoutBtn");
      if (out) out.onclick = doLogout;
    } else {
      slot.innerHTML = `
        <a href="/pages/login.html" class="btn btn-ghost btn-sm">Log in</a>
        <a href="/pages/register.html" class="btn btn-gold btn-sm">Sign up</a>`;
    }
  }

  renderMobileMenu();   // runs on EVERY page (even without #navAuth)
}

function doLogout() {
  api.clearSession();
  toast("Logged out — see you soon!", "ok");
  setTimeout(() => (window.location.href = "/pages/login.html"), 500);
}

/* Mobile slide-down menu also carries auth + theme (navbar hides them ≤720px) */
function renderMobileMenu() {
  const links = $("#navLinks");
  if (!links || links.querySelector(".m-only")) return;

  const auth = api.isLoggedIn()
    ? `${api.isAdmin() ? `<a class="m-only" href="/pages/admin.html">🛠 Admin panel</a>` : ""}
       <a class="m-only" href="/pages/dashboard.html">👤 My account</a>
       <a class="m-only" href="#" data-logout>⎋ Log out</a>`
    : `<a class="m-only" href="/pages/login.html">🔑 Log in</a>
       <a class="m-only" href="/pages/register.html">✨ Sign up</a>`;

  links.insertAdjacentHTML("beforeend", `
    ${auth}
    <a class="m-only" href="#" data-theme-switch>🌙 Switch theme</a>`);

  const lo = links.querySelector("[data-logout]");
  if (lo) lo.addEventListener("click", (e) => { e.preventDefault(); doLogout(); });

  const th = links.querySelector("[data-theme-switch]");
  if (th) th.addEventListener("click", (e) => {
    e.preventDefault();
    Theme.toggle();
    th.textContent = Theme.get() === "dark" ? "☀️ Switch theme" : "🌙 Switch theme";
  });
}

function initNav() {
  const burger = $("#hamburger");
  const links = $("#navLinks");
  if (burger && links) burger.onclick = () => links.classList.toggle("open");

  // close mobile menu after tapping a link
  $$("#navLinks a").forEach(a => a.onclick = () => links.classList.remove("open"));

  // active link highlight
  const here = location.pathname.split("/").pop() || "index.html";
  $$("#navLinks a").forEach(a => {
    if (a.getAttribute("href") && a.getAttribute("href").endsWith(here)) a.classList.add("active");
  });

  // shadow on scroll
  const nav = $(".navbar");
  if (nav) {
    const onScroll = () => nav.classList.toggle("scrolled", window.scrollY > 12);
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }
}

/* ---------------- Reveal-on-scroll ---------------- */
function initReveal(root = document) {
  const els = $$(".reveal", root);
  if (!("IntersectionObserver" in window)) { els.forEach(e => e.classList.add("in")); return; }
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); } });
  }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
  els.forEach(el => io.observe(el));
}

/* ---------------- Animated counters ---------------- */
function animateCounters(root = document) {
  $$("[data-count]", root).forEach(el => {
    const target = Number(el.dataset.count);
    const prefix = el.dataset.prefix || "";
    let started = false;
    const run = () => {
      if (started) return; started = true;
      const duration = 1200, t0 = performance.now();
      const final = prefix + Math.round(target).toLocaleString("en-IN");
      const tick = (t) => {
        const p = Math.min((t - t0) / duration, 1);
        const eased = 1 - Math.pow(1 - p, 3);
        el.textContent = prefix + Math.round(target * eased).toLocaleString("en-IN");
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
      // fallback: background tabs throttle rAF — force the final value
      setTimeout(() => { el.textContent = final; }, duration + 250);
    };
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((es) => es.forEach(e => e.isIntersecting && (run(), io.disconnect())));
      io.observe(el);
    } else run();
  });
}

/* ---------------- 3D card tilt ---------------- */
function initTilt(root = document) {
  if (window.matchMedia("(hover: none)").matches) return; // touch → skip
  $$(".tilt", root).forEach(card => {
    card.addEventListener("mousemove", (e) => {
      const r = card.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      card.style.setProperty("--ry", (x * 10).toFixed(2) + "deg");
      card.style.setProperty("--rx", (-y * 10).toFixed(2) + "deg");
    });
    card.addEventListener("mouseleave", () => {
      card.style.setProperty("--rx", "0deg");
      card.style.setProperty("--ry", "0deg");
    });
  });
}

/* ---------------- Gentle parallax on hero blobs ---------------- */
function initParallax() {
  const blobs = $$(".hero .blob");
  if (!blobs.length) return;
  window.addEventListener("scroll", () => {
    const y = window.scrollY;
    blobs.forEach((b, i) => b.style.transform = `translateY(${y * (i ? 0.14 : 0.22)}px)`);
  }, { passive: true });
}

/* ---------------- Guard protected pages ---------------- */
function requireLogin(adminOnly = false) {
  if (!api.isLoggedIn()) {
    toast("Please log in to continue.", "err");
    setTimeout(() => (window.location.href = "/pages/login.html?next=" + encodeURIComponent(location.pathname)), 700);
    return false;
  }
  if (adminOnly && !api.isAdmin()) {
    toast("Admin access required.", "err");
    setTimeout(() => (window.location.href = "/pages/dashboard.html"), 700);
    return false;
  }
  return true;
}

/* ---------------- Skeleton helper ---------------- */
function skeletonCards(count = 6, root = "#grid") {
  const el = $(root);
  if (!el) return;
  el.innerHTML = Array.from({ length: count }).map(() => `
    <div class="sk-card">
      <div class="skeleton sk-img"></div>
      <div class="sk-body">
        <div class="skeleton sk-line" style="width:70%"></div>
        <div class="skeleton sk-line" style="width:45%"></div>
        <div class="skeleton sk-line" style="width:60%"></div>
      </div>
    </div>`).join("");
}

/* ============================================================
   COPY PROTECTION — app-like: no right-click menu, no text
   selection, no image drag, no view-source / save shortcuts.
   Form fields (inputs, textarea) stay fully usable.
   ============================================================ */
function isFormField(el) {
  return !!el && (el.tagName === "INPUT" || el.tagName === "TEXTAREA" || el.tagName === "SELECT" || el.isContentEditable);
}

document.addEventListener("contextmenu", (e) => {      // right-click / long-press
  if (!isFormField(e.target)) e.preventDefault();
});
document.addEventListener("selectstart", (e) => {      // drag-select text
  if (!isFormField(e.target)) e.preventDefault();
});
document.addEventListener("copy", (e) => {             // Ctrl+C outside fields
  if (!isFormField(e.target)) e.preventDefault();
});
document.addEventListener("cut", (e) => {
  if (!isFormField(e.target)) e.preventDefault();
});
document.addEventListener("dragstart", (e) => {
  if (e.target && e.target.tagName === "IMG") e.preventDefault();
});
document.addEventListener("keydown", (e) => {
  const k = (e.key || "").toLowerCase();
  const mod = e.ctrlKey || e.metaKey;
  if (mod && !e.shiftKey && ["c", "u", "p", "s"].includes(k) && !isFormField(document.activeElement)) {
    e.preventDefault();                              // copy / view-source / print / save
  }
  if (mod && e.shiftKey && ["i", "j", "c"].includes(k)) e.preventDefault();  // devtools
  if (e.key === "F12") e.preventDefault();
});

/* ============================================================
   Extra motion: gold scroll-progress bar + button ripples
   ============================================================ */
function initScrollProgress() {
  const bar = document.createElement("div");
  bar.className = "scroll-progress";
  document.body.appendChild(bar);
  const update = () => {
    const max = document.documentElement.scrollHeight - window.innerHeight;
    const p = max > 0 ? Math.min(window.scrollY / max, 1) : 0;
    bar.style.transform = `scaleX(${p})`;
  };
  window.addEventListener("scroll", update, { passive: true });
  window.addEventListener("resize", update);
  update();
}

function initRipple() {
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".btn, .icon-btn, .cat-tile, .pager button, .wish-btn");
    if (!btn) return;
    const r = btn.getBoundingClientRect();
    const size = Math.max(r.width, r.height);
    const span = document.createElement("span");
    span.className = "ripple";
    span.style.width = span.style.height = size + "px";
    span.style.left = (e.clientX - r.left - size / 2) + "px";
    span.style.top = (e.clientY - r.top - size / 2) + "px";
    if (getComputedStyle(btn).position === "static") btn.style.position = "relative";
    if (getComputedStyle(btn).overflow === "visible") btn.style.overflow = "hidden";
    btn.appendChild(span);
    setTimeout(() => span.remove(), 700);
  }, { passive: true });
}

/* ---------------- Boot shared UI ---------------- */
document.addEventListener("DOMContentLoaded", () => {
  Theme.set(Theme.get());                       // apply saved theme early
  const t = $("#themeToggle"); if (t) t.onclick = () => Theme.toggle();
  renderNav();
  initNav();
  initReveal();
  initParallax();
  animateCounters();
  initTilt();
  initScrollProgress();
  initRipple();
});

/* ============================================================
   PWA: register service worker (installable app + offline shell)
   ============================================================ */
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => { /* SW optional — never break the page */ });
  });
}

/* ============================================================
   Stayscape Alwar — service worker (PWA: installable + fast)
   Strategy: network-first, fall back to cache when offline.
   ============================================================ */

const CACHE = "stayscape-v1";
const CORE = [
  "/",
  "/index.html",
  "/css/main.css",
  "/css/animations.css",
  "/js/api.js",
  "/js/main.js",
  "/icons/icon-192.png",
  "/icons/icon-512.png",
  "/manifest.json",
];

self.addEventListener("install", (e) => {
  e.waitUntil(
    caches.open(CACHE).then((c) => Promise.allSettled(CORE.map((u) => c.add(u)))).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET" || new URL(req.url).origin !== location.origin) return;

  // API → always network (never cache bookings/payments)
  if (new URL(req.url).pathname.startsWith("/api/")) return;

  e.respondWith(
    fetch(req)
      .then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      })
      .catch(() =>
        caches.match(req).then((hit) => hit || caches.match("/index.html").then((h) => h || Response.error()))
      )
  );
});

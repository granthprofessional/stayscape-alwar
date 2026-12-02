/* ============================================================
   Stayscape Alwar — hotels.js
   Listing page: search / filter / sort / pagination + map.
   ============================================================ */

const state = { q: "", category: "", sort: "popularity", min_price: "", max_price: "", min_rating: "", page: 1 };
let map = null, markerLayer = null;

document.addEventListener("DOMContentLoaded", () => {
  if (!requireLogin()) return;          // app use requires login (frontend landing stays public)

  // restore state from URL (links from home page)
  const p = new URLSearchParams(location.search);
  ["q", "category", "sort", "min_price", "max_price", "min_rating"].forEach(k => {
    if (p.get(k)) state[k] = p.get(k);
    const el = $("#" + k); if (el) el.value = state[k];
  });

  $("#applyBtn").onclick = () => { collectFilters(); state.page = 1; loadHotels(); };
  $("#q").addEventListener("keydown", (e) => { if (e.key === "Enter") { collectFilters(); state.page = 1; loadHotels(); } });
  ["category", "sort", "min_rating"].forEach(id => $("#" + id).onchange = () => { collectFilters(); state.page = 1; loadHotels(); });
  $("#gpsBtn").onclick = locateMe;

  loadHotels();
  initMap();
});

function collectFilters() {
  ["q", "category", "sort", "min_price", "max_price", "min_rating"].forEach(k => {
    const el = $("#" + k); if (el) state[k] = el.value.trim();
  });
}

function queryString() {
  const p = new URLSearchParams({ page: state.page, page_size: 9, sort: state.sort });
  Object.entries(state).forEach(([k, v]) => { if (v) p.set(k, v); });
  return p.toString();
}

async function loadHotels() {
  const grid = $("#grid"), count = $("#resultCount");
  skeletonCards(6, "#grid");
  $("#pager").innerHTML = "";
  count.textContent = "Searching…";

  try {
    const data = await api.get("/hotels?" + queryString());
    renderChips();

    if (!data.items.length) {
      grid.innerHTML = `
        <div class="center" style="grid-column:1/-1; padding:50px 0">
          <div style="font-size:44px">🔍</div>
          <h3 style="margin:10px 0 6px">No hotels match those filters</h3>
          <p class="muted">Try clearing filters or searching “Alwar”.</p>
        </div>`;
      count.textContent = "0 results";
      return;
    }

    grid.innerHTML = data.items.map((h, i) => hotelCard(h, i)).join("");
    count.textContent = `${data.total} hotel(s) found · page ${data.page} of ${Math.max(Math.ceil(data.total / data.page_size), 1)}`;
    renderPager(data);
    initReveal(grid); initTilt(grid);
    bindWishlistHearts(grid); markSavedHearts(grid);
    updateMarkers(data.items);
  } catch (err) {
    grid.innerHTML = `<div class="alert alert-err" style="grid-column:1/-1">${esc(err.message)}</div>`;
    count.textContent = "Failed to load";
  }
}

function renderChips() {
  const row = $("#chipRow"); const chips = [];
  if (state.q) chips.push(["q", `“${state.q}”`]);
  if (state.category) chips.push(["category", state.category]);
  if (state.min_price || state.max_price) chips.push(["price", `₹${state.min_price || 0} – ₹${state.max_price || "∞"}`]);
  if (state.min_rating) chips.push(["min_rating", `${state.min_rating}★+`]);
  row.innerHTML = chips.length
    ? chips.map(([k, label]) => `<span class="chip chip-cat-mid-range">${esc(label)} <button data-clear="${k}" style="border:none;background:none;cursor:pointer">✕</button></span>`).join("") +
      `<button class="btn btn-ghost btn-sm" id="clearAll">Clear all</button>`
    : "";
  $$("#chipRow [data-clear]").forEach(b => b.onclick = () => {
    state[b.dataset.clear] = ""; const el = $("#" + b.dataset.clear); if (el) el.value = "";
    state.page = 1; loadHotels();
  });
  const ca = $("#clearAll"); if (ca) ca.onclick = () => {
    ["q", "category", "min_price", "max_price", "min_rating"].forEach(k => { state[k] = ""; const el = $("#" + k); if (el) el.value = ""; });
    state.sort = "popularity"; $("#sort").value = "popularity";
    state.page = 1; loadHotels();
  };
}

function renderPager(data) {
  const pages = Math.ceil(data.total / data.page_size);
  if (pages <= 1) return;
  const pager = $("#pager");
  let html = `<button ${state.page === 1 ? "disabled" : ""} data-go="${state.page - 1}">‹</button>`;
  for (let i = 1; i <= pages; i++) html += `<button class="${i === state.page ? "on" : ""}" data-go="${i}">${i}</button>`;
  html += `<button ${state.page === pages ? "disabled" : ""} data-go="${state.page + 1}">›</button>`;
  pager.innerHTML = html;
  $$("#pager button").forEach(b => b.onclick = () => {
    state.page = Number(b.dataset.go);
    loadHotels();
    window.scrollTo({ top: 0, behavior: "smooth" });
  });
}

/* ---------------- Map (OpenStreetMap) ---------------- */
function initMap() {
  if (typeof L === "undefined") return;
  map = L.map("hotelMap", { scrollWheelZoom: false }).setView([27.5530, 76.6346], 11);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "© OpenStreetMap contributors",
  }).addTo(map);
  markerLayer = L.layerGroup().addTo(map);
}

function updateMarkers(hotels) {
  if (!map || !markerLayer) return;
  markerLayer.clearLayers();
  const goldIcon = L.divIcon({
    className: "",
    html: `<div style="background:linear-gradient(135deg,#C9A227,#E8C766);width:34px;height:34px;border-radius:50% 50% 50% 4px;transform:rotate(-45deg);display:grid;place-items:center;box-shadow:0 6px 14px -6px #000;border:2px solid #fff"><span style="transform:rotate(45deg);font-size:15px">🏰</span></div>`,
    iconSize: [34, 34], iconAnchor: [17, 34],
  });

  const bounds = [];
  hotels.forEach(h => {
    const m = L.marker([h.latitude, h.longitude], { icon: goldIcon }).addTo(markerLayer);
    m.bindPopup(`
      <div style="min-width:210px; font-family:Inter,sans-serif">
        <b style="font-size:15px">${esc(h.name)}</b><br/>
        <span style="color:#5B6B82;font-size:13px">📍 ${esc(h.address)}</span><br/>
        <span style="color:#1E8E52;font-weight:700">★ ${Number(h.rating).toFixed(1)}</span>
        <span style="color:#5B6B82;font-size:13px"> · ${h.review_count} reviews</span><br/>
        <b style="color:#0B1F3A">${fmtINR(h.price_from)} / night</b><br/>
        <a href="/pages/hotel.html?id=${h.id}" style="color:#C9A227;font-weight:700">View details →</a>
      </div>`);
    bounds.push([h.latitude, h.longitude]);
  });
  if (bounds.length) map.fitBounds(bounds, { padding: [40, 40], maxZoom: 12 });
}

function locateMe() {
  if (!navigator.geolocation) { toast("Geolocation not supported by this browser.", "err"); return; }
  const btn = $("#gpsBtn"); setLoading(btn, true, "Locating…");
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      setLoading(btn, false);
      const { latitude, longitude } = pos.coords;
      map.setView([latitude, longitude], 13);
      L.circleMarker([latitude, longitude], {
        radius: 9, color: "#1B3E6B", fillColor: "#1B3E6B", fillOpacity: .9,
      }).addTo(map).bindPopup("📍 You are here").openPopup();
      toast("Location found", "ok");
    },
    (err) => {
      setLoading(btn, false);
      toast("Could not get location: " + err.message, "err");
    },
    { enableHighAccuracy: true, timeout: 8000 }
  );
}

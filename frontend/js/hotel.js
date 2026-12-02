/* ============================================================
   Stayscape Alwar — hotel.js
   Hotel detail page: gallery, rooms, reviews, map + directions.
   ============================================================ */

const hotelId = Number(new URLSearchParams(location.search).get("id"));

document.addEventListener("DOMContentLoaded", async () => {
  if (!requireLogin()) return;          // app use requires login (frontend landing stays public)
  if (!hotelId) { renderMissing("No hotel id in the URL."); return; }
  try {
    const hotel = await api.get(`/hotels/${hotelId}`);
    renderHotel(hotel);
    loadReviews(hotelId);
  } catch (err) {
    renderMissing(err.message);
  }
});

function renderMissing(msg) {
  $("#page").innerHTML = `
    <div class="panel center" style="margin-top:40px">
      <div style="font-size:46px">🤷</div>
      <h2 class="mt-1">Hotel not found</h2>
      <p class="muted">${esc(msg)}</p>
      <a class="btn btn-navy mt-3" href="/pages/hotels.html">← Back to all hotels</a>
    </div>`;
}

function renderHotel(h) {
  document.title = `${h.name} — Stayscape Alwar`;
  const gallery = (h.images && h.images.length ? h.images : [h.image]).slice(0, 3);
  const amenities = h.amenities || [];

  $("#page").innerHTML = `
    <div class="row between mb-2">
      <a href="/pages/hotels.html" class="btn btn-ghost btn-sm">← All hotels</a>
      <span class="chip badge-demo">Verified property</span>
    </div>

    <!-- Gallery -->
    <div class="grid" style="grid-template-columns:2fr 1fr; gap:14px">
      <div class="reveal in" style="border-radius:18px; overflow:hidden; position:relative">
        <img src="${esc(h.image)}" alt="${esc(h.name)}" style="width:100%; height:clamp(240px,42vh,420px); object-fit:cover"
             onerror="this.src='https://picsum.photos/seed/${esc(h.slug)}/1200/700'" />
        <span class="chip chip-featured" style="position:absolute; top:14px; left:14px">★ Featured</span>
      </div>
      <div class="stack" style="gap:14px">
        ${gallery.map(g => `
          <img src="${esc(g)}" loading="lazy" style="width:100%; height:clamp(110px,20vh,196px); object-fit:cover; border-radius:16px"
               onerror="this.src='https://picsum.photos/seed/${esc(h.slug)}x/700/400'" />`).join("")}
      </div>
    </div>

    <!-- Info -->
    <div class="grid mt-3" style="grid-template-columns:2fr 1fr; gap:24px; align-items:start">
      <div class="stack">
        <div class="panel reveal in">
          <div class="row between">
            <div>
              <h1 style="font-size:clamp(26px,3.4vw,38px)">${esc(h.name)}</h1>
              <p class="loc muted mt-1">📍 ${esc(h.address)}, ${esc(h.city)}, ${esc(h.state)}</p>
            </div>
            <div class="row" style="gap:8px">
              <span class="chip chip-cat-${esc(h.category)}">${esc(h.category)}</span>
              <span class="chip chip-rating">★ ${Number(h.rating).toFixed(1)}</span>
            </div>
          </div>
          <hr class="divider" />
          <p style="color:var(--muted); line-height:1.75">${esc(h.description)}</p>

          ${amenities.length ? `
          <hr class="divider" />
          <h3 style="font-size:18px; margin-bottom:12px">Amenities</h3>
          <div class="row" style="gap:10px">
            ${amenities.map(a => `<span class="chip chip-cat-budget">✓ ${esc(a)}</span>`).join("")}
          </div>` : ""}
        </div>

        <!-- Rooms -->
        <div class="panel reveal in">
          <div class="row between mb-2">
            <h3 style="font-size:21px">Room types & pricing</h3>
            <span class="text-sm muted">per night</span>
          </div>
          <div class="stack">
            ${(h.rooms || []).map((r, i) => `
              <div class="row between" style="border:1px solid var(--line); border-radius:14px; padding:16px; gap:16px"
                   data-delay="${i + 1}">
                <div style="flex:1; min-width:200px">
                  <b style="font-size:16.5px">${esc(r.name)}</b>
                  <div class="text-sm muted mt-1">🛏 ${esc(r.bed_type)} · 👥 up to ${r.capacity} · 🛟 ${r.total_rooms} rooms</div>
                  <div class="text-sm muted">${esc(r.description)}</div>
                </div>
                <div class="center">
                  <div class="price-big">${fmtINR(r.price_per_night)}</div>
                  <div class="text-sm muted">per night</div>
                </div>
                <a class="btn btn-gold" href="/pages/booking.html?room=${r.id}&hotel=${h.id}">Book now →</a>
              </div>`).join("") || `<p class="muted">No rooms configured (run the seed script).</p>`}
          </div>
        </div>

        <!-- Reviews -->
        <div class="panel reveal in">
          <h3 style="font-size:21px; margin-bottom:14px">Guest reviews <span class="text-sm muted">(${h.review_count} guest reviews)</span></h3>
          <div id="reviews" class="stack">
            <div class="skeleton sk-line" style="width:70%"></div>
            <div class="skeleton sk-line" style="width:55%"></div>
          </div>
          ${api.isLoggedIn() ? `
          <hr class="divider" />
          <form id="reviewForm" class="form-grid">
            <div class="row" style="gap:10px">
              <select class="select" id="rvRating" style="width:140px">
                <option value="5">★★★★★ 5</option><option value="4">★★★★ 4</option>
                <option value="3">★★★ 3</option><option value="2">★★ 2</option><option value="1">★ 1</option>
              </select>
              <input class="input" id="rvComment" placeholder="Share your experience…" maxlength="300" required />
            </div>
            <button class="btn btn-navy btn-sm" type="submit">Post review</button>
          </form>` : `<p class="text-sm muted mt-2">Log in to post a review.</p>`}
        </div>
      </div>

      <!-- Booking summary card -->
      <div class="stack" style="position:sticky; top:88px">
        <div class="panel tilt reveal in">
          <div class="row between">
            <div class="price-big">${fmtINR(h.price_from)}</div>
            <span class="text-sm muted">per night onwards</span>
          </div>
          <hr class="divider" />
          <div class="stack" style="gap:8px">
            <div class="row between text-sm"><span>Category</span><b>${esc(h.category)}</b></div>
            <div class="row between text-sm"><span>Rating</span><b class="gold">★ ${Number(h.rating).toFixed(1)} / 5</b></div>
            <div class="row between text-sm"><span>Reviews</span><b>${h.review_count}</b></div>
            <div class="row between text-sm"><span>City</span><b>${esc(h.city)}</b></div>
          </div>
          <hr class="divider" />
          <div class="stack">
            <a class="btn btn-gold btn-block" href="${(h.rooms && h.rooms[0]) ? `/pages/booking.html?room=${h.rooms[0].id}&hotel=${h.id}` : "/pages/hotels.html"}">
              Book a room →
            </a>
            <button class="btn btn-ghost btn-block" id="wishBtn">♡ Save to wishlist</button>
          </div>
          <p class="text-sm muted center mt-2">Free cancellation on selected rates</p>
        </div>

        <!-- Mini map -->
        <div class="panel reveal in">
          <h3 style="font-size:17px; margin-bottom:10px">Location</h3>
          <div class="map-box" style="height:240px"><div id="miniMap"></div></div>
          <a class="btn btn-ghost btn-sm btn-block mt-2" target="_blank"
             href="https://www.openstreetmap.org/directions?to=${h.latitude}%2C${h.longitude}">
             🧭 Get directions
          </a>
        </div>
      </div>
    </div>`;

  initReveal($("#page")); initTilt($("#page"));
  initMiniMap(h);
  bindWishButton(h);

  const rf = $("#reviewForm");
  if (rf) rf.onsubmit = async (e) => {
    e.preventDefault();
    const btn = rf.querySelector("button");
    setLoading(btn, true, "Posting…");
    try {
      await api.post(`/hotels/${h.id}/reviews`, {
        rating: Number($("#rvRating").value),
        comment: $("#rvComment").value.trim(),
      });
      toast("Review posted ✓", "ok");
      loadReviews(h.id);
      $("#rvComment").value = "";
    } catch (err) { toast(err.message, "err"); }
    finally { setLoading(btn, false); }
  };
}

/* ---- reviews ---- */
async function loadReviews(hotelId) {
  const box = $("#reviews");
  try {
    const reviews = await api.get(`/hotels/${hotelId}/reviews`);
    box.innerHTML = reviews.length ? reviews.map(r => `
      <div style="border:1px solid var(--line); border-radius:14px; padding:14px 16px">
        <div class="row between">
          <b>👤 ${esc(r.user_name)}</b>
          <span class="chip chip-rating">${"★".repeat(r.rating)}</span>
        </div>
        <p class="text-sm muted" style="margin-top:6px">${esc(r.comment)}</p>
        <div class="text-sm" style="color:var(--muted); margin-top:6px">${fmtDate(r.created_at)}</div>
      </div>`).join("") : `<p class="muted">No reviews yet — be the first!</p>`;
  } catch (err) {
    box.innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  }
}

/* ---- wishlist button ---- */
function bindWishButton(h) {
  const btn = $("#wishBtn");
  if (!btn) return;
  (async () => {
    if (api.isLoggedIn()) {
      try {
        const { hotel_ids } = await api.get("/wishlist/ids");
        if (hotel_ids.includes(h.id)) { btn.textContent = "♥ Saved in wishlist"; btn.classList.add("on"); }
      } catch { /* ignore */ }
    }
  })();

  btn.onclick = async () => {
    if (!api.isLoggedIn()) { toast("Log in to save favourites 💛", "err"); return setTimeout(() => location.href = "/pages/login.html?next=" + encodeURIComponent(location.pathname), 600); }
    setLoading(btn, true);
    try {
      if (btn.textContent.includes("Saved")) {
        await api.del(`/wishlist/${h.id}`);
        btn.textContent = "♡ Save to wishlist";
        toast("Removed from wishlist", "ok");
      } else {
        await api.post(`/wishlist/${h.id}`);
        btn.textContent = "♥ Saved in wishlist";
        toast("Saved ♥", "ok");
      }
    } catch (err) {
      if (err.status === 409) { btn.textContent = "♥ Saved in wishlist"; }
      else toast(err.message, "err");
    } finally { setLoading(btn, false); }
  };
}

/* ---- mini map ---- */
function initMiniMap(h) {
  if (typeof L === "undefined") return;
  const m = L.map("miniMap", { scrollWheelZoom: false, zoomControl: false }).setView([h.latitude, h.longitude], 14);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", { attribution: "© OpenStreetMap" }).addTo(m);
  L.marker([h.latitude, h.longitude]).addTo(m).bindPopup(`<b>${esc(h.name)}</b>`).openPopup();
}

/* ============================================================
   Stayscape Alwar — home.js
   Landing page: search form, category tiles, featured hotels.
   ============================================================ */

/* ---- defaults for date pickers ---- */
document.addEventListener("DOMContentLoaded", () => {
  const ci = $("#check_in"), co = $("#check_out");
  if (ci && co) {
    ci.min = ci.value = todayISO(1);
    co.min = co.value = todayISO(2);
    ci.onchange = () => {
      const next = new Date(ci.value); next.setDate(next.getDate() + 1);
      co.min = next.toISOString().split("T")[0];
      if (!co.value || co.value <= ci.value) co.value = co.min;
    };
  }

  /* ---- search → hotels page with query params ---- */
  const form = $("#searchForm");
  if (form) form.onsubmit = (e) => {
    e.preventDefault();
    const p = new URLSearchParams();
    if ($("#q").value.trim()) p.set("q", $("#q").value.trim());
    if ($("#category").value) p.set("category", $("#category").value);
    if (ci.value) p.set("check_in", ci.value);
    if (co.value) p.set("check_out", co.value);
    location.href = "/pages/hotels.html?" + p.toString();
  };

  /* ---- category tiles ---- */
  $$("#categoryGrid .cat-tile").forEach(tile => {
    tile.onclick = () => (location.href = "/pages/hotels.html?category=" + tile.dataset.cat);
  });

  loadFeatured();
});

/* ---- featured hotels (3 top-rated) ---- */
async function loadFeatured() {
  const grid = $("#featuredGrid");
  if (!grid) return;
  skeletonCards(3, "#featuredGrid");

  try {
    const data = await api.get("/hotels?sort=popularity&page_size=6");
    const featured = (data.items || []).slice(0, 6);
    grid.innerHTML = featured.map((h, i) => hotelCard(h, i)).join("") ||
      `<p class="muted">No hotels loaded yet — run the seed script (Step 5).</p>`;
    initReveal(grid);
    initTilt(grid);
    bindWishlistHearts(grid);
    markSavedHearts(grid);
  } catch (err) {
    grid.innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  }
}

/* ---- hotel card markup (shared pattern) ---- */
function hotelCard(h, i = 0) {
  return `
  <article class="hotel-card tilt reveal" data-delay="${(i % 3) + 1}">
    <div class="thumb">
      <img src="${esc(h.image)}" alt="${esc(h.name)}" loading="lazy"
           onerror="this.src='https://picsum.photos/seed/${esc(h.slug)}/900/600'" />
      <button class="wish-btn" data-hotel="${h.id}" title="Save to wishlist">♡</button>
      ${h.is_featured ? `<span class="chip chip-featured" style="position:absolute; top:12px; left:12px">★ Featured</span>` : ""}
    </div>
    <div class="body">
      <div class="row between">
        <h3>${esc(h.name)}</h3>
      </div>
      <div class="loc">📍 ${esc(h.address)}</div>
      <div class="meta">
        <span class="chip chip-cat-${esc(h.category)}">${esc(h.category)}</span>
        <span class="chip chip-rating">★ ${Number(h.rating).toFixed(1)}</span>
        <span class="text-sm muted">${h.review_count} reviews</span>
      </div>
      <div class="price">
        <div><b>${fmtINR(h.price_from)}</b> <span>/ night · from</span></div>
        <a class="btn btn-navy btn-sm" href="/pages/hotel.html?id=${h.id}">View →</a>
      </div>
    </div>
  </article>`;
}

/* ---- heart buttons: login-aware wishlist toggle ---- */
function bindWishlistHearts(root) {
  $$(".wish-btn", root).forEach(btn => {
    btn.onclick = async (e) => {
      e.stopPropagation(); e.preventDefault();
      if (!api.isLoggedIn()) {
        toast("Log in to save favourites 💛", "err");
        setTimeout(() => (location.href = "/pages/login.html?next=" + encodeURIComponent(location.pathname)), 600);
        return;
      }
      const id = btn.dataset.hotel;
      setLoading(btn, true);
      try {
        if (btn.classList.contains("on")) {
          await api.del(`/wishlist/${id}`);
          btn.classList.remove("on"); btn.textContent = "♡";
          toast("Removed from wishlist", "ok");
        } else {
          await api.post(`/wishlist/${id}`);
          btn.classList.add("on"); btn.textContent = "♥";
          toast("Saved to wishlist ♥", "ok");
        }
      } catch (err) {
        if (err.status === 409) { btn.classList.add("on"); btn.textContent = "♥"; }
        else toast(err.message, "err");
      } finally { setLoading(btn, false); }
    };
  });
}

/* mark hearts already saved (if logged in) */
async function markSavedHearts(root = document) {
  if (!api.isLoggedIn()) return;
  try {
    const { hotel_ids } = await api.get("/wishlist/ids");
    $$(".wish-btn", root).forEach(b => {
      if (hotel_ids.includes(Number(b.dataset.hotel))) { b.classList.add("on"); b.textContent = "♥"; }
    });
  } catch { /* not logged in / token expired */ }
}

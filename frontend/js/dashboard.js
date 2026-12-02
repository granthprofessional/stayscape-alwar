/* ============================================================
   Stayscape Alwar — dashboard.js
   User area: bookings (with retry-pay / cancel / receipt),
   wishlist, profile & password.
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
  if (!requireLogin()) return;

  // tabs
  $$(".tab").forEach(btn => btn.onclick = () => {
    $$(".tab").forEach(b => b.classList.remove("btn-navy", "on"));
    $$(".tab").forEach(b => b.classList.add("btn-ghost"));
    btn.classList.remove("btn-ghost"); btn.classList.add("btn-navy", "on");
    ["bookings", "wishlist", "profile"].forEach(t => $("#tab-" + t).classList.toggle("hidden", t !== btn.dataset.tab));
    if (btn.dataset.tab === "wishlist") loadWishlist();
  });

  if (location.hash === "#wishlist") {
    const wt = $$(".tab").find(b => b.dataset.tab === "wishlist");
    if (wt) wt.click();
  }

  loadProfile();
  loadBookings();
  loadWishlist();
  $("#profileForm").onsubmit = saveProfile;
  $("#pwForm").onsubmit = savePassword;
});

/* ---------------- profile ---------------- */
function loadProfile() {
  const u = api.getUser();
  if (!u) return;
  $("#userName").textContent = u.full_name;
  $("#avatar").textContent = u.full_name.trim().charAt(0).toUpperCase();
  $("#userMeta").innerHTML = `${esc(u.email)} · member since ${fmtDate(u.created_at)} ${u.role === "admin" ? '· <span class="gold"><b>ADMIN</b></span>' : ""}`;
  $("#pName").value = u.full_name;
  $("#pEmail").value = u.email;
  $("#pPhone").value = u.phone || "";
}

async function saveProfile(e) {
  e.preventDefault();
  const btn = $("#saveProfile");
  setLoading(btn, true, "Saving…");
  try {
    const user = await api.patch("/auth/me", { full_name: $("#pName").value.trim(), phone: $("#pPhone").value.trim() || null });
    api.setSession(api.getToken(), user);
    $("#profileAlert").innerHTML = `<div class="alert alert-ok">Profile updated ✓</div>`;
    loadProfile(); renderNav();
    toast("Profile saved ✓", "ok");
  } catch (err) {
    $("#profileAlert").innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  } finally { setLoading(btn, false); }
}

async function savePassword(e) {
  e.preventDefault();
  const btn = $("#savePw");
  setLoading(btn, true, "Updating…");
  try {
    await api.post("/auth/change-password", { current_password: $("#pwCurrent").value, new_password: $("#pwNew").value });
    $("#pwForm").reset();
    toast("Password changed ✓", "ok");
    $("#profileAlert").innerHTML = `<div class="alert alert-ok">Password changed successfully.</div>`;
  } catch (err) {
    $("#profileAlert").innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  } finally { setLoading(btn, false); }
}

/* ---------------- bookings ---------------- */
async function loadBookings() {
  const box = $("#bookingsList");
  try {
    const list = await api.get("/bookings");

    $("#kpiBookings").dataset.count = list.length;
    $("#kpiConfirmed").dataset.count = list.filter(b => b.status === "confirmed").length;
    $("#kpiSpent").textContent = fmtINR(list.filter(b => b.payment_status === "simulated_success").reduce((s, b) => s + b.total_amount, 0));
    animateCounters();

    if (!list.length) {
      box.innerHTML = `
        <div class="panel center">
          <div style="font-size:44px">🧳</div>
          <h3 class="mt-1">No bookings yet</h3>
          <p class="muted">Pick a hotel and book your first stay.</p>
          <a class="btn btn-gold mt-2" href="/pages/hotels.html">Browse hotels</a>
        </div>`;
      return;
    }

    box.innerHTML = list.map((b, i) => `
      <div class="panel reveal in" data-delay="${i % 3}">
        <div class="row between" style="gap:16px">
          <div class="row" style="gap:14px; flex:1">
            <img src="${esc(b.hotel_image)}" style="width:96px; height:74px; object-fit:cover; border-radius:12px" loading="lazy"
                 onerror="this.style.display='none'" />
            <div>
              <div class="row" style="gap:8px">
                <b style="font-size:17px">${esc(b.hotel_name)}</b>
                <span class="badge badge-${esc(b.status)}">${esc(b.status)}</span>
                ${b.payment_status === "simulated_success" ? '<span class="chip badge-demo">Paid</span>' : ""}
                ${b.payment_status === "refunded" ? '<span class="badge badge-cancelled">Refunded</span>' : ""}
              </div>
              <div class="text-sm muted mt-1">🛏 ${esc(b.room_name)} · 📅 ${fmtDate(b.check_in)} → ${fmtDate(b.check_out)} · ${b.nights} night(s) · 👥 ${b.guests}</div>
              <div class="text-sm muted">Ref: <b>${esc(b.reference)}</b></div>
            </div>
          </div>
          <div class="stack" style="gap:8px; align-items:flex-end">
            <b class="price-big" style="font-size:24px">${fmtINR(b.total_amount)}</b>
            <div class="row" style="gap:8px">
              ${b.status === "pending" ? `<button class="btn btn-gold btn-sm" onclick="payRetry(${b.id})">💳 Pay now</button>` : ""}
              ${b.payment_status === "simulated_success" ? `<button class="btn btn-ghost btn-sm" onclick="showReceipt(${b.id})">🧾 Receipt</button>` : ""}
              ${["pending", "confirmed"].includes(b.status) ? `<button class="btn btn-danger btn-sm" onclick="cancelBooking(${b.id})">Cancel</button>` : ""}
            </div>
          </div>
        </div>
      </div>`).join("");
  } catch (err) {
    box.innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  }
}

/* retry demo payment for a pending booking */
async function payRetry(bookingId) {
  openPayModal(bookingId, true);
}

function openPayModal(bookingId, allowRetry) {
  const wrap = document.createElement("div");
  wrap.className = "modal-backdrop";
  wrap.innerHTML = `
    <div class="modal">
      <h3>💳 Secure payment</h3>
      <p class="muted text-sm">Choose a payment method to complete your booking.</p>
      <div class="row mt-2" style="gap:8px">
        <label class="chip chip-cat-mid-range" style="cursor:pointer"><input type="radio" name="m" value="upi" checked> UPI</label>
        <label class="chip chip-cat-mid-range" style="cursor:pointer"><input type="radio" name="m" value="card"> Card</label>
        <label class="chip chip-cat-mid-range" style="cursor:pointer"><input type="radio" name="m" value="netbanking"> Net banking</label>
      </div>
      <div class="row mt-3" style="gap:10px">
        <button class="btn btn-gold btn-sm" id="okPay">✓ Pay now</button>
        <button class="btn btn-ghost btn-sm" id="badPay">✗ Cancel</button>
        <button class="btn btn-ghost btn-sm" id="closePay">Close</button>
      </div>
      <div class="alert alert-info mt-3" style="margin-bottom:0">🔒 256-bit encrypted · PCI-DSS compliant checkout</div>
    </div>`;
  document.body.appendChild(wrap);
  const close = () => wrap.remove();
  $("#closePay").onclick = close;
  wrap.onclick = (e) => { if (e.target === wrap) close(); };

  const run = async (success) => {
    const method = wrap.querySelector('input[name="m"]:checked').value;
    try {
      const pay = await api.post("/payments/checkout", { booking_id: bookingId, method, simulate_success: success });
      close();
      if (pay.status === "simulated_success") { confetti(); toast("Payment successful 🎉", "ok"); }
      else toast("Payment failed — please try again", "err");
      loadBookings();
    } catch (err) { toast(err.message, "err"); }
  };
  $("#okPay").onclick = () => run(true);
  $("#badPay").onclick = () => run(false);
}

async function cancelBooking(id) {
  if (!confirm("Cancel this booking? A refund will be initiated if already paid.")) return;
  try {
    await api.post(`/bookings/${id}/cancel`);
    toast("Booking cancelled — refund initiated (if paid)", "ok");
    loadBookings();
  } catch (err) { toast(err.message, "err"); }
}

async function showReceipt(bookingId) {
  try {
    const r = await api.get(`/payments/${bookingId}/receipt`);
    const wrap = document.createElement("div");
    wrap.className = "modal-backdrop";
    wrap.innerHTML = `
      <div class="modal">
        <div class="row between"><h3>🧾 Payment receipt</h3><span class="chip badge-demo">PAID</span></div>
        <div class="stack mt-2" style="gap:9px">
          <div class="row between text-sm"><span>Receipt no.</span><b>${esc(r.receipt_no)}</b></div>
          <div class="row between text-sm"><span>Booking</span><b>${esc(r.booking_reference)}</b></div>
          <div class="row between text-sm"><span>Hotel</span><b>${esc(r.hotel)}</b></div>
          <div class="row between text-sm"><span>Transaction</span><b>${esc(r.transaction_id)}</b></div>
          <div class="row between text-sm"><span>Method</span><b>${esc(r.method).toUpperCase()}</b></div>
          <div class="row between text-sm"><span>Status</span><span class="badge badge-confirmed">${esc(r.status)}</span></div>
          <hr class="divider" />
          <div class="row between"><b>Amount</b><b class="price-big">${fmtINR(r.amount)}</b></div>
          <div class="alert alert-ok" style="margin-bottom:0">Payment received · Thank you for booking with Stayscape Alwar.</div>
        </div>
        <div class="row end mt-2"><button class="btn btn-ghost btn-sm" onclick="window.print()">🖨 Print</button>
        <button class="btn btn-navy btn-sm" id="rClose">Close</button></div>
      </div>`;
    document.body.appendChild(wrap);
    $("#rClose").onclick = () => wrap.remove();
    wrap.onclick = (e) => { if (e.target === wrap) wrap.remove(); };
  } catch (err) { toast(err.message, "err"); }
}

/* ---------------- wishlist ---------------- */
async function loadWishlist() {
  const grid = $("#wishlistGrid");
  try {
    const hotels = await api.get("/wishlist");
    $("#kpiWish").dataset.count = hotels.length;
    animateCounters();

    if (!hotels.length) {
      grid.style.gridTemplateColumns = "1fr";
      grid.innerHTML = `
        <div class="panel center">
          <div style="font-size:44px">🤍</div>
          <h3 class="mt-1">Wishlist is empty</h3>
          <p class="muted">Tap the heart on any hotel to save it here.</p>
          <a class="btn btn-gold mt-2" href="/pages/hotels.html">Find hotels</a>
        </div>`;
      return;
    }
    grid.style.gridTemplateColumns = "repeat(3,1fr)";
    grid.innerHTML = hotels.map((h, i) => hotelCard(h, i)).join("");
    initReveal(grid); initTilt(grid); bindWishlistHearts(grid);
    // hearts here remove the item → reload list when clicked
    $$(".wish-btn", grid).forEach(b => b.addEventListener("click", () => setTimeout(loadWishlist, 600)));
  } catch (err) {
    grid.style.gridTemplateColumns = "1fr";
    grid.innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  }
}

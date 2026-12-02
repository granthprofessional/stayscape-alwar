/* ============================================================
   Stayscape Alwar — booking.js
   4-step demo flow: dates → review → simulated payment → done.
   ============================================================ */

const params = new URLSearchParams(location.search);
const roomId = Number(params.get("room"));
const hotelId = Number(params.get("hotel"));

const booking = { room: null, hotel: null, quote: null, nights: 0, bookingId: null, coupon: null };

document.addEventListener("DOMContentLoaded", () => {
  if (!api.isLoggedIn()) return;          // requireLogin shows toast + redirect
  if (!requireLogin()) return;

  if (!roomId) {
    $("#panelDates").innerHTML = `<div class="alert alert-err">No room selected. <a href="/pages/hotels.html">Pick a hotel</a> first.</div>`;
    return;
  }

  // sensible default dates
  const ci = $("#check_in"), co = $("#check_out");
  ci.min = ci.value = todayISO(1);
  co.min = co.value = todayISO(2);
  ci.onchange = () => {
    const next = new Date(ci.value); next.setDate(next.getDate() + 1);
    co.min = next.toISOString().split("T")[0];
    if (!co.value || co.value <= ci.value) co.value = co.min;
    clearAvailability();
  };
  co.onchange = clearAvailability;

  loadRoom();
  $("#dateForm").onsubmit = onCheckAvailability;
  $("#backToDates").onclick = () => showStep(1);
  $("#applyCoupon").onclick = applyCoupon;
  $("#toPayment").onclick = () => showStep(3);
  $("#backToReview").onclick = () => showStep(2);
  $("#paySuccess").onclick = () => checkout(true);
  $("#payFail").onclick = () => checkout(false);
});

function showStep(n) {
  [1, 2, 3, 4].forEach(i => {
    const panel = $(`#panel${["Dates", "Review", "Pay", "Done"][i - 1]}`);
    const step = $("#st" + i);
    if (panel) { panel.classList.toggle("hidden", i !== n); if (i === n) { panel.classList.remove("view-enter"); void panel.offsetWidth; panel.classList.add("view-enter"); } }
    if (step) { step.classList.toggle("active", i === n); step.classList.toggle("done", i < n); }
  });
  window.scrollTo({ top: 0, behavior: "smooth" });
}

/* ---------------- load room + hotel ---------------- */
async function loadRoom() {
  try {
    const hotel = await api.get(`/hotels/${hotelId}`);
    booking.hotel = hotel;
    booking.room = (hotel.rooms || []).find(r => r.id === roomId);
    if (!booking.room) throw { message: "Room type not found in this hotel." };

    const r = booking.room;
    $("#guests").innerHTML = Array.from({ length: r.capacity }, (_, i) =>
      `<option value="${i + 1}">${i + 1} guest${i ? "s" : ""}</option>`).join("");

    $("#roomInfo").className = "row between";
    $("#roomInfo").innerHTML = `
      <div class="row" style="gap:14px">
        <img src="${esc(hotel.image)}" style="width:76px; height:62px; object-fit:cover; border-radius:12px"
             onerror="this.style.display='none'" />
        <div>
          <b>${esc(hotel.name)}</b>
          <div class="text-sm muted">🛏 ${esc(r.name)} · ${esc(r.bed_type)} · 👥 up to ${r.capacity}</div>
        </div>
      </div>
      <div class="center"><div class="price-big">${fmtINR(r.price_per_night)}</div><span class="text-sm muted">/ night</span></div>`;
  } catch (err) {
    $("#roomInfo").className = "";
    $("#roomInfo").innerHTML = `<div class="alert alert-err">${esc(err.message)}</div>`;
  }
}

function clearAvailability() {
  $("#availabilityBox").classList.add("hidden");
  booking.quote = null;
  $("#priceBox").innerHTML = `<p class="text-sm muted">Select dates to see pricing…</p>`;
}

/* ---------------- step 1 → availability ---------------- */
async function onCheckAvailability(e) {
  e.preventDefault();
  const btn = $("#checkBtn");
  setLoading(btn, true, "Checking…");
  try {
    const q = {
      room_id: roomId,
      check_in: $("#check_in").value,
      check_out: $("#check_out").value,
      rooms_count: Number($("#rooms_count").value),
    };
    const res = await api.get(
      `/rooms/${roomId}/availability?check_in=${q.check_in}&check_out=${q.check_out}&rooms_count=${q.rooms_count}`
    );

    const box = $("#availabilityBox");
    box.classList.remove("hidden");
    if (res.available < q.rooms_count) {
      box.className = "alert alert-err";
      box.innerHTML = `✗ Only <b>${res.available}</b> room(s) available for these dates. Try other dates.`;
      return;
    }
    box.className = "alert alert-ok";
    box.innerHTML = `✓ <b>${res.available}</b> room(s) free · ${res.nights} night(s) · great choice!`;

    booking.quote = res.quote;
    booking.nights = res.nights;
    booking.details = { ...q, guests: Number($("#guests").value), special_requests: $("#special_requests").value.trim() };
    renderReview();
    showStep(2);
  } catch (err) {
    toast(err.message, "err");
    $("#availabilityBox").className = "alert alert-err";
    $("#availabilityBox").classList.remove("hidden");
    $("#availabilityBox").textContent = err.message;
  } finally { setLoading(btn, false); }
}

/* ---------------- step 2 → review ---------------- */
function renderReview() {
  const { quote, room, hotel } = booking;
  const d = booking.details;
  $("#reviewSummary").innerHTML = `
    <div class="stack" style="gap:10px">
      <div class="row between text-sm"><span>🏨 Hotel</span><b>${esc(hotel.name)}</b></div>
      <div class="row between text-sm"><span>🛏 Room</span><b>${esc(room.name)}</b></div>
      <div class="row between text-sm"><span>📅 Check-in</span><b>${fmtDate(d.check_in)} · 12:00 PM</b></div>
      <div class="row between text-sm"><span>📅 Check-out</span><b>${fmtDate(d.check_out)} · 11:00 AM</b></div>
      <div class="row between text-sm"><span>👥 Guests</span><b>${d.guests} · ${d.rooms_count} room(s)</b></div>
      <div class="row between text-sm"><span>🌙 Nights</span><b>${quote.nights}</b></div>
      ${d.special_requests ? `<div class="row between text-sm"><span>📝 Note</span><b>${esc(d.special_requests)}</b></div>` : ""}
    </div>`;
  renderPrice(quote);
}

function renderPrice(q) {
  if (!q) return;
  $("#priceBox").innerHTML = `
    <div class="row between text-sm"><span>${fmtINR(q.price_per_night)} × ${q.nights} night(s) × ${q.rooms_count} room(s)</span><span>${fmtINR(q.subtotal)}</span></div>
    ${q.discount > 0 ? `<div class="row between text-sm" style="color:var(--success)"><span>🎟 Coupon ${esc(booking.coupon || "")}</span><span>− ${fmtINR(q.discount)}</span></div>` : ""}
    <hr class="divider" style="margin:6px 0" />
    <div class="row between"><b>Total payable</b><b class="price-big">${fmtINR(q.total)}</b></div>
    <p class="text-sm muted center">${esc(q.demo_note || "")}</p>`;
}

async function applyCoupon() {
  const code = $("#couponCode").value.trim().toUpperCase();
  const msg = $("#couponMsg");
  if (!code) return;
  try {
    const res = await api.post("/coupons/validate", { code, subtotal: booking.quote.subtotal });
    if (!res.valid) { msg.style.color = "var(--danger)"; msg.textContent = res.message; return; }
    msg.style.color = "var(--success)"; msg.textContent = res.message;
    booking.coupon = code;
    // refresh quote with coupon
    const q = await api.post("/quotes", {
      room_id: roomId, check_in: booking.details.check_in, check_out: booking.details.check_out,
      rooms_count: booking.details.rooms_count, coupon_code: code,
    });
    booking.quote = q.quote;
    renderPrice(q.quote);
    toast(res.message, "ok");
  } catch (err) { msg.style.color = "var(--danger)"; msg.textContent = err.message; }
}

/* ---------------- step 3 → create booking + simulated checkout ---------------- */
async function checkout(simulateSuccess) {
  const payBtn = simulateSuccess ? $("#paySuccess") : $("#payFail");
  setLoading(payBtn, true, "Processing…");
  try {
    // 1) create the booking (status: pending)
    const b = await api.post("/bookings", {
      room_id: roomId,
      check_in: booking.details.check_in,
      check_out: booking.details.check_out,
      guests: booking.details.guests,
      rooms_count: booking.details.rooms_count,
      coupon_code: booking.coupon,
      special_requests: booking.details.special_requests || null,
    });
    booking.bookingId = b.id;
    booking.reference = b.reference;

    // 2) simulate the gateway step
    const method = document.querySelector('input[name="method"]:checked').value;
    const pay = await api.post("/payments/checkout", {
      booking_id: b.id, method, simulate_success: simulateSuccess,
    });

    if (pay.status === "simulated_success") {
      showStep(4);
      confetti();
      $("#doneIcon").textContent = "🎉";
      $("#doneTitle").textContent = "Booking confirmed!";
      $("#doneMsg").textContent = "Your booking is confirmed! Reference below.";
      $("#doneDetails").innerHTML = `
        <div class="panel" style="background:var(--gold-soft); border-color:var(--gold)">
          <div class="row between text-sm"><span>Booking reference</span><b>${esc(b.reference)}</b></div>
          <div class="row between text-sm mt-1"><span>Transaction ID</span><b>${esc(pay.transaction_id)}</b></div>
          <div class="row between text-sm mt-1"><span>Amount paid</span><b>${fmtINR(pay.amount)}</b></div>
          <div class="row between text-sm mt-1"><span>Method</span><b>${esc(pay.method).toUpperCase()}</b></div>
          <div class="alert alert-ok mt-2" style="margin-bottom:0">✅ Payment successful — your reservation is locked in.</div>
        </div>`;
      toast("Booking confirmed 🎉", "ok");
    } else {
      showStep(4);
      $("#doneIcon").textContent = "😕";
      $("#doneTitle").textContent = "Payment failed (simulated)";
      $("#doneMsg").textContent = "The payment was declined — your booking is still pending.";
      $("#doneDetails").innerHTML = `
        <div class="panel" style="background:var(--danger-soft); border-color:var(--danger)">
          <div class="row between text-sm"><span>Booking reference</span><b>${esc(b.reference)}</b></div>
          <div class="row between text-sm mt-1"><span>Transaction ID</span><b>${esc(pay.transaction_id)}</b></div>
          <p class="text-sm mt-2">You can retry the payment anytime from <b>My Bookings</b>.</p>
        </div>`;
      toast("Simulated payment failed — try again in My Bookings", "err");
    }
  } catch (err) {
    toast(err.message, "err");
  } finally {
    setLoading(payBtn, false);
  }
}

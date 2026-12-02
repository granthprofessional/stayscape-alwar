/* ============================================================
   Stayscape Alwar — admin.js
   Admin dashboard: KPIs, mini charts, CRUD for hotels/rooms,
   booking status control, users and demo payments.
   ============================================================ */

let HOTELS = [];

document.addEventListener("DOMContentLoaded", () => {
  if (!requireLogin(true)) return;        // admin-only page

  $$(".atabab"); // noop (keep linters quiet)
  $$(".atab").forEach(btn => btn.onclick = () => {
    $$(".atab").forEach(b => { b.classList.remove("btn-navy", "on"); b.classList.add("btn-ghost"); });
    btn.classList.remove("btn-ghost"); btn.classList.add("btn-navy");
    ["bookings", "hotels", "rooms", "users", "payments"].forEach(t =>
      $("#atab-" + t).classList.toggle("hidden", t !== btn.dataset.tab));
  });

  loadStats();
  loadBookings();
  loadHotels();
  loadUsers();
  loadPayments();
});

/* ---------------- stats & charts ---------------- */
async function loadStats() {
  try {
    const s = await api.get("/admin/stats");
    $("#kRevenue").dataset.count = Math.round(s.total_revenue);
    $("#kBookings").dataset.count = s.total_bookings;
    $("#kUsers").dataset.count = s.total_users;
    $("#kHotels").dataset.count = s.total_hotels;
    $("#kConfirmed").dataset.count = s.confirmed_bookings;
    $("#kPending").dataset.count = s.pending_bookings;
    $("#kCancelled").dataset.count = s.cancelled_bookings;
    $("#kOccupancy").dataset.count = s.occupancy_pct;
    animateCounters();

    // 7-day bar chart (CSS bars)
    const max = Math.max(...s.bookings_by_day.map(d => d.bookings), 1);
    $("#dayChart").innerHTML = s.bookings_by_day.map((d, i) => `
      <div style="flex:1; text-align:center">
        <div style="height:${(d.bookings / max) * 120}px; min-height:4px; border-radius:8px 8px 0 0;
                    background:linear-gradient(180deg,var(--gold-2),var(--gold));
                    transition:height .9s var(--ease) ${i * .08}s"></div>
        <div class="text-sm muted" style="margin-top:6px">${d.date.slice(5)}</div>
        <b class="text-sm">${d.bookings}</b>
      </div>`).join("");

    // category revenue bars
    const catMax = Math.max(...s.revenue_by_category.map(c => c.revenue), 1);
    const colors = { heritage: "#C9A227", resort: "#1E8E52", "mid-range": "#1B3E6B", budget: "#5B6B82" };
    $("#catChart").innerHTML = s.revenue_by_category.length ? s.revenue_by_category.map(c => `
      <div>
        <div class="row between text-sm"><span>${esc(c.category)}</span><b>${fmtINR(c.revenue)}</b></div>
        <div class="progress-bar mt-1"><i style="--p:${(c.revenue / catMax) * 100}%; background:${colors[c.category] || "#C9A227"}"></i></div>
      </div>`).join("") : `<p class="muted text-sm">No payments yet.</p>`;
  } catch (err) { toast(err.message, "err"); }
}

/* ---------------- bookings ---------------- */
async function loadBookings() {
  try {
    const rows = await api.get("/admin/bookings");
    $("#bookingsTbl tbody").innerHTML = rows.map(b => `
      <tr>
        <td><b>${esc(b.reference)}</b></td>
        <td>${esc(b.guest_name)}<div class="text-sm muted">${esc(b.guest_email)}</div></td>
        <td>${esc(b.hotel_name)}<div class="text-sm muted">${esc(b.room_name)}</div></td>
        <td class="text-sm">${fmtDate(b.check_in)} → ${fmtDate(b.check_out)}<div class="muted">${b.nights}n · ${b.guests}g</div></td>
        <td><b>${fmtINR(b.total_amount)}</b></td>
        <td>${b.payment_status ? `<span class="badge badge-${b.payment_status === "simulated_success" ? "confirmed" : b.payment_status === "refunded" ? "cancelled" : "pending"}">${esc(b.payment_status)}</span>` : "—"}</td>
        <td>
          <select class="select" style="padding:6px 10px; font-size:13px" onchange="setBookingStatus(${b.id}, this.value)">
            ${["pending", "confirmed", "cancelled", "completed"].map(s => `<option ${s === b.status ? "selected" : ""}>${s}</option>`).join("")}
          </select>
        </td>
      </tr>`).join("") || `<tr><td colspan="7" class="muted">No bookings yet.</td></tr>`;
  } catch (err) { toast(err.message, "err"); }
}

async function setBookingStatus(id, status) {
  try {
    await api.patch(`/admin/bookings/${id}`, { status });
    toast(`Booking → ${status}`, "ok");
    loadStats();
  } catch (err) { toast(err.message, "err"); loadBookings(); }
}

/* ---------------- hotels ---------------- */
async function loadHotels() {
  try {
    HOTELS = await api.get("/admin/hotels");
    $("#hotelsTbl tbody").innerHTML = HOTELS.map(h => `
      <tr>
        <td><b>${esc(h.name)}</b><div class="text-sm muted">${esc(h.address)}</div></td>
        <td><span class="chip chip-cat-${esc(h.category)}">${esc(h.category)}</span></td>
        <td>★ ${Number(h.rating).toFixed(1)}</td>
        <td>${fmtINR(h.price_from)}</td>
        <td>${h.is_featured ? '<span class="chip chip-featured">Featured</span>' : ""}${h.is_active === false ? '<span class="badge badge-cancelled">inactive</span>' : ""}</td>
        <td class="row" style="gap:6px">
          <button class="btn btn-ghost btn-sm" onclick="editHotel(${h.id})">Edit</button>
          <button class="btn btn-danger btn-sm" onclick="deleteHotel(${h.id})">Delete</button>
        </td>
      </tr>`).join("") || `<tr><td colspan="6" class="muted">No hotels.</td></tr>`;

    // room tab hotel dropdown
    $("#roomHotel").innerHTML = `<option value="">Choose a hotel…</option>` +
      HOTELS.map(h => `<option value="${h.id}">${esc(h.name)}</option>`).join("");
    $("#roomHotel").onchange = loadRooms;
  } catch (err) { toast(err.message, "err"); }
}

$("#addHotel").onclick = () => hotelModal();
$("#hName").addEventListener("keydown", e => { if (e.key === "Enter") e.preventDefault(); });

function hotelModal(hotel = null) {
  const isEdit = !!hotel;
  const wrap = document.createElement("div");
  wrap.className = "modal-backdrop";
  wrap.innerHTML = `
    <div class="modal">
      <h3>${isEdit ? "Edit hotel" : "Add new hotel"}</h3>
      <div class="form-grid mt-2">
        <div class="field"><label>Name</label><input class="input" id="fName" value="${isEdit ? esc(hotel.name) : ""}" /></div>
        <div class="row" style="gap:10px">
          <div class="field" style="flex:1"><label>Category</label>
            <select class="select" id="fCat">
              ${["budget", "mid-range", "heritage", "resort"].map(c => `<option ${isEdit && hotel.category === c ? "selected" : ""}>${c}</option>`).join("")}
            </select></div>
          <div class="field" style="flex:1"><label>Rating</label><input class="input" type="number" id="fRating" min="0" max="5" step="0.1" value="${isEdit ? hotel.rating : 4.0}" /></div>
        </div>
        <div class="field"><label>Address</label><input class="input" id="fAddr" value="${isEdit ? esc(hotel.address) : "Alwar, Rajasthan"}" /></div>
        <div class="field"><label>Description</label><textarea class="input" id="fDesc" rows="3">${isEdit ? esc(hotel.description) : "A comfortable stay in the heart of Alwar."}</textarea></div>
        <label class="row text-sm" style="gap:8px"><input type="checkbox" id="fFeat" ${isEdit && hotel.is_featured ? "checked" : ""}/> Featured on home page</label>
        <div class="row" style="gap:10px">
          <button class="btn btn-gold" id="fSave">${isEdit ? "Save changes" : "Create hotel"}</button>
          <button class="btn btn-ghost" id="fCancel">Cancel</button>
        </div>
      </div>
    </div>`;
  document.body.appendChild(wrap);
  const close = () => wrap.remove();
  $("#fCancel").onclick = close;
  wrap.onclick = (e) => { if (e.target === wrap) close(); };

  $("#fSave").onclick = async () => {
    const btn = $("#fSave");
    setLoading(btn, true, "Saving…");
    const body = {
      name: $("#fName").value.trim(),
      category: $("#fCat").value,
      rating: Number($("#fRating").value),
      address: $("#fAddr").value.trim(),
      description: $("#fDesc").value.trim(),
      is_featured: $("#fFeat").checked,
    };
    try {
      if (isEdit) await api.patch(`/admin/hotels/${hotel.id}`, body);
      else await api.post("/admin/hotels", body);
      close(); toast(isEdit ? "Hotel updated ✓" : "Hotel created ✓", "ok"); loadHotels(); loadStats();
    } catch (err) { toast(err.message, "err"); }
    finally { setLoading(btn, false); }
  };
}

window.editHotel = async (id) => {
  try { hotelModal(HOTELS.find(h => h.id === id)); }
  catch { toast("Hotel not loaded", "err"); }
};

window.deleteHotel = async (id) => {
  if (!confirm("Delete this hotel? Its rooms and reviews will be removed too.")) return;
  try { await api.del(`/admin/hotels/${id}`); toast("Hotel deleted", "ok"); loadHotels(); loadStats(); }
  catch (err) { toast(err.message, "err"); }
};

/* ---------------- rooms ---------------- */
async function loadRooms() {
  const hotelId = $("#roomHotel").value;
  if (!hotelId) return;
  try {
    const rooms = await api.get(`/admin/rooms/${hotelId}`);
    $("#roomsTbl tbody").innerHTML = rooms.map(r => `
      <tr>
        <td><b>${esc(r.name)}</b></td>
        <td class="text-sm">${esc(r.bed_type)}</td>
        <td>${r.capacity}</td>
        <td><input class="input" type="number" value="${r.price_per_night}" style="width:110px; padding:6px 10px"
                   onchange="updateRoom(${r.id}, {price_per_night: Number(this.value)})" /></td>
        <td><input class="input" type="number" value="${r.total_rooms}" style="width:80px; padding:6px 10px"
                   onchange="updateRoom(${r.id}, {total_rooms: Number(this.value)})" /></td>
        <td><button class="btn btn-danger btn-sm" onclick="deleteRoom(${r.id})">Delete</button></td>
      </tr>`).join("") || `<tr><td colspan="6" class="muted">No rooms.</td></tr>`;
  } catch (err) { toast(err.message, "err"); }
}

window.updateRoom = async (id, body) => {
  try { await api.patch(`/admin/rooms/${id}`, body); toast("Room updated ✓", "ok"); loadHotels(); }
  catch (err) { toast(err.message, "err"); }
};

window.deleteRoom = async (id) => {
  if (!confirm("Delete this room type?")) return;
  try { await api.del(`/admin/rooms/${id}`); toast("Room deleted", "ok"); loadRooms(); }
  catch (err) { toast(err.message, "err"); }
};

$("#addRoom").onclick = () => {
  const hotelId = $("#roomHotel").value;
  if (!hotelId) { toast("Choose a hotel first", "err"); return; }
  const wrap = document.createElement("div");
  wrap.className = "modal-backdrop";
  wrap.innerHTML = `
    <div class="modal">
      <h3>Add room type</h3>
      <div class="form-grid mt-2">
        <div class="field"><label>Room name</label><input class="input" id="rName" placeholder="Deluxe King Room" /></div>
        <div class="row" style="gap:10px">
          <div class="field" style="flex:1"><label>Price / night (₹)</label><input class="input" type="number" id="rPrice" value="2500" min="1" /></div>
          <div class="field" style="flex:1"><label>Inventory</label><input class="input" type="number" id="rTotal" value="10" min="1" /></div>
        </div>
        <div class="row" style="gap:10px">
          <div class="field" style="flex:1"><label>Bed type</label><input class="input" id="rBed" value="1 King Bed" /></div>
          <div class="field" style="flex:1"><label>Capacity</label><input class="input" type="number" id="rCap" value="2" min="1" /></div>
        </div>
        <div class="row" style="gap:10px">
          <button class="btn btn-gold" id="rSave">Add room</button>
          <button class="btn btn-ghost" id="rCancel">Cancel</button>
        </div>
      </div>
    </div>`;
  document.body.appendChild(wrap);
  const close = () => wrap.remove();
  $("#rCancel").onclick = close;
  wrap.onclick = (e) => { if (e.target === wrap) close(); };
  $("#rSave").onclick = async () => {
    const btn = $("#rSave"); setLoading(btn, true, "Adding…");
    try {
      await api.post("/admin/rooms", {
        hotel_id: Number(hotelId),
        name: $("#rName").value.trim(),
        price_per_night: Number($("#rPrice").value),
        total_rooms: Number($("#rTotal").value),
        bed_type: $("#rBed").value.trim(),
        capacity: Number($("#rCap").value),
      });
      close(); toast("Room added ✓", "ok"); loadRooms();
    } catch (err) { toast(err.message, "err"); }
    finally { setLoading(btn, false); }
  };
};

/* ---------------- users ---------------- */
async function loadUsers() {
  try {
    const rows = await api.get("/admin/users");
    $("#usersTbl tbody").innerHTML = rows.map(u => `
      <tr>
        <td><b>${esc(u.full_name)}</b></td>
        <td>${esc(u.email)}</td>
        <td>${u.role === "admin" ? '<span class="chip chip-featured">admin</span>' : '<span class="chip chip-cat-budget">user</span>'}</td>
        <td>${u.total_bookings}</td>
        <td class="text-sm muted">${fmtDate(u.created_at)}</td>
        <td>${u.role === "admin" ? "—" : `<button class="btn btn-ghost btn-sm" onclick="toggleUser(${u.id})">${u.is_active ? "Deactivate" : "Activate"}</button>`}</td>
      </tr>`).join("");
  } catch (err) { toast(err.message, "err"); }
}

window.toggleUser = async (id) => {
  try { await api.patch(`/admin/users/${id}`); toast("User updated", "ok"); loadUsers(); }
  catch (err) { toast(err.message, "err"); }
};

/* ---------------- payments ---------------- */
async function loadPayments() {
  try {
    const data = await api.get("/admin/payments");
    $("#payTbl tbody").innerHTML = data.payments.map(p => `
      <tr>
        <td><b>${esc(p.transaction_id)}</b><div class="text-sm muted">${new Date(p.created_at).toLocaleString("en-IN")}</div></td>
        <td>${esc(p.guest)}</td>
        <td>${esc(p.booking_reference)}</td>
        <td>${esc(p.method).toUpperCase()}</td>
        <td><b>${fmtINR(p.amount)}</b></td>
        <td><span class="badge badge-${p.status === "simulated_success" ? "confirmed" : p.status === "refunded" ? "cancelled" : p.status === "simulated_failed" ? "cancelled" : "pending"}">${esc(p.status)}</span></td>
      </tr>`).join("") || `<tr><td colspan="6" class="muted">No payments yet.</td></tr>`;
  } catch (err) { toast(err.message, "err"); }
}

/* ============================================================
   Stayscape Alwar — auth.js
   Handles: login, register, forgot-password & reset-password.
   (Works on login.html and register.html; form ids decide mode.)
   ============================================================ */

function showAlert(msg, type = "err") {
  const box = $("#alertBox");
  if (!box) return;
  box.innerHTML = msg ? `<div class="alert alert-${type}">${esc(msg)}</div>` : "";
}

function redirectAfterAuth() {
  const next = new URLSearchParams(location.search).get("next");
  const dest = next && next.startsWith("/") ? next : "/pages/dashboard.html";
  setTimeout(() => (location.href = dest), 600);
}

document.addEventListener("DOMContentLoaded", () => {

  /* ---- ⚡ Quick login chips: click = fields auto-filled ---- */
  $$("[data-fill]").forEach((b) => {
    b.onclick = () => {
      const [email, pwd] = b.dataset.fill.split("|");
      $("#email").value = email;
      $("#password").value = pwd;
      $("#password").focus();
      toast("Credentials filled — tap Log in ✓", "ok");
    };
  });

  /* ---------------- LOGIN ---------------- */
  const loginForm = $("#loginForm");
  if (loginForm) loginForm.onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("#submitBtn");
    showAlert("");
    setLoading(btn, true, "Logging in…");
    try {
      const res = await api.post("/auth/login", {
        email: $("#email").value.trim(),
        password: $("#password").value,
      });
      api.setSession(res.access_token, res.user);
      showAlert(`Welcome back, ${res.user.full_name}!`, "ok");
      toast("Logged in successfully ✓", "ok");
      redirectAfterAuth();
    } catch (err) {
      showAlert(err.message);
      $("#password").classList.add("err");
      setTimeout(() => $("#password").classList.remove("err"), 600);
    } finally {
      setLoading(btn, false);
    }
  };

  /* ---------------- REGISTER ---------------- */
  const registerForm = $("#registerForm");
  if (registerForm) registerForm.onsubmit = async (e) => {
    e.preventDefault();
    const btn = $("#submitBtn");
    showAlert("");
    setLoading(btn, true, "Creating…");
    try {
      const res = await api.post("/auth/register", {
        full_name: $("#full_name").value.trim(),
        email: $("#email").value.trim(),
        password: $("#password").value,
        phone: $("#phone")?.value.trim() || null,
      });
      api.setSession(res.access_token, res.user);
      showAlert("Account created — welcome to Stayscape Alwar!", "ok");
      toast("Account created ✓", "ok");
      confetti();
      redirectAfterAuth();
    } catch (err) {
      const details = err.details?.map(d => `${d.field}: ${d.message}`).join("<br/>");
      showAlert(details || err.message);
    } finally {
      setLoading(btn, false);
    }
  };

  /* ---------------- FORGOT / RESET (login page) ---------------- */
  const forgotLink = $("#forgotLink");
  if (forgotLink) forgotLink.onclick = async (e) => {
    e.preventDefault();
    const email = $("#email").value.trim();
    if (!email) { showAlert("Enter your email above first, then click ‘Forgot password’."); return; }
    try {
      const res = await api.post("/auth/forgot-password", { email });
      // DEMO: the API returns the reset token directly (no email is sent)
      openResetModal(res);
    } catch (err) { showAlert(err.message); }
  };
});

function openResetModal(res) {
  const wrap = document.createElement("div");
  wrap.className = "modal-backdrop";
  wrap.innerHTML = `
    <div class="modal">
      <h3>🔑 Reset password</h3>
      <p class="muted text-sm">${esc(res.message)}</p>
      <div class="form-grid mt-2">
        ${res.demo_token ? `
          <div class="field">
            <label>Reset token (auto-filled)</label>
            <input class="input" id="mToken" value="${esc(res.demo_token)}" readonly />
          </div>` : `
          <div class="alert alert-info">If an account exists for this email, a reset token was generated.</div>`}
        <div class="field">
          <label>New password</label>
          <input class="input" type="password" id="mPass" placeholder="Min 8 chars, letter + number" />
        </div>
        <div class="row" style="gap:10px">
          <button class="btn btn-gold" id="mReset" ${res.demo_token ? "" : "disabled"}>Reset password</button>
          <button class="btn btn-ghost" id="mCancel">Cancel</button>
        </div>
      </div>
      <p class="text-sm muted mt-2">The reset token expires in 30 minutes.</p>
    </div>`;
  document.body.appendChild(wrap);
  $("#mCancel").onclick = () => wrap.remove();
  wrap.onclick = (e) => { if (e.target === wrap) wrap.remove(); };

  const btn = $("#mReset");
  if (btn && res.demo_token) btn.onclick = async () => {
    setLoading(btn, true, "Resetting…");
    try {
      await api.post("/auth/reset-password", { token: $("#mToken").value, new_password: $("#mPass").value });
      wrap.remove();
      showAlert("Password reset successful — log in with your new password.", "ok");
      toast("Password reset ✓", "ok");
    } catch (err) {
      showAlert(err.message);
    } finally { setLoading(btn, false); }
  };
}

/* ============================================================
   Stayscape Alwar — google-auth.js
   "Continue with Google" via Firebase Auth.
   Flow: browser signs in with Google → Firebase ID token →
   POST /api/auth/google → backend returns our normal JWT.
   Popup first; falls back to redirect (WebViews block popups).
   ============================================================ */

const FB_CONFIG = {
  apiKey: "AIzaSyAp-xkDwInyeEYuCKIkxXcqvvT5X08Zq6M",
  authDomain: "stayscape-alwar2.firebaseapp.com",
  projectId: "stayscape-alwar2",
  appId: "1:516479748445:web:59cce512c74db3dc2680b4",
};

function fbReady() {
  return typeof firebase !== "undefined" && FB_CONFIG.apiKey &&
         !FB_CONFIG.apiKey.startsWith("__");
}

function fbApp() {
  if (!fbReady()) return null;
  if (!firebase.apps.length) firebase.initializeApp(FB_CONFIG);
  return firebase.app();
}

async function exchangeGoogleToken(idToken, redirectHref) {
  const res = await api.post("/auth/google", { id_token: idToken });
  api.setSession(res.access_token, res.user);
  toast(`Welcome, ${res.user.full_name}! ✓`, "ok");
  confetti();
  setTimeout(() => (window.location.href = redirectHref || "/pages/dashboard.html"), 700);
}

async function signInWithGoogle(btn) {
  if (!fbApp()) { toast("Google sign-in is not configured yet.", "err"); return; }
  setLoading(btn, true, "Opening Google…");
  const provider = new firebase.auth.GoogleAuthProvider();
  try {
    const cred = await firebase.auth().signInWithPopup(provider);
    const idToken = await cred.user.getIdToken();
    await exchangeGoogleToken(idToken);
  } catch (err) {
    const code = (err && err.code) || "";
    const soft = ["auth/popup-closed-by-user", "auth/cancelled-popup-request"];
    if (soft.includes(code)) return;                       // user closed it — no error
    if (["auth/popup-blocked", "auth/operation-not-supported-in-this-environment"].includes(code)) {
      try { await firebase.auth().signInWithRedirect(provider); return; } catch (_) {}
    }
    toast((err && err.message) || "Google sign-in failed — try again.", "err");
  } finally {
    if (btn && document.contains(btn)) setLoading(btn, false);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const btn = $("#googleBtn");
  if (btn) btn.addEventListener("click", () => signInWithGoogle(btn));

  // redirect-flow result (popup-blocked WebViews)
  if (fbApp()) {
    firebase.auth().getRedirectResult()
      .then(async (cred) => {
        if (cred && cred.user) {
          const idToken = await cred.user.getIdToken();
          await exchangeGoogleToken(idToken);
        }
      })
      .catch(() => {});
  }
});

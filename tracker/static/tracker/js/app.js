/* Service worker registration */
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("/sw.js").catch(() => {});
  });
}

/* Offline form queuing for /applications/add/ */
document.addEventListener("DOMContentLoaded", () => {
  const form = document.querySelector("form[action*='/add/']") ||
               (document.querySelector("form") && location.pathname.includes("/add/")
                 ? document.querySelector("form") : null);
  if (!form) return;

  form.addEventListener("submit", async e => {
    if (navigator.onLine) return;
    e.preventDefault();

    const fd = new FormData(form);
    const data = {};
    fd.forEach((v, k) => { if (k !== "csrfmiddlewaretoken") data[k] = v; });
    const csrf = fd.get("csrfmiddlewaretoken") || "";

    try {
      const db = await openIDB();
      await new Promise((res, rej) => {
        const tx = db.transaction("queue", "readwrite");
        const req = tx.objectStore("queue").add({ data, csrf, ts: Date.now() });
        req.onsuccess = res;
        req.onerror = rej;
      });

      if ("serviceWorker" in navigator && "SyncManager" in window) {
        const sw = await navigator.serviceWorker.ready;
        await sw.sync.register("add-application").catch(() => {});
      }

      showToast("Saved offline — will sync when you reconnect.");
      form.reset();
    } catch (_) {
      showToast("Could not save offline. Please try again when online.");
    }
  });
});

function showToast(msg) {
  const t = document.createElement("div");
  t.textContent = msg;
  t.style.cssText = [
    "position:fixed", "bottom:1.5rem", "left:50%", "transform:translateX(-50%)",
    "background:var(--accent,#1a73e8)", "color:var(--accent-text,#fff)",
    "padding:.6rem 1.4rem", "border-radius:2rem", "z-index:9999",
    "font-size:.9rem", "box-shadow:0 4px 12px rgba(0,0,0,.25)",
    "white-space:nowrap",
  ].join(";");
  document.body.appendChild(t);
  setTimeout(() => t.remove(), 4500);
}

function openIDB() {
  return new Promise((res, rej) => {
    const r = indexedDB.open("job-tracker", 1);
    r.onupgradeneeded = () =>
      r.result.createObjectStore("queue", { keyPath: "id", autoIncrement: true });
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
}

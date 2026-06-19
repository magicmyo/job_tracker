const CACHE = "job-tracker-v1";
const PRECACHE = [
  "/",
  "/applications/",
  "/offline/",
  "/static/tracker/css/theme.css",
  "https://cdn.jsdelivr.net/npm/@picocss/pico@2/css/pico.min.css",
  "https://cdn.jsdelivr.net/npm/chart.js@4",
];

self.addEventListener("install", e =>
  e.waitUntil(
    caches.open(CACHE)
      .then(c => c.addAll(PRECACHE))
      .then(() => self.skipWaiting())
  )
);

self.addEventListener("activate", e =>
  e.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  )
);

self.addEventListener("fetch", e => {
  if (e.request.method !== "GET") return;
  e.respondWith(
    fetch(e.request)
      .then(r => {
        if (r && r.ok) {
          const clone = r.clone();
          caches.open(CACHE).then(c => c.put(e.request, clone));
        }
        return r;
      })
      .catch(() =>
        caches.match(e.request).then(r => r || caches.match("/offline/"))
      )
  );
});

self.addEventListener("sync", e => {
  if (e.tag === "add-application") {
    e.waitUntil(flushQueue());
  }
});

async function flushQueue() {
  const db = await openDB();
  const all = await getAllPending(db);
  for (const item of all) {
    try {
      const r = await fetch("/applications/add/", {
        method: "POST",
        headers: {
          "Content-Type": "application/x-www-form-urlencoded",
          "X-CSRFToken": item.csrf,
        },
        body: new URLSearchParams(item.data),
        redirect: "follow",
      });
      if (r.ok || r.redirected) {
        await deletePending(db, item.id);
      }
    } catch (_) {
      /* network still down, try next tick */
    }
  }
}

function openDB() {
  return new Promise((res, rej) => {
    const r = indexedDB.open("job-tracker", 1);
    r.onupgradeneeded = () =>
      r.result.createObjectStore("queue", { keyPath: "id", autoIncrement: true });
    r.onsuccess = () => res(r.result);
    r.onerror = () => rej(r.error);
  });
}

function getAllPending(db) {
  return new Promise((res, rej) => {
    const tx = db.transaction("queue", "readonly");
    const req = tx.objectStore("queue").getAll();
    req.onsuccess = () => res(req.result);
    req.onerror = () => rej(req.error);
  });
}

function deletePending(db, id) {
  return new Promise((res, rej) => {
    const tx = db.transaction("queue", "readwrite");
    const req = tx.objectStore("queue").delete(id);
    req.onsuccess = () => res();
    req.onerror = () => rej(req.error);
  });
}

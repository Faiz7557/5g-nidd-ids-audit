// Static assets: cache-first. GET API: network-first, cache fallback. Everything else (POST, other origins' non-GET): untouched.
const STATIC = "nidd-static-v1";
const API = "nidd-api-v1";
const isStatic = (u) => u.pathname.startsWith("/_next/static/") || u.pathname.startsWith("/icons/") || /\.(?:png|svg|ico|woff2?)$/.test(u.pathname);

self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));

self.addEventListener("fetch", (e) => {
  const req = e.request;
  if (req.method !== "GET") return; // POST etc.: straight to the network, never cached
  const url = new URL(req.url);
  if (url.pathname.endsWith("/stream") || req.headers.get("accept") === "text/event-stream") return;
  if (url.origin === self.location.origin && isStatic(url)) {
    e.respondWith(
      caches.open(STATIC).then(async (c) => (await c.match(req)) ?? fetch(req).then((r) => (r.ok && c.put(req, r.clone()), r))),
    );
    return;
  }
  // API = any other-origin GET, or same-origin navigations/data (fallback to last cached copy when offline)
  e.respondWith(
    fetch(req)
      .then((r) => {
        if (r.ok) caches.open(API).then((c) => c.put(req, r.clone()));
        return r;
      })
      .catch(async () => (await caches.match(req)) ?? Response.error()),
  );
});

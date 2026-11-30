/* Pakka service worker: caches the app shell so it opens instantly on a slow connection.
   API calls and the share target always go to the network. */
const CACHE = "pakka-shell-v4";
const SHELL = ["/", "/static/app.js", "/static/styles.css", "/static/icons/icon.svg",
  "/static/icons/icon-192.png", "/manifest.webmanifest",
  "/static/fonts/anek-latin-latin-wdth-normal.woff2"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.origin !== location.origin) return;
  // API calls, the share target and customers' pay pages (live amounts) are never cached.
  if (url.pathname.startsWith("/api/") || url.pathname.startsWith("/pay/") || url.pathname === "/share-target") return;
  // Stale-while-revalidate for the shell.
  event.respondWith(
    caches.open(CACHE).then(async (cache) => {
      const cached = await cache.match(event.request);
      const network = fetch(event.request).then((res) => {
        if (res.ok) cache.put(event.request, res.clone());
        return res;
      }).catch(() => cached);
      return cached || network;
    }),
  );
});

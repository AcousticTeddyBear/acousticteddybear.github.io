/* Offline support for the Sealion 6 guide. The build stamps a new version whenever content changes. */
const VERSION = '__VERSION__';
const CACHE = 'sealion6-guide-' + VERSION;
const PRECACHE = __PRECACHE__;

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(PRECACHE)).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('sealion6-guide-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    // Pages: serve the saved copy instantly; fall back to the network for anything not saved.
    event.respondWith(
      caches.open(CACHE).then((cache) =>
        cache.match(req, { ignoreSearch: true }).then((hit) => {
          if (hit) return hit;
          const path = url.pathname.endsWith('/') ? './' : null;
          return (path ? cache.match(path) : Promise.resolve(null)).then((home) =>
            home || fetch(req).catch(() => cache.match('./'))
          );
        })
      )
    );
    return;
  }

  event.respondWith(
    caches.open(CACHE).then((cache) =>
      cache.match(req).then((hit) => hit || cache.match(req, { ignoreSearch: true }).then((loose) =>
        loose || fetch(req).then((res) => {
          if (res && res.ok) cache.put(req, res.clone());
          return res;
        })
      ))
    )
  );
});

/* Offline support for the Sealion 6 guide. The build stamps a new version whenever content changes. */
const VERSION = 'ee11aff691';
const CACHE = 'sealion6-guide-' + VERSION;
const PRECACHE = [
 "./",
 "assets/app.js?v=ee11aff691",
 "assets/search.json",
 "assets/style.css?v=ee11aff691",
 "assists.html",
 "charging.html",
 "controls.html",
 "driving.html",
 "emergency.html",
 "icons/apple-touch-icon.png",
 "icons/favicon-32.png",
 "icons/icon-192.png",
 "icons/icon-512.png",
 "icons/icon-maskable-512.png",
 "img/acc_buttons.webp",
 "img/charging_port.webp",
 "img/cluster.webp",
 "img/dashboard.webp",
 "img/ev_mode_levers.webp",
 "img/inflator_gauge.webp",
 "img/inflator_plug.webp",
 "img/light_stalk.webp",
 "img/mechanical_key.webp",
 "img/nfc_mirror.webp",
 "img/no_power_key.webp",
 "img/p_button.webp",
 "img/panorama.webp",
 "img/portable_charger.webp",
 "img/refuel_1.webp",
 "img/refuel_3.webp",
 "img/smart_key.webp",
 "img/tailgate_buttons.webp",
 "img/tools.webp",
 "img/triangle.webp",
 "img/trunk_release.webp",
 "img/v2l_adapter.webp",
 "img/warning_lights_1.webp",
 "img/warning_lights_2.webp",
 "index.html",
 "keys.html",
 "lights.html",
 "maintenance.html",
 "manifest.json",
 "tips.html"
];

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

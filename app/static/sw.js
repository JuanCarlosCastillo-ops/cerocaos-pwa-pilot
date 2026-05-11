const CACHE_NAME = 'cerocaos-pwa-market-test-v2-render';
const CORE_ASSETS = [
  '/',
  '/onboarding',
  '/offline',
  '/static/styles.css',
  '/static/app.js',
  '/static/manifest.webmanifest',
  '/static/icons/icon-192.png',
  '/static/icons/icon-512.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE_NAME).then((cache) => cache.addAll(CORE_ASSETS)));
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))))
  );
  self.clients.claim();
});

function isCoreAsset(request) {
  const url = new URL(request.url);
  return url.origin === self.location.origin && CORE_ASSETS.includes(url.pathname);
}

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;

  const url = new URL(req.url);
  const sameOrigin = url.origin === self.location.origin;

  // Do not cache API responses or user-specific query pages during a public pilot.
  if (sameOrigin && url.pathname.startsWith('/api/')) {
    event.respondWith(fetch(req).catch(() => caches.match('/offline')));
    return;
  }

  if (isCoreAsset(req)) {
    event.respondWith(
      caches.match(req).then((cached) => cached || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        return res;
      }))
    );
    return;
  }

  // Network-first for pages so testers see fresh chat/dashboard data.
  if (req.mode === 'navigate' || (sameOrigin && req.headers.get('accept')?.includes('text/html'))) {
    event.respondWith(fetch(req).catch(() => caches.match('/offline')));
  }
});

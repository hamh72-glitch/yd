const CACHE_NAME = 'yatta-schools-v6';
const APP_SHELL = [
  '/yd/',
  '/yd/index.html',
  '/yd/logo.png',
  '/yd/manifest.json'
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(names => Promise.all(
        names.filter(name => name.startsWith('yatta-schools-') && name !== CACHE_NAME)
          .map(name => caches.delete(name))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);

  // Do not intercept cross-origin resources such as map tiles and Leaflet CDN.
  if (url.origin !== self.location.origin) return;

  const isDataFile = url.pathname.endsWith('/data/schools.json');
  const isNavigation = request.mode === 'navigate';

  if (isNavigation || isDataFile) {
    event.respondWith(
      fetch(request)
        .then(response => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then(cache => cache.put(request, copy));
          }
          return response;
        })
        .catch(async () => {
          const cached = await caches.match(request);
          if (cached) return cached;
          if (isNavigation) {
            return (await caches.match('/yd/index.html')) ||
              new Response('التطبيق غير متاح حالياً دون اتصال.', {
                status: 503,
                headers: { 'Content-Type': 'text/plain; charset=utf-8' }
              });
          }
          return new Response('', { status: 503 });
        })
    );
    return;
  }

  // Cache-first for the app shell, with a network fallback for other same-origin assets.
  event.respondWith(
    caches.match(request).then(cached => {
      if (cached) return cached;
      return fetch(request).then(response => {
        if (response && response.ok && response.type === 'basic') {
          const copy = response.clone();
          caches.open(CACHE_NAME).then(cache => cache.put(request, copy));
        }
        return response;
      });
    })
  );
});

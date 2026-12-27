const CACHE_NAME = 'vidyasetu-shell-v2';
const NAV_TIMEOUT_MS = 3000;
const BASE_PATH = '/'; // __VS_BASE_PATH__
const PRECACHE_ASSETS = []; // __VS_PRECACHE_ASSETS__

function joinBase(relPath) {
  const normalizedBase = typeof BASE_PATH === 'string' && BASE_PATH ? BASE_PATH : '/';
  const base = normalizedBase.endsWith('/') ? normalizedBase : `${normalizedBase}/`;
  const cleanRel = relPath.startsWith('/') ? relPath.slice(1) : relPath;
  return `${base}${cleanRel}`;
}

const APP_SHELL_URLS = Array.from(
  new Set([
    joinBase(''),
    joinBase('index.html'),
    joinBase('manifest.webmanifest'),
    joinBase('icon.svg'),
    ...(Array.isArray(PRECACHE_ASSETS) ? PRECACHE_ASSETS : []),
  ])
);

function fetchWithTimeout(request, timeoutMs) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('Network timeout')), timeoutMs);
    fetch(request)
      .then((res) => {
        clearTimeout(timer);
        resolve(res);
      })
      .catch((err) => {
        clearTimeout(timer);
        reject(err);
      });
  });
}

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) =>
      Promise.allSettled(APP_SHELL_URLS.map((url) => cache.add(url)))
    )
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => key !== CACHE_NAME)
            .map((oldKey) => caches.delete(oldKey))
        )
      )
      .then(() => self.clients.claim())
  );
});

self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') {
    self.skipWaiting();
  }
});

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;

  const url = new URL(request.url);
  if (url.protocol !== 'http:' && url.protocol !== 'https:') return;

  // Never intercept or cache backend API calls (/api/auth/*, /api/sync, etc.)
  if (url.origin === self.location.origin && url.pathname.includes('/api/')) {
    return;
  }

  // SPA navigation: network-first with short timeout so flaky "lie-fi" falls back cleanly
  if (request.mode === 'navigate') {
    const indexUrl = joinBase('index.html');
    event.respondWith(
      fetchWithTimeout(request, NAV_TIMEOUT_MS)
        .then((response) => {
          if (response && response.ok && url.origin === self.location.origin) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(indexUrl, copy));
          }
          return response;
        })
        .catch(() => caches.match(indexUrl))
    );
    return;
  }

  // Static assets (JS, CSS, fonts, images): cache-first with background revalidation
  const isSameOrigin = url.origin === self.location.origin;
  const isGoogleFonts =
    url.origin === 'https://fonts.googleapis.com' ||
    url.origin === 'https://fonts.gstatic.com';

  if (!isSameOrigin && !isGoogleFonts) return;

  event.respondWith(
    caches.match(request).then((cached) => {
      const networkFetch = fetch(request)
        .then((response) => {
          if (response && response.ok) {
            const copy = response.clone();
            caches.open(CACHE_NAME).then((cache) => cache.put(request, copy));
          }
          return response;
        })
        .catch(() => cached);

      return cached || networkFetch;
    })
  );
});

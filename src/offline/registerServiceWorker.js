/**
 * Registers the VidyaSetu offline app-shell service worker in production builds.
 * Never throws when Service Workers are unsupported (e.g. Node/Vitest or older browsers).
 */
export async function registerServiceWorker({
  navigatorObj = typeof navigator !== 'undefined' ? navigator : undefined,
  isProd = Boolean(import.meta.env?.PROD),
  force = false,
  swUrl = '/sw.js',
  onReady,
  onUpdate,
} = {}) {
  const supported = Boolean(navigatorObj && 'serviceWorker' in navigatorObj);
  if (!supported || (!isProd && !force)) {
    return {
      supported,
      registered: false,
      offlineReady: false,
      updateAvailable: false,
      registration: null,
      error: null,
    };
  }

  try {
    const base = import.meta.env?.BASE_URL || '/';
    const scope = base.endsWith('/') ? base : `${base}/`;
    const resolvedSwUrl = swUrl || `${scope}sw.js`;
    const registration = await navigatorObj.serviceWorker.register(resolvedSwUrl, {
      scope,
    });

    const state = {
      supported: true,
      registered: true,
      offlineReady: Boolean(registration.active && !registration.waiting),
      updateAvailable: Boolean(registration.waiting),
      registration,
      error: null,
    };

    if (registration.waiting) {
      onUpdate?.(registration);
    }

    if (typeof registration.addEventListener === 'function') {
      registration.addEventListener('updatefound', () => {
        const worker = registration.installing;
        if (!worker || typeof worker.addEventListener !== 'function') return;

        worker.addEventListener('statechange', () => {
          if (worker.state !== 'installed') return;
          if (navigatorObj.serviceWorker.controller) {
            state.updateAvailable = true;
            onUpdate?.(registration);
          } else {
            state.offlineReady = true;
            onReady?.(registration);
          }
        });
      });
    }

    return state;
  } catch (err) {
    return {
      supported: true,
      registered: false,
      offlineReady: false,
      updateAvailable: false,
      registration: null,
      error: err?.message || 'Service worker registration failed',
    };
  }
}

/**
 * Prompts a waiting Service Worker to activate immediately.
 */
export function applyServiceWorkerUpdate(registration) {
  const waiting = registration?.waiting;
  if (!waiting || typeof waiting.postMessage !== 'function') {
    return false;
  }
  waiting.postMessage({ type: 'SKIP_WAITING' });
  return true;
}

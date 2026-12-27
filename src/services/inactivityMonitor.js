/**
 * Inactivity & background-visibility monitor for shared-device auto-lock.
 * Tracks real elapsed time so backgrounded/throttled tabs lock immediately on return.
 */

export function createInactivityMonitor({
  timeoutMs = 5 * 60 * 1000,
  onLock,
  windowObj = typeof window !== 'undefined' ? window : null,
  documentObj = typeof document !== 'undefined' ? document : null,
} = {}) {
  if (!windowObj || !documentObj || typeof onLock !== 'function') {
    return () => {};
  }

  let timer = null;
  let lastActivityAt = Date.now();
  let stopped = false;

  const scheduleTimer = (delayMs) => {
    if (stopped) return;
    if (timer) clearTimeout(timer);
    timer = setTimeout(() => {
      if (!stopped) onLock();
    }, Math.max(0, delayMs));
  };

  const recordActivity = () => {
    lastActivityAt = Date.now();
    scheduleTimer(timeoutMs);
  };

  const checkElapsedAndLock = () => {
    if (stopped || documentObj.visibilityState === 'hidden') return;
    const elapsed = Date.now() - lastActivityAt;
    if (elapsed >= timeoutMs) {
      if (timer) clearTimeout(timer);
      onLock();
    } else {
      scheduleTimer(timeoutMs - elapsed);
    }
  };

  const events = ['mousemove', 'mousedown', 'keydown', 'touchstart', 'scroll'];
  events.forEach((ev) =>
    windowObj.addEventListener(ev, recordActivity, { passive: true })
  );
  documentObj.addEventListener('visibilitychange', checkElapsedAndLock);
  windowObj.addEventListener('focus', checkElapsedAndLock);
  scheduleTimer(timeoutMs);

  return () => {
    stopped = true;
    if (timer) clearTimeout(timer);
    events.forEach((ev) => windowObj.removeEventListener(ev, recordActivity));
    documentObj.removeEventListener('visibilitychange', checkElapsedAndLock);
    windowObj.removeEventListener('focus', checkElapsedAndLock);
  };
}

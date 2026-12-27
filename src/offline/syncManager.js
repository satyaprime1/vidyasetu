import {
  isSyntheticStudentId,
  getPendingSyncEvents,
  getSyncOutboxEvents,
  deleteSyncEvents,
  updateSyncEventStatus,
  recoverStaleSyncingEvents,
} from './db';
import {
  checkBackendHealth,
  getAuthTokens,
  syncOfflineEvents,
  resolveSyncConflict,
} from '../services/api';

const DEFAULT_BASE_DELAY_MS = 2000;
const DEFAULT_MAX_DELAY_MS = 30000;
const DEFAULT_POLL_INTERVAL_MS = 30000;
const DEFAULT_STALE_SYNCING_MS = 60000;

const statusByStudent = new Map();
const inFlightByStudent = new Map();
const listeners = new Set();

let activeManagerStudentId = null;
let activeManagerOptions = {};
let retryTimer = null;
let pollTimer = null;
let retryAttempt = 0;
let onlineHandler = null;
let offlineHandler = null;
let visibilityHandler = null;
let syncChannel = null;

function buildDefaultStatus(studentId) {
  return {
    studentId,
    state: 'idle', // 'idle' | 'syncing' | 'reconnecting' | 'offline' | 'auth_required' | 'error' | 'conflict'
    isSyncing: false,
    pendingCount: 0,
    conflictCount: 0,
    rejectedCount: 0,
    conflicts: [],
    rejectedEvents: [],
    lastSyncAt: null,
    lastError: null,
  };
}

function setStudentStatus(studentId, patch) {
  const prev = statusByStudent.get(studentId) || buildDefaultStatus(studentId);
  const next = { ...prev, ...patch };
  statusByStudent.set(studentId, next);
  listeners.forEach((cb) => {
    try {
      cb(next);
    } catch {
      // ignore subscriber errors
    }
  });
  return next;
}

function broadcastSyncCompleted(studentId) {
  try {
    if (syncChannel) {
      syncChannel.postMessage({ type: 'SYNC_COMPLETED', studentId });
    }
  } catch {
    // ignore BroadcastChannel errors
  }
}

export function subscribeSyncStatus(listener) {
  if (typeof listener !== 'function') return () => {};
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export async function getSyncStatus(studentId) {
  if (!studentId || isSyntheticStudentId(studentId)) {
    return {
      ...buildDefaultStatus(studentId || 'synthetic'),
      state: 'isolated',
    };
  }
  const allEvents = await getSyncOutboxEvents(studentId);
  const pendingCount = allEvents.filter(
    (e) => e.status === 'pending' || e.status === 'syncing'
  ).length;
  const conflicts = allEvents.filter((e) => e.status === 'conflict');
  const rejectedEvents = allEvents.filter((e) => e.status === 'rejected');
  const existing = statusByStudent.get(studentId) || buildDefaultStatus(studentId);

  return {
    ...existing,
    pendingCount,
    conflictCount: conflicts.length,
    rejectedCount: rejectedEvents.length,
    conflicts,
    rejectedEvents,
  };
}

function isTransientFailure(res) {
  if (!res) return false;
  if (res.status === 0 || res.status === 429) return true;
  return res.status >= 500 && res.status < 600;
}

function clearRetryTimer() {
  if (retryTimer) {
    clearTimeout(retryTimer);
    retryTimer = null;
  }
}

function clearPollTimer() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

function computeBackoffDelay(attempt, baseDelayMs, maxDelayMs, enableJitter = true) {
  const exp = Math.min(maxDelayMs, baseDelayMs * 2 ** Math.min(attempt, 8));
  if (!enableJitter) return exp;
  const jitter = Math.round(Math.random() * Math.min(500, exp * 0.2));
  return Math.min(maxDelayMs, exp + jitter);
}

/**
 * Lightweight backend reachability probe so we don't rely solely on navigator.onLine.
 */
export async function checkBackendReachable({ healthCheck = checkBackendHealth } = {}) {
  try {
    const res = await healthCheck();
    return Boolean(res?.ok);
  } catch {
    return false;
  }
}

/**
 * Runs a callback under a cross-tab Web Lock when available to prevent duplicate uploads.
 */
async function withCrossTabLock(lockName, fn) {
  if (typeof navigator !== 'undefined' && typeof navigator.locks?.request === 'function') {
    return navigator.locks.request(lockName, { ifAvailable: true }, async (lock) => {
      if (!lock) {
        return { ok: false, skipped: true, reason: 'locked_by_other_tab' };
      }
      return fn();
    });
  }
  return fn();
}

async function executeFlush(studentId, options = {}) {
  clearRetryTimer();

  const tokens = getAuthTokens();
  if (!tokens?.accessToken) {
    const status = await getSyncStatus(studentId);
    const hasQueued = status.pendingCount > 0 || status.conflictCount > 0;
    setStudentStatus(studentId, {
      ...status,
      state: hasQueued ? 'auth_required' : 'idle',
      isSyncing: false,
      lastError: hasQueued ? 'Authentication required to synchronize.' : null,
    });
    return { ok: false, reason: 'unauthenticated' };
  }

  const online =
    options.isOnline !== undefined
      ? options.isOnline
      : typeof navigator !== 'undefined'
      ? navigator.onLine
      : true;

  if (!online) {
    const status = await getSyncStatus(studentId);
    setStudentStatus(studentId, {
      ...status,
      state: 'offline',
      isSyncing: false,
      lastError: null,
    });
    return { ok: false, reason: 'offline' };
  }

  // Recover any stale 'syncing' events left behind after crash or tab close
  await recoverStaleSyncingEvents(
    studentId,
    options.staleSyncingMs ?? DEFAULT_STALE_SYNCING_MS
  ).catch(() => 0);

  const pending = await getPendingSyncEvents(studentId);
  if (pending.length === 0) {
    retryAttempt = 0;
    const status = await getSyncStatus(studentId);
    setStudentStatus(studentId, {
      ...status,
      state: status.conflictCount > 0 ? 'conflict' : 'idle',
      isSyncing: false,
      lastError: null,
    });
    return {
      ok: true,
      applied: [],
      skippedDuplicates: [],
      conflicts: [],
      rejected: [],
    };
  }

  // Optional health probe when explicitly requested (e.g. startup/poll/visibility recovery)
  if (options.probeHealth) {
    const reachable = await checkBackendReachable({
      healthCheck: options.healthCheck,
    });
    if (!reachable) {
      const status = await getSyncStatus(studentId);
      setStudentStatus(studentId, {
        ...status,
        state: 'reconnecting',
        isSyncing: false,
        lastError: 'Backend unreachable — will retry automatically.',
      });
      return { ok: false, status: 0, transient: true, reason: 'backend_unreachable' };
    }
  }

  const startedAt = new Date().toISOString();
  // Mark events as syncing before upload so stale crashes can be recovered accurately
  for (const ev of pending) {
    await updateSyncEventStatus(studentId, ev.event_id, 'syncing', {
      sync_started_at: startedAt,
    }).catch(() => null);
  }

  setStudentStatus(studentId, {
    state: 'syncing',
    isSyncing: true,
    pendingCount: pending.length,
    lastError: null,
  });

  const sentIds = new Set(pending.map((e) => e.event_id));
  const payloadEvents = pending.map((ev) => ({
    event_id: ev.event_id,
    event_type: ev.event_type,
    entity_type: ev.entity_type || 'learning_progress',
    entity_id: ev.entity_id || '',
    payload: ev.payload || {},
    client_timestamp: ev.client_timestamp,
  }));

  const res = await syncOfflineEvents({
    student_id: studentId,
    events: payloadEvents,
  });

  if (!res.ok) {
    const authFailed = res.status === 401;
    const transient = isTransientFailure(res);
    const maxRetries = options.maxRetries ?? null; // null = never permanently abandon

    // Restore events to 'pending' — NEVER delete without confirmed acknowledgement
    for (const ev of pending) {
      const nextRetryCount = (ev.retry_count || 0) + (transient ? 1 : 0);
      await updateSyncEventStatus(studentId, ev.event_id, 'pending', {
        retry_count: nextRetryCount,
        last_error: res.error || 'Sync failed.',
      }).catch(() => null);
    }

    const latest = await getSyncStatus(studentId);
    setStudentStatus(studentId, {
      ...latest,
      state: authFailed ? 'auth_required' : transient ? 'reconnecting' : 'error',
      isSyncing: false,
      lastError: res.error || 'Sync failed.',
    });

    const canScheduleRetry =
      transient &&
      !authFailed &&
      options.enableRetry !== false &&
      activeManagerStudentId === studentId &&
      (maxRetries === null || retryAttempt < maxRetries);

    if (canScheduleRetry) {
      const baseDelay = options.baseDelayMs ?? DEFAULT_BASE_DELAY_MS;
      const maxDelay = options.maxDelayMs ?? DEFAULT_MAX_DELAY_MS;
      const delay = computeBackoffDelay(
        retryAttempt,
        baseDelay,
        maxDelay,
        options.enableJitter !== false
      );
      retryAttempt += 1;
      retryTimer = setTimeout(() => {
        flushPendingEvents(studentId, { ...options, probeHealth: false });
      }, delay);
    }

    return {
      ok: false,
      status: res.status,
      transient,
      reason: authFailed ? 'unauthenticated' : 'sync_failed',
      error: res.error,
    };
  }

  retryAttempt = 0;
  const data = res.data || {};
  const applied = Array.isArray(data.applied_event_ids)
    ? data.applied_event_ids.filter((id) => sentIds.has(id))
    : [];
  const skippedDuplicates = Array.isArray(data.skipped_duplicate_ids)
    ? data.skipped_duplicate_ids.filter((id) => sentIds.has(id))
    : [];
  const rejected = Array.isArray(data.rejected_events) ? data.rejected_events : [];
  const conflicts = Array.isArray(data.conflicts) ? data.conflicts : [];

  const accountedIds = new Set([...applied, ...skippedDuplicates]);

  // Delete ONLY events explicitly confirmed as applied or acknowledged duplicates
  if (accountedIds.size > 0) {
    await deleteSyncEvents(studentId, Array.from(accountedIds));
  }

  // Preserve rejected & conflicting events in outbox with non-pending status (no auto-retry)
  for (const rej of rejected) {
    if (rej?.event_id && sentIds.has(rej.event_id)) {
      accountedIds.add(rej.event_id);
      await updateSyncEventStatus(studentId, rej.event_id, 'rejected', {
        rejection_reason: rej.reason || 'Rejected by server',
      });
    }
  }

  for (const conf of conflicts) {
    if (conf?.event_id && sentIds.has(conf.event_id)) {
      accountedIds.add(conf.event_id);
      await updateSyncEventStatus(studentId, conf.event_id, 'conflict', {
        conflict_reason: conf.reason || 'Conflict detected',
        resolution: conf.resolution || 'preserved_server_state',
      });
    }
  }

  // Any event sent in a partial response but omitted by server stays pending
  for (const ev of pending) {
    if (!accountedIds.has(ev.event_id)) {
      await updateSyncEventStatus(studentId, ev.event_id, 'pending', {
        last_error: 'Awaiting server acknowledgement.',
      }).catch(() => null);
    }
  }

  const updatedStatus = await getSyncStatus(studentId);
  const nextState =
    updatedStatus.conflictCount > 0
      ? 'conflict'
      : updatedStatus.rejectedCount > 0
      ? 'error'
      : updatedStatus.pendingCount > 0
      ? 'idle'
      : 'idle';

  setStudentStatus(studentId, {
    ...updatedStatus,
    state: nextState,
    isSyncing: false,
    lastSyncAt: new Date().toISOString(),
    lastError: null,
  });

  if (applied.length > 0 || skippedDuplicates.length > 0) {
    broadcastSyncCompleted(studentId);
    const cb = options.onSyncSuccess || activeManagerOptions.onSyncSuccess;
    if (typeof cb === 'function') {
      try {
        cb({ studentId, applied, skippedDuplicates, conflicts, rejected });
      } catch {
        // ignore callback errors
      }
    }
  }

  return {
    ok: true,
    applied,
    skippedDuplicates,
    rejected,
    conflicts,
  };
}

export async function flushPendingEvents(studentId, options = {}) {
  if (!studentId || typeof studentId !== 'string') {
    return { ok: false, reason: 'invalid_student_id' };
  }
  if (isSyntheticStudentId(studentId)) {
    return { ok: false, skipped: true, reason: 'synthetic_isolated' };
  }

  // Single-flight concurrency guard within tab
  if (inFlightByStudent.has(studentId)) {
    return inFlightByStudent.get(studentId);
  }

  const runFlush = withCrossTabLock(`vidyasetu_sync_${studentId}`, () =>
    executeFlush(studentId, options)
  );

  inFlightByStudent.set(studentId, runFlush);
  try {
    return await runFlush;
  } finally {
    inFlightByStudent.delete(studentId);
  }
}

export async function retrySyncEvent(studentId, eventId) {
  if (!studentId || !eventId || isSyntheticStudentId(studentId)) {
    return { ok: false, reason: 'invalid_args' };
  }
  const updated = await updateSyncEventStatus(studentId, eventId, 'pending', {
    last_error: null,
    rejection_reason: null,
    conflict_reason: null,
  });
  if (!updated) return { ok: false, reason: 'not_found' };
  retryAttempt = 0;
  return flushPendingEvents(studentId, { ...activeManagerOptions });
}

export async function resolveConflictEvent(studentId, eventId, resolution) {
  if (!studentId || !eventId || isSyntheticStudentId(studentId)) {
    return { ok: false, reason: 'invalid_args' };
  }
  const allowed = new Set(['keep_server', 'accept_client', 'dismiss']);
  if (!allowed.has(resolution)) {
    return { ok: false, reason: 'invalid_resolution' };
  }

  // Confirm resolution with backend BEFORE deleting local conflict event
  const res = await resolveSyncConflict(studentId, eventId, resolution);
  if (!res.ok) {
    return {
      ok: false,
      status: res.status,
      error: res.error || 'Could not resolve conflict on server.',
    };
  }

  await deleteSyncEvents(studentId, [eventId]);
  const updatedStatus = await getSyncStatus(studentId);
  setStudentStatus(studentId, {
    ...updatedStatus,
    state: updatedStatus.conflictCount > 0 ? 'conflict' : 'idle',
    isSyncing: false,
    lastSyncAt: new Date().toISOString(),
    lastError: null,
  });

  if (typeof activeManagerOptions.onSyncSuccess === 'function') {
    try {
      activeManagerOptions.onSyncSuccess({
        studentId,
        resolvedConflictId: eventId,
        resolution,
      });
    } catch {
      // ignore callback error
    }
  }
  return { ok: true, event: res.data?.event || null };
}

export function stopSyncManager() {
  clearRetryTimer();
  clearPollTimer();
  retryAttempt = 0;
  activeManagerStudentId = null;
  activeManagerOptions = {};

  if (typeof window !== 'undefined') {
    if (onlineHandler) {
      window.removeEventListener('online', onlineHandler);
      onlineHandler = null;
    }
    if (offlineHandler) {
      window.removeEventListener('offline', offlineHandler);
      offlineHandler = null;
    }
  }
  if (typeof document !== 'undefined' && visibilityHandler) {
    document.removeEventListener('visibilitychange', visibilityHandler);
    visibilityHandler = null;
  }
  if (syncChannel) {
    try {
      syncChannel.close();
    } catch {
      // ignore
    }
    syncChannel = null;
  }
}

export function startSyncManager(studentId, options = {}) {
  stopSyncManager();

  if (!studentId || isSyntheticStudentId(studentId)) {
    return { started: false, reason: 'invalid_or_synthetic_student' };
  }

  activeManagerStudentId = studentId;
  activeManagerOptions = { ...options };

  if (typeof window !== 'undefined') {
    if (typeof BroadcastChannel !== 'undefined') {
      try {
        syncChannel = new BroadcastChannel('vidyasetu_sync_channel');
        syncChannel.onmessage = (ev) => {
          if (ev.data?.type === 'SYNC_COMPLETED' && ev.data?.studentId === studentId) {
            getSyncStatus(studentId)
              .then((st) => setStudentStatus(studentId, st))
              .catch(() => {});
          }
        };
      } catch {
        syncChannel = null;
      }
    }

    onlineHandler = () => {
      retryAttempt = 0;
      flushPendingEvents(studentId, {
        ...activeManagerOptions,
        isOnline: true,
        probeHealth: true,
      });
    };
    offlineHandler = () => {
      clearRetryTimer();
      getSyncStatus(studentId)
        .then((st) =>
          setStudentStatus(studentId, { ...st, state: 'offline', isSyncing: false })
        )
        .catch(() =>
          setStudentStatus(studentId, { state: 'offline', isSyncing: false })
        );
    };
    window.addEventListener('online', onlineHandler);
    window.addEventListener('offline', offlineHandler);
  }

  if (typeof document !== 'undefined') {
    visibilityHandler = () => {
      if (document.visibilityState === 'visible') {
        retryAttempt = 0;
        flushPendingEvents(studentId, {
          ...activeManagerOptions,
          probeHealth: true,
        });
      }
    };
    document.addEventListener('visibilitychange', visibilityHandler);
  }

  // Periodic recovery poll ONLY when pending events exist (avoids idle traffic)
  const pollIntervalMs = options.pollIntervalMs ?? DEFAULT_POLL_INTERVAL_MS;
  if (pollIntervalMs > 0) {
    pollTimer = setInterval(async () => {
      if (activeManagerStudentId !== studentId) return;
      if (inFlightByStudent.has(studentId)) return;
      const tokens = getAuthTokens();
      if (!tokens?.accessToken) return;
      const pending = await getPendingSyncEvents(studentId).catch(() => []);
      if (pending.length > 0) {
        flushPendingEvents(studentId, {
          ...activeManagerOptions,
          probeHealth: true,
        });
      }
    }, pollIntervalMs);
  }

  // Startup auto-flush of any leftover pending events from previous offline sessions
  if (options.flushOnStart !== false) {
    Promise.resolve().then(() => {
      if (activeManagerStudentId === studentId) {
        flushPendingEvents(studentId, {
          ...activeManagerOptions,
          probeHealth: options.probeHealthOnStart ?? false,
        });
      }
    });
  }

  return { started: true, studentId };
}

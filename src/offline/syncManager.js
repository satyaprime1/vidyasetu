import {
  isSyntheticStudentId,
  getPendingSyncEvents,
  getSyncOutboxEvents,
  deleteSyncEvents,
  updateSyncEventStatus,
} from './db';
import { getAuthTokens, syncOfflineEvents } from '../services/api';

const DEFAULT_BASE_DELAY_MS = 1000;
const DEFAULT_MAX_DELAY_MS = 16000;
const DEFAULT_MAX_RETRIES = 3;

const statusByStudent = new Map();
const inFlightByStudent = new Map();
const listeners = new Set();

let activeManagerStudentId = null;
let retryTimer = null;
let retryAttempt = 0;
let onlineHandler = null;
let offlineHandler = null;

function buildDefaultStatus(studentId) {
  return {
    studentId,
    state: 'idle', // 'idle' | 'syncing' | 'offline' | 'auth_required' | 'error' | 'conflict'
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
  const pendingCount = allEvents.filter((e) => e.status === 'pending').length;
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

export async function flushPendingEvents(studentId, options = {}) {
  if (!studentId || typeof studentId !== 'string') {
    return { ok: false, reason: 'invalid_student_id' };
  }
  if (isSyntheticStudentId(studentId)) {
    return { ok: false, skipped: true, reason: 'synthetic_isolated' };
  }

  // Concurrency guard: share existing in-flight flush for this student
  if (inFlightByStudent.has(studentId)) {
    return inFlightByStudent.get(studentId);
  }

  const runFlush = (async () => {
    clearRetryTimer();

    const tokens = getAuthTokens();
    if (!tokens?.accessToken) {
      setStudentStatus(studentId, {
        state: 'auth_required',
        isSyncing: false,
        lastError: 'Authentication required to synchronize.',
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
      setStudentStatus(studentId, {
        state: 'offline',
        isSyncing: false,
        lastError: null,
      });
      return { ok: false, reason: 'offline' };
    }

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
      const maxRetries = options.maxRetries ?? DEFAULT_MAX_RETRIES;

      setStudentStatus(studentId, {
        state: authFailed ? 'auth_required' : 'error',
        isSyncing: false,
        lastError: res.error || 'Sync failed.',
      });

      if (
        transient &&
        !authFailed &&
        options.enableRetry !== false &&
        retryAttempt < maxRetries &&
        activeManagerStudentId === studentId
      ) {
        const baseDelay = options.baseDelayMs ?? DEFAULT_BASE_DELAY_MS;
        const maxDelay = options.maxDelayMs ?? DEFAULT_MAX_DELAY_MS;
        const delay = Math.min(maxDelay, baseDelay * 2 ** retryAttempt);
        retryAttempt += 1;
        retryTimer = setTimeout(() => {
          flushPendingEvents(studentId, options);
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
    const rejected = Array.isArray(data.rejected_events)
      ? data.rejected_events
      : [];
    const conflicts = Array.isArray(data.conflicts) ? data.conflicts : [];

    // Delete ONLY events explicitly confirmed as applied or acknowledged duplicates
    const confirmedToDelete = Array.from(new Set([...applied, ...skippedDuplicates]));
    if (confirmedToDelete.length > 0) {
      await deleteSyncEvents(studentId, confirmedToDelete);
    }

    // Preserve rejected & conflicting events in outbox with non-pending status
    for (const rej of rejected) {
      if (rej?.event_id && sentIds.has(rej.event_id)) {
        await updateSyncEventStatus(studentId, rej.event_id, 'rejected', {
          rejection_reason: rej.reason || 'Rejected by server',
        });
      }
    }

    for (const conf of conflicts) {
      if (conf?.event_id && sentIds.has(conf.event_id)) {
        await updateSyncEventStatus(studentId, conf.event_id, 'conflict', {
          conflict_reason: conf.reason || 'Conflict detected',
          resolution: conf.resolution || 'preserved_server_state',
        });
      }
    }

    const updatedStatus = await getSyncStatus(studentId);
    setStudentStatus(studentId, {
      ...updatedStatus,
      state: conflicts.length > 0 || updatedStatus.conflictCount > 0 ? 'conflict' : 'idle',
      isSyncing: false,
      lastSyncAt: new Date().toISOString(),
      lastError: null,
    });

    return {
      ok: true,
      applied,
      skippedDuplicates,
      rejected,
      conflicts,
    };
  })();

  inFlightByStudent.set(studentId, runFlush);
  try {
    return await runFlush;
  } finally {
    inFlightByStudent.delete(studentId);
  }
}

export function stopSyncManager() {
  clearRetryTimer();
  retryAttempt = 0;
  activeManagerStudentId = null;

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
}

export function startSyncManager(studentId, options = {}) {
  stopSyncManager();

  if (!studentId || isSyntheticStudentId(studentId)) {
    return { started: false, reason: 'invalid_or_synthetic_student' };
  }

  activeManagerStudentId = studentId;

  if (typeof window !== 'undefined') {
    onlineHandler = () => {
      flushPendingEvents(studentId, { ...options, isOnline: true });
    };
    offlineHandler = () => {
      clearRetryTimer();
      setStudentStatus(studentId, { state: 'offline', isSyncing: false });
    };
    window.addEventListener('online', onlineHandler);
    window.addEventListener('offline', offlineHandler);
  }

  return { started: true, studentId };
}

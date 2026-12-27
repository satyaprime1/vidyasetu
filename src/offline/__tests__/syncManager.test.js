import 'fake-indexeddb/auto';
import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import {
  DB_NAME,
  closeDatabase,
  addSyncEvent,
  getPendingSyncEvents,
  getSyncOutboxEvents,
} from '../db';
import {
  flushPendingEvents,
  startSyncManager,
  stopSyncManager,
  getSyncStatus,
} from '../syncManager';
import { setAuthTokens, clearAuthTokens } from '../../services/api';

function deleteTestDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
    req.onblocked = () => resolve();
  });
}

describe('Phase 2B Offline Sync Manager (src/offline/syncManager.js)', () => {
  beforeEach(async () => {
    stopSyncManager();
    clearAuthTokens();
    closeDatabase();
    await deleteTestDb();
    vi.restoreAllMocks();
    vi.useRealTimers();
  });

  afterEach(async () => {
    stopSyncManager();
    clearAuthTokens();
    closeDatabase();
    await deleteTestDb();
  });

  it('1. flushes pending events successfully and clears confirmed events', async () => {
    setAuthTokens({ accessToken: 'acc_1', refreshToken: 'ref_1' });
    await addSyncEvent('stu_101', {
      event_id: 'evt_1',
      event_type: 'lesson_progress',
      entity_type: 'learning_progress',
      entity_id: '1',
      payload: { completion_percent: 100 },
    });

    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'success',
        applied_event_ids: ['evt_1'],
        skipped_duplicate_ids: [],
        rejected_events: [],
        conflicts: [],
      }),
    });

    const res = await flushPendingEvents('stu_101', { isOnline: true });
    expect(res.ok).toBe(true);
    expect(res.applied).toEqual(['evt_1']);
    expect(await getPendingSyncEvents('stu_101')).toEqual([]);
  });

  it('2. deletes events acknowledged in skipped_duplicate_ids', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', {
      event_id: 'evt_dup',
      event_type: 'quiz_submitted',
    });

    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'success',
        applied_event_ids: [],
        skipped_duplicate_ids: ['evt_dup'],
        rejected_events: [],
        conflicts: [],
      }),
    });

    const res = await flushPendingEvents('stu_101', { isOnline: true });
    expect(res.ok).toBe(true);
    expect(res.skippedDuplicates).toEqual(['evt_dup']);
    expect(await getPendingSyncEvents('stu_101')).toEqual([]);
  });

  it('3 & 4. preserves rejected and conflicting events without retrying them as pending', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', { event_id: 'evt_rej', event_type: 'bad' });
    await addSyncEvent('stu_101', { event_id: 'evt_conf', event_type: 'lesson_progress' });

    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'partial',
        applied_event_ids: [],
        skipped_duplicate_ids: [],
        rejected_events: [{ event_id: 'evt_rej', reason: 'Invalid payload' }],
        conflicts: [{ event_id: 'evt_conf', reason: 'Newer timestamp on server' }],
      }),
    });

    const res = await flushPendingEvents('stu_101', { isOnline: true });
    expect(res.ok).toBe(true);
    expect(await getPendingSyncEvents('stu_101')).toEqual([]);

    const outbox = await getSyncOutboxEvents('stu_101');
    expect(outbox).toHaveLength(2);
    expect(outbox.find((e) => e.event_id === 'evt_rej').status).toBe('rejected');
    expect(outbox.find((e) => e.event_id === 'evt_conf').status).toBe('conflict');

    const status = await getSyncStatus('stu_101');
    expect(status.conflictCount).toBe(1);
    expect(status.rejectedCount).toBe(1);
  });

  it('5. handles partial responses and preserves unknown-outcome events as pending', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', { event_id: 'evt_ok', event_type: 'lesson_progress' });
    await addSyncEvent('stu_101', { event_id: 'evt_unknown', event_type: 'lesson_progress' });

    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'partial',
        applied_event_ids: ['evt_ok'],
        skipped_duplicate_ids: [],
      }),
    });

    await flushPendingEvents('stu_101', { isOnline: true });
    const pending = await getPendingSyncEvents('stu_101');
    expect(pending.map((e) => e.event_id)).toEqual(['evt_unknown']);
  });

  it('6. does not call API or delete events when offline', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', { event_id: 'evt_off', event_type: 'lesson_progress' });
    globalThis.fetch = vi.fn();

    const res = await flushPendingEvents('stu_101', { isOnline: false });
    expect(res.ok).toBe(false);
    expect(res.reason).toBe('offline');
    expect(globalThis.fetch).not.toHaveBeenCalled();
    expect(await getPendingSyncEvents('stu_101')).toHaveLength(1);
  });

  it('7 & 9. retries 5xx server failure with exponential backoff and stable event IDs', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', { event_id: 'evt_retry_1', event_type: 'lesson_progress' });

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: false,
        status: 503,
        json: async () => ({ message: 'Service unavailable' }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          status: 'success',
          applied_event_ids: ['evt_retry_1'],
          skipped_duplicate_ids: [],
        }),
      });
    globalThis.fetch = fetchMock;

    startSyncManager('stu_101', { baseDelayMs: 25, maxRetries: 2 });
    const first = await flushPendingEvents('stu_101', {
      isOnline: true,
      baseDelayMs: 25,
      maxRetries: 2,
    });
    expect(first.ok).toBe(false);
    expect(first.transient).toBe(true);
    expect(await getPendingSyncEvents('stu_101')).toHaveLength(1);

    await vi.waitFor(
      async () => {
        expect(fetchMock).toHaveBeenCalledTimes(2);
        expect(await getPendingSyncEvents('stu_101')).toEqual([]);
      },
      { timeout: 1000 }
    );

    const firstBody = JSON.parse(fetchMock.mock.calls[0][1].body);
    const secondBody = JSON.parse(fetchMock.mock.calls[1][1].body);
    expect(firstBody.events[0].event_id).toBe('evt_retry_1');
    expect(secondBody.events[0].event_id).toBe('evt_retry_1');
  });

  it('8. does not retry permanent 400 client errors', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', { event_id: 'evt_400', event_type: 'lesson_progress' });

    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: false,
      status: 400,
      json: async () => ({ message: 'Bad request' }),
    });
    globalThis.fetch = fetchMock;

    startSyncManager('stu_101', { baseDelayMs: 20, maxRetries: 2 });
    const res = await flushPendingEvents('stu_101', {
      isOnline: true,
      baseDelayMs: 20,
      maxRetries: 2,
    });
    expect(res.ok).toBe(false);
    expect(res.transient).toBe(false);

    await new Promise((r) => setTimeout(r, 60));
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it('10. prevents concurrent overlapping flushes for the same student', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    await addSyncEvent('stu_101', { event_id: 'evt_conc', event_type: 'lesson_progress' });

    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'success',
        applied_event_ids: ['evt_conc'],
        skipped_duplicate_ids: [],
      }),
    });
    globalThis.fetch = fetchMock;

    const [r1, r2] = await Promise.all([
      flushPendingEvents('stu_101', { isOnline: true }),
      flushPendingEvents('stu_101', { isOnline: true }),
    ]);

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(r1.ok).toBe(true);
    expect(r2.ok).toBe(true);
  });

  it('11 & 18. triggers sync on online event and cleans up listeners without duplicates', async () => {
    const origWindow = globalThis.window;
    if (!globalThis.window) {
      globalThis.window = new EventTarget();
    }
    try {
      setAuthTokens({ accessToken: 'acc_1' });
      await addSyncEvent('stu_101', { event_id: 'evt_online', event_type: 'lesson_progress' });

      const addSpy = vi.spyOn(window, 'addEventListener');
      const removeSpy = vi.spyOn(window, 'removeEventListener');

      globalThis.fetch = vi.fn().mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({
          status: 'success',
          applied_event_ids: ['evt_online'],
          skipped_duplicate_ids: [],
        }),
      });

      startSyncManager('stu_101');
      startSyncManager('stu_101'); // calling twice must remove previous listeners first
      expect(removeSpy).toHaveBeenCalledWith('online', expect.any(Function));
      expect(addSpy).toHaveBeenCalledWith('online', expect.any(Function));

      window.dispatchEvent(new Event('online'));
      await vi.waitFor(async () => {
        expect(await getPendingSyncEvents('stu_101')).toEqual([]);
      });

      stopSyncManager();
      expect(removeSpy).toHaveBeenCalledWith('offline', expect.any(Function));
    } finally {
      globalThis.window = origWindow;
    }
  });

  it('12 & 13. handles missing auth and empty outbox cleanly', async () => {
    await addSyncEvent('stu_101', { event_id: 'evt_noauth', event_type: 'lesson_progress' });
    const noAuth = await flushPendingEvents('stu_101', { isOnline: true });
    expect(noAuth.ok).toBe(false);
    expect(noAuth.reason).toBe('unauthenticated');

    setAuthTokens({ accessToken: 'acc_1' });
    const empty = await flushPendingEvents('stu_202', { isOnline: true });
    expect(empty.ok).toBe(true);
    expect(empty.applied).toEqual([]);
  });

  it('14 & 15. isolates synthetic students and prevents cross-student event syncing', async () => {
    setAuthTokens({ accessToken: 'acc_1' });
    globalThis.fetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'success',
        applied_event_ids: ['evt_a'],
        skipped_duplicate_ids: [],
      }),
    });

    const synRes = await flushPendingEvents('stu_syn_001', { isOnline: true });
    expect(synRes.skipped).toBe(true);
    expect(synRes.reason).toBe('synthetic_isolated');

    await addSyncEvent('stu_A', { event_id: 'evt_a', event_type: 'lesson_progress' });
    await addSyncEvent('stu_B', { event_id: 'evt_b', event_type: 'lesson_progress' });

    await flushPendingEvents('stu_A', { isOnline: true });
    const bodySent = JSON.parse(globalThis.fetch.mock.calls[0][1].body);
    expect(bodySent.student_id).toBe('stu_A');
    expect(bodySent.events.map((e) => e.event_id)).toEqual(['evt_a']);
    expect(await getPendingSyncEvents('stu_B')).toHaveLength(1);
  });
});

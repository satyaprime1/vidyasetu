import 'fake-indexeddb/auto';
import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import {
  DB_NAME,
  DB_VERSION,
  STORES,
  openDatabase,
  closeDatabase,
  isSyntheticStudentId,
  saveDownloadedLesson,
  getDownloadedLesson,
  getDownloadedLessons,
  saveLessonProgress,
  getLessonProgress,
  getStudentProgress,
  saveQuizAttempt,
  getQuizAttempts,
  saveStudentSettings,
  getStudentSettings,
  acknowledgeAchievement,
  getAcknowledgedAchievements,
  addSyncEvent,
  getPendingSyncEvents,
  deleteSyncEvents,
} from '../db';

function deleteTestDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
    req.onblocked = () => resolve();
  });
}

describe('IndexedDB Local Storage (src/offline/db.js)', () => {
  beforeEach(async () => {
    closeDatabase();
    await deleteTestDb();
  });

  afterEach(async () => {
    closeDatabase();
    await deleteTestDb();
  });

  it('initializes versioned database with all 6 required object stores and indexes', async () => {
    const db = await openDatabase();
    expect(db.name).toBe(DB_NAME);
    expect(db.version).toBe(DB_VERSION);

    Object.values(STORES).forEach((storeName) => {
      expect(db.objectStoreNames.contains(storeName)).toBe(true);
    });

    const tx = db.transaction(STORES.SYNC_OUTBOX, 'readonly');
    const outbox = tx.objectStore(STORES.SYNC_OUTBOX);
    expect(outbox.indexNames.contains('by_student')).toBe(true);
    expect(outbox.indexNames.contains('by_student_status')).toBe(true);
    expect(outbox.indexNames.contains('by_timestamp')).toBe(true);
  });

  it('handles empty database reads gracefully', async () => {
    expect(await getDownloadedLessons('stu_101')).toEqual([]);
    expect(await getDownloadedLesson('stu_101', 'math-1')).toBeNull();
    expect(await getStudentProgress('stu_101')).toEqual([]);
    expect(await getLessonProgress('stu_101', 'math-1')).toBeNull();
    expect(await getQuizAttempts('stu_101')).toEqual([]);
    expect(await getStudentSettings('stu_101')).toBeNull();
    expect(await getAcknowledgedAchievements('stu_101')).toEqual([]);
    expect(await getPendingSyncEvents('stu_101')).toEqual([]);
  });

  it('isolates downloaded lessons, progress, quizzes, settings, and achievements per student', async () => {
    await saveDownloadedLesson('stu_101', {
      id: 'sci-1',
      subject: 'Science',
      title: 'Force & Pressure',
    });
    await saveDownloadedLesson('stu_202', {
      id: 'math-1',
      subject: 'Mathematics',
      title: 'Linear Equations',
    });

    expect(await getDownloadedLessons('stu_101')).toHaveLength(1);
    expect((await getDownloadedLesson('stu_101', 'sci-1')).title).toBe('Force & Pressure');
    expect(await getDownloadedLesson('stu_101', 'math-1')).toBeNull();
    expect(await getDownloadedLessons('stu_202')).toHaveLength(1);

    await saveLessonProgress('stu_101', { lesson_id: 'sci-1', completion_percent: 60 });
    await saveLessonProgress('stu_202', { lesson_id: 'sci-1', completion_percent: 100 });
    expect((await getLessonProgress('stu_101', 'sci-1')).status).toBe('in_progress');
    expect((await getLessonProgress('stu_202', 'sci-1')).status).toBe('completed');
    expect(await getStudentProgress('stu_101')).toHaveLength(1);

    await saveQuizAttempt('stu_101', { quiz_id: 'q-1', score: 3, total_questions: 3 });
    await saveQuizAttempt('stu_202', { quiz_id: 'q-1', score: 1, total_questions: 3 });
    expect(await getQuizAttempts('stu_101', 'q-1')).toHaveLength(1);
    expect((await getQuizAttempts('stu_101'))[0].score).toBe(3);

    await saveStudentSettings('stu_101', { language: 'te', dailyGoalMinutes: 60 });
    expect((await getStudentSettings('stu_101')).language).toBe('te');
    expect(await getStudentSettings('stu_202')).toBeNull();

    await acknowledgeAchievement('stu_101', 'daily-challenge');
    expect(await getAcknowledgedAchievements('stu_101')).toHaveLength(1);
    expect(await getAcknowledgedAchievements('stu_202')).toHaveLength(0);
  });

  it('rejects duplicate sync event IDs and deletes only the specified student events', async () => {
    await addSyncEvent('stu_101', {
      event_id: 'evt_001',
      event_type: 'quiz_submitted',
      payload: { score: 3 },
    });
    await addSyncEvent('stu_101', {
      event_id: 'evt_002',
      event_type: 'lesson_progress',
      payload: { completion_percent: 100 },
    });
    await addSyncEvent('stu_202', {
      event_id: 'evt_003',
      event_type: 'lesson_progress',
      payload: { completion_percent: 50 },
    });

    await expect(
      addSyncEvent('stu_101', {
        event_id: 'evt_001',
        event_type: 'quiz_submitted',
      })
    ).rejects.toThrow();

    expect(await getPendingSyncEvents('stu_101')).toHaveLength(2);

    // Cross-student delete attempt for evt_003 should not delete stu_202's event
    const deleted = await deleteSyncEvents('stu_101', ['evt_001', 'evt_003']);
    expect(deleted).toBe(1);
    expect(await getPendingSyncEvents('stu_101')).toHaveLength(1);
    expect(await getPendingSyncEvents('stu_202')).toHaveLength(1);
  });

  it('enforces strict synthetic-data isolation on all reads and writes', async () => {
    expect(isSyntheticStudentId('stu_syn_001')).toBe(true);
    expect(isSyntheticStudentId('syn-zero')).toBe(true);
    expect(isSyntheticStudentId('stu_101')).toBe(false);

    await expect(
      saveDownloadedLesson('stu_syn_001', { id: 'l1', title: 'Test' })
    ).rejects.toThrow(/isolated/i);
    await expect(getStudentProgress('syn-master')).rejects.toThrow(/isolated/i);
    await expect(
      addSyncEvent('stu_syn_002', { event_id: 'e1', event_type: 'test' })
    ).rejects.toThrow(/isolated/i);
    await expect(
      saveDownloadedLesson('stu_101', { id: 'l1', title: 'Fake', isSynthetic: true })
    ).rejects.toThrow(/synthetic/i);
  });

  it('rejects invalid records and missing required fields without silent success', async () => {
    await expect(saveDownloadedLesson('', { id: 'l1' })).rejects.toThrow();
    await expect(saveDownloadedLesson('stu_101', null)).rejects.toThrow();
    await expect(
      saveLessonProgress('stu_101', { lesson_id: 'l1', completion_percent: 150 })
    ).rejects.toThrow();
    await expect(saveQuizAttempt('stu_101', {})).rejects.toThrow();
    await expect(acknowledgeAchievement('stu_101', '')).rejects.toThrow();
  });

  it('handles database upgrade safely and preserves existing records', async () => {
    const db1 = await openDatabase({ version: 1 });
    expect(db1.version).toBe(1);
    await saveDownloadedLesson('stu_101', {
      id: 'sci-1',
      subject: 'Science',
      title: 'Force & Pressure',
    });
    closeDatabase();

    const db2 = await openDatabase({ version: 2 });
    expect(db2.version).toBe(2);
    expect(db2.objectStoreNames.contains(STORES.DOWNLOADED_LESSONS)).toBe(true);
    const preserved = await getDownloadedLesson('stu_101', 'sci-1');
    expect(preserved?.title).toBe('Force & Pressure');
  });

  it('throws a meaningful error when IndexedDB is unavailable', async () => {
    const orig = globalThis.indexedDB;
    Object.defineProperty(globalThis, 'indexedDB', {
      value: undefined,
      configurable: true,
    });
    try {
      await expect(openDatabase()).rejects.toThrow(/not available/i);
    } finally {
      Object.defineProperty(globalThis, 'indexedDB', {
        value: orig,
        configurable: true,
      });
    }
  });

  it('rejects meaningfully when database upgrade is blocked', async () => {
    const orig = globalThis.indexedDB;
    const mockOpen = () => {
      const req = {};
      setTimeout(() => {
        if (typeof req.onblocked === 'function') req.onblocked(new Event('blocked'));
      }, 0);
      return req;
    };
    Object.defineProperty(globalThis, 'indexedDB', {
      value: { open: mockOpen },
      configurable: true,
    });
    try {
      await expect(openDatabase()).rejects.toThrow(/blocked/i);
    } finally {
      Object.defineProperty(globalThis, 'indexedDB', {
        value: orig,
        configurable: true,
      });
    }
  });
});

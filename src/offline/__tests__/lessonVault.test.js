import 'fake-indexeddb/auto';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import {
  DB_NAME,
  closeDatabase,
  getDownloadedLesson,
  getLessonProgress,
  getQuizAttempts,
  saveLessonProgress,
  saveQuizAttempt,
} from '../db';
import {
  downloadLessonForOffline,
  listDownloadedLessons,
  loadLessonForViewing,
  removeDownloadedLesson,
} from '../lessonVault';

function deleteTestDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
    req.onblocked = () => resolve();
  });
}

const SAMPLE_BACKEND_LESSON = {
  id: 'math_ch2',
  lesson_code: 'MATH-8-02',
  subject: 'Mathematics',
  subjectTe: 'గణితం',
  grade: 'Class 8',
  title: 'Linear Equations in One Variable',
  titleTe: 'ఒక చరరాశిలో రేఖీయ సమీకరణాలు',
  summaryEn: 'Learn to solve linear equations step by step.',
  summaryTe: 'రేఖీయ సమీకరణాలను దశలవారీగా సాధించండి.',
  translationGroupId: 'grp_math_02',
  contentNotice: 'Bilingual edition verified for Class 8.',
  sections: [
    {
      id: 's1',
      title: 'Balancing Equations',
      titleTe: 'సమీకరణాలను సమతుల్యం చేయడం',
      contentEn: 'Keep both sides equal.',
      contentTe: 'రెండు వైపులా సమానంగా ఉంచండి.',
    },
  ],
};

describe('lessonVault (Milestone 5)', () => {
  beforeEach(async () => {
    closeDatabase();
    await deleteTestDb();
  });

  it('downloads and persists a valid bilingual lesson with metadata', async () => {
    const fetchLesson = vi
      .fn()
      .mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON });

    const res = await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson,
      isOnline: true,
    });

    expect(res.ok).toBe(true);
    expect(res.alreadyDownloaded).toBe(false);
    expect(res.lesson.id).toBe('math_ch2');
    expect(res.lesson.student_id).toBe('stu_101');
    expect(res.lesson.grade).toBe('Class 8');
    expect(res.lesson.language).toBe('bilingual');
    expect(res.lesson.translationGroupId).toBe('grp_math_02');
    expect(res.lesson.contentNotice).toBe('Bilingual edition verified for Class 8.');
    expect(res.lesson.downloaded_at).toBeTruthy();

    const stored = await getDownloadedLesson('stu_101', 'math_ch2');
    expect(stored?.titleTe).toBe('ఒక చరరాశిలో రేఖీయ సమీకరణాలు');
  });

  it('prevents duplicate downloads without re-fetching', async () => {
    const fetchLesson = vi
      .fn()
      .mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON });

    await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson,
      isOnline: true,
    });
    const second = await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson,
      isOnline: true,
    });

    expect(second.ok).toBe(true);
    expect(second.alreadyDownloaded).toBe(true);
    expect(fetchLesson).toHaveBeenCalledTimes(1);
  });

  it('opens a downloaded lesson offline from IndexedDB without network calls', async () => {
    await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON }),
      isOnline: true,
    });

    const offlineFetch = vi.fn();
    const viewRes = await loadLessonForViewing('stu_101', 'math_ch2', {
      fetchLesson: offlineFetch,
      isOnline: false,
    });

    expect(viewRes.ok).toBe(true);
    expect(viewRes.source).toBe('indexeddb');
    expect(viewRes.isOfflineCopy).toBe(true);
    expect(viewRes.lesson.titleTe).toBe('ఒక చరరాశిలో రేఖీయ సమీకరణాలు');
    expect(offlineFetch).not.toHaveBeenCalled();
  });

  it('refreshes an already downloaded lesson when opened online', async () => {
    await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON }),
      isOnline: true,
    });

    const updatedPayload = {
      ...SAMPLE_BACKEND_LESSON,
      summaryEn: 'Updated online summary.',
      version: 2,
    };

    const viewRes = await loadLessonForViewing('stu_101', 'math_ch2', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: updatedPayload }),
      isOnline: true,
    });

    expect(viewRes.ok).toBe(true);
    expect(viewRes.source).toBe('network');
    const cached = await getDownloadedLesson('stu_101', 'math_ch2');
    expect(cached?.summaryEn).toBe('Updated online summary.');
  });

  it('isolates downloaded lessons per student and blocks synthetic IDs', async () => {
    await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON }),
      isOnline: true,
    });

    expect(await listDownloadedLessons('stu_101')).toHaveLength(1);
    expect(await listDownloadedLessons('stu_202')).toEqual([]);

    const synRes = await downloadLessonForOffline('stu_syn_001', 'math_ch2', {
      fetchLesson: vi.fn(),
      isOnline: true,
    });
    expect(synRes.ok).toBe(false);
    expect(synRes.error_code).toBe('synthetic_isolated');
    expect(await listDownloadedLessons('stu_syn_001')).toEqual([]);
  });

  it('removes a downloaded lesson while preserving progress and quiz attempts', async () => {
    await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON }),
      isOnline: true,
    });
    await saveLessonProgress('stu_101', {
      lesson_id: 'math_ch2',
      completion_percent: 67,
      status: 'in_progress',
    });
    await saveQuizAttempt('stu_101', {
      quiz_id: 'quiz_math_02',
      score: 4,
      total_questions: 5,
      percentage: 80,
    });

    const removed = await removeDownloadedLesson('stu_101', 'math_ch2');
    expect(removed).toBe(true);
    expect(await getDownloadedLesson('stu_101', 'math_ch2')).toBeNull();

    const progress = await getLessonProgress('stu_101', 'math_ch2');
    const attempts = await getQuizAttempts('stu_101');
    expect(progress?.completion_percent).toBe(67);
    expect(attempts).toHaveLength(1);
  });

  it('returns clear error when offline and lesson is not downloaded locally', async () => {
    const viewRes = await loadLessonForViewing('stu_101', 'missing_id', {
      fetchLesson: vi.fn(),
      isOnline: false,
    });
    expect(viewRes.ok).toBe(false);
    expect(viewRes.source).toBe('none');
  });

  it('never fabricates a download when backend fails or is offline', async () => {
    const failRes = await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson: vi.fn().mockResolvedValue({
        ok: false,
        status: 0,
        error: 'Network error',
        error_code: 'network_error',
      }),
      isOnline: true,
    });
    expect(failRes.ok).toBe(false);
    expect(await getDownloadedLesson('stu_101', 'math_ch2')).toBeNull();

    const offlineRes = await downloadLessonForOffline('stu_101', 'math_ch2', {
      fetchLesson: vi.fn(),
      isOnline: false,
    });
    expect(offlineRes.ok).toBe(false);
    expect(offlineRes.error_code).toBe('offline');
  });

  it('handles storage quota errors gracefully', async () => {
    const origPut = IDBObjectStore.prototype.put;
    IDBObjectStore.prototype.put = function () {
      const err = new Error('Quota exceeded');
      err.name = 'QuotaExceededError';
      throw err;
    };

    try {
      const res = await downloadLessonForOffline('stu_101', 'math_ch2', {
        fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: SAMPLE_BACKEND_LESSON }),
        isOnline: true,
      });
      expect(res.ok).toBe(false);
      expect(res.quotaExceeded).toBe(true);
      expect(res.error_code).toBe('quota_exceeded');
    } finally {
      IDBObjectStore.prototype.put = origPut;
    }
  });
});

import 'fake-indexeddb/auto';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { getLocalizedQuizText } from '../../pages/PracticeQuizzesPage';
import {
  DB_NAME,
  closeDatabase,
  getDownloadedLesson,
  getStudentSettings,
} from '../db';
import { downloadLessonForOffline } from '../lessonVault';
import {
  hydrateStudentState,
  persistAchievement,
  persistLessonUpdate,
  persistQuizSubmission,
  persistSettings,
} from '../persistenceBridge';

function deleteTestDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
    req.onblocked = () => resolve();
  });
}

function makeLesson(id) {
  return {
    id,
    subject: 'Mathematics',
    title: `Lesson ${id}`,
    titleTe: `పాఠం ${id}`,
    summaryEn: 'Summary',
    summaryTe: 'సారాంశం',
    sections: [
      {
        id: 's1',
        title: 'Part 1',
        titleTe: 'భాగం 1',
        contentEn: 'Content 1',
        contentTe: 'విషయం 1',
        completed: false,
      },
    ],
  };
}

describe('Audit Fixes: Shared-promise AbortSignal, Telugu Quiz Fallback & XP Persistence', () => {
  beforeEach(async () => {
    closeDatabase();
    await deleteTestDb();
  });

  it('caller 1 aborting does not cancel caller 2 on shared in-flight download', async () => {
    let resolveFetch;
    let capturedSignal;
    const fetchLesson = vi.fn(
      (_id, { signal }) =>
        new Promise((resolve) => {
          capturedSignal = signal;
          resolveFetch = resolve;
        })
    );

    const c1 = new AbortController();
    const c2 = new AbortController();

    const p1 = downloadLessonForOffline('stu_A', 'l1', {
      fetchLesson,
      isOnline: true,
      signal: c1.signal,
    });
    const p2 = downloadLessonForOffline('stu_A', 'l1', {
      fetchLesson,
      isOnline: true,
      signal: c2.signal,
    });

    await vi.waitFor(() => {
      expect(fetchLesson).toHaveBeenCalledTimes(1);
    });

    // Caller 1 aborts while caller 2 remains interested
    c1.abort();
    const r1 = await p1;
    expect(r1.ok).toBe(false);
    expect(r1.aborted).toBe(true);
    expect(capturedSignal.aborted).toBe(false);

    // Underlying fetch completes -> caller 2 succeeds
    resolveFetch({ ok: true, data: makeLesson('l1') });
    const r2 = await p2;
    expect(r2.ok).toBe(true);
    expect(r2.lesson.id).toBe('l1');
    expect(await getDownloadedLesson('stu_A', 'l1')).not.toBeNull();
  });

  it('aborts underlying fetch only when all callers abort, and later request succeeds', async () => {
    let capturedSignal;
    const fetchLesson = vi.fn(
      (id, { signal }) =>
        new Promise((resolve, reject) => {
          capturedSignal = signal;
          signal.addEventListener('abort', () => {
            const err = new Error('Aborted');
            err.name = 'AbortError';
            reject(err);
          });
          if (id === 'l2') {
            resolve({ ok: true, data: makeLesson('l2') });
          }
        })
    );

    const c1 = new AbortController();
    const c2 = new AbortController();

    const p1 = downloadLessonForOffline('stu_A', 'l1', {
      fetchLesson,
      isOnline: true,
      signal: c1.signal,
    });
    const p2 = downloadLessonForOffline('stu_A', 'l1', {
      fetchLesson,
      isOnline: true,
      signal: c2.signal,
    });

    await vi.waitFor(() => {
      expect(fetchLesson).toHaveBeenCalledTimes(1);
      expect(capturedSignal).toBeDefined();
    });
    c1.abort();
    c2.abort();

    const [r1, r2] = await Promise.all([p1, p2]);
    expect(r1.aborted).toBe(true);
    expect(r2.aborted).toBe(true);
    expect(capturedSignal.aborted).toBe(true);

    // Later request after cleanup works cleanly
    const r3 = await downloadLessonForOffline('stu_A', 'l1', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: makeLesson('l1') }),
      isOnline: true,
    });
    expect(r3.ok).toBe(true);
  });

  it('cleans up in-flight state on fetch failure and isolates different students', async () => {
    const failingFetch = vi
      .fn()
      .mockResolvedValue({ ok: false, status: 500, error: 'Server error' });

    const failRes = await downloadLessonForOffline('stu_A', 'l_err', {
      fetchLesson: failingFetch,
      isOnline: true,
    });
    expect(failRes.ok).toBe(false);

    // Subsequent retry works
    const okRes = await downloadLessonForOffline('stu_A', 'l_err', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: makeLesson('l_err') }),
      isOnline: true,
    });
    expect(okRes.ok).toBe(true);

    // Different student requesting same lesson ID runs independently
    const stuBRes = await downloadLessonForOffline('stu_B', 'l_err', {
      fetchLesson: vi.fn().mockResolvedValue({ ok: true, data: makeLesson('l_err') }),
      isOnline: true,
    });
    expect(stuBRes.ok).toBe(true);
    expect(stuBRes.alreadyDownloaded).toBe(false);
  });

  it('getLocalizedQuizText falls back to English when Telugu is missing or empty', () => {
    expect(getLocalizedQuizText('te', 'English Q', 'తెలుగు ప్రశ్న')).toBe(
      'తెలుగు ప్రశ్న'
    );
    expect(getLocalizedQuizText('te', 'English Q', '')).toBe('English Q');
    expect(getLocalizedQuizText('te', 'English Q', '   ')).toBe('English Q');
    expect(getLocalizedQuizText('te', 'English Q', undefined)).toBe('English Q');
    expect(getLocalizedQuizText('en', 'English Q', 'తెలుగు ప్రశ్న')).toBe(
      'English Q'
    );
  });

  it('persistSettings merges XP without clobbering profile and hydrates across refresh', async () => {
    await persistSettings('stu_A', {
      name: 'Ravi Kumar',
      school: 'ZPHS',
      language: 'te',
      dailyGoalMinutes: 45,
      xp: 0,
    });

    // Simulate lesson completion (+20 XP) and quiz completion (+30 XP)
    const completedLesson = {
      ...makeLesson('l1'),
      progress: 100,
      status: 'completed',
      sections: [{ ...makeLesson('l1').sections[0], completed: true }],
    };
    await persistLessonUpdate('stu_A', completedLesson, 'lesson_completed');
    await persistAchievement('stu_A', 'lesson-l1', { title: 'Lesson Completed' });
    await persistSettings('stu_A', { xp: 20, todayBonusMinutes: 5 });

    await persistQuizSubmission('stu_A', {
      quiz_id: 'q1',
      score: 4,
      total_questions: 5,
      percentage: 80,
    });
    await persistAchievement('stu_A', 'quiz-q1', { title: 'Quiz Completed' });
    await persistSettings('stu_A', { xp: 50, todayBonusMinutes: 13 });

    const rawSettings = await getStudentSettings('stu_A');
    expect(rawSettings.name).toBe('Ravi Kumar');
    expect(rawSettings.xp).toBe(50);

    const hydrated = await hydrateStudentState('stu_A', [makeLesson('l1')]);
    expect(hydrated.settings.xp).toBe(50);
    expect(hydrated.lessons[0].progress).toBe(100);
    expect(hydrated.quizAttempts).toHaveLength(1);
    expect(hydrated.acknowledgedIds).toContain('lesson-l1');
    expect(hydrated.acknowledgedIds).toContain('quiz-q1');
  });
});

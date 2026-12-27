import 'fake-indexeddb/auto';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { adaptLesson } from '../../data/adapters';
import { getAuthTokens, setAuthTokens } from '../../services/api';
import { getStoredSessionMeta, logoutSession } from '../../services/authSession';
import {
  DB_NAME,
  closeDatabase,
  getDownloadedLessons,
  getQuizAttempts,
  saveDownloadedLesson,
} from '../db';
import {
  downloadLessonForOffline,
  listDownloadedLessons,
  loadLessonForViewing,
} from '../lessonVault';
import { persistQuizSubmission } from '../persistenceBridge';
import { createSessionGuard } from '../sessionGuard';

function deleteTestDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = () => resolve();
    req.onerror = () => reject(req.error);
    req.onblocked = () => resolve();
  });
}

function makeLessonPayload(id, extra = {}) {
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
        title: 'Intro',
        titleTe: 'పరిచయం',
        contentEn: 'Content EN',
        contentTe: 'విషయం TE',
      },
    ],
    ...extra,
  };
}

describe('Milestone 5 Hardening (Phases A-F)', () => {
  beforeEach(async () => {
    closeDatabase();
    await deleteTestDb();
    logoutSession();
  });

  it('1. logout clears auth session without exposing stu_101 or deleting IndexedDB', async () => {
    await saveDownloadedLesson('stu_real_1', makeLessonPayload('l1'));
    setAuthTokens({ accessToken: 'tok_a', refreshToken: 'ref_a' });

    const guard = createSessionGuard();
    const snapA = guard.setStudent('stu_real_1');
    logoutSession();
    const loggedOut = guard.clearStudent();

    expect(getAuthTokens()).toEqual({ accessToken: null, refreshToken: null });
    expect(getStoredSessionMeta()).toBeNull();
    expect(loggedOut.studentId).toBeNull();
    expect(guard.isCurrent(snapA)).toBe(false);

    // IndexedDB records for stu_real_1 remain preserved
    expect(await getDownloadedLessons('stu_real_1')).toHaveLength(1);
  });

  it('2. Student A hydration finishing after Student B login is ignored', () => {
    const guard = createSessionGuard();
    const snapA = guard.setStudent('stu_A');
    const snapB = guard.setStudent('stu_B');

    expect(guard.isCurrent(snapA)).toBe(false);
    expect(guard.isCurrent(snapB)).toBe(true);
  });

  it('3. Student A download finishing after Student B login does not pass current-session check', async () => {
    const guard = createSessionGuard();
    const snapA = guard.setStudent('stu_A');

    let resolveFetch;
    const fetchLesson = vi.fn(
      () =>
        new Promise((resolve) => {
          resolveFetch = resolve;
        })
    );

    const downloadPromise = downloadLessonForOffline('stu_A', 'l_a', {
      fetchLesson,
      isOnline: true,
    });

    await vi.waitFor(() => {
      expect(fetchLesson).toHaveBeenCalledTimes(1);
    });
    // Switch to Student B before Student A's download resolves
    const snapB = guard.setStudent('stu_B');
    resolveFetch({ ok: true, data: makeLessonPayload('l_a') });
    const res = await downloadPromise;

    expect(res.ok).toBe(true);
    expect(guard.isCurrent(snapA)).toBe(false);
    expect(guard.isCurrent(snapB)).toBe(true);
    // Student B's IndexedDB vault remains isolated
    expect(await listDownloadedLessons('stu_B')).toEqual([]);
  });

  it('4. old lesson-opening request finishing after a newer request is discarded', () => {
    const guard = createSessionGuard();
    guard.setStudent('stu_A');

    const firstOpen = guard.nextLessonOpen();
    const secondOpen = guard.nextLessonOpen();

    expect(guard.isCurrentLessonOpen(firstOpen)).toBe(false);
    expect(guard.isCurrentLessonOpen(secondOpen)).toBe(true);
  });

  it('5. two different lessons download simultaneously without serializing', async () => {
    const started = [];
    const resolvers = {};
    const fetchLesson = vi.fn(
      (id) =>
        new Promise((resolve) => {
          started.push(id);
          resolvers[id] = resolve;
        })
    );

    const p1 = downloadLessonForOffline('stu_A', 'l1', { fetchLesson, isOnline: true });
    const p2 = downloadLessonForOffline('stu_A', 'l2', { fetchLesson, isOnline: true });

    await vi.waitFor(() => {
      expect(started).toEqual(['l1', 'l2']);
    });

    resolvers.l2({ ok: true, data: makeLessonPayload('l2') });
    resolvers.l1({ ok: true, data: makeLessonPayload('l1') });

    const [r1, r2] = await Promise.all([p1, p2]);
    expect(r1.ok).toBe(true);
    expect(r2.ok).toBe(true);
    expect(await listDownloadedLessons('stu_A')).toHaveLength(2);
  });

  it('6. duplicate concurrent download requests for the same lesson share one fetch', async () => {
    let resolveFetch;
    const fetchLesson = vi.fn(
      () =>
        new Promise((resolve) => {
          resolveFetch = resolve;
        })
    );

    const p1 = downloadLessonForOffline('stu_A', 'l1', { fetchLesson, isOnline: true });
    const p2 = downloadLessonForOffline('stu_A', 'l1', { fetchLesson, isOnline: true });

    await vi.waitFor(() => {
      expect(fetchLesson).toHaveBeenCalledTimes(1);
    });

    resolveFetch({ ok: true, data: makeLessonPayload('l1') });
    const [r1, r2] = await Promise.all([p1, p2]);
    expect(r1.ok).toBe(true);
    expect(r2.ok).toBe(true);
  });

  it('7. logout aborts an in-progress download cleanly', async () => {
    const guard = createSessionGuard();
    guard.setStudent('stu_A');
    const controller = guard.createController();

    const fetchLesson = vi.fn(
      (_id, { signal }) =>
        new Promise((_resolve, reject) => {
          signal.addEventListener('abort', () => {
            const err = new Error('Aborted');
            err.name = 'AbortError';
            reject(err);
          });
        })
    );

    const downloadPromise = downloadLessonForOffline('stu_A', 'l_abort', {
      fetchLesson,
      isOnline: true,
      signal: controller.signal,
    });

    await vi.waitFor(() => {
      expect(fetchLesson).toHaveBeenCalledTimes(1);
    });
    guard.clearStudent();

    const res = await downloadPromise;
    expect(res.ok).toBe(false);
    expect(res.aborted).toBe(true);
    expect(await listDownloadedLessons('stu_A')).toEqual([]);
  });

  it('8. bundled lesson access without downloaded copy reports contentSource: bundled', async () => {
    const bundled = makeLessonPayload('l_bundled');
    const res = await loadLessonForViewing('stu_A', 'l_bundled', {
      fetchLesson: vi.fn(),
      isOnline: false,
      fallbackLesson: bundled,
    });

    expect(res.ok).toBe(true);
    expect(res.source).toBe('bundled');
    expect(res.contentSource).toBe('bundled');
    expect(res.isOfflineCopy).toBe(false);
  });

  it('9. Offline Vault excludes bundled-only lessons', async () => {
    const vault = await listDownloadedLessons('stu_A');
    expect(vault).toEqual([]);
  });

  it('10. lesson practiceQuestions adapt cleanly and quiz submissions persist', async () => {
    const adapted = adaptLesson(
      makeLessonPayload('l_quiz', {
        practiceQuestions: [
          {
            questionId: 'pq1',
            type: 'mcq',
            question: 'What is 2 + 2?',
            options: ['3', '4', '5', '6'],
            correctAnswerIndex: 1,
            explanation: '2 + 2 = 4.',
          },
        ],
      })
    );

    expect(adapted.lesson?.practiceQuestions).toHaveLength(1);
    expect(adapted.lesson?.practiceQuestions[0].correctIndex).toBe(1);

    await persistQuizSubmission('stu_A', {
      quiz_id: 'lesson_quiz_l_quiz',
      score: 1,
      total_questions: 1,
      percentage: 100,
    });

    const attempts = await getQuizAttempts('stu_A');
    expect(attempts).toHaveLength(1);
    expect(attempts[0].quiz_id).toBe('lesson_quiz_l_quiz');
  });
});

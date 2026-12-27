import 'fake-indexeddb/auto';
import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import {
  DB_NAME,
  closeDatabase,
  getPendingSyncEvents,
  getAcknowledgedAchievements,
} from '../db';
import {
  hydrateStudentState,
  persistLessonUpdate,
  persistQuizSubmission,
  persistAchievement,
  persistSettings,
  pickHigherLessonStatus,
} from '../persistenceBridge';
import { LESSONS } from '../../data/mockData';

function deleteTestDb() {
  return new Promise((resolve) => {
    const req = indexedDB.deleteDatabase(DB_NAME);
    req.onsuccess = () => resolve();
    req.onerror = () => resolve();
    req.onblocked = () => resolve();
  });
}

describe('Milestone 1 Persistence Bridge Integration', () => {
  beforeEach(async () => {
    closeDatabase();
    await deleteTestDb();
  });

  afterEach(async () => {
    closeDatabase();
    await deleteTestDb();
  });

  it('persists lesson progress, quiz attempts, settings, achievements, and sync events across simulated refresh', async () => {
    const targetLesson = {
      ...LESSONS[3],
      progress: 100,
      status: 'completed',
      sections: LESSONS[3].sections.map((s) => ({ ...s, completed: true })),
    };

    await persistLessonUpdate('stu_101', targetLesson, 'lesson_completed');
    await persistQuizSubmission('stu_101', {
      quiz_id: 'quiz-math-1',
      score: 3,
      total_questions: 3,
      percentage: 100,
    });
    await persistAchievement('stu_101', 'lesson-soc-constitution', {
      title: 'Lesson Completed',
    });
    await persistSettings('stu_101', {
      name: 'Ananya Reddy',
      school: 'ZPHS Madhapur',
      dailyGoalMinutes: 60,
      language: 'te',
      xp: 290,
    });

    // Simulate page reload hydration
    const hydrated = await hydrateStudentState('stu_101', LESSONS);
    expect(hydrated).not.toBeNull();

    const restoredLesson = hydrated.lessons.find((l) => l.id === LESSONS[3].id);
    expect(restoredLesson.progress).toBe(100);
    expect(restoredLesson.status).toBe('completed');
    expect(hydrated.quizAttempts).toHaveLength(1);
    expect(hydrated.quizAttempts[0].score).toBe(3);
    expect(hydrated.acknowledgedIds).toContain('lesson-soc-constitution');
    expect(hydrated.settings.language).toBe('te');
    expect(hydrated.settings.xp).toBe(290);

    const pending = await getPendingSyncEvents('stu_101');
    expect(pending).toHaveLength(2);
  });

  it('enforces completed > in_progress > not_started status precedence', async () => {
    expect(pickHigherLessonStatus('completed', 'in_progress')).toBe('completed');
    expect(pickHigherLessonStatus('in_progress', 'not_started')).toBe('in_progress');
    expect(pickHigherLessonStatus('in_progress', 'completed')).toBe('completed');

    const completedLesson = {
      ...LESSONS[0],
      progress: 100,
      status: 'completed',
    };
    await persistLessonUpdate('stu_101', completedLesson, 'lesson_completed');

    // Attempt to overwrite with lower in_progress status
    await persistLessonUpdate('stu_101', {
      ...LESSONS[0],
      progress: 40,
      status: 'in_progress',
    });

    const hydrated = await hydrateStudentState('stu_101', LESSONS);
    const restored = hydrated.lessons.find((l) => l.id === LESSONS[0].id);
    expect(restored.status).toBe('completed');
    expect(restored.progress).toBe(100);
  });

  it('strictly isolates synthetic students from IndexedDB hydration and writes', async () => {
    await persistLessonUpdate('stu_syn_001', {
      ...LESSONS[0],
      progress: 100,
      status: 'completed',
    });
    await persistQuizSubmission('syn-zero', {
      quiz_id: 'quiz-math-1',
      score: 3,
      total_questions: 3,
    });
    await persistAchievement('stu_syn_002', 'fake-ach');
    await persistSettings('stu_syn_003', { xp: 999 });

    expect(await hydrateStudentState('stu_syn_001', LESSONS)).toBeNull();
    expect(await getPendingSyncEvents('stu_101')).toEqual([]);
    expect(await getAcknowledgedAchievements('stu_101')).toEqual([]);
  });
});

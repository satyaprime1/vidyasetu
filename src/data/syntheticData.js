import { LESSONS, QUIZZES } from './mockData';
import { adaptLessonsList } from './adapters';

/**
 * Development-only Synthetic Data System.
 * Never activates in production (`import.meta.env.DEV` is false in production builds).
 */
export function isSyntheticAllowed() {
  return Boolean(import.meta.env?.DEV);
}

const RAW_SYNTHETIC_SCENARIOS = [
  {
    id: 'syn-zero',
    label: 'Synthetic: Kiran (Class 8 • 0% Progress)',
    isSynthetic: true,
    student: {
      id: 'stu_syn_001',
      name: 'Kiran Kumar [SYNTHETIC]',
      firstName: 'Kiran',
      grade: 'Class 8',
      school: 'Demo ZPHS Warangal',
      avatarInitials: 'KK',
      streakDays: 0,
      dailyGoalMinutes: 45,
    },
    xp: 0,
    baseTodayMinutes: 0,
    todayBonusMinutes: 0,
    completedExperiments: [],
    dailyChallengeDone: false,
    syncState: { pendingCount: 0, lastSynced: 'Never', status: 'idle' },
    lessons: LESSONS.map((l) => ({
      ...l,
      progress: 0,
      status: 'not_started',
      sections: l.sections.map((s) => ({ ...s, completed: false })),
    })),
    quizHistory: [],
  },
  {
    id: 'syn-partial',
    label: 'Synthetic: Meena (Class 8 • Partial + Pending Sync)',
    isSynthetic: true,
    student: {
      id: 'stu_syn_002',
      name: 'Meena Kumari [SYNTHETIC]',
      firstName: 'Meena',
      grade: 'Class 8',
      school: 'Demo ZPHS Nalgonda',
      avatarInitials: 'MK',
      streakDays: 3,
      dailyGoalMinutes: 30,
    },
    xp: 160,
    baseTodayMinutes: 15,
    todayBonusMinutes: 0,
    completedExperiments: ['exp-fractions'],
    dailyChallengeDone: false,
    syncState: {
      pendingCount: 2,
      lastSynced: '2026-12-26T09:15:00Z',
      status: 'pending_offline',
      pendingEvents: [
        {
          event_id: 'evt_syn_offline_1',
          event_type: 'lesson_completed',
          entity_type: 'lesson_progress',
          entity_id: 'eng-active-passive',
        },
        {
          event_id: 'evt_syn_offline_2',
          event_type: 'quiz_submitted',
          entity_type: 'quiz_attempts',
          entity_id: QUIZZES[0].id,
        },
      ],
    },
    lessons: LESSONS.map((l, idx) =>
      idx < 2
        ? {
            ...l,
            progress: 50,
            status: 'in_progress',
            sections: l.sections.map((s, si) => ({ ...s, completed: si === 0 })),
          }
        : {
            ...l,
            progress: 0,
            status: 'not_started',
            sections: l.sections.map((s) => ({ ...s, completed: false })),
          }
    ),
    quizHistory: [{ quizId: QUIZZES[0].id, score: 2, totalQuestions: 3 }],
  },
  {
    id: 'syn-high',
    label: 'Synthetic: Ravi (Class 7 • High Progress + Conflict)',
    isSynthetic: true,
    student: {
      id: 'stu_syn_003',
      name: 'Ravi Teja [SYNTHETIC]',
      firstName: 'Ravi',
      grade: 'Class 7',
      school: 'Demo ZPHS Khammam',
      avatarInitials: 'RT',
      streakDays: 14,
      dailyGoalMinutes: 60,
    },
    xp: 480,
    baseTodayMinutes: 30,
    todayBonusMinutes: 0,
    completedExperiments: ['exp-fractions', 'exp-algebra-balance', 'exp-force-motion'],
    dailyChallengeDone: true,
    syncState: {
      pendingCount: 1,
      lastSynced: '2026-12-26T18:00:00Z',
      status: 'sync_conflict_detected',
    },
    lessons: LESSONS.map((l, idx) =>
      idx < 6
        ? {
            ...l,
            progress: 100,
            status: 'completed',
            sections: l.sections.map((s) => ({ ...s, completed: true })),
          }
        : l
    ),
    quizHistory: [
      { quizId: QUIZZES[0].id, score: 3, totalQuestions: 3 },
      { quizId: QUIZZES[1].id, score: 2, totalQuestions: 2 },
    ],
  },
  {
    id: 'syn-master',
    label: 'Synthetic: Divya (Class 8 • 100% Completed)',
    isSynthetic: true,
    student: {
      id: 'stu_syn_004',
      name: 'Divya Sri [SYNTHETIC]',
      firstName: 'Divya',
      grade: 'Class 8',
      school: 'Demo ZPHS Karimnagar',
      avatarInitials: 'DS',
      streakDays: 30,
      dailyGoalMinutes: 45,
    },
    xp: 950,
    baseTodayMinutes: 45,
    todayBonusMinutes: 0,
    completedExperiments: [
      'exp-fractions',
      'exp-algebra-balance',
      'exp-force-motion',
      'exp-electric-circuit',
    ],
    dailyChallengeDone: true,
    syncState: { pendingCount: 0, lastSynced: '2026-12-27T04:00:00Z', status: 'synced' },
    lessons: LESSONS.map((l) => ({
      ...l,
      progress: 100,
      status: 'completed',
      sections: l.sections.map((s) => ({ ...s, completed: true })),
    })),
    quizHistory: QUIZZES.map((q) => ({
      quizId: q.id,
      score: q.questions.length,
      totalQuestions: q.questions.length,
    })),
  },
];

export function getSyntheticScenarios({ forceAllowForTest = false } = {}) {
  if (!forceAllowForTest && !isSyntheticAllowed()) {
    return [];
  }
  return RAW_SYNTHETIC_SCENARIOS.map((sc) => ({
    ...sc,
    lessons: adaptLessonsList(sc.lessons).lessons,
  }));
}

export function getSyntheticScenarioById(id, options) {
  return getSyntheticScenarios(options).find((s) => s.id === id) || null;
}

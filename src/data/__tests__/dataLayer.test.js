import { describe, it, expect } from 'vitest';
import {
  validateStudentProfile,
  validateSubject,
  validateLessonSection,
  validateLesson,
  validateLessonsList,
  validateQuizQuestion,
  validateQuiz,
  validateQuizResult,
  validateStudentProgress,
  validateMilestone,
} from '../validators';
import {
  adaptLesson,
  adaptLessonsList,
  adaptQuizQuestion,
  adaptQuiz,
  adaptStudentProgress,
} from '../adapters';
import {
  getSyntheticScenarios,
  getSyntheticScenarioById,
} from '../syntheticData';
import { LESSONS, QUIZZES, STUDENT_PROFILE } from '../mockData';

describe('Data Validators', () => {
  it('validates student profiles and rejects invalid/missing fields', () => {
    expect(validateStudentProfile(STUDENT_PROFILE).valid).toBe(true);
    expect(validateStudentProfile(null).valid).toBe(false);
    expect(validateStudentProfile({ name: '', grade: 'Class 8' }).valid).toBe(false);
    expect(
      validateStudentProfile({ name: 'Test', grade: 'Class 8', streakDays: -2 }).valid
    ).toBe(false);
  });

  it('validates subjects, sections, and milestones', () => {
    expect(validateSubject({ name: 'Mathematics' }).valid).toBe(true);
    expect(validateSubject({}).valid).toBe(false);

    expect(
      validateLessonSection({ heading: 'Intro', content: 'Force pushes objects.' }).valid
    ).toBe(true);
    expect(validateLessonSection({ heading: 'Empty' }).valid).toBe(false);

    expect(
      validateMilestone({ id: 'r1', title: 'Foundations', status: 'completed' }).valid
    ).toBe(true);
    expect(
      validateMilestone({ id: 'r1', title: 'Bad', status: 'unknown' }).valid
    ).toBe(false);
  });

  it('detects duplicate lesson IDs and invalid lessons', () => {
    const dupList = [
      { id: 'l1', subject: 'Science', title: 'Force' },
      { id: 'l1', subject: 'Science', title: 'Duplicate Force' },
      null,
    ];
    const res = validateLessonsList(dupList);
    expect(res.valid).toBe(false);
    expect(res.validItems).toHaveLength(1);
    expect(res.errors.some((e) => e.includes('Duplicate lesson id'))).toBe(true);
    expect(validateLesson(null).valid).toBe(false);
  });

  it('rejects malformed quiz questions and validates collaborator format', () => {
    expect(
      validateQuizQuestion({
        questionId: 'q-1',
        question: 'What is 2+2?',
        options: ['3', '4'],
        correctAnswerIndex: 1,
      }).valid
    ).toBe(true);

    expect(
      validateQuizQuestion({
        id: 'q-bad-1',
        question: 'Broken?',
        options: ['Only one'],
        correctIndex: 0,
      }).valid
    ).toBe(false);

    expect(
      validateQuizQuestion({
        id: 'q-bad-2',
        question: 'Out of bounds?',
        options: ['A', 'B'],
        correctIndex: 5,
      }).valid
    ).toBe(false);

    expect(validateQuiz({ id: 'q1', title: 'Empty', questions: [] }).valid).toBe(false);
  });

  it('validates quiz results and progress ranges', () => {
    expect(
      validateQuizResult({ quizId: 'q1', score: 2, totalQuestions: 3 }).valid
    ).toBe(true);
    expect(
      validateQuizResult({ quizId: 'q1', score: 5, totalQuestions: 3 }).valid
    ).toBe(false);

    expect(validateStudentProgress({ completion_percent: 60 }).valid).toBe(true);
    expect(validateStudentProgress({ progress: 120 }).valid).toBe(false);
  });
});

describe('Data Adapters', () => {
  it('adapts backend API_CONTRACT.md lesson format and preserves Telugu', () => {
    const backendLesson = {
      id: 1,
      lesson_code: 'SCI-8-01',
      subject: 'Science',
      grade: 'Class 8',
      title: 'Force and Pressure',
      telugu_title: 'బలం మరియు పీడనం',
      summary: 'Introduction to force and pressure.',
      content_en: 'Force is a push or pull.',
      content_te: 'బలం అంటే తోయడం లేదా లాగడం.',
      version: 1,
    };

    const { lesson, errors } = adaptLesson(backendLesson);
    expect(errors).toHaveLength(0);
    expect(lesson.id).toBe('1');
    expect(lesson.titleTe).toBe('బలం మరియు పీడనం');
    expect(lesson.sections).toHaveLength(1);
    expect(lesson.sections[0].contentTe).toBe('బలం అంటే తోయడం లేదా లాగడం.');
    expect(lesson.lesson_code).toBe('SCI-8-01');
  });

  it('adapts sample_data/lessons.json lesson & practiceQuestions format', () => {
    const sampleLesson = {
      id: 'sci-8-nutrition',
      subject: 'Science',
      title: 'మొక్కలలో పోషణ',
      sections: [{ heading: 'కిరణజన్య సంయోగక్రియ', content: 'ఆకులు ఆహారం తయారు చేస్తాయి.' }],
      summary: 'సారాంశం',
      practiceQuestions: [
        {
          questionId: 'q-1',
          type: 'mcq',
          question: 'ఏ వాయువు అవసరం?',
          options: ['O2', 'CO2'],
          correctAnswerIndex: 1,
          explanation: 'CO2 అవసరం.',
        },
        {
          questionId: 'q-invalid',
          question: 'Bad',
          options: ['Only1'],
          correctAnswerIndex: 0,
        },
      ],
    };

    const { lesson } = adaptLesson(sampleLesson);
    expect(lesson.sections[0].title).toBe('కిరణజన్య సంయోగక్రియ');
    expect(lesson.sections[0].contentTe).toBe('ఆకులు ఆహారం తయారు చేస్తాయి.');

    const { quiz, errors } = adaptQuiz(sampleLesson);
    expect(quiz.questions).toHaveLength(1);
    expect(quiz.questions[0].correctIndex).toBe(1);
    expect(errors.length).toBeGreaterThan(0);
  });

  it('adapts existing mockData.js lessons & quizzes cleanly', () => {
    const { lessons, errors } = adaptLessonsList(LESSONS);
    expect(errors).toHaveLength(0);
    expect(lessons).toHaveLength(LESSONS.length);

    const adaptedQuiz = adaptQuiz(QUIZZES[0]);
    expect(adaptedQuiz.errors).toHaveLength(0);
    expect(adaptedQuiz.quiz.questions).toHaveLength(QUIZZES[0].questions.length);

    expect(adaptLessonsList(null).lessons).toEqual([]);
    expect(adaptQuizQuestion(null).question).toBeNull();
  });

  it('computes accurate student progress metrics including empty state', () => {
    expect(adaptStudentProgress({ lessons: [], quizAttempts: [] })).toEqual({
      completedLessons: 0,
      totalLessons: 0,
      overallPercent: 0,
      avgQuizScore: 0,
      xp: 0,
      streakDays: 0,
    });

    const summary = adaptStudentProgress({
      lessons: [
        { progress: 100 },
        { progress: 50 },
      ],
      quizAttempts: [{ score: 3, totalQuestions: 4 }],
      xp: 240,
      streakDays: 7,
    });
    expect(summary.completedLessons).toBe(1);
    expect(summary.overallPercent).toBe(75);
    expect(summary.avgQuizScore).toBe(75);
  });
});

describe('Dev-Only Synthetic Data System', () => {
  it('handles missing translations, missing sections, unknown optional fields, and clamps progress <= 100', () => {
    const partialLesson = {
      id: 'ext-101',
      subject: 'Mathematics',
      title: 'Fractions',
      completion_percent: 140,
      extraCollaboratorMeta: { source: 'offline-pack-v2' },
    };
    const { lesson, errors } = adaptLesson(partialLesson);
    expect(errors).toHaveLength(0);
    expect(lesson.progress).toBe(100);
    expect(lesson.sections).toEqual([]);
    expect(lesson.extraCollaboratorMeta).toEqual({ source: 'offline-pack-v2' });

    const noExplQ = adaptQuizQuestion({
      questionId: 'q-no-exp',
      question: '2 + 3 = ?',
      options: ['4', '5'],
      correctAnswerIndex: 1,
    });
    expect(noExplQ.errors).toHaveLength(0);
    expect(noExplQ.question.explanation).toBe('');
  });

  it('provides zero, partial, high, and 100% synthetic scenarios with accurate baseTodayMinutes', () => {
    const scenarios = getSyntheticScenarios({ forceAllowForTest: true });
    expect(scenarios).toHaveLength(4);
    expect(scenarios.every((s) => s.isSynthetic === true)).toBe(true);

    const zero = getSyntheticScenarioById('syn-zero', { forceAllowForTest: true });
    expect(zero.xp).toBe(0);
    expect(zero.baseTodayMinutes).toBe(0);
    expect(zero.student.streakDays).toBe(0);
    expect(zero.lessons.every((l) => l.progress === 0)).toBe(true);

    const partial = getSyntheticScenarioById('syn-partial', { forceAllowForTest: true });
    expect(partial.syncState.pendingCount).toBe(2);
    expect(partial.syncState.status).toBe('pending_offline');

    const master = getSyntheticScenarioById('syn-master', { forceAllowForTest: true });
    expect(master.lessons.every((l) => l.progress === 100)).toBe(true);
    expect(master.xp).toBe(950);
    expect(master.baseTodayMinutes).toBe(45);
    expect(master.student.dailyGoalMinutes).toBe(45);
  });
});

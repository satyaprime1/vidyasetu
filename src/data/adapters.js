import {
  validateLesson,
  validateLessonSection,
  validateQuizQuestion,
} from './validators';

const SUBJECT_TE_MAP = {
  Mathematics: 'గణితం',
  Science: 'సైన్స్',
  English: 'ఇంగ్లీష్',
  'Social Studies': 'సాంఘిక శాస్త్రం',
  Telugu: 'తెలుగు',
};

/**
 * Normalizes a lesson section from:
 * - Existing mockData.js ({ id, title, titleTe, contentEn, contentTe, ... })
 * - Collaborator sample_data/lessons.json ({ heading, content })
 */
export function adaptLessonSection(raw, index = 0) {
  if (!raw || typeof raw !== 'object') return null;
  const check = validateLessonSection(raw);
  if (!check.valid) return null;

  const title = raw.title || raw.heading || raw.titleTe || `Topic ${index + 1}`;
  const titleTe = raw.titleTe || raw.heading || title;
  const contentEn = raw.contentEn ?? raw.content ?? '';
  const contentTe = raw.contentTe ?? raw.content ?? '';

  return {
    ...raw,
    id: raw.id || `s${index + 1}`,
    title,
    titleTe,
    completed: Boolean(raw.completed),
    contentEn,
    contentTe,
    exampleEn: raw.exampleEn || '',
    exampleTe: raw.exampleTe || '',
    takeawayEn: raw.takeawayEn || '',
    takeawayTe: raw.takeawayTe || '',
  };
}

/**
 * Normalizes a lesson from:
 * - Backend API_CONTRACT.md ({ id: number, lesson_code, telugu_title, content_en, content_te, summary, version })
 * - sample_data/lessons.json ({ sections: [{ heading, content }], summary, practiceQuestions })
 * - Existing mockData.js format
 */
export function adaptLesson(raw) {
  const check = validateLesson(raw);
  if (!check.valid) return { lesson: null, errors: check.errors };

  const id = String(raw.id ?? raw.lesson_code);
  const subject = raw.subject;
  const subjectTe = raw.subjectTe || SUBJECT_TE_MAP[subject] || subject;
  const title = raw.title || raw.titleTe || '';
  const titleTe = raw.titleTe || raw.telugu_title || title;

  const summaryEn = raw.summaryEn ?? raw.summary ?? '';
  const summaryTe = raw.summaryTe ?? raw.summary ?? '';

  let sections = [];
  if (Array.isArray(raw.sections) && raw.sections.length > 0) {
    sections = raw.sections
      .map((s, idx) => adaptLessonSection(s, idx))
      .filter(Boolean);
  } else if (raw.content_en || raw.content_te) {
    sections = [
      {
        id: 's1',
        title,
        titleTe,
        completed: false,
        contentEn: raw.content_en || '',
        contentTe: raw.content_te || '',
        exampleEn: '',
        exampleTe: '',
        takeawayEn: '',
        takeawayTe: '',
      },
    ];
  }

  const rawProgress =
    typeof raw.completion_percent === 'number'
      ? raw.completion_percent
      : typeof raw.progress === 'number'
      ? raw.progress
      : 0;
  const progress = Math.max(0, Math.min(100, Math.round(rawProgress)));
  const status =
    raw.status ||
    (progress === 100
      ? 'completed'
      : progress > 0
      ? 'in_progress'
      : 'not_started');

  const practiceQuestions = Array.isArray(raw.practiceQuestions)
    ? raw.practiceQuestions
        .map((q) => adaptQuizQuestion(q).question)
        .filter(Boolean)
    : [];

  return {
    lesson: {
      ...raw,
      id,
      subject,
      subjectTe,
      title,
      titleTe,
      difficulty: raw.difficulty || 'Beginner',
      duration: raw.duration || '20 mins',
      progress,
      status,
      recommended: Boolean(raw.recommended),
      saved: Boolean(raw.saved),
      chapter: raw.chapter || raw.lesson_code || 'Unit 1',
      grade: raw.grade || raw.class || 'Class 8',
      language:
        raw.language ||
        (titleTe && title ? 'bilingual' : titleTe ? 'te' : 'en'),
      translationGroupId:
        raw.translationGroupId ?? raw.translation_group_id ?? null,
      contentNotice: raw.contentNotice ?? raw.content_notice ?? null,
      summaryEn,
      summaryTe,
      objectivesEn: Array.isArray(raw.objectivesEn) ? raw.objectivesEn : [],
      objectivesTe: Array.isArray(raw.objectivesTe) ? raw.objectivesTe : [],
      sections,
      practiceQuestions,
    },
    errors: [],
  };
}

export function adaptLessonsList(rawList) {
  if (!Array.isArray(rawList)) {
    return { lessons: [], errors: ['Expected an array of lessons.'] };
  }
  const seen = new Set();
  const lessons = [];
  const errors = [];

  rawList.forEach((raw, idx) => {
    const { lesson, errors: itemErrors } = adaptLesson(raw);
    if (!lesson) {
      errors.push(`Lesson[${idx}]: ${itemErrors.join(' ')}`);
      return;
    }
    if (seen.has(lesson.id)) {
      errors.push(`Duplicate lesson id skipped: "${lesson.id}".`);
      return;
    }
    seen.add(lesson.id);
    lessons.push(lesson);
  });

  return { lessons, errors };
}

/**
 * Normalizes a quiz question from:
 * - sample_data/lessons.json practiceQuestions ({ questionId, type, question, options, correctAnswerIndex, explanation })
 * - Existing QUIZZES format
 */
export function adaptQuizQuestion(rawQ) {
  const check = validateQuizQuestion(rawQ);
  if (!check.valid) return { question: null, errors: check.errors };

  const id = String(rawQ.id ?? rawQ.questionId);
  const correctIndex =
    typeof rawQ.correctIndex === 'number'
      ? rawQ.correctIndex
      : rawQ.correctAnswerIndex;

  return {
    question: {
      ...rawQ,
      id,
      type: rawQ.type || 'mcq',
      question: rawQ.question || rawQ.questionTe || '',
      questionTe: rawQ.questionTe || rawQ.question || '',
      options: rawQ.options.map((o) => String(o)),
      correctIndex,
      explanation: rawQ.explanation || '',
      explanationTe: rawQ.explanationTe || rawQ.explanation || '',
    },
    errors: [],
  };
}

/**
 * Normalizes a quiz object or a lesson containing `practiceQuestions`.
 */
export function adaptQuiz(raw) {
  if (!raw || typeof raw !== 'object') {
    return { quiz: null, errors: ['Quiz must be an object.'] };
  }

  const rawQuestions = raw.questions || raw.practiceQuestions || [];
  if (!Array.isArray(rawQuestions)) {
    return { quiz: null, errors: ['Quiz questions must be an array.'] };
  }

  const seenQ = new Set();
  const questions = [];
  const errors = [];

  rawQuestions.forEach((rq, idx) => {
    const { question, errors: qErr } = adaptQuizQuestion(rq);
    if (!question) {
      errors.push(`Question[${idx}]: ${qErr.join(' ')}`);
      return;
    }
    if (seenQ.has(question.id)) {
      errors.push(`Duplicate question id skipped: "${question.id}".`);
      return;
    }
    seenQ.add(question.id);
    questions.push(question);
  });

  if (questions.length === 0) {
    return { quiz: null, errors: [...errors, 'No valid questions found.'] };
  }

  const subject = raw.subject || 'General';
  return {
    quiz: {
      ...raw,
      id: String(raw.id ?? `quiz-${raw.lesson_code || 'custom'}`),
      title: raw.title || 'Practice Quiz',
      titleTe: raw.titleTe || raw.telugu_title || raw.title || 'క్విజ్',
      subject,
      subjectTe: raw.subjectTe || SUBJECT_TE_MAP[subject] || subject,
      difficulty: raw.difficulty || 'Beginner',
      duration: raw.duration || `${Math.max(3, questions.length * 2)} mins`,
      bestScore: raw.bestScore || '—',
      questions,
    },
    errors,
  };
}

/**
 * Computes normalized student progress summary from lessons & quiz attempts.
 */
export function adaptStudentProgress({
  lessons = [],
  quizAttempts = [],
  xp = 0,
  streakDays = 0,
} = {}) {
  const safeLessons = Array.isArray(lessons) ? lessons : [];
  const safeQuizzes = Array.isArray(quizAttempts) ? quizAttempts : [];

  const completedLessons = safeLessons.filter((l) => l.progress === 100).length;
  const totalLessons = safeLessons.length;
  const overallPercent = totalLessons
    ? Math.round(
        safeLessons.reduce((acc, l) => acc + (Number(l.progress) || 0), 0) /
          totalLessons
      )
    : 0;

  const avgQuizScore = safeQuizzes.length
    ? Math.round(
        safeQuizzes.reduce((acc, q) => {
          const total = q.totalQuestions || 1;
          return acc + ((Number(q.score) || 0) / total) * 100;
        }, 0) / safeQuizzes.length
      )
    : 0;

  return {
    completedLessons,
    totalLessons,
    overallPercent,
    avgQuizScore,
    xp: Math.max(0, Number(xp) || 0),
    streakDays: Math.max(0, Number(streakDays) || 0),
  };
}

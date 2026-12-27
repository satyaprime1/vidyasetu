/**
 * Runtime data validation layer for VidyaSetu.
 * Guards UI components against null/missing fields, malformed questions,
 * unexpected data types, and duplicate IDs without inventing educational content.
 */

function isNonEmptyString(val) {
  return typeof val === 'string' && val.trim().length > 0;
}

export function validateStudentProfile(profile) {
  const errors = [];
  if (!profile || typeof profile !== 'object') {
    return { valid: false, errors: ['Student profile must be an object.'] };
  }
  if (!isNonEmptyString(profile.name)) errors.push('Missing student name.');
  if (!isNonEmptyString(profile.grade)) errors.push('Missing student grade.');
  if (
    profile.dailyGoalMinutes !== undefined &&
    (typeof profile.dailyGoalMinutes !== 'number' ||
      Number.isNaN(profile.dailyGoalMinutes) ||
      profile.dailyGoalMinutes <= 0)
  ) {
    errors.push('dailyGoalMinutes must be a positive number.');
  }
  if (
    profile.streakDays !== undefined &&
    (typeof profile.streakDays !== 'number' ||
      Number.isNaN(profile.streakDays) ||
      profile.streakDays < 0)
  ) {
    errors.push('streakDays cannot be negative.');
  }
  return { valid: errors.length === 0, errors };
}

export function validateSubject(subject) {
  const errors = [];
  if (!subject || typeof subject !== 'object') {
    return { valid: false, errors: ['Subject must be an object.'] };
  }
  if (!isNonEmptyString(subject.name || subject.subject)) {
    errors.push('Subject name is required.');
  }
  return { valid: errors.length === 0, errors };
}

export function validateLessonSection(section) {
  const errors = [];
  if (!section || typeof section !== 'object') {
    return { valid: false, errors: ['Lesson section must be an object.'] };
  }
  const hasTitle =
    isNonEmptyString(section.title) ||
    isNonEmptyString(section.titleTe) ||
    isNonEmptyString(section.heading);
  const hasContent =
    isNonEmptyString(section.contentEn) ||
    isNonEmptyString(section.contentTe) ||
    isNonEmptyString(section.content);

  if (!hasTitle) errors.push('Section missing title or heading.');
  if (!hasContent) errors.push('Section missing educational content.');
  return { valid: errors.length === 0, errors };
}

export function validateLesson(lesson) {
  const errors = [];
  if (!lesson || typeof lesson !== 'object') {
    return { valid: false, errors: ['Lesson must be an object.'] };
  }
  if (
    !isNonEmptyString(String(lesson.id ?? '')) &&
    !isNonEmptyString(lesson.lesson_code)
  ) {
    errors.push('Lesson missing id or lesson_code.');
  }
  if (!isNonEmptyString(lesson.subject)) {
    errors.push('Lesson missing subject.');
  }
  if (!isNonEmptyString(lesson.title) && !isNonEmptyString(lesson.titleTe)) {
    errors.push('Lesson missing title.');
  }
  if (lesson.sections !== undefined && !Array.isArray(lesson.sections)) {
    errors.push('Lesson sections must be an array.');
  }
  return { valid: errors.length === 0, errors };
}

export function validateLessonsList(lessons) {
  if (!Array.isArray(lessons)) {
    return { valid: false, errors: ['Lessons payload must be an array.'], validItems: [] };
  }
  const errors = [];
  const seenIds = new Set();
  const validItems = [];

  lessons.forEach((item, idx) => {
    const res = validateLesson(item);
    if (!res.valid) {
      errors.push(`Lesson[${idx}]: ${res.errors.join(' ')}`);
      return;
    }
    const idKey = String(item.id ?? item.lesson_code);
    if (seenIds.has(idKey)) {
      errors.push(`Duplicate lesson id detected: "${idKey}".`);
      return;
    }
    seenIds.add(idKey);
    validItems.push(item);
  });

  return { valid: errors.length === 0, errors, validItems };
}

export function validateQuizQuestion(q) {
  const errors = [];
  if (!q || typeof q !== 'object') {
    return { valid: false, errors: ['Question must be an object.'] };
  }
  if (!isNonEmptyString(q.id) && !isNonEmptyString(q.questionId)) {
    errors.push('Question missing id or questionId.');
  }
  if (!isNonEmptyString(q.question) && !isNonEmptyString(q.questionTe)) {
    errors.push('Question missing prompt text.');
  }
  if (!Array.isArray(q.options) || q.options.length < 2) {
    errors.push('Question must have at least 2 options.');
  } else if (q.options.some((opt) => !isNonEmptyString(String(opt ?? '')))) {
    errors.push('Question contains empty option.');
  }

  const idx =
    typeof q.correctIndex === 'number'
      ? q.correctIndex
      : q.correctAnswerIndex;

  if (
    typeof idx !== 'number' ||
    !Number.isInteger(idx) ||
    idx < 0 ||
    (Array.isArray(q.options) && idx >= q.options.length)
  ) {
    errors.push('Question has invalid correct answer index.');
  }

  return { valid: errors.length === 0, errors };
}

export function validateQuiz(quiz) {
  const errors = [];
  if (!quiz || typeof quiz !== 'object') {
    return { valid: false, errors: ['Quiz must be an object.'] };
  }
  if (!isNonEmptyString(String(quiz.id ?? ''))) {
    errors.push('Quiz missing id.');
  }
  if (!isNonEmptyString(quiz.title) && !isNonEmptyString(quiz.titleTe)) {
    errors.push('Quiz missing title.');
  }
  const rawQuestions = quiz.questions || quiz.practiceQuestions;
  if (!Array.isArray(rawQuestions) || rawQuestions.length === 0) {
    errors.push('Quiz must contain at least one question.');
  } else {
    const seenQIds = new Set();
    rawQuestions.forEach((q, idx) => {
      const qRes = validateQuizQuestion(q);
      if (!qRes.valid) {
        errors.push(`Question[${idx}]: ${qRes.errors.join(' ')}`);
        return;
      }
      const qId = String(q.id ?? q.questionId);
      if (seenQIds.has(qId)) {
        errors.push(`Duplicate question id: "${qId}".`);
      }
      seenQIds.add(qId);
    });
  }
  return { valid: errors.length === 0, errors };
}

export function validateQuizResult(result) {
  const errors = [];
  if (!result || typeof result !== 'object') {
    return { valid: false, errors: ['Quiz result must be an object.'] };
  }
  if (!isNonEmptyString(String(result.quizId ?? ''))) {
    errors.push('Quiz result missing quizId.');
  }
  if (typeof result.score !== 'number' || result.score < 0) {
    errors.push('Invalid quiz score.');
  }
  if (
    typeof result.totalQuestions !== 'number' ||
    result.totalQuestions <= 0 ||
    result.score > result.totalQuestions
  ) {
    errors.push('Invalid totalQuestions count.');
  }
  return { valid: errors.length === 0, errors };
}

export function validateStudentProgress(progress) {
  const errors = [];
  if (!progress || typeof progress !== 'object') {
    return { valid: false, errors: ['Progress record must be an object.'] };
  }
  const pct =
    progress.completion_percent !== undefined
      ? progress.completion_percent
      : progress.progress;
  if (typeof pct !== 'number' || Number.isNaN(pct) || pct < 0 || pct > 100) {
    errors.push('Progress percentage must be between 0 and 100.');
  }
  return { valid: errors.length === 0, errors };
}

export function validateMilestone(milestone) {
  const errors = [];
  if (!milestone || typeof milestone !== 'object') {
    return { valid: false, errors: ['Milestone must be an object.'] };
  }
  if (!isNonEmptyString(String(milestone.id ?? ''))) {
    errors.push('Milestone missing id.');
  }
  if (!isNonEmptyString(milestone.title) && !isNonEmptyString(milestone.titleTe)) {
    errors.push('Milestone missing title.');
  }
  if (!['completed', 'current', 'upcoming'].includes(milestone.status)) {
    errors.push('Milestone status must be completed, current, or upcoming.');
  }
  return { valid: errors.length === 0, errors };
}

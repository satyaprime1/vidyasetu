import {
  isSyntheticStudentId,
  getDownloadedLessons,
  getLessonProgress,
  getStudentProgress,
  saveLessonProgress,
  saveLessonProgressAndEvent,
  getQuizAttempts,
  saveQuizAttemptAndEvent,
  getStudentSettings,
  saveStudentSettings,
  getAcknowledgedAchievements,
  acknowledgeAchievement,
  saveLessonCatalog,
  getLessonCatalog,
  isQuotaExceededError,
} from './db';

export function parsePositiveIntLessonId(value) {
  if (value === null || value === undefined) return null;
  const s = String(value).trim();
  if (!/^\d+$/.test(s)) return null;
  const n = Number(s);
  return Number.isSafeInteger(n) && n > 0 ? n : null;
}

export async function cacheLessonCatalog(lessons) {
  try {
    return await saveLessonCatalog(lessons);
  } catch {
    return 0;
  }
}

export async function loadCachedLessonCatalog() {
  try {
    return await getLessonCatalog();
  } catch {
    return [];
  }
}

/**
 * Resolves any locally-saved lesson progress marked `awaiting_mapping: true`
 * once the authoritative numeric backend lesson catalog is loaded.
 * Matches strictly by exact title or lesson_code (never invents arbitrary IDs).
 */
export async function resolveUnmappedLessonProgress(studentId, catalogLessons) {
  if (!studentId || isSyntheticStudentId(studentId) || !Array.isArray(catalogLessons) || catalogLessons.length === 0) {
    return 0;
  }
  try {
    const progressList = await getStudentProgress(studentId);
    const unmapped = progressList.filter(
      (p) => p.awaiting_mapping && !parsePositiveIntLessonId(p.lesson_id)
    );
    if (unmapped.length === 0) return 0;

    let resolvedCount = 0;
    for (const p of unmapped) {
      const matched = catalogLessons.find((c) => {
        const cid = parsePositiveIntLessonId(c.id);
        if (!cid) return false;
        if (p.lesson_code && c.lesson_code && String(p.lesson_code).toLowerCase() === String(c.lesson_code).toLowerCase()) {
          return true;
        }
        if (p.lesson_title && c.title && String(p.lesson_title).trim().toLowerCase() === String(c.title).trim().toLowerCase()) {
          return true;
        }
        return false;
      });
      if (!matched) continue;

      const numericId = parsePositiveIntLessonId(matched.id);
      const eventId = generateEventId(`evt_prog_${studentId}_${numericId}`);
      await saveLessonProgressAndEvent(
        studentId,
        {
          lesson_id: numericId,
          completion_percent: p.completion_percent,
          status: p.status,
          completed_section_ids: p.completed_section_ids || [],
          lesson_code: matched.lesson_code || p.lesson_code || null,
          lesson_title: matched.title || p.lesson_title || null,
          awaiting_mapping: false,
          mapped_from_id: p.lesson_id,
        },
        {
          event_id: eventId,
          event_type: p.status === 'completed' ? 'lesson_completed' : 'lesson_progress',
          entity_type: 'learning_progress',
          entity_id: String(numericId),
          payload: {
            lesson_id: numericId,
            completion_percent: p.completion_percent,
            status: p.status,
          },
        }
      );
      await saveLessonProgress(studentId, {
        ...p,
        awaiting_mapping: false,
        mapped_to_id: numericId,
      });
      resolvedCount += 1;
    }
    return resolvedCount;
  } catch {
    return 0;
  }
}

const STATUS_RANK = {
  not_started: 0,
  in_progress: 1,
  completed: 2,
};

export function pickHigherLessonStatus(currentStatus, nextStatus) {
  const curRank = STATUS_RANK[currentStatus] ?? 0;
  const nextRank = STATUS_RANK[nextStatus] ?? 0;
  return nextRank >= curRank ? nextStatus : currentStatus;
}

function generateEventId(prefix) {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return `${prefix}_${crypto.randomUUID()}`;
  }
  return `${prefix}_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
}

/**
 * Hydrates real student state from IndexedDB.
 * Strictly skips any synthetic student ID (`stu_syn_*` / `syn-*`).
 */
export async function hydrateStudentState(studentId, baseLessons) {
  if (!studentId || isSyntheticStudentId(studentId)) {
    return null;
  }

  try {
    const [progressList, quizAttempts, downloaded, settings, achievements] =
      await Promise.all([
        getStudentProgress(studentId),
        getQuizAttempts(studentId),
        getDownloadedLessons(studentId),
        getStudentSettings(studentId),
        getAcknowledgedAchievements(studentId),
      ]);

    const progressMap = new Map(
      progressList.map((p) => [String(p.lesson_id), p])
    );

    const hydratedLessons = baseLessons.map((lesson) => {
      const saved = progressMap.get(String(lesson.id));
      if (!saved) return lesson;

      const mergedStatus = pickHigherLessonStatus(lesson.status, saved.status);
      const mergedProgress =
        mergedStatus === 'completed'
          ? 100
          : Math.max(lesson.progress || 0, saved.completion_percent || 0);

      const completedSet = new Set(
        Array.isArray(saved.completed_section_ids)
          ? saved.completed_section_ids
          : []
      );
      const sections = lesson.sections.map((sec) => ({
        ...sec,
        completed: mergedProgress === 100 ? true : completedSet.has(sec.id),
      }));

      return {
        ...lesson,
        progress: mergedProgress,
        status: mergedStatus,
        sections,
      };
    });

    return {
      lessons: hydratedLessons,
      quizAttempts,
      downloadedIds: downloaded.map((d) => String(d.id)),
      downloadedLessons: downloaded,
      settings,
      acknowledgedIds: achievements.map((a) => a.achievement_id),
    };
  } catch {
    return null;
  }
}

export async function persistLessonUpdate(
  studentId,
  lesson,
  eventType = 'lesson_progress'
) {
  if (!studentId || isSyntheticStudentId(studentId) || !lesson) return;
  try {
    const existing = await getLessonProgress(studentId, lesson.id);
    const finalStatus = existing
      ? pickHigherLessonStatus(existing.status, lesson.status)
      : lesson.status;
    const finalProgress =
      finalStatus === 'completed'
        ? 100
        : Math.max(existing?.completion_percent || 0, lesson.progress || 0);

    const completedSectionIds = (lesson.sections || [])
      .filter((s) => s.completed || finalStatus === 'completed')
      .map((s) => s.id);

    const numericLessonId = parsePositiveIntLessonId(lesson.id);
    const awaitingMapping = numericLessonId === null;
    const event = awaitingMapping
      ? null
      : {
          event_id: generateEventId(`evt_prog_${studentId}_${numericLessonId}`),
          event_type: finalStatus === 'completed' ? 'lesson_completed' : eventType,
          entity_type: 'learning_progress',
          entity_id: String(numericLessonId),
          payload: {
            lesson_id: numericLessonId,
            completion_percent: finalProgress,
            status: finalStatus,
          },
        };

    await saveLessonProgressAndEvent(
      studentId,
      {
        lesson_id: awaitingMapping ? String(lesson.id) : numericLessonId,
        lesson_code: lesson.lesson_code || null,
        lesson_title: lesson.title || null,
        completion_percent: finalProgress,
        status: finalStatus,
        completed_section_ids: completedSectionIds,
        awaiting_mapping: awaitingMapping,
      },
      event
    );
    return { ok: true, awaitingMapping, queued: Boolean(event) };
  } catch (err) {
    return {
      ok: false,
      quotaExceeded: isQuotaExceededError(err),
      error: err?.message || 'Failed to save progress locally.',
    };
  }
}

export async function persistQuizSubmission(studentId, attempt) {
  if (!studentId || isSyntheticStudentId(studentId) || !attempt) return null;
  try {
    const syncEventId =
      attempt.sync_event_id ||
      generateEventId(`evt_quiz_${studentId}_${attempt.quiz_id}`);

    const numericLessonId = parsePositiveIntLessonId(attempt.lesson_id);
    const numericQuizId = parsePositiveIntLessonId(attempt.quiz_id);
    const score = Number.isFinite(Number(attempt.score)) ? Math.max(0, Math.round(Number(attempt.score))) : 0;
    const totalQuestions = Number.isFinite(Number(attempt.total_questions))
      ? Math.max(1, Math.round(Number(attempt.total_questions)))
      : 1;

    const event =
      numericLessonId !== null
        ? {
            event_id: syncEventId,
            event_type: 'quiz_submitted',
            entity_type: 'quiz_attempts',
            entity_id: String(numericLessonId),
            payload: {
              quiz_id: numericQuizId,
              lesson_id: numericLessonId,
              score: Math.min(score, totalQuestions),
              total_questions: totalQuestions,
              percentage: attempt.percentage,
              answers: attempt.answers && typeof attempt.answers === 'object' ? attempt.answers : null,
            },
          }
        : null;

    const { attempt: saved } = await saveQuizAttemptAndEvent(
      studentId,
      {
        ...attempt,
        lesson_id: numericLessonId ?? attempt.lesson_id ?? null,
        score: Math.min(score, totalQuestions),
        total_questions: totalQuestions,
        sync_event_id: syncEventId,
        awaiting_mapping: numericLessonId === null,
      },
      event
    );
    return saved;
  } catch {
    return null;
  }
}

export async function persistAchievement(studentId, achievementId, meta) {
  if (!studentId || isSyntheticStudentId(studentId) || !achievementId) return;
  try {
    await acknowledgeAchievement(studentId, achievementId, meta);
  } catch {
    // ignore
  }
}

export async function persistSettings(studentId, settings) {
  if (!studentId || isSyntheticStudentId(studentId) || !settings) return;
  try {
    const existing = await getStudentSettings(studentId);
    await saveStudentSettings(studentId, {
      ...(existing || {}),
      ...settings,
    });
  } catch {
    // ignore
  }
}

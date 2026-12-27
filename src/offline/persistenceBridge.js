import {
  isSyntheticStudentId,
  getDownloadedLessons,
  getLessonProgress,
  getStudentProgress,
  saveLessonProgress,
  getQuizAttempts,
  saveQuizAttempt,
  getStudentSettings,
  saveStudentSettings,
  getAcknowledgedAchievements,
  acknowledgeAchievement,
  addSyncEvent,
} from './db';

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

    await saveLessonProgress(studentId, {
      lesson_id: lesson.id,
      completion_percent: finalProgress,
      status: finalStatus,
      completed_section_ids: completedSectionIds,
    });

    const eventId = generateEventId(`evt_prog_${studentId}_${lesson.id}`);
    await addSyncEvent(studentId, {
      event_id: eventId,
      event_type: finalStatus === 'completed' ? 'lesson_completed' : eventType,
      entity_type: 'learning_progress',
      entity_id: String(lesson.id),
      payload: {
        lesson_id: lesson.id,
        completion_percent: finalProgress,
        status: finalStatus,
      },
    });
  } catch {
    // Graceful fallback if IndexedDB is unavailable
  }
}

export async function persistQuizSubmission(studentId, attempt) {
  if (!studentId || isSyntheticStudentId(studentId) || !attempt) return null;
  try {
    const syncEventId =
      attempt.sync_event_id ||
      generateEventId(`evt_quiz_${studentId}_${attempt.quiz_id}`);

    const saved = await saveQuizAttempt(studentId, {
      ...attempt,
      sync_event_id: syncEventId,
    });

    await addSyncEvent(studentId, {
      event_id: syncEventId,
      event_type: 'quiz_submitted',
      entity_type: 'quiz_attempts',
      entity_id: String(attempt.quiz_id),
      payload: {
        quiz_id: attempt.quiz_id,
        score: attempt.score,
        total_questions: attempt.total_questions,
        percentage: attempt.percentage,
      },
    });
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

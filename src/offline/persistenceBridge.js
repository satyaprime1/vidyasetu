import {
  isSyntheticStudentId,
  getDownloadedLessons,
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

      const completedSet = new Set(
        Array.isArray(saved.completed_section_ids)
          ? saved.completed_section_ids
          : []
      );
      const sections = lesson.sections.map((sec) => ({
        ...sec,
        completed:
          saved.completion_percent === 100 ? true : completedSet.has(sec.id),
      }));

      return {
        ...lesson,
        progress: saved.completion_percent,
        status: saved.status,
        sections,
      };
    });

    return {
      lessons: hydratedLessons,
      quizAttempts,
      downloadedIds: downloaded.map((d) => String(d.id)),
      settings,
      acknowledgedIds: achievements.map((a) => a.achievement_id),
    };
  } catch {
    return null;
  }
}

export async function persistLessonUpdate(studentId, lesson, eventType = 'lesson_progress') {
  if (!studentId || isSyntheticStudentId(studentId) || !lesson) return;
  try {
    const completedSectionIds = (lesson.sections || [])
      .filter((s) => s.completed)
      .map((s) => s.id);

    await saveLessonProgress(studentId, {
      lesson_id: lesson.id,
      completion_percent: lesson.progress,
      status: lesson.status,
      completed_section_ids: completedSectionIds,
    });

    const eventId = `evt_prog_${studentId}_${lesson.id}_${lesson.progress}_${Date.now()}`;
    await addSyncEvent(studentId, {
      event_id: eventId,
      event_type: eventType,
      entity_type: 'learning_progress',
      entity_id: String(lesson.id),
      payload: {
        lesson_id: lesson.id,
        completion_percent: lesson.progress,
        status: lesson.status,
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
      `evt_quiz_${studentId}_${attempt.quiz_id}_${Date.now()}`;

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
    await saveStudentSettings(studentId, settings);
  } catch {
    // ignore
  }
}

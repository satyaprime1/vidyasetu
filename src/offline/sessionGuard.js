/**
 * Tracks active student session generation, lesson-open sequence, and AbortControllers
 * so stale async operations (hydration, downloads, lesson loads) from a previous
 * student, logged-out session, or older navigation click can never mutate current UI state.
 */
export function createSessionGuard() {
  let generation = 0;
  let activeStudentId = null;
  let lessonOpenSeq = 0;
  const controllers = new Set();

  function abortAll() {
    for (const controller of controllers) {
      try {
        controller.abort();
      } catch {
        // ignore abort errors
      }
    }
    controllers.clear();
  }

  return {
    setStudent(studentId) {
      generation += 1;
      activeStudentId = studentId || null;
      abortAll();
      return { generation, studentId: activeStudentId };
    },

    clearStudent() {
      generation += 1;
      activeStudentId = null;
      abortAll();
      return { generation, studentId: null };
    },

    snapshot(expectedStudentId = activeStudentId) {
      return {
        generation,
        studentId: expectedStudentId,
      };
    },

    isCurrent(snap) {
      return (
        Boolean(snap) &&
        snap.generation === generation &&
        snap.studentId === activeStudentId
      );
    },

    nextLessonOpen() {
      lessonOpenSeq += 1;
      return {
        generation,
        studentId: activeStudentId,
        openSeq: lessonOpenSeq,
      };
    },

    isCurrentLessonOpen(snap) {
      return (
        this.isCurrent(snap) &&
        snap.openSeq === lessonOpenSeq
      );
    },

    createController() {
      const controller = new AbortController();
      controllers.add(controller);
      return controller;
    },

    releaseController(controller) {
      if (controller) {
        controllers.delete(controller);
      }
    },
  };
}

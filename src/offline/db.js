/**
 * VidyaSetu Phase 1: Versioned IndexedDB Local Storage (`vidyasetu_offline_db`)
 *
 * Strictly enforces:
 * - Student-level isolation (`student_id` on every student-owned record)
 * - Synthetic-data isolation (synthetic IDs `stu_syn_*` / `syn-*` cannot read/write real DB)
 * - Transaction-safe promises (rejects/returns `{ ok: false }` on abort/error; never silent)
 */

export const DB_NAME = 'vidyasetu_offline_db';
export const DB_VERSION = 1;

export const STORES = {
  DOWNLOADED_LESSONS: 'downloaded_lessons',
  LESSON_PROGRESS: 'lesson_progress',
  QUIZ_ATTEMPTS: 'quiz_attempts',
  STUDENT_SETTINGS: 'student_settings',
  ACKNOWLEDGED_ACHIEVEMENTS: 'acknowledged_achievements',
  SYNC_OUTBOX: 'sync_outbox',
};

let dbInstance = null;

export function isSyntheticStudentId(studentId) {
  if (typeof studentId !== 'string') return false;
  const trimmed = studentId.trim();
  return trimmed.startsWith('stu_syn_') || trimmed.startsWith('syn-');
}

function assertValidStudentId(studentId) {
  if (typeof studentId !== 'string' || studentId.trim().length === 0) {
    throw new Error('Valid student_id is required.');
  }
  if (isSyntheticStudentId(studentId)) {
    throw new Error(
      `Synthetic student "${studentId}" is isolated from real IndexedDB storage.`
    );
  }
  return studentId.trim();
}

function getIndexedDB() {
  if (typeof globalThis !== 'undefined' && globalThis.indexedDB) {
    return globalThis.indexedDB;
  }
  throw new Error('IndexedDB is not available in this environment.');
}

export function createSchema(db) {
  if (!db.objectStoreNames.contains(STORES.DOWNLOADED_LESSONS)) {
    const store = db.createObjectStore(STORES.DOWNLOADED_LESSONS, {
      keyPath: ['student_id', 'id'],
    });
    store.createIndex('by_student', 'student_id', { unique: false });
    store.createIndex('by_subject', ['student_id', 'subject'], { unique: false });
    store.createIndex('by_downloaded_at', 'downloaded_at', { unique: false });
  }

  if (!db.objectStoreNames.contains(STORES.LESSON_PROGRESS)) {
    const store = db.createObjectStore(STORES.LESSON_PROGRESS, {
      keyPath: ['student_id', 'lesson_id'],
    });
    store.createIndex('by_student', 'student_id', { unique: false });
    store.createIndex('by_status', ['student_id', 'status'], { unique: false });
    store.createIndex('by_updated_at', 'updated_at', { unique: false });
  }

  if (!db.objectStoreNames.contains(STORES.QUIZ_ATTEMPTS)) {
    const store = db.createObjectStore(STORES.QUIZ_ATTEMPTS, {
      keyPath: 'attempt_id',
    });
    store.createIndex('by_student', 'student_id', { unique: false });
    store.createIndex('by_student_quiz', ['student_id', 'quiz_id'], { unique: false });
    store.createIndex('by_submitted_at', 'submitted_at', { unique: false });
  }

  if (!db.objectStoreNames.contains(STORES.STUDENT_SETTINGS)) {
    const store = db.createObjectStore(STORES.STUDENT_SETTINGS, {
      keyPath: 'student_id',
    });
    store.createIndex('by_updated_at', 'updated_at', { unique: false });
  }

  if (!db.objectStoreNames.contains(STORES.ACKNOWLEDGED_ACHIEVEMENTS)) {
    const store = db.createObjectStore(STORES.ACKNOWLEDGED_ACHIEVEMENTS, {
      keyPath: ['student_id', 'achievement_id'],
    });
    store.createIndex('by_student', 'student_id', { unique: false });
  }

  if (!db.objectStoreNames.contains(STORES.SYNC_OUTBOX)) {
    const store = db.createObjectStore(STORES.SYNC_OUTBOX, {
      keyPath: 'event_id',
    });
    store.createIndex('by_student', 'student_id', { unique: false });
    store.createIndex('by_student_status', ['student_id', 'status'], { unique: false });
    store.createIndex('by_timestamp', 'client_timestamp', { unique: false });
  }
}

export function openDatabase({ name = DB_NAME, version } = {}) {
  if (
    dbInstance &&
    dbInstance.name === name &&
    (version === undefined || dbInstance.version === version)
  ) {
    return Promise.resolve(dbInstance);
  }

  const targetVersion = version ?? DB_VERSION;

  return new Promise((resolve, reject) => {
    let idb;
    try {
      idb = getIndexedDB();
    } catch (err) {
      reject(err);
      return;
    }

    const request = idb.open(name, targetVersion);

    request.onupgradeneeded = (event) => {
      const db = event.target.result;
      createSchema(db);
    };

    request.onblocked = () => {
      reject(new Error('IndexedDB upgrade was blocked by another open tab.'));
    };

    request.onerror = () => {
      reject(request.error || new Error('Failed to open IndexedDB.'));
    };

    request.onsuccess = () => {
      const db = request.result;
      db.onversionchange = () => {
        db.close();
        if (dbInstance === db) dbInstance = null;
      };
      dbInstance = db;
      resolve(db);
    };
  });
}

export function closeDatabase() {
  if (dbInstance) {
    dbInstance.close();
    dbInstance = null;
  }
}

async function withStore(storeName, mode, operation) {
  const db = await openDatabase();
  return new Promise((resolve, reject) => {
    let tx;
    try {
      tx = db.transaction(storeName, mode);
    } catch (err) {
      reject(err);
      return;
    }

    const store = tx.objectStore(storeName);
    let opResult;

    tx.oncomplete = () => resolve(opResult);
    tx.onerror = () =>
      reject(tx.error || new Error(`IndexedDB transaction failed on ${storeName}.`));
    tx.onabort = () =>
      reject(tx.error || new Error(`IndexedDB transaction aborted on ${storeName}.`));

    try {
      operation(store, (val) => {
        opResult = val;
      });
    } catch (err) {
      try {
        tx.abort();
      } catch {
        // ignore abort error
      }
      reject(err);
    }
  });
}

function readRequest(req, setResult) {
  req.onsuccess = () => setResult(req.result);
}

export function isQuotaExceededError(err) {
  return Boolean(
    err &&
      (err.name === 'QuotaExceededError' ||
        err.name === 'NS_ERROR_DOM_QUOTA_REACHED' ||
        err.code === 22 ||
        err.code === 1014)
  );
}

// 1. Downloaded Lessons
export async function saveDownloadedLesson(studentId, lesson) {
  const sid = assertValidStudentId(studentId);
  if (!lesson || typeof lesson !== 'object' || !lesson.id) {
    throw new Error('Lesson must be an object with a valid id.');
  }
  if (lesson.isSynthetic) {
    throw new Error('Cannot persist synthetic lesson data.');
  }
  const language =
    lesson.language ||
    (lesson.titleTe && lesson.title ? 'bilingual' : lesson.titleTe ? 'te' : 'en');
  const grade = lesson.grade || lesson.class || 'Class 8';
  const subject = lesson.subject || 'General';

  const record = {
    ...lesson,
    id: String(lesson.id),
    student_id: sid,
    subject,
    grade,
    language,
    translationGroupId:
      lesson.translationGroupId ?? lesson.translation_group_id ?? null,
    contentNotice: lesson.contentNotice ?? lesson.content_notice ?? null,
    downloaded_at: lesson.downloaded_at || new Date().toISOString(),
    metadata: lesson.metadata || {
      subject,
      grade,
      language,
      version: lesson.version ?? 1,
    },
  };
  await withStore(STORES.DOWNLOADED_LESSONS, 'readwrite', (store, setResult) => {
    readRequest(store.put(record), () => setResult(record));
  });
  return record;
}

export async function getDownloadedLesson(studentId, lessonId) {
  const sid = assertValidStudentId(studentId);
  if (!lessonId) return null;
  const result = await withStore(
    STORES.DOWNLOADED_LESSONS,
    'readonly',
    (store, setResult) => {
      readRequest(store.get([sid, String(lessonId)]), setResult);
    }
  );
  return result || null;
}

export async function getDownloadedLessons(studentId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.DOWNLOADED_LESSONS,
    'readonly',
    (store, setResult) => {
      const idx = store.index('by_student');
      readRequest(idx.getAll(sid), setResult);
    }
  );
  return Array.isArray(result) ? result : [];
}

export async function deleteDownloadedLesson(studentId, lessonId) {
  const sid = assertValidStudentId(studentId);
  if (!lessonId) return false;
  await withStore(STORES.DOWNLOADED_LESSONS, 'readwrite', (store, setResult) => {
    readRequest(store.delete([sid, String(lessonId)]), () => setResult(true));
  });
  return true;
}

// 2. Lesson Progress
export async function saveLessonProgress(studentId, progress) {
  const sid = assertValidStudentId(studentId);
  if (!progress || typeof progress !== 'object' || !progress.lesson_id) {
    throw new Error('Progress record requires lesson_id.');
  }
  const pct = Number(progress.completion_percent ?? progress.progress ?? 0);
  if (Number.isNaN(pct) || pct < 0 || pct > 100) {
    throw new Error('completion_percent must be between 0 and 100.');
  }
  const record = {
    ...progress,
    student_id: sid,
    lesson_id: String(progress.lesson_id),
    completion_percent: Math.round(pct),
    status:
      progress.status ||
      (pct === 100 ? 'completed' : pct > 0 ? 'in_progress' : 'not_started'),
    updated_at: progress.updated_at || new Date().toISOString(),
  };
  await withStore(STORES.LESSON_PROGRESS, 'readwrite', (store, setResult) => {
    readRequest(store.put(record), () => setResult(record));
  });
  return record;
}

export async function getLessonProgress(studentId, lessonId) {
  const sid = assertValidStudentId(studentId);
  if (!lessonId) return null;
  const result = await withStore(
    STORES.LESSON_PROGRESS,
    'readonly',
    (store, setResult) => {
      readRequest(store.get([sid, String(lessonId)]), setResult);
    }
  );
  return result || null;
}

export async function getStudentProgress(studentId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.LESSON_PROGRESS,
    'readonly',
    (store, setResult) => {
      const idx = store.index('by_student');
      readRequest(idx.getAll(sid), setResult);
    }
  );
  return Array.isArray(result) ? result : [];
}

// 3. Quiz Attempts
export async function saveQuizAttempt(studentId, attempt) {
  const sid = assertValidStudentId(studentId);
  if (!attempt || typeof attempt !== 'object' || !attempt.quiz_id) {
    throw new Error('Quiz attempt requires quiz_id.');
  }
  const attemptId =
    attempt.attempt_id ||
    `att_${sid}_${attempt.quiz_id}_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;

  const record = {
    ...attempt,
    attempt_id: String(attemptId),
    student_id: sid,
    quiz_id: String(attempt.quiz_id),
    submitted_at: attempt.submitted_at || new Date().toISOString(),
  };
  await withStore(STORES.QUIZ_ATTEMPTS, 'readwrite', (store, setResult) => {
    readRequest(store.put(record), () => setResult(record));
  });
  return record;
}

export async function getQuizAttempts(studentId, quizId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.QUIZ_ATTEMPTS,
    'readonly',
    (store, setResult) => {
      if (quizId) {
        const idx = store.index('by_student_quiz');
        readRequest(idx.getAll([sid, String(quizId)]), setResult);
      } else {
        const idx = store.index('by_student');
        readRequest(idx.getAll(sid), setResult);
      }
    }
  );
  return Array.isArray(result) ? result : [];
}

// 4. Student Settings
export async function saveStudentSettings(studentId, settings) {
  const sid = assertValidStudentId(studentId);
  if (!settings || typeof settings !== 'object') {
    throw new Error('Settings must be an object.');
  }
  const record = {
    ...settings,
    student_id: sid,
    updated_at: new Date().toISOString(),
  };
  await withStore(STORES.STUDENT_SETTINGS, 'readwrite', (store, setResult) => {
    readRequest(store.put(record), () => setResult(record));
  });
  return record;
}

export async function getStudentSettings(studentId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.STUDENT_SETTINGS,
    'readonly',
    (store, setResult) => {
      readRequest(store.get(sid), setResult);
    }
  );
  return result || null;
}

// 5. Acknowledged Achievements
export async function acknowledgeAchievement(studentId, achievementId, meta = {}) {
  const sid = assertValidStudentId(studentId);
  if (!achievementId || typeof achievementId !== 'string') {
    throw new Error('achievementId is required.');
  }
  const record = {
    ...meta,
    student_id: sid,
    achievement_id: achievementId,
    acknowledged_at: meta.acknowledged_at || new Date().toISOString(),
  };
  await withStore(
    STORES.ACKNOWLEDGED_ACHIEVEMENTS,
    'readwrite',
    (store, setResult) => {
      readRequest(store.put(record), () => setResult(record));
    }
  );
  return record;
}

export async function getAcknowledgedAchievements(studentId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.ACKNOWLEDGED_ACHIEVEMENTS,
    'readonly',
    (store, setResult) => {
      const idx = store.index('by_student');
      readRequest(idx.getAll(sid), setResult);
    }
  );
  return Array.isArray(result) ? result : [];
}

// 6. Sync Outbox
export async function addSyncEvent(studentId, event) {
  const sid = assertValidStudentId(studentId);
  if (
    !event ||
    typeof event !== 'object' ||
    !event.event_id ||
    !event.event_type
  ) {
    throw new Error('Sync event requires event_id and event_type.');
  }
  const record = {
    ...event,
    event_id: String(event.event_id),
    student_id: sid,
    status: 'pending',
    client_timestamp: event.client_timestamp || new Date().toISOString(),
  };
  await withStore(STORES.SYNC_OUTBOX, 'readwrite', (store, setResult) => {
    // store.add enforces unique event_id and fails transaction on duplicate
    readRequest(store.add(record), () => setResult(record));
  });
  return record;
}

export async function getPendingSyncEvents(studentId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.SYNC_OUTBOX,
    'readonly',
    (store, setResult) => {
      const idx = store.index('by_student_status');
      readRequest(idx.getAll([sid, 'pending']), setResult);
    }
  );
  return Array.isArray(result) ? result : [];
}

export async function getSyncOutboxEvents(studentId) {
  const sid = assertValidStudentId(studentId);
  const result = await withStore(
    STORES.SYNC_OUTBOX,
    'readonly',
    (store, setResult) => {
      const idx = store.index('by_student');
      readRequest(idx.getAll(sid), setResult);
    }
  );
  return Array.isArray(result) ? result : [];
}

export async function updateSyncEventStatus(studentId, eventId, status, meta = {}) {
  const sid = assertValidStudentId(studentId);
  if (!eventId || !status) {
    throw new Error('eventId and status are required.');
  }
  return withStore(STORES.SYNC_OUTBOX, 'readwrite', (store, setResult) => {
    const getReq = store.get(String(eventId));
    getReq.onsuccess = () => {
      const existing = getReq.result;
      if (!existing || existing.student_id !== sid) {
        setResult(null);
        return;
      }
      const updated = {
        ...existing,
        ...meta,
        status,
        updated_at: new Date().toISOString(),
      };
      readRequest(store.put(updated), () => setResult(updated));
    };
  });
}

export async function deleteSyncEvents(studentId, eventIds) {
  const sid = assertValidStudentId(studentId);
  if (!Array.isArray(eventIds) || eventIds.length === 0) return 0;

  let deletedCount = 0;
  await withStore(STORES.SYNC_OUTBOX, 'readwrite', (store, setResult) => {
    let remaining = eventIds.length;
    eventIds.forEach((eid) => {
      const getReq = store.get(String(eid));
      getReq.onsuccess = () => {
        const existing = getReq.result;
        if (existing && existing.student_id === sid) {
          const delReq = store.delete(String(eid));
          delReq.onsuccess = () => {
            deletedCount += 1;
            remaining -= 1;
            if (remaining === 0) setResult(deletedCount);
          };
        } else {
          remaining -= 1;
          if (remaining === 0) setResult(deletedCount);
        }
      };
    });
  });
  return deletedCount;
}

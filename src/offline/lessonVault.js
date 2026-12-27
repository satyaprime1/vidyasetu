import { adaptLesson } from '../data/adapters';
import { fetchLessonById } from '../services/api';
import {
  deleteDownloadedLesson,
  getDownloadedLesson,
  getDownloadedLessons,
  isQuotaExceededError,
  isSyntheticStudentId,
  saveDownloadedLesson,
} from './db';

const inFlightDownloads = new Map();

function defaultIsOnline() {
  return typeof navigator !== 'undefined' ? navigator.onLine !== false : true;
}

/**
 * Downloads a complete lesson from the backend API, validates it via adaptLesson,
 * and stores it in IndexedDB scoped to the active student.
 * Deduplicates concurrent requests for the same (studentId, lessonId).
 * Never fabricates a fake successful download when the backend is unreachable.
 */
export async function downloadLessonForOffline(
  studentId,
  lessonOrId,
  {
    fetchLesson = fetchLessonById,
    isOnline = defaultIsOnline(),
    forceRefresh = false,
    signal,
  } = {}
) {
  if (!studentId || isSyntheticStudentId(studentId)) {
    return {
      ok: false,
      error: 'Synthetic demo profiles cannot save offline downloads.',
      error_code: 'synthetic_isolated',
      quotaExceeded: false,
    };
  }

  const lessonId =
    typeof lessonOrId === 'object' && lessonOrId !== null
      ? String(lessonOrId.id || '')
      : String(lessonOrId || '');

  if (!lessonId) {
    return {
      ok: false,
      error: 'A valid lesson ID is required to download.',
      error_code: 'invalid_lesson_id',
      quotaExceeded: false,
    };
  }

  const inflightKey = `${studentId}::${lessonId}`;

  if (signal?.aborted) {
    return {
      ok: false,
      aborted: true,
      error: 'Download cancelled.',
      error_code: 'aborted',
      quotaExceeded: false,
    };
  }

  let entry = inFlightDownloads.get(inflightKey);
  if (!entry) {
    const internalController = new AbortController();
    entry = {
      activeCallers: 0,
      controller: internalController,
      promise: null,
    };

    entry.promise = (async () => {
      try {
        const existing = await getDownloadedLesson(studentId, lessonId);
        if (existing && !forceRefresh) {
          return {
            ok: true,
            alreadyDownloaded: true,
            lesson: existing,
          };
        }

        if (!isOnline) {
          return {
            ok: false,
            error: 'You are offline. Connect to the internet to download this lesson.',
            error_code: 'offline',
            quotaExceeded: false,
          };
        }

        const res = await fetchLesson(lessonId, {
          signal: internalController.signal,
        });

        if (internalController.signal.aborted) {
          return {
            ok: false,
            aborted: true,
            error: 'Download cancelled.',
            error_code: 'aborted',
            quotaExceeded: false,
          };
        }

        if (!res?.ok) {
          return {
            ok: false,
            error: res?.error || 'Failed to retrieve lesson from backend.',
            error_code: res?.error_code || 'download_failed',
            status: res?.status ?? 0,
            quotaExceeded: false,
          };
        }

        const rawLesson = res.data?.lesson || res.data;
        const adapted = adaptLesson(rawLesson);
        if (!adapted.lesson) {
          return {
            ok: false,
            error:
              adapted.errors?.join(' ') ||
              'Received invalid lesson data from server.',
            error_code: 'validation_failed',
            quotaExceeded: false,
          };
        }

        const saved = await saveDownloadedLesson(studentId, {
          ...adapted.lesson,
          downloaded_at: new Date().toISOString(),
        });

        return {
          ok: true,
          alreadyDownloaded: false,
          lesson: saved,
        };
      } catch (err) {
        if (err?.name === 'AbortError' || internalController.signal.aborted) {
          return {
            ok: false,
            aborted: true,
            quotaExceeded: false,
            error: 'Download cancelled.',
            error_code: 'aborted',
          };
        }
        if (isQuotaExceededError(err)) {
          return {
            ok: false,
            quotaExceeded: true,
            error:
              'Device storage quota exceeded. Remove an older downloaded lesson to free space.',
            error_code: 'quota_exceeded',
          };
        }
        return {
          ok: false,
          quotaExceeded: false,
          error: err?.message || 'Failed to save downloaded lesson locally.',
          error_code: 'storage_error',
        };
      } finally {
        if (inFlightDownloads.get(inflightKey) === entry) {
          inFlightDownloads.delete(inflightKey);
        }
      }
    })();

    inFlightDownloads.set(inflightKey, entry);
  }

  entry.activeCallers += 1;

  if (!signal) {
    return entry.promise.finally(() => {
      entry.activeCallers = Math.max(0, entry.activeCallers - 1);
    });
  }

  return new Promise((resolve) => {
    let settled = false;

    const onAbort = () => {
      if (settled) return;
      settled = true;
      entry.activeCallers = Math.max(0, entry.activeCallers - 1);
      if (entry.activeCallers === 0) {
        if (inFlightDownloads.get(inflightKey) === entry) {
          inFlightDownloads.delete(inflightKey);
        }
        entry.controller.abort();
      }
      resolve({
        ok: false,
        aborted: true,
        error: 'Download cancelled.',
        error_code: 'aborted',
        quotaExceeded: false,
      });
    };

    signal.addEventListener('abort', onAbort, { once: true });

    entry.promise.then((result) => {
      if (settled) return;
      settled = true;
      signal.removeEventListener('abort', onAbort);
      entry.activeCallers = Math.max(0, entry.activeCallers - 1);
      resolve(result);
    });
  });
}

/**
 * Loads a lesson for viewing:
 * - Online (non-synthetic): fetches latest from backend and refreshes local copy if already downloaded.
 * - Offline (or backend unreachable): loads downloaded copy from IndexedDB without requiring network.
 * - Fallback: uses bundled lesson if provided, or returns a clear unavailable error.
 */
export async function loadLessonForViewing(
  studentId,
  lessonId,
  {
    fetchLesson = fetchLessonById,
    isOnline = defaultIsOnline(),
    fallbackLesson = null,
    signal,
  } = {}
) {
  const sid = studentId;
  const id = String(lessonId || '');
  const isRealStudent = Boolean(sid && !isSyntheticStudentId(sid));

  if (signal?.aborted) {
    return {
      ok: false,
      aborted: true,
      lesson: null,
      source: 'none',
      contentSource: 'none',
      isOfflineCopy: false,
    };
  }

  if (isOnline && isRealStudent && id) {
    try {
      const res = await fetchLesson(id, { signal });
      if (signal?.aborted) {
        return {
          ok: false,
          aborted: true,
          lesson: null,
          source: 'none',
          contentSource: 'none',
          isOfflineCopy: false,
        };
      }
      if (res?.ok) {
        const rawLesson = res.data?.lesson || res.data;
        const adapted = adaptLesson(rawLesson);
        if (adapted.lesson) {
          try {
            const existing = await getDownloadedLesson(sid, id);
            if (existing) {
              await saveDownloadedLesson(sid, {
                ...adapted.lesson,
                downloaded_at: existing.downloaded_at,
                refreshed_at: new Date().toISOString(),
              });
            }
          } catch {
            // Never block viewing if cache refresh fails (e.g. quota)
          }
          return {
            ok: true,
            lesson: adapted.lesson,
            source: 'network',
            contentSource: 'online',
            isOfflineCopy: false,
          };
        }
      }
    } catch {
      if (signal?.aborted) {
        return {
          ok: false,
          aborted: true,
          lesson: null,
          source: 'none',
          contentSource: 'none',
          isOfflineCopy: false,
        };
      }
      // Fall through to IndexedDB offline copy
    }
  }

  if (isRealStudent && id) {
    try {
      const localLesson = await getDownloadedLesson(sid, id);
      if (localLesson) {
        return {
          ok: true,
          lesson: localLesson,
          source: 'indexeddb',
          contentSource: 'downloaded',
          isOfflineCopy: true,
        };
      }
    } catch {
      // Fall through
    }
  }

  if (fallbackLesson && String(fallbackLesson.id) === id) {
    return {
      ok: true,
      lesson: fallbackLesson,
      source: 'bundled',
      contentSource: 'bundled',
      isOfflineCopy: false,
    };
  }

  return {
    ok: false,
    lesson: null,
    source: 'none',
    contentSource: 'none',
    isOfflineCopy: false,
    error:
      'This lesson is not available offline. Connect to the internet or download it first.',
  };
}

export async function removeDownloadedLesson(studentId, lessonId) {
  if (!studentId || isSyntheticStudentId(studentId) || !lessonId) {
    return false;
  }
  return deleteDownloadedLesson(studentId, lessonId);
}

export async function listDownloadedLessons(studentId) {
  if (!studentId || isSyntheticStudentId(studentId)) {
    return [];
  }
  try {
    return await getDownloadedLessons(studentId);
  } catch {
    return [];
  }
}

export function estimateLessonSizeKb(lesson) {
  if (!lesson) return 0;
  try {
    const bytes = new Blob([JSON.stringify(lesson)]).size;
    return Math.max(1, Math.round(bytes / 1024));
  } catch {
    const len = JSON.stringify(lesson).length;
    return Math.max(1, Math.round(len / 1024));
  }
}

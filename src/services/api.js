/**
 * VidyaSetu Phase 2A: Round 5 API Service Abstraction
 * Aligned strictly with `origin/saicharan:docs/round5/backend/frontend_contract.md`
 * and verified against `origin/saicharan:backend/routes/*.py`.
 *
 * NOTE:
 * - Never returns fabricated success responses when offline or unimplemented.
 * - Synthetic student IDs (`stu_syn_*`, `syn-*`) are blocked from real API calls.
 */

import { isSyntheticStudentId } from '../offline/db';

const DEFAULT_BASE_URL = import.meta.env?.VITE_API_BASE_URL || '';

export const ENDPOINTS_STATUS = {
  health: 'operational',
  authLogin: 'backend_branch_ready',
  authRefresh: 'backend_branch_ready',
  lessons: 'backend_branch_ready',
  lessonDetail: 'backend_branch_ready',
  progress: 'backend_branch_ready',
  quizSubmit: 'backend_branch_ready',
  quizAttempts: 'backend_branch_ready',
  sync: 'backend_branch_ready',
  lessonManifest: 'backend_branch_ready',
  lessonChanges: 'backend_branch_ready',
  recommendations: 'backend_branch_ready',
  insights: 'backend_branch_ready',
  assistant: 'backend_branch_ready',
};

let tokenStore = {
  accessToken: null,
  refreshToken: null,
};
let refreshPromise = null;
let tokenGeneration = 0;
let tokenRefreshListener = null;
let authExpiredListener = null;

export function registerTokenRefreshListener(fn) {
  tokenRefreshListener = typeof fn === 'function' ? fn : null;
  return () => {
    if (tokenRefreshListener === fn) tokenRefreshListener = null;
  };
}

export function registerAuthExpiredListener(fn) {
  authExpiredListener = typeof fn === 'function' ? fn : null;
  return () => {
    if (authExpiredListener === fn) authExpiredListener = null;
  };
}

export function setAuthTokens({ accessToken = null, refreshToken = null } = {}) {
  tokenGeneration += 1;
  refreshPromise = null;
  tokenStore = { accessToken, refreshToken };
}

export function clearAuthTokens() {
  tokenGeneration += 1;
  refreshPromise = null;
  tokenStore = { accessToken: null, refreshToken: null };
}

export function getAuthTokens() {
  return { ...tokenStore };
}

async function rawFetchJson(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), options.timeoutMs || 8000);
  const externalSignal = options.signal;
  const onExternalAbort = () => controller.abort();

  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true });
    }
  }

  try {
    const headers = {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    };
    if (options.requiresAuth && tokenStore.accessToken) {
      headers.Authorization = `Bearer ${tokenStore.accessToken}`;
    }

    const res = await fetch(`${DEFAULT_BASE_URL}${path}`, {
      ...options,
      headers,
      signal: controller.signal,
    });
    const data = await res.json().catch(() => null);

    if (!res.ok) {
      const errorMessage =
        (typeof data?.message === 'string' && data.message) ||
        (typeof data?.error === 'string' && data.error) ||
        (typeof data?.error?.message === 'string' && data.error.message) ||
        `HTTP ${res.status}`;
      return {
        ok: false,
        status: res.status,
        error: errorMessage,
        error_code: data?.error_code || data?.details?.code || data?.error?.code || null,
        request_id: data?.request_id || res.headers?.get?.('X-Request-Id') || null,
        data,
      };
    }
    return {
      ok: true,
      status: res.status,
      request_id: data?.request_id || res.headers?.get?.('X-Request-Id') || null,
      data,
    };
  } catch (err) {
    return {
      ok: false,
      status: 0,
      error:
        err?.name === 'AbortError'
          ? 'Request timed out'
          : err?.message || 'Network error',
      error_code: 'network_error',
      request_id: null,
      offline: typeof navigator !== 'undefined' ? !navigator.onLine : false,
    };
  } finally {
    clearTimeout(timeout);
    if (externalSignal) {
      externalSignal.removeEventListener('abort', onExternalAbort);
    }
  }
}

export async function refreshAuthToken() {
  if (!tokenStore.refreshToken) {
    return { ok: false, status: 401, error: 'No refresh token available.' };
  }
  if (refreshPromise) return refreshPromise;

  const currentRefresh = tokenStore.refreshToken;
  const startGen = tokenGeneration;
  refreshPromise = (async () => {
    const res = await rawFetchJson('/api/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: currentRefresh }),
    });
    if (tokenGeneration !== startGen) {
      refreshPromise = null;
      return {
        ok: false,
        status: 401,
        stale: true,
        error: 'Session changed during token refresh.',
      };
    }
    if (res.ok && res.data?.access_token) {
      const nextRefresh = res.data.refresh_token || null;
      tokenStore = {
        accessToken: res.data.access_token,
        // Always replace rotated refresh token; never reuse the old one
        refreshToken: nextRefresh,
      };
      try {
        tokenRefreshListener?.(nextRefresh);
      } catch {
        // ignore listener errors
      }
    } else {
      clearAuthTokens();
      if (res.status !== 0) {
        try {
          authExpiredListener?.(res);
        } catch {
          // ignore listener errors
        }
      }
    }
    refreshPromise = null;
    return res;
  })();

  return refreshPromise;
}

async function requestJson(path, options = {}) {
  if (options.studentId && isSyntheticStudentId(options.studentId)) {
    return {
      ok: false,
      status: 0,
      error: 'Synthetic student data cannot be sent to backend APIs.',
      error_code: 'synthetic_isolated',
    };
  }

  const res = await rawFetchJson(path, options);
  if (
    !res.ok &&
    res.status === 401 &&
    options.requiresAuth &&
    !options._retried &&
    tokenStore.refreshToken
  ) {
    const refreshed = await refreshAuthToken();
    if (refreshed.ok) {
      return rawFetchJson(path, { ...options, _retried: true });
    }
  }
  return res;
}

// Public endpoints (no Authorization header)
export function checkBackendHealth() {
  return requestJson('/api/health', { method: 'GET' });
}

export function fetchLessons({ subject, grade, page, pageSize, limit, q } = {}) {
  const params = new URLSearchParams();
  if (subject) params.set('subject', subject);
  if (grade) params.set('grade', grade);
  if (page !== undefined) params.set('page', String(page));
  const effectiveLimit = limit !== undefined ? limit : pageSize;
  if (effectiveLimit !== undefined) params.set('limit', String(effectiveLimit));
  if (q) params.set('q', q);
  const query = params.toString();
  return requestJson(query ? `/api/lessons?${query}` : '/api/lessons', {
    method: 'GET',
  });
}

export function fetchLessonById(lessonId, { signal } = {}) {
  return requestJson(`/api/lessons/${encodeURIComponent(lessonId)}`, {
    method: 'GET',
    signal,
  });
}

export function fetchLessonManifest() {
  return requestJson('/api/sync/lessons/manifest', { method: 'GET' });
}

export function fetchLessonChanges(sinceVersion) {
  const params = new URLSearchParams();
  if (sinceVersion !== undefined) params.set('since_version', String(sinceVersion));
  return requestJson(`/api/sync/lessons/changes?${params.toString()}`, {
    method: 'GET',
  });
}

// Auth endpoints
export function enrollStudentApi({ enrollment_token, username, password }) {
  return rawFetchJson('/api/auth/enroll', {
    method: 'POST',
    body: JSON.stringify({ enrollment_token, username, password }),
  });
}

export async function loginStudent({ username, password }) {
  const res = await rawFetchJson('/api/auth/login', {
    method: 'POST',
    body: JSON.stringify({ username, password }),
  });
  if (res.ok && res.data?.access_token) {
    setAuthTokens({
      accessToken: res.data.access_token,
      refreshToken: res.data.refresh_token || null,
    });
  }
  return res;
}

export function logoutStudentApi(refreshToken = null) {
  return rawFetchJson('/api/auth/logout', {
    method: 'POST',
    requiresAuth: true,
    timeoutMs: 3000,
    body: JSON.stringify(refreshToken ? { refresh_token: refreshToken } : {}),
  });
}

// Student-scoped endpoints (require Authorization: Bearer <access_token>)
export function saveLessonProgress(payload) {
  return requestJson('/api/progress', {
    method: 'POST',
    requiresAuth: true,
    studentId: payload?.student_id,
    body: JSON.stringify(payload),
  });
}

export function submitQuiz(payload) {
  return requestJson('/api/quiz/submit', {
    method: 'POST',
    requiresAuth: true,
    studentId: payload?.student_id,
    body: JSON.stringify(payload),
  });
}

export function fetchQuizAttempts(studentId) {
  return requestJson('/api/quiz/attempts', {
    method: 'GET',
    requiresAuth: true,
    studentId,
  });
}

export function syncOfflineEvents(payload) {
  return requestJson('/api/sync', {
    method: 'POST',
    requiresAuth: true,
    studentId: payload?.student_id,
    body: JSON.stringify(payload),
  });
}

export function resolveSyncConflict(studentId, eventId, resolution) {
  return requestJson(
    `/api/sync/conflicts/${encodeURIComponent(eventId)}/resolve`,
    {
      method: 'POST',
      requiresAuth: true,
      studentId,
      body: JSON.stringify({
        student_id: studentId,
        resolution,
      }),
    }
  );
}

export function fetchRecommendations(studentId) {
  return requestJson('/api/recommendations', {
    method: 'GET',
    requiresAuth: true,
    studentId,
  });
}

export function fetchTextbooks() {
  return requestJson('/api/textbooks', {
    method: 'GET',
  });
}

export function fetchTextbookTopic(bookId, chapterId, topicId) {
  return requestJson(
    `/api/textbooks/${encodeURIComponent(bookId)}/chapters/${encodeURIComponent(
      chapterId
    )}/topics/${encodeURIComponent(topicId)}`,
    { method: 'GET' }
  );
}

export function getChapterDownloadUrl(bookId, chapterId) {
  return `${DEFAULT_BASE_URL}/api/textbooks/${encodeURIComponent(
    bookId
  )}/chapters/${encodeURIComponent(chapterId)}/download`;
}

export function fetchChapterTest(
  bookId,
  chapterId,
  { language = 'en', forceRefresh = false } = {}
) {
  return requestJson(
    `/api/textbooks/${encodeURIComponent(bookId)}/chapters/${encodeURIComponent(
      chapterId
    )}/test`,
    {
      method: 'POST',
      timeoutMs: 45000,
      body: JSON.stringify({
        language: language === 'te' ? 'te' : 'en',
        force_refresh: Boolean(forceRefresh),
      }),
    }
  );
}

export function fetchChapterTestsBundle({ language } = {}) {
  const qs = language ? `?language=${encodeURIComponent(language)}` : '';
  return requestJson(`/api/textbooks/tests/bundle${qs}`, {
    method: 'GET',
    timeoutMs: 10000,
  });
}

export function fetchStudentInsights(studentId) {
  const params = new URLSearchParams({ student_id: String(studentId) });
  return requestJson(`/api/insights?${params.toString()}`, {
    method: 'GET',
    requiresAuth: true,
    studentId,
  });
}

export function askBackendAssistant(payload) {
  return requestJson('/api/assistant', {
    method: 'POST',
    requiresAuth: true,
    timeoutMs: 20000,
    studentId: payload?.student_id,
    body: JSON.stringify(payload),
  });
}

export function askAssistant({
  message,
  question,
  language = 'bilingual',
  lesson_id,
  lesson_context,
  subject_context,
  mode,
  student_id,
} = {}) {
  const normalizedQuestion = String(question ?? message ?? '').trim();
  const normalizedLang =
    language === 'en' || language === 'te' || language === 'bilingual'
      ? language
      : 'bilingual';

  const body = {
    question: normalizedQuestion,
    language: normalizedLang,
  };

  if (student_id) {
    body.student_id = String(student_id);
  }
  if (subject_context) {
    body.subject_context = String(subject_context);
  }

  // Backend /api/assistant requires lesson_id to be a positive integer;
  // for local string IDs (e.g. "math-rational-numbers"), send lesson_context instead.
  const numericLessonId =
    lesson_id !== undefined &&
    lesson_id !== null &&
    /^\d+$/.test(String(lesson_id).trim())
      ? Number(String(lesson_id).trim())
      : null;

  if (numericLessonId && numericLessonId > 0) {
    body.lesson_id = numericLessonId;
  } else if (lesson_context !== undefined && lesson_context !== null) {
    body.lesson_context = lesson_context;
  }

  if (mode) {
    body.mode = mode;
  }

  return requestJson('/api/assistant', {
    method: 'POST',
    requiresAuth: true,
    timeoutMs: 20000,
    studentId: student_id,
    body: JSON.stringify(body),
  });
}

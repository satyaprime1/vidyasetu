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

export function setAuthTokens({ accessToken = null, refreshToken = null } = {}) {
  tokenStore = { accessToken, refreshToken };
}

export function clearAuthTokens() {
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
      return {
        ok: false,
        status: res.status,
        error: data?.message || data?.error || `HTTP ${res.status}`,
        error_code: data?.error_code || data?.details?.code || null,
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
  refreshPromise = (async () => {
    const res = await rawFetchJson('/api/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: currentRefresh }),
    });
    if (res.ok && res.data?.access_token) {
      setAuthTokens({
        accessToken: res.data.access_token,
        // Always replace rotated refresh token; never reuse the old one
        refreshToken: res.data.refresh_token || null,
      });
    } else {
      clearAuthTokens();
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

export function fetchLessons({ subject, grade = 'Class 8', page, limit, pageSize } = {}) {
  const params = new URLSearchParams();
  if (subject) params.set('subject', subject);
  if (grade) params.set('grade', grade);
  if (page !== undefined) params.set('page', String(page));
  const resolvedLimit = limit ?? pageSize;
  if (resolvedLimit !== undefined) params.set('limit', String(resolvedLimit));
  return requestJson(`/api/lessons?${params.toString()}`, { method: 'GET' });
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

export function fetchRecommendations(studentId) {
  return requestJson('/api/recommendations', {
    method: 'GET',
    requiresAuth: true,
    studentId,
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
    studentId: payload?.student_id,
    body: JSON.stringify(payload),
  });
}

export function askAssistant({
  message,
  language = 'en',
  lesson_id,
  lesson_context,
  subject_context,
  mode,
  student_id,
} = {}) {
  const payload = {
    question: message,
    message,
    language: language === 'te' ? 'te' : language === 'bilingual' ? 'bilingual' : 'en',
    student_id,
  };
  if (lesson_id !== undefined && lesson_id !== null && /^\d+$/.test(String(lesson_id))) {
    payload.lesson_id = Number(lesson_id);
  }
  if (lesson_context) payload.lesson_context = lesson_context;
  if (subject_context) payload.subject_context = subject_context;
  if (mode) payload.mode = mode;

  return askBackendAssistant(payload);
}

// Round 8 Student Notifications API
export function syncStudentNotifications(studentId) {
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/notifications/sync`,
    {
      method: 'POST',
      requiresAuth: true,
      studentId,
      body: JSON.stringify({}),
    }
  );
}

export function fetchStudentNotifications(studentId, { unreadOnly = false } = {}) {
  const params = new URLSearchParams();
  if (unreadOnly) params.set('unread_only', 'true');
  const qs = params.toString();
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/notifications${qs ? `?${qs}` : ''}`,
    {
      method: 'GET',
      requiresAuth: true,
      studentId,
    }
  );
}

export function markNotificationRead(studentId, notificationId) {
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/notifications/${encodeURIComponent(notificationId)}/read`,
    {
      method: 'PATCH',
      requiresAuth: true,
      studentId,
    }
  );
}

export function markAllNotificationsRead(studentId) {
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/notifications/read-all`,
    {
      method: 'POST',
      requiresAuth: true,
      studentId,
      body: JSON.stringify({}),
    }
  );
}

export function fetchNotificationPreferences(studentId) {
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/notification-preferences`,
    {
      method: 'GET',
      requiresAuth: true,
      studentId,
    }
  );
}

export function updateNotificationPreferences(studentId, preferences) {
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/notification-preferences`,
    {
      method: 'PUT',
      requiresAuth: true,
      studentId,
      body: JSON.stringify(preferences || {}),
    }
  );
}

// Round 8 Multimodal Studio API
export function fetchMultimodalManifest(packageId) {
  return requestJson(
    `/api/v1/multimodal/packages/${encodeURIComponent(packageId)}/manifest`,
    {
      method: 'GET',
      requiresAuth: true,
    }
  );
}

export function fetchMultimodalSyncUpdates({ sinceVersion } = {}) {
  const params = new URLSearchParams();
  if (sinceVersion !== undefined) params.set('since_version', String(sinceVersion));
  const qs = params.toString();
  return requestJson(`/api/v1/multimodal/sync/updates${qs ? `?${qs}` : ''}`, {
    method: 'GET',
    requiresAuth: true,
  });
}

export function recordMultimodalActivity(studentId, activity) {
  return requestJson(
    `/api/v1/students/${encodeURIComponent(studentId)}/multimodal-activities`,
    {
      method: 'POST',
      requiresAuth: true,
      studentId,
      body: JSON.stringify(activity || {}),
    }
  );
}

// Round 9 Data Governance API
export function fetchStudentGovernancePreview(studentId) {
  return requestJson(
    `/api/v1/governance/students/${encodeURIComponent(studentId)}/preview`,
    {
      method: 'GET',
      requiresAuth: true,
      studentId,
    }
  );
}

/**
 * VidyaSetu API Service Abstraction
 * Aligned strictly with `backend/API_CONTRACT.md` on `origin/saicharan`.
 *
 * NOTE: Only `/api/health` is operational in Round 1.
 * All other endpoints are planned and must NOT return fabricated success responses.
 */

const DEFAULT_BASE_URL = import.meta.env?.VITE_API_BASE_URL || '';

export const ENDPOINTS_STATUS = {
  health: 'operational',
  lessons: 'planned',
  lessonDetail: 'planned',
  progress: 'planned',
  sync: 'planned',
  insights: 'planned',
  assistant: 'planned',
};

async function requestJson(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), options.timeoutMs || 8000);

  try {
    const res = await fetch(`${DEFAULT_BASE_URL}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
      ...options,
      signal: controller.signal,
    });
    const data = await res.json().catch(() => null);
    if (!res.ok) {
      return {
        ok: false,
        status: res.status,
        error: data?.message || `HTTP ${res.status}`,
        data,
      };
    }
    return { ok: true, status: res.status, data };
  } catch (err) {
    return {
      ok: false,
      status: 0,
      error: err?.name === 'AbortError' ? 'Request timed out' : err?.message || 'Network error',
      offline: typeof navigator !== 'undefined' ? !navigator.onLine : false,
    };
  } finally {
    clearTimeout(timeout);
  }
}

export function checkBackendHealth() {
  return requestJson('/api/health', { method: 'GET' });
}

export function fetchLessons({ subject, grade = 'Class 8' } = {}) {
  const params = new URLSearchParams();
  if (subject) params.set('subject', subject);
  if (grade) params.set('grade', grade);
  return requestJson(`/api/lessons?${params.toString()}`, { method: 'GET' });
}

export function fetchLessonById(id) {
  return requestJson(`/api/lessons/${encodeURIComponent(id)}`, { method: 'GET' });
}

export function saveLessonProgress(payload) {
  return requestJson('/api/progress', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function syncOfflineEvents(payload) {
  return requestJson('/api/sync', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export function fetchStudentInsights(studentId) {
  const params = new URLSearchParams({ student_id: String(studentId) });
  return requestJson(`/api/insights?${params.toString()}`, { method: 'GET' });
}

export function askBackendAssistant(payload) {
  return requestJson('/api/assistant', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

import {
  loginStudent,
  enrollStudentApi,
  refreshAuthToken,
  setAuthTokens,
  clearAuthTokens,
  getAuthTokens,
} from './api';

const SESSION_KEY = 'vidyasetu_auth_session';

function getStorage() {
  if (typeof globalThis !== 'undefined' && globalThis.sessionStorage) {
    return globalThis.sessionStorage;
  }
  return null;
}

export function normalizeAuthStudent(account) {
  if (!account || typeof account !== 'object') return null;
  const id = String(
    account.student_id || account.account_id || account.id || account.username || ''
  );
  if (!id) return null;
  const name = account.name || account.full_name || account.username || 'Student';
  const parts = String(name).trim().split(/\s+/);
  const initials =
    parts.length >= 2
      ? `${parts[0][0]}${parts[1][0]}`.toUpperCase()
      : String(name).slice(0, 2).toUpperCase();

  return {
    id,
    username: account.username || id,
    name,
    firstName: parts[0] || 'Student',
    grade: account.grade || 'Class 8',
    school: account.school || 'VidyaSetu Student',
    avatarInitials: initials,
    streakDays: typeof account.streak_days === 'number' ? account.streak_days : 0,
    dailyGoalMinutes:
      typeof account.daily_goal_minutes === 'number'
        ? account.daily_goal_minutes
        : 45,
    role: account.role || 'student',
    isAuthenticated: true,
  };
}

function saveSessionMeta(student, refreshToken) {
  const storage = getStorage();
  if (!storage) return;
  try {
    // Store only non-secret student summary + refreshToken in sessionStorage (never IndexedDB, never password)
    storage.setItem(
      SESSION_KEY,
      JSON.stringify({
        student,
        refreshToken: refreshToken || null,
      })
    );
  } catch {
    // ignore storage errors
  }
}

export function clearSessionMeta() {
  const storage = getStorage();
  if (!storage) return;
  try {
    storage.removeItem(SESSION_KEY);
  } catch {
    // ignore
  }
}

export function getStoredSessionMeta() {
  const storage = getStorage();
  if (!storage) return null;
  try {
    const raw = storage.getItem(SESSION_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export async function loginWithCredentials({ username, password }) {
  if (!username?.trim() || !password) {
    return { ok: false, error: 'Username and password are required.' };
  }

  const res = await loginStudent({
    username: username.trim(),
    password,
  });

  if (!res.ok) {
    return {
      ok: false,
      status: res.status,
      error: res.error || 'Invalid credentials.',
      error_code: res.error_code,
    };
  }

  const student = normalizeAuthStudent(res.data?.student || { username });
  if (!student) {
    clearAuthTokens();
    return { ok: false, error: 'Invalid student account response from server.' };
  }

  saveSessionMeta(student, res.data?.refresh_token || null);
  return { ok: true, student };
}

export async function enrollNewStudent({ enrollment_token, username, password }) {
  if (!enrollment_token?.trim() || !username?.trim() || !password) {
    return {
      ok: false,
      error: 'Enrollment token, username, and password are required.',
    };
  }

  const res = await enrollStudentApi({
    enrollment_token: enrollment_token.trim(),
    username: username.trim(),
    password,
  });

  if (!res.ok) {
    return {
      ok: false,
      status: res.status,
      error: res.error || 'Enrollment failed.',
      error_code: res.error_code,
    };
  }

  return { ok: true, account: res.data?.account || null };
}

export async function restoreSession() {
  const meta = getStoredSessionMeta();
  if (!meta?.student || !meta?.refreshToken) {
    return { ok: false, student: null };
  }

  setAuthTokens({ accessToken: null, refreshToken: meta.refreshToken });
  const refreshed = await refreshAuthToken();

  if (!refreshed.ok) {
    clearAuthTokens();
    clearSessionMeta();
    return { ok: false, student: null, expired: true };
  }

  const nextTokens = getAuthTokens();
  saveSessionMeta(meta.student, nextTokens.refreshToken);
  return { ok: true, student: meta.student };
}

export function logoutSession() {
  clearAuthTokens();
  clearSessionMeta();
}

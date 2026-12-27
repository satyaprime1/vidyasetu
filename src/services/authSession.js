import {
  loginStudent,
  logoutStudentApi,
  enrollStudentApi,
  refreshAuthToken,
  registerTokenRefreshListener,
  setAuthTokens,
  clearAuthTokens,
  getAuthTokens,
} from './api';
import {
  getDeviceProfile,
  registerDeviceProfile,
  verifyProfilePin,
} from './deviceProfiles';

const SESSION_KEY = 'vidyasetu_auth_session';
const SAFE_PAGES = new Set([
  'dashboard',
  'my-learning',
  'explore',
  'concept-lab',
  'quizzes',
  'ai-assistant',
  'progress',
  'settings',
]);

export function sanitizeSafePage(page) {
  return SAFE_PAGES.has(page) ? page : 'dashboard';
}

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

function saveSessionMeta(student, refreshToken, extra = {}) {
  const storage = getStorage();
  if (!storage) return;
  try {
    const prev = getStoredSessionMeta() || {};
    // Store only non-secret student summary + refreshToken in sessionStorage (never IndexedDB, never password/PIN)
    storage.setItem(
      SESSION_KEY,
      JSON.stringify({
        student,
        refreshToken: refreshToken ?? null,
        offlineUnlocked: Boolean(extra.offlineUnlocked),
        locked: Boolean(extra.locked),
        lastSafePage: sanitizeSafePage(
          extra.lastSafePage ?? prev.lastSafePage ?? 'dashboard'
        ),
      })
    );
  } catch {
    // ignore storage errors
  }
}

registerTokenRefreshListener((nextRefreshToken) => {
  const meta = getStoredSessionMeta();
  if (!meta?.student) return;
  saveSessionMeta(meta.student, nextRefreshToken, {
    offlineUnlocked: false,
    locked: Boolean(meta.locked),
    lastSafePage: meta.lastSafePage,
  });
});

export function updateLastSafePage(page) {
  const meta = getStoredSessionMeta();
  if (!meta?.student) return;
  saveSessionMeta(meta.student, meta.refreshToken, {
    offlineUnlocked: meta.offlineUnlocked,
    locked: Boolean(meta.locked),
    lastSafePage: sanitizeSafePage(page),
  });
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

  await registerDeviceProfile(student, null);
  saveSessionMeta(student, res.data?.refresh_token || null, {
    offlineUnlocked: false,
    locked: false,
  });
  return { ok: true, student };
}

export async function unlockProfileWithPin(studentId, pin) {
  const verified = await verifyProfilePin(studentId, pin);
  if (!verified.ok) {
    return verified;
  }

  const student = verified.student;
  const meta = getStoredSessionMeta();
  // Strict ownership check: never reuse another student's refreshToken
  const sameStudentRefreshToken =
    meta?.student?.id === student.id ? meta.refreshToken || null : null;

  if (meta?.student?.id && meta.student.id !== student.id) {
    clearSessionMeta();
    clearAuthTokens();
  }

  const isOnline =
    typeof navigator === 'undefined' ? true : navigator.onLine !== false;

  let networkUnreachable = !isOnline;
  if (isOnline && sameStudentRefreshToken) {
    setAuthTokens({ accessToken: null, refreshToken: sameStudentRefreshToken });
    const refreshed = await refreshAuthToken();
    if (refreshed.ok) {
      const nextTokens = getAuthTokens();
      const authStudent = {
        ...student,
        isAuthenticated: true,
        offlineUnlocked: false,
      };
      saveSessionMeta(authStudent, nextTokens.refreshToken, {
        offlineUnlocked: false,
        locked: false,
      });
      return {
        ok: true,
        student: authStudent,
        offlineUnlocked: false,
        lastSafePage: sanitizeSafePage(meta?.lastSafePage),
      };
    }
    if (refreshed.status === 0) {
      networkUnreachable = true;
    }
    clearAuthTokens();
  }

  // Offline unlock: keep tokenStore empty (no API access), but preserve matching
  // student's refreshToken in sessionStorage only when offline/network-unreachable (status 0).
  clearAuthTokens();
  const preservedRefresh = networkUnreachable ? sameStudentRefreshToken : null;
  saveSessionMeta(student, preservedRefresh, {
    offlineUnlocked: true,
    locked: false,
  });
  return {
    ok: true,
    student,
    offlineUnlocked: true,
    lastSafePage: sanitizeSafePage(
      meta?.student?.id === student.id ? meta?.lastSafePage : 'dashboard'
    ),
  };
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
  if (!meta?.student) {
    return { ok: false, student: null };
  }

  const lastSafePage = sanitizeSafePage(meta.lastSafePage);

  if (meta.locked) {
    clearAuthTokens();
    return {
      ok: false,
      locked: true,
      offline: typeof navigator !== 'undefined' ? navigator.onLine === false : false,
      student: meta.student,
      lastSafePage,
    };
  }

  if (!meta.refreshToken) {
    // Offline-unlocked sessions always require PIN re-entry after browser restart
    clearAuthTokens();
    const profile = getDeviceProfile(meta.student.id);
    if (profile?.hasPin) {
      return {
        ok: false,
        locked: true,
        offline: true,
        student: meta.student,
        lastSafePage,
      };
    }
    clearSessionMeta();
    return { ok: false, student: null };
  }

  setAuthTokens({ accessToken: null, refreshToken: meta.refreshToken });
  const refreshed = await refreshAuthToken();

  if (!refreshed.ok) {
    clearAuthTokens();
    if (refreshed.status === 0) {
      // Offline / network unreachable: allow PIN unlock if profile has a PIN
      return {
        ok: false,
        locked: true,
        offline: true,
        student: meta.student,
        lastSafePage,
      };
    }
    clearSessionMeta();
    return { ok: false, student: null, expired: true };
  }

  const nextTokens = getAuthTokens();
  saveSessionMeta(meta.student, nextTokens.refreshToken, {
    offlineUnlocked: false,
    locked: false,
    lastSafePage,
  });
  return { ok: true, student: meta.student, lastSafePage };
}

export function lockSession(currentPage = 'dashboard') {
  const meta = getStoredSessionMeta();
  clearAuthTokens();
  if (meta?.student) {
    saveSessionMeta(meta.student, meta.refreshToken, {
      offlineUnlocked: meta.offlineUnlocked,
      locked: true,
      lastSafePage: sanitizeSafePage(currentPage),
    });
  }
}

export function logoutSession() {
  const tokens = getAuthTokens();
  const meta = getStoredSessionMeta();
  const rt = tokens.refreshToken || meta?.refreshToken || null;
  if (tokens.accessToken || rt) {
    try {
      void logoutStudentApi(rt).catch(() => {});
    } catch {
      // best-effort backend revocation
    }
  }
  clearAuthTokens();
  clearSessionMeta();
}

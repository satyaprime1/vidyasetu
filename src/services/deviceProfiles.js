/**
 * VidyaSetu Shared Device & Multi-User Profile Store
 *
 * Security model:
 * - Stores ONLY non-secret student summary + salted PBKDF2-SHA256 PIN hash in localStorage.
 * - Never stores plaintext PINs, passwords, or long-lived server tokens.
 * - Local PIN unlock grants offline local access ONLY; server APIs still require valid JWTs.
 */

const PROFILES_KEY = 'vidyasetu_device_profiles_v1';
export const PBKDF2_ITERATIONS = 120000;
const SALT_BYTES = 16;

// Escalating cooldowns (in ms) after consecutive failed PIN attempts:
// 1-2 fails -> 0ms, 3 -> 15s, 4 -> 60s, 5+ -> 300s (5 min)
const COOLDOWN_BY_ATTEMPT = {
  3: 15_000,
  4: 60_000,
};
const MAX_COOLDOWN_MS = 300_000;

function getLocalStorage() {
  if (typeof globalThis !== 'undefined' && globalThis.localStorage) {
    return globalThis.localStorage;
  }
  return null;
}

function getCrypto() {
  if (typeof globalThis !== 'undefined' && globalThis.crypto?.subtle) {
    return globalThis.crypto;
  }
  throw new Error('Web Crypto API is not available in this environment.');
}

function bytesToBase64(bytes) {
  let binary = '';
  for (let i = 0; i < bytes.length; i += 1) {
    binary += String.fromCharCode(bytes[i]);
  }
  return btoa(binary);
}

function base64ToBytes(b64) {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

function constantTimeEqual(a, b) {
  if (typeof a !== 'string' || typeof b !== 'string' || a.length !== b.length) {
    return false;
  }
  let diff = 0;
  for (let i = 0; i < a.length; i += 1) {
    diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return diff === 0;
}

export function isValidFourDigitPin(pin) {
  return typeof pin === 'string' && /^\d{4}$/.test(pin);
}

export async function derivePinHash(pin, saltBase64, iterations = PBKDF2_ITERATIONS) {
  const cryptoObj = getCrypto();
  const encoder = new TextEncoder();
  const keyMaterial = await cryptoObj.subtle.importKey(
    'raw',
    encoder.encode(pin),
    { name: 'PBKDF2' },
    false,
    ['deriveBits']
  );
  const saltBytes = base64ToBytes(saltBase64);
  const derivedBits = await cryptoObj.subtle.deriveBits(
    {
      name: 'PBKDF2',
      salt: saltBytes,
      iterations,
      hash: 'SHA-256',
    },
    keyMaterial,
    256
  );
  return bytesToBase64(new Uint8Array(derivedBits));
}

function readProfilesMap() {
  const storage = getLocalStorage();
  if (!storage) return {};
  try {
    const raw = storage.getItem(PROFILES_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeProfilesMap(map) {
  const storage = getLocalStorage();
  if (!storage) return;
  try {
    storage.setItem(PROFILES_KEY, JSON.stringify(map));
  } catch {
    // ignore storage quota errors
  }
}

export function listDeviceProfiles() {
  const map = readProfilesMap();
  return Object.values(map)
    .map((p) => ({
      id: p.id,
      username: p.username,
      name: p.name,
      firstName: p.firstName,
      grade: p.grade,
      school: p.school,
      avatarInitials: p.avatarInitials,
      streakDays: p.streakDays ?? 0,
      dailyGoalMinutes: p.dailyGoalMinutes ?? 45,
      hasPin: Boolean(p.pinHash && p.pinSalt),
      failedAttempts: p.failedAttempts ?? 0,
      lockedUntil: p.lockedUntil ?? null,
      lastActiveAt: p.lastActiveAt ?? null,
    }))
    .sort((a, b) => (b.lastActiveAt || '').localeCompare(a.lastActiveAt || ''));
}

export function getDeviceProfile(studentId) {
  if (!studentId) return null;
  const map = readProfilesMap();
  const p = map[String(studentId)];
  if (!p) return null;
  return {
    id: p.id,
    username: p.username,
    name: p.name,
    firstName: p.firstName,
    grade: p.grade,
    school: p.school,
    avatarInitials: p.avatarInitials,
    streakDays: p.streakDays ?? 0,
    dailyGoalMinutes: p.dailyGoalMinutes ?? 45,
    hasPin: Boolean(p.pinHash && p.pinSalt),
    failedAttempts: p.failedAttempts ?? 0,
    lockedUntil: p.lockedUntil ?? null,
    lastActiveAt: p.lastActiveAt ?? null,
  };
}

export async function registerDeviceProfile(student, pin = null) {
  if (!student?.id) {
    return { ok: false, error: 'Valid student profile is required.' };
  }
  const map = readProfilesMap();
  const existing = map[String(student.id)] || {};

  let pinHash = existing.pinHash || null;
  let pinSalt = existing.pinSalt || null;
  let pinIterations = existing.pinIterations || PBKDF2_ITERATIONS;

  if (pin !== null && pin !== undefined) {
    if (!isValidFourDigitPin(pin)) {
      return { ok: false, error: 'PIN must be exactly 4 digits.' };
    }
    const cryptoObj = getCrypto();
    const saltBytes = new Uint8Array(SALT_BYTES);
    cryptoObj.getRandomValues(saltBytes);
    pinSalt = bytesToBase64(saltBytes);
    pinIterations = PBKDF2_ITERATIONS;
    pinHash = await derivePinHash(pin, pinSalt, pinIterations);
  }

  map[String(student.id)] = {
    id: String(student.id),
    username: student.username || String(student.id),
    name: student.name || 'Student',
    firstName: student.firstName || (student.name || 'Student').split(' ')[0],
    grade: student.grade || 'Class 8',
    school: student.school || 'VidyaSetu Student',
    avatarInitials:
      student.avatarInitials ||
      String(student.name || 'ST').slice(0, 2).toUpperCase(),
    streakDays: typeof student.streakDays === 'number' ? student.streakDays : 0,
    dailyGoalMinutes:
      typeof student.dailyGoalMinutes === 'number'
        ? student.dailyGoalMinutes
        : 45,
    pinHash,
    pinSalt,
    pinIterations,
    failedAttempts: 0,
    lockedUntil: null,
    lastActiveAt: new Date().toISOString(),
  };

  writeProfilesMap(map);
  return { ok: true, profile: getDeviceProfile(student.id) };
}

export async function verifyProfilePin(studentId, pin, nowMs = Date.now()) {
  if (!studentId) {
    return { ok: false, error: 'Student profile is required.' };
  }
  const map = readProfilesMap();
  const record = map[String(studentId)];
  if (!record || !record.pinHash || !record.pinSalt) {
    return {
      ok: false,
      error: 'No offline PIN is set for this profile. Please sign in online.',
      error_code: 'pin_not_set',
    };
  }

  if (record.lockedUntil && nowMs < record.lockedUntil) {
    const remainingSec = Math.ceil((record.lockedUntil - nowMs) / 1000);
    return {
      ok: false,
      error: `Too many incorrect PIN attempts. Try again in ${remainingSec}s.`,
      error_code: 'pin_locked',
      retryAfterSeconds: remainingSec,
      lockedUntil: record.lockedUntil,
    };
  }

  if (!isValidFourDigitPin(pin)) {
    return { ok: false, error: 'Enter a valid 4-digit PIN.' };
  }

  const candidateHash = await derivePinHash(
    pin,
    record.pinSalt,
    record.pinIterations || PBKDF2_ITERATIONS
  );

  if (constantTimeEqual(candidateHash, record.pinHash)) {
    record.failedAttempts = 0;
    record.lockedUntil = null;
    record.lastActiveAt = new Date(nowMs).toISOString();
    map[String(studentId)] = record;
    writeProfilesMap(map);
    return {
      ok: true,
      student: {
        ...getDeviceProfile(studentId),
        role: 'student',
        isAuthenticated: false,
        offlineUnlocked: true,
      },
    };
  }

  const attempts = (record.failedAttempts || 0) + 1;
  record.failedAttempts = attempts;
  const cooldownMs =
    attempts >= 5 ? MAX_COOLDOWN_MS : COOLDOWN_BY_ATTEMPT[attempts] || 0;
  record.lockedUntil = cooldownMs > 0 ? nowMs + cooldownMs : null;
  map[String(studentId)] = record;
  writeProfilesMap(map);

  if (cooldownMs > 0) {
    const waitSec = Math.ceil(cooldownMs / 1000);
    return {
      ok: false,
      error: `Incorrect PIN. Locked for ${waitSec}s after ${attempts} failed attempts.`,
      error_code: 'pin_locked',
      failedAttempts: attempts,
      retryAfterSeconds: waitSec,
      lockedUntil: record.lockedUntil,
    };
  }

  return {
    ok: false,
    error: `Incorrect PIN (${attempts} failed attempt${attempts > 1 ? 's' : ''}).`,
    error_code: 'invalid_pin',
    failedAttempts: attempts,
  };
}

/**
 * Removes a student's local device profile & PIN from the picker.
 * Intentionally preserves all IndexedDB lesson progress, quiz attempts, and pending sync_outbox events.
 */
export function removeDeviceProfile(studentId) {
  if (!studentId) return false;
  const map = readProfilesMap();
  if (!map[String(studentId)]) return false;
  delete map[String(studentId)];
  writeProfilesMap(map);
  return true;
}

export function clearAllDeviceProfiles() {
  const storage = getLocalStorage();
  if (!storage) return;
  try {
    storage.removeItem(PROFILES_KEY);
  } catch {
    // ignore
  }
}

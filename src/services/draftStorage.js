/**
 * Student-scoped draft persistence in sessionStorage for surviving lock/unlock
 * without leaving sensitive DOM content mounted while locked.
 */

const DRAFT_PREFIX = 'vidyasetu_student_drafts_v1:';

function getSessionStorage() {
  if (typeof globalThis !== 'undefined' && globalThis.sessionStorage) {
    return globalThis.sessionStorage;
  }
  return null;
}

function readDrafts(studentId) {
  if (!studentId) return {};
  const storage = getSessionStorage();
  if (!storage) return {};
  try {
    const raw = storage.getItem(`${DRAFT_PREFIX}${studentId}`);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeDrafts(studentId, drafts) {
  if (!studentId) return;
  const storage = getSessionStorage();
  if (!storage) return;
  try {
    storage.setItem(`${DRAFT_PREFIX}${studentId}`, JSON.stringify(drafts));
  } catch {
    // ignore storage quota errors
  }
}

export function saveQuizDraft(studentId, draft) {
  if (!studentId) return;
  const drafts = readDrafts(studentId);
  drafts.quiz = draft;
  writeDrafts(studentId, drafts);
}

export function loadQuizDraft(studentId) {
  return readDrafts(studentId).quiz || null;
}

export function saveAssistantDraft(studentId, draft) {
  if (!studentId) return;
  const drafts = readDrafts(studentId);
  drafts.assistant = draft;
  writeDrafts(studentId, drafts);
}

export function loadAssistantDraft(studentId) {
  return readDrafts(studentId).assistant || null;
}

export function clearStudentDrafts(studentId) {
  if (!studentId) return;
  const storage = getSessionStorage();
  if (!storage) return;
  try {
    storage.removeItem(`${DRAFT_PREFIX}${studentId}`);
  } catch {
    // ignore
  }
}

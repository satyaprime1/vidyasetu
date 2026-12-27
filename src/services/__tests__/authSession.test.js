import { describe, it, expect, beforeEach, vi } from 'vitest';
import {
  loginWithCredentials,
  enrollNewStudent,
  restoreSession,
  logoutSession,
  getStoredSessionMeta,
} from '../authSession';
import { clearAuthTokens, getAuthTokens } from '../api';

function createMemorySessionStorage() {
  const map = new Map();
  return {
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => map.set(k, String(v)),
    removeItem: (k) => map.delete(k),
    clear: () => map.clear(),
  };
}

describe('Milestone 2 Auth & Session Management (src/services/authSession.js)', () => {
  beforeEach(() => {
    globalThis.sessionStorage = createMemorySessionStorage();
    clearAuthTokens();
    vi.restoreAllMocks();
  });

  it('logs in student, stores tokens in memory, and never stores password in sessionStorage', async () => {
    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'success',
        access_token: 'acc_123',
        refresh_token: 'ref_123',
        student: {
          account_id: 42,
          username: 'ananya8',
          name: 'Ananya Reddy',
          grade: 'Class 8',
        },
      }),
    });

    const res = await loginWithCredentials({
      username: 'ananya8',
      password: 'my-secret-password',
    });

    expect(res.ok).toBe(true);
    expect(res.student.id).toBe('42');
    expect(res.student.firstName).toBe('Ananya');
    expect(getAuthTokens().accessToken).toBe('acc_123');

    const stored = getStoredSessionMeta();
    expect(stored.student.username).toBe('ananya8');
    expect(JSON.stringify(stored)).not.toContain('my-secret-password');
    expect(JSON.stringify(stored)).not.toContain('acc_123');
  });

  it('handles invalid credentials and empty inputs cleanly', async () => {
    const emptyRes = await loginWithCredentials({ username: '', password: '' });
    expect(emptyRes.ok).toBe(false);

    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: async () => ({ message: 'Invalid username or password' }),
    });

    const badRes = await loginWithCredentials({
      username: 'ananya8',
      password: 'wrong',
    });
    expect(badRes.ok).toBe(false);
    expect(badRes.error).toContain('Invalid');
    expect(getAuthTokens().accessToken).toBeNull();
  });

  it('enrolls new student with one-time token', async () => {
    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 201,
      json: async () => ({
        status: 'success',
        account: { account_id: 99, username: 'ravi8', role: 'student' },
      }),
    });

    const res = await enrollNewStudent({
      enrollment_token: 'tok_abc',
      username: 'ravi8',
      password: 'Password123!',
    });
    expect(res.ok).toBe(true);
    expect(res.account.username).toBe('ravi8');
  });

  it('restores session via rotated refresh token and clears on expired refresh token', async () => {
    globalThis.fetch = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          access_token: 'acc_1',
          refresh_token: 'ref_1',
          student: { account_id: 42, username: 'ananya8', name: 'Ananya Reddy' },
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          access_token: 'acc_2',
          refresh_token: 'ref_2',
        }),
      });

    await loginWithCredentials({ username: 'ananya8', password: 'pw' });
    clearAuthTokens(); // simulate page refresh clearing in-memory access token

    const restored = await restoreSession();
    expect(restored.ok).toBe(true);
    expect(restored.student.id).toBe('42');
    expect(getAuthTokens()).toEqual({ accessToken: 'acc_2', refreshToken: 'ref_2' });

    // Simulate expired refresh token
    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: false,
      status: 401,
      json: async () => ({ message: 'Refresh token expired' }),
    });
    const expired = await restoreSession();
    expect(expired.ok).toBe(false);
    expect(expired.expired).toBe(true);
    expect(getStoredSessionMeta()).toBeNull();
  });

  it('clears tokens and session storage on logout', async () => {
    globalThis.fetch = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        access_token: 'acc_1',
        refresh_token: 'ref_1',
        student: { account_id: 42, username: 'ananya8' },
      }),
    });

    await loginWithCredentials({ username: 'ananya8', password: 'pw' });
    logoutSession();
    expect(getAuthTokens()).toEqual({ accessToken: null, refreshToken: null });
    expect(getStoredSessionMeta()).toBeNull();
  });
});

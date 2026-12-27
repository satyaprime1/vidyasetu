import { describe, it, expect, beforeEach, vi } from 'vitest';
import {
  setAuthTokens,
  clearAuthTokens,
  getAuthTokens,
  loginStudent,
  saveLessonProgress,
  submitQuiz,
  syncOfflineEvents,
  fetchRecommendations,
} from '../api';

describe('Phase 2A API Client (src/services/api.js)', () => {
  beforeEach(() => {
    clearAuthTokens();
    vi.restoreAllMocks();
  });

  it('stores rotated tokens on login and attaches Bearer header on student calls', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          status: 'success',
          access_token: 'acc_1',
          refresh_token: 'ref_1',
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({ status: 'success', recommendations: [] }),
      });

    globalThis.fetch = fetchMock;

    const loginRes = await loginStudent({ username: 'ananya', password: 'secret' });
    expect(loginRes.ok).toBe(true);
    expect(getAuthTokens()).toEqual({ accessToken: 'acc_1', refreshToken: 'ref_1' });

    await fetchRecommendations('stu_101');
    const [, reqInit] = fetchMock.mock.calls[1];
    expect(reqInit.headers.Authorization).toBe('Bearer acc_1');
  });

  it('automatically refreshes token once on 401 and retries with rotated token', async () => {
    setAuthTokens({ accessToken: 'expired_acc', refreshToken: 'ref_old' });

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce({
        ok: false,
        status: 401,
        json: async () => ({
          status: 'error',
          error_code: 'token_expired',
          request_id: 'req_1',
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 200,
        json: async () => ({
          access_token: 'acc_new',
          refresh_token: 'ref_rotated',
        }),
      })
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        json: async () => ({
          status: 'success',
          duplicate_submission: false,
          attempt: { attempt_id: 10, score: 3 },
        }),
      });

    globalThis.fetch = fetchMock;

    const res = await submitQuiz({
      student_id: 'stu_101',
      quiz_id: 'q-1',
      answers: { 'q-1': '4' },
      sync_event_id: 'evt_q_1',
    });

    expect(res.ok).toBe(true);
    expect(res.data.attempt.attempt_id).toBe(10);
    expect(getAuthTokens()).toEqual({
      accessToken: 'acc_new',
      refreshToken: 'ref_rotated',
    });
    expect(fetchMock.mock.calls[2][1].headers.Authorization).toBe('Bearer acc_new');
  });

  it('blocks synthetic student records from hitting real backend endpoints', async () => {
    const fetchMock = vi.fn();
    globalThis.fetch = fetchMock;

    const res1 = await saveLessonProgress({
      student_id: 'stu_syn_001',
      lesson_id: 1,
      status: 'in_progress',
    });
    const res2 = await syncOfflineEvents({
      student_id: 'syn-partial',
      events: [],
    });

    expect(res1.ok).toBe(false);
    expect(res1.error_code).toBe('synthetic_isolated');
    expect(res2.ok).toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});

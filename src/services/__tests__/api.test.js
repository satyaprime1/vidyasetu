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
  fetchLessons,
  askAssistant,
  syncStudentNotifications,
  fetchStudentNotifications,
  markNotificationRead,
  fetchMultimodalManifest,
  fetchStudentGovernancePreview,
  fetchStudentInsights,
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

  it('fetchLessons sends limit query parameter matching backend contract', async () => {
    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({ status: 'success', lessons: [] }),
    });
    globalThis.fetch = fetchMock;

    await fetchLessons({ subject: 'Science', limit: 25 });
    const [url] = fetchMock.mock.calls[0];
    expect(url).toContain('limit=25');
    expect(url).toContain('subject=Science');
  });

  it('askAssistant attaches Bearer token and omits non-numeric lesson_id', async () => {
    setAuthTokens({ accessToken: 'acc_ai', refreshToken: 'ref_ai' });
    const fetchMock = vi.fn().mockResolvedValueOnce({
      ok: true,
      status: 200,
      json: async () => ({
        status: 'success',
        answer: 'Force is a push or pull.',
        source: 'local_content',
      }),
    });
    globalThis.fetch = fetchMock;

    const res = await askAssistant({
      message: 'What is force?',
      language: 'en',
      lesson_id: 'math_ch2',
      lesson_context: { title: 'Force' },
      student_id: 'stu_101',
    });

    expect(res.ok).toBe(true);
    const [, init] = fetchMock.mock.calls[0];
    expect(init.headers.Authorization).toBe('Bearer acc_ai');
    const body = JSON.parse(init.body);
    expect(body.lesson_id).toBeUndefined();
    expect(body.lesson_context).toEqual({ title: 'Force' });
  });

  it('askAssistant blocks synthetic student IDs', async () => {
    const fetchMock = vi.fn();
    globalThis.fetch = fetchMock;

    const res = await askAssistant({
      message: 'Hello',
      student_id: 'stu_syn_001',
    });
    expect(res.ok).toBe(false);
    expect(res.error_code).toBe('synthetic_isolated');
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it('Round 8 notifications & multimodal helpers attach Bearer token and isolate synthetics', async () => {
    setAuthTokens({ accessToken: 'acc_r8', refreshToken: 'ref_r8' });
    const fetchMock = vi
      .fn()
      .mockResolvedValue({
        ok: true,
        status: 200,
        json: async () => ({ status: 'success', notifications: [], unread_count: 0 }),
      });
    globalThis.fetch = fetchMock;

    await syncStudentNotifications('stu_101');
    await fetchStudentNotifications('stu_101', { unreadOnly: true });
    await markNotificationRead('stu_101', 7);
    await fetchMultimodalManifest(3);

    expect(fetchMock).toHaveBeenCalledTimes(4);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/students/stu_101/notifications/sync');
    expect(fetchMock.mock.calls[1][0]).toBe('/api/v1/students/stu_101/notifications?unread_only=true');
    expect(fetchMock.mock.calls[2][0]).toBe('/api/v1/students/stu_101/notifications/7/read');
    expect(fetchMock.mock.calls[3][0]).toBe('/api/v1/multimodal/packages/3/manifest');
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe('Bearer acc_r8');

    const synRes = await fetchStudentNotifications('stu_syn_001');
    expect(synRes.ok).toBe(false);
    expect(synRes.error_code).toBe('synthetic_isolated');
  });

  it('Round 9 governance preview & insights helpers attach Bearer token and isolate synthetics', async () => {
    setAuthTokens({ accessToken: 'acc_r9', refreshToken: 'ref_r9' });
    const fetchMock = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ status: 'success', governance_preview: { activity_events_eligible: 2 } }),
    });
    globalThis.fetch = fetchMock;

    const govRes = await fetchStudentGovernancePreview('stu_101');
    const insRes = await fetchStudentInsights('stu_101');

    expect(govRes.ok).toBe(true);
    expect(insRes.ok).toBe(true);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/v1/governance/students/stu_101/preview');
    expect(fetchMock.mock.calls[1][0]).toBe('/api/insights?student_id=stu_101');
    expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe('Bearer acc_r9');

    const synGov = await fetchStudentGovernancePreview('stu_syn_001');
    expect(synGov.ok).toBe(false);
    expect(synGov.error_code).toBe('synthetic_isolated');
  });
});

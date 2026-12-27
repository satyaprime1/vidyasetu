import { describe, expect, it, vi } from 'vitest';
import {
  applyServiceWorkerUpdate,
  registerServiceWorker,
} from '../registerServiceWorker';

describe('registerServiceWorker', () => {
  it('returns unsupported when navigator lacks serviceWorker', async () => {
    const res = await registerServiceWorker({ navigatorObj: {}, isProd: true });
    expect(res.supported).toBe(false);
    expect(res.registered).toBe(false);
    expect(res.registration).toBeNull();
  });

  it('skips registration in non-production unless forced', async () => {
    const register = vi.fn();
    const res = await registerServiceWorker({
      navigatorObj: { serviceWorker: { register } },
      isProd: false,
    });
    expect(res.supported).toBe(true);
    expect(res.registered).toBe(false);
    expect(register).not.toHaveBeenCalled();
  });

  it('registers /sw.js in production and fires onReady on first install', async () => {
    const listeners = {};
    const workerListeners = {};
    const installingWorker = {
      state: 'installing',
      addEventListener: (evt, cb) => {
        workerListeners[evt] = cb;
      },
    };
    const mockRegistration = {
      active: null,
      waiting: null,
      installing: installingWorker,
      addEventListener: (evt, cb) => {
        listeners[evt] = cb;
      },
    };
    const register = vi.fn().mockResolvedValue(mockRegistration);
    const onReady = vi.fn();
    const onUpdate = vi.fn();

    const res = await registerServiceWorker({
      navigatorObj: { serviceWorker: { register, controller: null } },
      isProd: true,
      onReady,
      onUpdate,
    });

    expect(register).toHaveBeenCalledWith('/sw.js', { scope: '/' });
    expect(res.registered).toBe(true);

    listeners.updatefound();
    installingWorker.state = 'installed';
    workerListeners.statechange();

    expect(onReady).toHaveBeenCalledWith(mockRegistration);
    expect(onUpdate).not.toHaveBeenCalled();
  });

  it('fires onUpdate when controller already exists', async () => {
    const listeners = {};
    const workerListeners = {};
    const installingWorker = {
      state: 'installing',
      addEventListener: (evt, cb) => {
        workerListeners[evt] = cb;
      },
    };
    const mockRegistration = {
      active: {},
      waiting: null,
      installing: installingWorker,
      addEventListener: (evt, cb) => {
        listeners[evt] = cb;
      },
    };
    const onUpdate = vi.fn();

    await registerServiceWorker({
      navigatorObj: {
        serviceWorker: {
          register: vi.fn().mockResolvedValue(mockRegistration),
          controller: {},
        },
      },
      isProd: true,
      onUpdate,
    });

    listeners.updatefound();
    installingWorker.state = 'installed';
    workerListeners.statechange();

    expect(onUpdate).toHaveBeenCalledWith(mockRegistration);
  });

  it('handles registration failure gracefully without throwing', async () => {
    const res = await registerServiceWorker({
      navigatorObj: {
        serviceWorker: {
          register: vi.fn().mockRejectedValue(new Error('SW blocked')),
        },
      },
      isProd: true,
    });
    expect(res.supported).toBe(true);
    expect(res.registered).toBe(false);
    expect(res.error).toBe('SW blocked');
  });

  it('applyServiceWorkerUpdate posts SKIP_WAITING when waiting worker exists', () => {
    const postMessage = vi.fn();
    expect(applyServiceWorkerUpdate({ waiting: { postMessage } })).toBe(true);
    expect(postMessage).toHaveBeenCalledWith({ type: 'SKIP_WAITING' });
    expect(applyServiceWorkerUpdate({ waiting: null })).toBe(false);
  });
});

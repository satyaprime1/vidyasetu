import React, {
  useState,
  useCallback,
  useMemo,
  useRef,
  useEffect,
  lazy,
  Suspense,
} from 'react';
import Sidebar from './components/Sidebar';
import TopNav from './components/TopNav';
import AmbientBackground from './components/common/AmbientBackground';
import AchievementToast from './components/achievements/AchievementToast';
import AuthModal from './components/auth/AuthModal';
import DashboardPage from './pages/DashboardPage';
import {
  LESSONS as INITIAL_LESSONS,
  NOTIFICATIONS as INITIAL_NOTIFICATIONS,
  STUDENT_PROFILE,
} from './data/mockData';
import { adaptLessonsList } from './data/adapters';
import { isSyntheticStudentId } from './offline/db';
import {
  hydrateStudentState,
  persistLessonUpdate,
  persistQuizSubmission,
  persistAchievement,
  persistSettings,
  cacheLessonCatalog,
  loadCachedLessonCatalog,
  resolveUnmappedLessonProgress,
} from './offline/persistenceBridge';
import {
  startSyncManager,
  stopSyncManager,
  flushPendingEvents,
  getSyncStatus,
  subscribeSyncStatus,
  retrySyncEvent,
  resolveConflictEvent,
} from './offline/syncManager';
import { applyServiceWorkerUpdate } from './offline/registerServiceWorker';
import {
  downloadLessonForOffline,
  loadLessonForViewing,
  removeDownloadedLesson,
} from './offline/lessonVault';
import { createSessionGuard } from './offline/sessionGuard';
import {
  fetchLessons,
  fetchQuizAttempts,
  fetchRecommendations,
  fetchStudentInsights,
  clearAuthTokens,
  registerAuthExpiredListener,
} from './services/api';
import {
  restoreSession,
  logoutSession,
  lockSession,
  updateLastSafePage,
  sanitizeSafePage,
  getStoredSessionMeta,
} from './services/authSession';
import { removeDeviceProfile } from './services/deviceProfiles';
import { clearStudentDrafts } from './services/draftStorage';
import { createInactivityMonitor } from './services/inactivityMonitor';

const INACTIVITY_LOCK_MS = 5 * 60 * 1000;

const MyLearningPage = lazy(() => import('./pages/MyLearningPage'));
const ExploreLessonsPage = lazy(() => import('./pages/ExploreLessonsPage'));
const LessonDetailsPage = lazy(() => import('./pages/LessonDetailsPage'));
const ConceptLabPage = lazy(() => import('./pages/ConceptLabPage'));
const PracticeQuizzesPage = lazy(() => import('./pages/PracticeQuizzesPage'));
const AIAssistantPage = lazy(() => import('./pages/AIAssistantPage'));
const MyProgressPage = lazy(() => import('./pages/MyProgressPage'));
const SettingsPage = lazy(() => import('./pages/SettingsPage'));

function PageLoader() {
  return (
    <div className="flex min-h-[320px] items-center justify-center rounded-3xl border border-[#EDE9FE] bg-white p-8">
      <div className="flex items-center gap-3 text-sm font-semibold text-[#4338CA]">
        <span className="h-5 w-5 animate-spin rounded-full border-2 border-[#EDE9FE] border-t-[#4338CA]" />
        <span>Loading VidyaSetu...</span>
      </div>
    </div>
  );
}

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [language, setLanguage] = useState('en');
  const [lessons, setLessons] = useState(INITIAL_LESSONS);
  const [selectedLessonId, setSelectedLessonId] = useState(INITIAL_LESSONS[0].id);
  const [selectedExperimentId, setSelectedExperimentId] = useState(null);
  const [xp, setXp] = useState(240);
  const [completedExperiments, setCompletedExperiments] = useState([]);
  const [completedQuizzes, setCompletedQuizzes] = useState([]);
  const [dailyChallengeDone, setDailyChallengeDone] = useState(false);
  const [todayBonusMinutes, setTodayBonusMinutes] = useState(0);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [activeAchievement, setActiveAchievement] = useState(null);
  const [activeStudent, setActiveStudent] = useState(null);
  const [sessionChecked, setSessionChecked] = useState(false);
  const [baseTodayMinutes, setBaseTodayMinutes] = useState(0);
  const [quizAttempts, setQuizAttempts] = useState([]);
  const [authenticatedStudent, setAuthenticatedStudent] = useState(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [isLocked, setIsLocked] = useState(false);
  const [lockedStudent, setLockedStudent] = useState(null);
  const preLockPageRef = useRef('dashboard');
  const [syncStatus, setSyncStatus] = useState(null);
  const [downloadedLessons, setDownloadedLessons] = useState([]);
  const [downloadingIds, setDownloadingIds] = useState(() => new Set());
  const [downloadFeedback, setDownloadFeedback] = useState(null);
  const [lessonLoadState, setLessonLoadState] = useState(null);
  const [viewedLessonOverride, setViewedLessonOverride] = useState(null);
  const [quizTargetLessonId, setQuizTargetLessonId] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [notifications, setNotifications] = useState(INITIAL_NOTIFICATIONS);
  const [studentInsights, setStudentInsights] = useState(null);
  const [swBanner, setSwBanner] = useState(null); // { type: 'ready' | 'update', registration?: ServiceWorkerRegistration }

  const downloadedIds = useMemo(
    () => new Set(downloadedLessons.map((d) => String(d.id))),
    [downloadedLessons]
  );

  const shownAchievementsRef = useRef(new Set());
  const toastTimerRef = useRef(null);
  const autoFlushTimerRef = useRef(null);
  const sessionGuardRef = useRef(null);
  if (!sessionGuardRef.current) {
    sessionGuardRef.current = createSessionGuard();
  }

  const scheduleAutoFlush = useCallback(
    (studentId) => {
      if (!studentId || isSyntheticStudentId(studentId)) return;
      if (!authenticatedStudent?.id || authenticatedStudent.id !== studentId) return;
      if (autoFlushTimerRef.current) clearTimeout(autoFlushTimerRef.current);
      autoFlushTimerRef.current = setTimeout(() => {
        flushPendingEvents(studentId, { probeHealth: false })
          .then(() => getSyncStatus(studentId).then(setSyncStatus).catch(() => {}))
          .catch(() => {});
      }, 500);
    },
    [authenticatedStudent?.id]
  );

  // Listen for Service Worker offline-ready / update-available notifications (never interrupts quizzes)
  useEffect(() => {
    const onReady = () => {
      setSwBanner({ type: 'ready' });
      setTimeout(() => {
        setSwBanner((curr) => (curr?.type === 'ready' ? null : curr));
      }, 4500);
    };
    const onUpdate = (e) => {
      setSwBanner({ type: 'update', registration: e?.detail?.registration || null });
    };
    window.addEventListener('vs:sw-ready', onReady);
    window.addEventListener('vs:sw-update', onUpdate);
    return () => {
      window.removeEventListener('vs:sw-ready', onReady);
      window.removeEventListener('vs:sw-update', onUpdate);
      if (autoFlushTimerRef.current) clearTimeout(autoFlushTimerRef.current);
    };
  }, []);

  // Request persistent browser storage so IndexedDB offline data isn't evicted under pressure
  useEffect(() => {
    if (!activeStudent?.id || isSyntheticStudentId(activeStudent.id)) return;
    if (typeof navigator !== 'undefined' && typeof navigator.storage?.persist === 'function') {
      navigator.storage.persist().catch(() => {});
    }
  }, [activeStudent?.id]);

  const handleSyncNow = useCallback(async () => {
    const sid = authenticatedStudent?.id;
    if (!sid || isSyntheticStudentId(sid)) return;
    await flushPendingEvents(sid, { probeHealth: true });
    const latest = await getSyncStatus(sid);
    setSyncStatus(latest);
  }, [authenticatedStudent?.id]);

  const handleRetryConflict = useCallback(
    async (eventId) => {
      const sid = authenticatedStudent?.id;
      if (!sid || isSyntheticStudentId(sid)) {
        return { ok: false, error: 'Sign in while online to retry.' };
      }
      const res = await retrySyncEvent(sid, eventId);
      const latest = await getSyncStatus(sid);
      setSyncStatus(latest);
      return res;
    },
    [authenticatedStudent?.id]
  );

  const handleKeepServerConflict = useCallback(
    async (eventId) => {
      const sid = authenticatedStudent?.id;
      if (!sid || isSyntheticStudentId(sid)) {
        return { ok: false, error: 'Sign in while online to resolve conflicts.' };
      }
      const res = await resolveConflictEvent(sid, eventId, 'keep_server');
      const latest = await getSyncStatus(sid);
      setSyncStatus(latest);
      return res;
    },
    [authenticatedStudent?.id]
  );

  const handleKeepLocalConflict = useCallback(
    async (eventId) => {
      const sid = authenticatedStudent?.id;
      if (!sid || isSyntheticStudentId(sid)) {
        return { ok: false, error: 'Sign in while online to resolve conflicts.' };
      }
      const res = await resolveConflictEvent(sid, eventId, 'accept_client');
      const latest = await getSyncStatus(sid);
      setSyncStatus(latest);
      return res;
    },
    [authenticatedStudent?.id]
  );

  const applyHydratedState = useCallback((hydrated, fallbackStudent) => {
    if (!hydrated) {
      setLessons(INITIAL_LESSONS);
      setQuizAttempts([]);
      setCompletedQuizzes([]);
      setXp(0);
      setTodayBonusMinutes(0);
      setDownloadedLessons([]);
      setActiveStudent(fallbackStudent);
      return;
    }
    setLessons(hydrated.lessons);
    setDownloadedLessons(
      Array.isArray(hydrated.downloadedLessons) ? hydrated.downloadedLessons : []
    );
    if (hydrated.quizAttempts?.length) {
      setQuizAttempts(hydrated.quizAttempts);
      setCompletedQuizzes(hydrated.quizAttempts.map((a) => a.quiz_id));
    } else {
      setQuizAttempts([]);
      setCompletedQuizzes([]);
    }
    hydrated.acknowledgedIds?.forEach((id) =>
      shownAchievementsRef.current.add(id)
    );
    if (hydrated.settings) {
      if (hydrated.settings.language) setLanguage(hydrated.settings.language);
      if (typeof hydrated.settings.xp === 'number') setXp(hydrated.settings.xp);
      if (typeof hydrated.settings.todayBonusMinutes === 'number') {
        setTodayBonusMinutes(hydrated.settings.todayBonusMinutes);
      }
      setActiveStudent({
        ...fallbackStudent,
        name: hydrated.settings.name || fallbackStudent.name,
        firstName: (hydrated.settings.name || fallbackStudent.name).split(' ')[0],
        school: hydrated.settings.school || fallbackStudent.school,
        dailyGoalMinutes:
          hydrated.settings.dailyGoalMinutes || fallbackStudent.dailyGoalMinutes,
      });
    } else {
      setActiveStudent(fallbackStudent);
    }
  }, []);

  const syncRemoteCatalogAndRecommendations = useCallback(
    async (studentId, snap) => {
      if (!studentId || isSyntheticStudentId(studentId)) return;
      const isOnline =
        typeof navigator !== 'undefined' ? navigator.onLine !== false : true;
      if (!isOnline) return;

      const [lessonsRes, recsRes, insightsRes, attemptsRes] = await Promise.all([
        fetchLessons({ limit: 50 }).catch(() => null),
        fetchRecommendations(studentId).catch(() => null),
        fetchStudentInsights(studentId).catch(() => null),
        fetchQuizAttempts(studentId).catch(() => null),
      ]);

      if (!sessionGuardRef.current.isCurrent(snap)) return;

      if (lessonsRes?.ok && Array.isArray(lessonsRes.data?.lessons) && lessonsRes.data.lessons.length > 0) {
        const { lessons: adapted } = adaptLessonsList(lessonsRes.data.lessons);
        if (adapted.length > 0) {
          await cacheLessonCatalog(adapted);
          const resolvedCount = await resolveUnmappedLessonProgress(studentId, adapted);
          if (resolvedCount > 0) {
            scheduleAutoFlush(studentId);
          }
          const rehydrated = await hydrateStudentState(studentId, adapted);
          if (sessionGuardRef.current.isCurrent(snap) && rehydrated) {
            setLessons(rehydrated.lessons);
          }
        }
      }

      if (recsRes?.ok && Array.isArray(recsRes.data?.recommendations)) {
        setRecommendations(recsRes.data.recommendations);
      } else {
        setRecommendations([]);
      }

      if (insightsRes?.ok && insightsRes.data) {
        setStudentInsights(insightsRes.data);
      }

      const remoteAttempts = attemptsRes?.ok
        ? attemptsRes.data?.attempts || attemptsRes.data?.quiz_attempts
        : null;
      if (Array.isArray(remoteAttempts) && remoteAttempts.length > 0) {
        setQuizAttempts((prev) => {
          const seen = new Set(prev.map((a) => String(a.attempt_id || a.id || a.quiz_id)));
          const merged = [...prev];
          for (const ra of remoteAttempts) {
            const key = String(ra.attempt_id || ra.id || ra.quiz_id);
            if (!seen.has(key)) {
              seen.add(key);
              merged.push(ra);
            }
          }
          return merged;
        });
        setCompletedQuizzes((prev) => {
          const set = new Set(prev);
          for (const ra of remoteAttempts) {
            if (ra.quiz_id !== undefined) set.add(String(ra.quiz_id));
          }
          return Array.from(set);
        });
      }
    },
    [scheduleAutoFlush]
  );

  // Manage Sync Manager lifecycle: active ONLY for authenticated non-synthetic students
  useEffect(() => {
    const sid = authenticatedStudent?.id;
    const unsub = subscribeSyncStatus((next) => {
      if (!sid || next.studentId === sid) {
        setSyncStatus(next);
      }
    });

    if (sid && !isSyntheticStudentId(sid)) {
      startSyncManager(sid, {
        onSyncSuccess: () => {
          const snap = sessionGuardRef.current.snapshot(sid);
          void syncRemoteCatalogAndRecommendations(sid, snap);
        },
      });
      getSyncStatus(sid).then(setSyncStatus).catch(() => {});
    } else {
      stopSyncManager();
      const localId = activeStudent?.id;
      if (localId && !isSyntheticStudentId(localId)) {
        getSyncStatus(localId).then(setSyncStatus).catch(() => {});
      } else {
        setSyncStatus(null);
      }
    }

    return () => {
      unsub();
      stopSyncManager();
    };
  }, [authenticatedStudent?.id, activeStudent?.id, syncRemoteCatalogAndRecommendations]);

  // Restore auth session & hydrate persisted state from IndexedDB on mount
  useEffect(() => {
    let active = true;
    (async () => {
      const session = await restoreSession();
      if (!active) return;

      if (!session.ok || !session.student) {
        sessionGuardRef.current.clearStudent();
        setAuthenticatedStudent(null);
        setActiveStudent(null);
        setDownloadedLessons([]);
        if (session.locked && session.student) {
          preLockPageRef.current = sanitizeSafePage(session.lastSafePage);
          setLockedStudent(session.student);
          setIsLocked(true);
        }
        setSessionChecked(true);
        return;
      }

      const snap = sessionGuardRef.current.setStudent(session.student.id);
      setAuthenticatedStudent(session.student);
      const cachedCatalog = await loadCachedLessonCatalog();
      const baseLessons = cachedCatalog.length > 0 ? cachedCatalog : INITIAL_LESSONS;
      const hydrated = await hydrateStudentState(session.student.id, baseLessons);
      if (!active || !sessionGuardRef.current.isCurrent(snap)) return;

      applyHydratedState(hydrated, session.student);
      if (session.lastSafePage) {
        setActivePage(sanitizeSafePage(session.lastSafePage));
      }
      setSessionChecked(true);
      void syncRemoteCatalogAndRecommendations(session.student.id, snap);
    })();
    return () => {
      active = false;
    };
  }, [applyHydratedState, syncRemoteCatalogAndRecommendations]);

  const handleLoginSuccess = useCallback(
    async (student, opts = {}) => {
      const snap = sessionGuardRef.current.setStudent(student.id);
      const isOfflineOnly = Boolean(opts.offlineUnlocked || student.offlineUnlocked);
      setAuthenticatedStudent(isOfflineOnly ? null : student);
      setActiveStudent(student);
      setIsLocked(false);
      setLockedStudent(null);
      setActiveAchievement(null);
      shownAchievementsRef.current.clear();
      setXp(0);
      setBaseTodayMinutes(0);
      setTodayBonusMinutes(0);
      setDownloadingIds(new Set());
      setDownloadFeedback(null);
      setViewedLessonOverride(null);
      setLessonLoadState(null);
      setDownloadedLessons([]);
      setRecommendations([]);
      setStudentInsights(null);

      const targetPage = sanitizeSafePage(
        opts.restorePage || preLockPageRef.current || 'dashboard'
      );
      setActivePage(targetPage);
      updateLastSafePage(targetPage);

      const cachedCatalog = await loadCachedLessonCatalog();
      const baseLessons = cachedCatalog.length > 0 ? cachedCatalog : INITIAL_LESSONS;
      const hydrated = await hydrateStudentState(student.id, baseLessons);
      if (!sessionGuardRef.current.isCurrent(snap)) return;
      applyHydratedState(hydrated, student);
      if (!isOfflineOnly) {
        void syncRemoteCatalogAndRecommendations(student.id, snap);
      }
    },
    [applyHydratedState, syncRemoteCatalogAndRecommendations]
  );

  const handleLockSession = useCallback(() => {
    if (!activeStudent) return;
    preLockPageRef.current = sanitizeSafePage(activePage);
    lockSession(preLockPageRef.current);
    stopSyncManager();
    setLockedStudent(activeStudent);
    setAuthenticatedStudent(null);
    setIsLocked(true);
  }, [activeStudent, activePage]);

  const handleSwitchStudent = useCallback(() => {
    const prevId = activeStudent?.id || lockedStudent?.id;
    if (prevId) clearStudentDrafts(prevId);
    sessionGuardRef.current.clearStudent();
    stopSyncManager();
    logoutSession();
    preLockPageRef.current = 'dashboard';
    setIsLocked(false);
    setLockedStudent(null);
    setAuthenticatedStudent(null);
    setActiveStudent(null);
    setActiveAchievement(null);
    shownAchievementsRef.current.clear();
    setLessons(INITIAL_LESSONS);
    setDownloadedLessons([]);
    setDownloadingIds(new Set());
    setDownloadFeedback(null);
    setViewedLessonOverride(null);
    setLessonLoadState(null);
    setQuizAttempts([]);
    setCompletedQuizzes([]);
    setCompletedExperiments([]);
    setDailyChallengeDone(false);
    setXp(0);
    setBaseTodayMinutes(0);
    setTodayBonusMinutes(0);
    setSyncStatus(null);
    setRecommendations([]);
    setNotifications(INITIAL_NOTIFICATIONS);
    setStudentInsights(null);
    setActivePage('dashboard');
  }, [activeStudent?.id, lockedStudent?.id]);

  const handleRemoveProfile = useCallback(
    (studentId) => {
      // Removes local profile & PIN only; preserves pending IndexedDB sync_outbox & progress
      removeDeviceProfile(studentId);
      clearStudentDrafts(studentId);
      const meta = getStoredSessionMeta();
      if (meta?.student?.id === studentId) {
        logoutSession();
      }
      if (activeStudent?.id === studentId || lockedStudent?.id === studentId) {
        handleSwitchStudent();
      }
    },
    [activeStudent?.id, lockedStudent?.id, handleSwitchStudent]
  );

  // Track safe navigation page for restore after lock/reload
  useEffect(() => {
    if (activeStudent && !isLocked) {
      preLockPageRef.current = sanitizeSafePage(activePage);
      updateLastSafePage(activePage);
    }
  }, [activePage, activeStudent, isLocked]);

  // 5-minute inactivity auto-lock for shared-device privacy (with background/visibility protection)
  useEffect(() => {
    if (!activeStudent || isLocked) return undefined;
    return createInactivityMonitor({
      timeoutMs: INACTIVITY_LOCK_MS,
      onLock: handleLockSession,
    });
  }, [activeStudent, isLocked, handleLockSession]);

  // Clear authenticatedStudent if refreshAuthToken fails with 401 mid-session
  useEffect(() => {
    return registerAuthExpiredListener(() => {
      setAuthenticatedStudent(null);
      stopSyncManager();
    });
  }, []);

  // Automatically refresh auth, flush queue, and refresh UI when connectivity returns
  useEffect(() => {
    const handleOnlineReconnect = async () => {
      if (!activeStudent?.id || isLocked || isSyntheticStudentId(activeStudent.id)) return;
      if (authenticatedStudent?.id) {
        const snap = sessionGuardRef.current.snapshot(authenticatedStudent.id);
        await flushPendingEvents(authenticatedStudent.id, { probeHealth: true });
        if (sessionGuardRef.current.isCurrent(snap)) {
          void syncRemoteCatalogAndRecommendations(authenticatedStudent.id, snap);
        }
        return;
      }
      const snap = sessionGuardRef.current.setStudent(activeStudent.id);
      const session = await restoreSession();
      if (!sessionGuardRef.current.isCurrent(snap)) {
        clearAuthTokens();
        return;
      }
      if (session.ok && session.student && session.student.id === activeStudent.id) {
        setAuthenticatedStudent(session.student);
        void syncRemoteCatalogAndRecommendations(session.student.id, snap);
      }
    };
    window.addEventListener('online', handleOnlineReconnect);
    return () => window.removeEventListener('online', handleOnlineReconnect);
  }, [activeStudent?.id, isLocked, authenticatedStudent, syncRemoteCatalogAndRecommendations]);

  const handleLogout = useCallback(() => {
    handleSwitchStudent();
  }, [handleSwitchStudent]);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const triggerAchievement = useCallback(
    (id, payload) => {
      const sid = activeStudent?.id;
      if (!sid || shownAchievementsRef.current.has(id)) return;
      shownAchievementsRef.current.add(id);
      setActiveAchievement(payload);
      if (!isSyntheticStudentId(sid)) {
        persistAchievement(sid, id, {
          title: payload.title,
        });
      }
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
      toastTimerRef.current = setTimeout(() => setActiveAchievement(null), 4000);
    },
    [activeStudent?.id]
  );

  const selectedLesson = useMemo(() => {
    const base = lessons.find((l) => l.id === selectedLessonId) || lessons[0];
    if (
      viewedLessonOverride &&
      String(viewedLessonOverride.id) === String(base?.id)
    ) {
      return {
        ...viewedLessonOverride,
        progress: base.progress,
        status: base.status,
        sections:
          viewedLessonOverride.sections?.length === base.sections?.length
            ? viewedLessonOverride.sections.map((sec, idx) => ({
                ...sec,
                completed: base.sections[idx]?.completed ?? sec.completed,
              }))
            : viewedLessonOverride.sections || base.sections,
      };
    }
    return base;
  }, [lessons, selectedLessonId, viewedLessonOverride]);

  const handleOpenLesson = useCallback(
    async (lesson) => {
      const sid = activeStudent?.id;
      if (!sid) return;
      const openSnap = sessionGuardRef.current.nextLessonOpen();
      const controller = sessionGuardRef.current.createController();

      setSelectedLessonId(lesson.id);
      setViewedLessonOverride(null);
      setLessonLoadState({
        loading: true,
        source: null,
        contentSource: null,
        isOfflineCopy: false,
        error: null,
      });
      setActivePage('lesson-details');

      try {
        const result = await loadLessonForViewing(sid, lesson.id, {
          fallbackLesson: lesson,
          signal: controller.signal,
        });

        if (!sessionGuardRef.current.isCurrentLessonOpen(openSnap)) return;

        if (result.ok && result.lesson) {
          setViewedLessonOverride(result.lesson);
          setLessonLoadState({
            loading: false,
            source: result.source,
            contentSource: result.contentSource || result.source,
            isOfflineCopy: Boolean(result.isOfflineCopy),
            error: null,
          });
        } else if (!result.aborted) {
          setLessonLoadState({
            loading: false,
            source: result.source || 'none',
            contentSource: result.contentSource || 'none',
            isOfflineCopy: false,
            error: result.error || 'Lesson unavailable offline.',
          });
        }
      } finally {
        sessionGuardRef.current.releaseController(controller);
      }
    },
    [activeStudent?.id]
  );

  const handleDownloadLesson = useCallback(
    async (lesson) => {
      const sid = activeStudent?.id;
      const lid = String(lesson?.id || '');
      if (!sid || !lid) return;

      const snap = sessionGuardRef.current.snapshot(sid);
      const controller = sessionGuardRef.current.createController();

      setDownloadingIds((prev) => {
        const next = new Set(prev);
        next.add(lid);
        return next;
      });
      setDownloadFeedback(null);

      try {
        const res = await downloadLessonForOffline(sid, lesson, {
          signal: controller.signal,
        });

        if (!sessionGuardRef.current.isCurrent(snap)) return;

        if (res.ok && res.lesson) {
          if (res.alreadyDownloaded) {
            setDownloadFeedback({
              type: 'info',
              message: `"${lesson.title}" is already saved in your Offline Vault.`,
            });
          } else {
            setDownloadedLessons((prev) => {
              const filtered = prev.filter((d) => String(d.id) !== lid);
              return [...filtered, res.lesson];
            });
            setDownloadFeedback({
              type: 'success',
              message: `"${lesson.title}" downloaded for offline study.`,
            });
          }
        } else if (!res.aborted) {
          setDownloadFeedback({
            type: 'error',
            message: res.error || 'Failed to download lesson.',
          });
        }
      } finally {
        sessionGuardRef.current.releaseController(controller);
        if (sessionGuardRef.current.isCurrent(snap)) {
          setDownloadingIds((prev) => {
            if (!prev.has(lid)) return prev;
            const next = new Set(prev);
            next.delete(lid);
            return next;
          });
        }
      }
    },
    [activeStudent?.id]
  );

  const handleRemoveDownload = useCallback(
    async (lessonId) => {
      const sid = activeStudent?.id;
      if (!sid) return;
      const snap = sessionGuardRef.current.snapshot(sid);
      const removed = await removeDownloadedLesson(sid, lessonId);
      if (!sessionGuardRef.current.isCurrent(snap)) return;
      if (removed) {
        setDownloadedLessons((prev) =>
          prev.filter((d) => String(d.id) !== String(lessonId))
        );
        setDownloadFeedback({
          type: 'info',
          message: 'Removed lesson from Offline Vault. Your progress is preserved.',
        });
      }
    },
    [activeStudent?.id]
  );

  const handleLaunchExperiment = useCallback((expId) => {
    setSelectedExperimentId(expId);
    setActivePage('concept-lab');
  }, []);

  const handleCompleteExperiment = useCallback(
    (expId, rewardXp) => {
      const sid = activeStudent?.id;
      const achId = `exp-${expId}`;
      if (
        completedExperiments.includes(expId) ||
        shownAchievementsRef.current.has(achId)
      ) {
        return;
      }
      setCompletedExperiments((prev) =>
        prev.includes(expId) ? prev : [...prev, expId]
      );
      const nextXp = xp + rewardXp;
      const nextBonus = todayBonusMinutes + 10;
      setXp(nextXp);
      setTodayBonusMinutes(nextBonus);
      if (sid && !isSyntheticStudentId(sid)) {
        persistSettings(sid, { xp: nextXp, todayBonusMinutes: nextBonus });
      }
      triggerAchievement(achId, {
        level: 3,
        title: 'Concept Lab Mastered',
        message: 'Excellent! You completed an interactive experiment.',
        xpGain: rewardXp,
      });
    },
    [activeStudent?.id, completedExperiments, todayBonusMinutes, triggerAchievement, xp]
  );

  const handleCompleteDailyChallenge = useCallback(
    (rewardXp) => {
      const sid = activeStudent?.id;
      if (dailyChallengeDone || shownAchievementsRef.current.has('daily-challenge')) {
        return;
      }
      setDailyChallengeDone(true);
      const nextXp = xp + rewardXp;
      const nextBonus = todayBonusMinutes + 5;
      setXp(nextXp);
      setTodayBonusMinutes(nextBonus);
      if (sid && !isSyntheticStudentId(sid)) {
        persistSettings(sid, { xp: nextXp, todayBonusMinutes: nextBonus });
      }
      triggerAchievement('daily-challenge', {
        level: 2,
        title: 'Daily Challenge Solved',
        message: 'Your practice is paying off! Keep the momentum going.',
        xpGain: rewardXp,
      });
    },
    [activeStudent?.id, dailyChallengeDone, todayBonusMinutes, triggerAchievement, xp]
  );

  const handleQuizComplete = useCallback(
    (quizId, accuracyPct, score = 0, totalQuestions = 1, lessonId = null, answers = null) => {
      const sid = activeStudent?.id;
      if (!sid) return;
      if (!isSyntheticStudentId(sid)) {
        const attempt = {
          quiz_id: quizId,
          lesson_id: lessonId,
          score,
          total_questions: totalQuestions,
          percentage: accuracyPct,
          answers,
        };
        setQuizAttempts((prev) => [...prev, attempt]);
        Promise.resolve(persistQuizSubmission(sid, attempt)).then(() => {
          getSyncStatus(sid).then(setSyncStatus).catch(() => {});
          scheduleAutoFlush(sid);
        });
      }

      const achId = `quiz-${quizId}`;
      if (completedQuizzes.includes(quizId) || shownAchievementsRef.current.has(achId)) {
        return;
      }
      setCompletedQuizzes((prev) => [...prev, quizId]);
      const nextBonus = todayBonusMinutes + 8;
      setTodayBonusMinutes(nextBonus);
      if (accuracyPct >= 70) {
        const nextXp = xp + 30;
        setXp(nextXp);
        if (!isSyntheticStudentId(sid)) {
          persistSettings(sid, { xp: nextXp, todayBonusMinutes: nextBonus });
        }
        triggerAchievement(achId, {
          level: 2,
          title: 'Quiz Completed',
          message: `You scored ${accuracyPct}%! Your practice is paying off!`,
          xpGain: 30,
        });
      } else if (!isSyntheticStudentId(sid)) {
        persistSettings(sid, { todayBonusMinutes: nextBonus });
      }
    },
    [activeStudent?.id, completedQuizzes, triggerAchievement, xp, todayBonusMinutes]
  );

  const handleToggleSectionComplete = useCallback(
    (lessonId, sectionId) => {
      const sid = activeStudent?.id;
      if (!sid) return;
      const listLesson = lessons.find((l) => l.id === lessonId);
      const overrideLesson =
        viewedLessonOverride && String(viewedLessonOverride.id) === String(lessonId)
          ? viewedLessonOverride
          : null;
      const targetLesson = overrideLesson || listLesson;
      if (!targetLesson) return;

      const wasCompleted = (listLesson?.progress ?? targetLesson.progress) === 100;
      const baseSections = Array.isArray(targetLesson.sections)
        ? targetLesson.sections
        : [];
      const targetSection = baseSections.find((s) => s.id === sectionId);
      const markingDone = Boolean(targetSection && !targetSection.completed);
      const updatedSections = baseSections.map((s) =>
        s.id === sectionId ? { ...s, completed: !s.completed } : s
      );
      const doneCount = updatedSections.filter((s) => s.completed).length;
      const progress =
        updatedSections.length > 0
          ? Math.round((doneCount / updatedSections.length) * 100)
          : 100;
      const status =
        progress === 100
          ? 'completed'
          : progress > 0
          ? 'in_progress'
          : 'not_started';

      const updatedLesson = {
        ...(listLesson || {}),
        ...targetLesson,
        sections: updatedSections,
        progress,
        status,
      };

      setLessons((prev) =>
        prev.map((l) => (l.id === lessonId ? updatedLesson : l))
      );
      if (overrideLesson) {
        setViewedLessonOverride(updatedLesson);
      }

      Promise.resolve(
        persistLessonUpdate(
          sid,
          updatedLesson,
          progress === 100 ? 'lesson_completed' : 'lesson_progress'
        )
      ).then(() => {
        getSyncStatus(sid).then(setSyncStatus).catch(() => {});
        scheduleAutoFlush(sid);
      });

      if (markingDone) {
        const nextBonus = todayBonusMinutes + 5;
        setTodayBonusMinutes(nextBonus);
        const lessonAchId = `lesson-${lessonId}`;
        if (
          progress === 100 &&
          !wasCompleted &&
          !shownAchievementsRef.current.has(lessonAchId)
        ) {
          const nextXp = xp + 20;
          setXp(nextXp);
          if (!isSyntheticStudentId(sid)) {
            persistSettings(sid, { xp: nextXp, todayBonusMinutes: nextBonus });
          }
          triggerAchievement(lessonAchId, {
            level: 2,
            title: 'Lesson Completed',
            message: 'Nice work! Another Class 8 lesson completed!',
            xpGain: 20,
          });
        } else {
          if (!isSyntheticStudentId(sid)) {
            persistSettings(sid, { todayBonusMinutes: nextBonus });
          }
          triggerAchievement(`sec-${lessonId}-${sectionId}`, {
            level: 1,
            title: 'Topic Completed',
            message: "You're making steady progress!",
            xpGain: 0,
          });
        }
      }
    },
    [activeStudent?.id, lessons, todayBonusMinutes, triggerAchievement, viewedLessonOverride, xp]
  );

  const handleMarkLessonComplete = useCallback(
    (lessonId) => {
      const sid = activeStudent?.id;
      if (!sid) return;
      const listLesson = lessons.find((l) => l.id === lessonId);
      const overrideLesson =
        viewedLessonOverride && String(viewedLessonOverride.id) === String(lessonId)
          ? viewedLessonOverride
          : null;
      const targetLesson = overrideLesson || listLesson;
      if (!targetLesson || (listLesson?.progress ?? targetLesson.progress) === 100) {
        return;
      }

      const baseSections = Array.isArray(targetLesson.sections)
        ? targetLesson.sections
        : [];
      const updatedSections = baseSections.map((s) => ({
        ...s,
        completed: true,
      }));
      const updatedLesson = {
        ...(listLesson || {}),
        ...targetLesson,
        sections: updatedSections,
        progress: 100,
        status: 'completed',
      };

      setLessons((prev) =>
        prev.map((l) => (l.id === lessonId ? updatedLesson : l))
      );
      if (overrideLesson) {
        setViewedLessonOverride(updatedLesson);
      }

      Promise.resolve(
        persistLessonUpdate(sid, updatedLesson, 'lesson_completed')
      ).then(() => {
        getSyncStatus(sid).then(setSyncStatus).catch(() => {});
        scheduleAutoFlush(sid);
      });

      const lessonAchId = `lesson-${lessonId}`;
      const nextBonus = todayBonusMinutes + 10;
      setTodayBonusMinutes(nextBonus);

      if (!shownAchievementsRef.current.has(lessonAchId)) {
        const nextXp = xp + 20;
        setXp(nextXp);
        if (!isSyntheticStudentId(sid)) {
          persistSettings(sid, { xp: nextXp, todayBonusMinutes: nextBonus });
        }
        triggerAchievement(lessonAchId, {
          level: 2,
          title: 'Lesson Completed',
          message: 'Nice work! Keep going on your Class 8 journey!',
          xpGain: 20,
        });
      } else if (!isSyntheticStudentId(sid)) {
        persistSettings(sid, { todayBonusMinutes: nextBonus });
      }
    },
    [activeStudent?.id, lessons, todayBonusMinutes, triggerAchievement, viewedLessonOverride, xp]
  );

  const handleSaveSettings = useCallback(
    (updates) => {
      const sid = activeStudent?.id;
      if (!sid) return;
      setActiveStudent((prev) => ({
        ...prev,
        ...updates,
        firstName: (updates.name || prev.name).split(' ')[0],
      }));
      if (!isSyntheticStudentId(sid)) {
        persistSettings(sid, {
          ...updates,
          language,
          xp,
          todayBonusMinutes,
        });
      }
    },
    [activeStudent?.id, language, xp, todayBonusMinutes]
  );

  const handleMarkNotificationRead = useCallback((notificationId) => {
    setNotifications((prev) =>
      prev.map((n) =>
        String(n.id) === String(notificationId)
          ? { ...n, unread: false, is_read: true }
          : n
      )
    );
  }, []);

  const handleMarkAllNotificationsRead = useCallback(() => {
    setNotifications((prev) =>
      prev.map((n) => ({ ...n, unread: false, is_read: true }))
    );
  }, []);

  const handleNavigate = useCallback((page, targetLessonId = null) => {
    setDownloadFeedback(null);
    if (page === 'quizzes') {
      setQuizTargetLessonId(targetLessonId ? String(targetLessonId) : null);
    }
    setActivePage(page);
  }, []);

  const todayMinutes = baseTodayMinutes + todayBonusMinutes;

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return (
          <DashboardPage
            lessons={lessons}
            student={activeStudent}
            language={language}
            onNavigate={handleNavigate}
            onOpenLesson={handleOpenLesson}
            xp={xp}
            completedExperiments={completedExperiments}
            dailyChallengeDone={dailyChallengeDone}
            onCompleteDailyChallenge={handleCompleteDailyChallenge}
            todayMinutes={todayMinutes}
            dailyGoalTarget={activeStudent.dailyGoalMinutes}
            downloadedIds={downloadedIds}
            downloadingIds={downloadingIds}
            onDownloadLesson={handleDownloadLesson}
            recommendations={recommendations}
          />
        );
      case 'my-learning':
        return (
          <MyLearningPage
            lessons={lessons}
            language={language}
            onNavigate={handleNavigate}
            onOpenLesson={handleOpenLesson}
            downloadedLessons={downloadedLessons}
            downloadedIds={downloadedIds}
            downloadingIds={downloadingIds}
            onDownloadLesson={handleDownloadLesson}
            onRemoveDownload={handleRemoveDownload}
          />
        );
      case 'explore':
        return (
          <ExploreLessonsPage
            lessons={lessons}
            language={language}
            onOpenLesson={handleOpenLesson}
            downloadedIds={downloadedIds}
            downloadingIds={downloadingIds}
            downloadFeedback={downloadFeedback}
            onDismissDownloadFeedback={() => setDownloadFeedback(null)}
            onDownloadLesson={handleDownloadLesson}
          />
        );
      case 'concept-lab':
        return (
          <ConceptLabPage
            language={language}
            completedExperiments={completedExperiments}
            onCompleteExperiment={handleCompleteExperiment}
            initialExperimentId={selectedExperimentId}
          />
        );
      case 'lesson-details':
        return (
          <LessonDetailsPage
            lesson={selectedLesson}
            lessons={lessons}
            language={language}
            onBack={() => setActivePage('explore')}
            onNavigate={handleNavigate}
            onOpenLesson={handleOpenLesson}
            onToggleSectionComplete={handleToggleSectionComplete}
            onMarkLessonComplete={handleMarkLessonComplete}
            isDownloaded={downloadedIds.has(String(selectedLesson?.id))}
            isDownloading={downloadingIds.has(String(selectedLesson?.id))}
            onDownloadLesson={handleDownloadLesson}
            lessonLoadState={lessonLoadState}
            downloadFeedback={downloadFeedback}
          />
        );
      case 'quizzes':
        return (
          <PracticeQuizzesPage
            language={language}
            onQuizComplete={handleQuizComplete}
            lessons={lessons}
            downloadedLessons={downloadedLessons}
            initialLessonId={quizTargetLessonId}
            studentId={activeStudent.id}
          />
        );
      case 'ai-assistant':
        return (
          <AIAssistantPage
            language={language}
            lessons={lessons}
            isAuthenticated={Boolean(authenticatedStudent)}
            student={activeStudent}
          />
        );
      case 'progress':
        return (
          <MyProgressPage
            language={language}
            lessons={lessons}
            student={activeStudent}
            xp={xp}
            completedExperiments={completedExperiments}
            todayMinutes={todayMinutes}
            todayBonusMinutes={todayBonusMinutes}
            dailyGoalTarget={activeStudent.dailyGoalMinutes}
            insights={studentInsights}
            quizAttempts={quizAttempts}
          />
        );
      case 'settings':
        return (
          <SettingsPage
            language={language}
            student={activeStudent}
            onToggleLanguage={setLanguage}
            onSaveSettings={handleSaveSettings}
            isAuthenticated={Boolean(authenticatedStudent)}
          />
        );
      default:
        return (
          <DashboardPage
            lessons={lessons}
            student={activeStudent}
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
            xp={xp}
            completedExperiments={completedExperiments}
            dailyChallengeDone={dailyChallengeDone}
            onCompleteDailyChallenge={handleCompleteDailyChallenge}
            todayMinutes={todayMinutes}
            dailyGoalTarget={activeStudent.dailyGoalMinutes}
            downloadedIds={downloadedIds}
            downloadingIds={downloadingIds}
            onDownloadLesson={handleDownloadLesson}
            recommendations={recommendations}
          />
        );
    }
  };

  if (!sessionChecked) {
    return (
      <div className="relative flex min-h-screen items-center justify-center p-4 text-[#172033]">
        <AmbientBackground activePage="dashboard" />
        <div className="relative z-10 w-full max-w-md">
          <PageLoader />
        </div>
      </div>
    );
  }

  if (!activeStudent || isLocked) {
    return (
      <div className="relative flex min-h-screen flex-col items-center justify-center p-4 text-[#172033]">
        <AmbientBackground activePage="dashboard" />
        <div className="relative z-10 w-full max-w-md text-center">
          <h1 className="text-2xl font-extrabold text-[#4338CA]">VidyaSetu</h1>
          <p className="mt-1 text-xs font-medium text-slate-500">
            Offline-First AI Learning Companion • Class 8
          </p>
        </div>

        <AuthModal
          isOpen={true}
          requiredGate={true}
          isLocked={isLocked}
          lockedStudent={lockedStudent}
          authenticatedStudent={null}
          onLoginSuccess={handleLoginSuccess}
          onSwitchStudent={handleSwitchStudent}
          onRemoveProfile={handleRemoveProfile}
          onLogout={handleLogout}
          language={language}
        />
      </div>
    );
  }

  return (
    <div className="relative flex min-h-screen text-[#172033]">
      <AmbientBackground activePage={activePage} />

      <Sidebar
        activePage={activePage}
        onNavigate={handleNavigate}
        language={language}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((c) => !c)}
      />

      <div className="relative z-10 flex min-w-0 flex-1 flex-col">
        <TopNav
          language={language}
          student={activeStudent}
          onToggleLanguage={setLanguage}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          onNavigate={handleNavigate}
          onOpenAuth={() => setAuthModalOpen(true)}
          onLockSession={handleLockSession}
          onSwitchStudent={handleSwitchStudent}
          isAuthenticated={Boolean(authenticatedStudent)}
          syncStatus={syncStatus}
          onSyncNow={handleSyncNow}
          onRetryConflict={handleRetryConflict}
          onKeepServerConflict={handleKeepServerConflict}
          onKeepLocalConflict={handleKeepLocalConflict}
          xp={xp}
          notifications={notifications}
          onMarkNotificationRead={handleMarkNotificationRead}
          onMarkAllNotificationsRead={handleMarkAllNotificationsRead}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Suspense key={activeStudent.id} fallback={<PageLoader />}>
            <div key={activePage} className="vs-page-enter">
              {renderPage()}
            </div>
          </Suspense>
        </main>
      </div>

      <AchievementToast
        achievement={activeAchievement}
        onDismiss={() => setActiveAchievement(null)}
      />

      {swBanner && (
        <div
          role="status"
          aria-live="polite"
          className="fixed right-4 bottom-4 z-40 flex max-w-xs items-center gap-3 rounded-2xl border border-[#EDE9FE] bg-white px-4 py-3 text-xs shadow-lg"
        >
          <span className="font-semibold text-[#172033]">
            {swBanner.type === 'update'
              ? activePage === 'quizzes'
                ? 'Update ready (finish your quiz first)'
                : 'A new version of VidyaSetu is ready.'
              : 'Ready for offline use.'}
          </span>
          {swBanner.type === 'update' && activePage !== 'quizzes' && (
            <button
              type="button"
              onClick={() => {
                if (swBanner.registration) {
                  applyServiceWorkerUpdate(swBanner.registration);
                }
                window.location.reload();
              }}
              className="shrink-0 rounded-lg bg-[#4338CA] px-2.5 py-1 text-[11px] font-bold text-white hover:bg-[#3730A3]"
            >
              Reload
            </button>
          )}
          <button
            type="button"
            onClick={() => setSwBanner(null)}
            className="shrink-0 text-[11px] font-semibold text-slate-400 hover:text-slate-600"
          >
            Dismiss
          </button>
        </div>
      )}

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        authenticatedStudent={authenticatedStudent}
        activeStudent={activeStudent}
        onLoginSuccess={handleLoginSuccess}
        onLockSession={handleLockSession}
        onSwitchStudent={handleSwitchStudent}
        onRemoveProfile={handleRemoveProfile}
        onLogout={handleLogout}
        language={language}
      />
    </div>
  );
}

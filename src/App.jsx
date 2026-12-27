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
import { LESSONS as INITIAL_LESSONS, STUDENT_PROFILE } from './data/mockData';
import {
  getSyntheticScenarios,
  getSyntheticScenarioById,
} from './data/syntheticData';
import { isSyntheticStudentId } from './offline/db';
import {
  hydrateStudentState,
  persistLessonUpdate,
  persistQuizSubmission,
  persistAchievement,
  persistSettings,
} from './offline/persistenceBridge';
import {
  startSyncManager,
  stopSyncManager,
  flushPendingEvents,
  getSyncStatus,
  subscribeSyncStatus,
} from './offline/syncManager';
import { restoreSession, logoutSession } from './services/authSession';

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
  const [syntheticId, setSyntheticId] = useState('default');
  const [activeStudent, setActiveStudent] = useState({
    id: 'stu_101',
    ...STUDENT_PROFILE,
  });
  const [baseTodayMinutes, setBaseTodayMinutes] = useState(35);
  const [quizAttempts, setQuizAttempts] = useState([]);
  const [authenticatedStudent, setAuthenticatedStudent] = useState(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);
  const [syncStatus, setSyncStatus] = useState(null);

  const shownAchievementsRef = useRef(new Set());
  const toastTimerRef = useRef(null);

  // Manage Sync Manager lifecycle: active ONLY for authenticated non-synthetic students
  useEffect(() => {
    const sid = authenticatedStudent?.id;
    const unsub = subscribeSyncStatus((next) => {
      if (!sid || next.studentId === sid) {
        setSyncStatus(next);
      }
    });

    if (sid && !isSyntheticStudentId(sid) && syntheticId === 'default') {
      startSyncManager(sid);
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
  }, [authenticatedStudent?.id, activeStudent?.id, syntheticId]);

  const handleSyncNow = useCallback(async () => {
    const sid = authenticatedStudent?.id;
    if (!sid || isSyntheticStudentId(sid)) return;
    await flushPendingEvents(sid);
    const latest = await getSyncStatus(sid);
    setSyncStatus(latest);
  }, [authenticatedStudent?.id]);

  const applyHydratedState = useCallback((hydrated, fallbackStudent) => {
    if (!hydrated) {
      setLessons(INITIAL_LESSONS);
      setQuizAttempts([]);
      setCompletedQuizzes([]);
      setXp(240);
      setTodayBonusMinutes(0);
      setActiveStudent(fallbackStudent);
      return;
    }
    setLessons(hydrated.lessons);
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

  // Restore auth session & hydrate persisted state from IndexedDB on mount
  useEffect(() => {
    let cancelled = false;
    (async () => {
      const session = await restoreSession();
      if (cancelled) return;
      const targetStudent =
        session.ok && session.student
          ? session.student
          : { id: 'stu_101', ...STUDENT_PROFILE };

      if (session.ok && session.student) {
        setAuthenticatedStudent(session.student);
      }
      const hydrated = await hydrateStudentState(targetStudent.id, INITIAL_LESSONS);
      if (!cancelled) {
        applyHydratedState(hydrated, targetStudent);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [applyHydratedState]);

  const handleLoginSuccess = useCallback(
    async (student) => {
      setSyntheticId('default');
      setAuthenticatedStudent(student);
      setActiveAchievement(null);
      shownAchievementsRef.current.clear();
      setXp(0);
      setBaseTodayMinutes(0);
      setTodayBonusMinutes(0);
      const hydrated = await hydrateStudentState(student.id, INITIAL_LESSONS);
      applyHydratedState(hydrated, student);
    },
    [applyHydratedState]
  );

  const handleLogout = useCallback(async () => {
    logoutSession();
    setAuthenticatedStudent(null);
    setSyntheticId('default');
    setActiveAchievement(null);
    shownAchievementsRef.current.clear();
    const defaultStudent = { id: 'stu_101', ...STUDENT_PROFILE };
    setBaseTodayMinutes(35);
    const hydrated = await hydrateStudentState(defaultStudent.id, INITIAL_LESSONS);
    applyHydratedState(hydrated, defaultStudent);
  }, [applyHydratedState]);

  const syntheticScenarios = useMemo(
    () => (import.meta.env.DEV ? getSyntheticScenarios() : []),
    []
  );

  const handleSwitchSynthetic = useCallback((id) => {
    if (!import.meta.env.DEV) return;
    setSyntheticId(id);
    setActiveAchievement(null);
    shownAchievementsRef.current.clear();
    setCompletedQuizzes([]);

    if (id === 'default') {
      setActiveStudent(STUDENT_PROFILE);
      setLessons(INITIAL_LESSONS);
      setXp(240);
      setCompletedExperiments([]);
      setDailyChallengeDone(false);
      setBaseTodayMinutes(35);
      setTodayBonusMinutes(0);
      return;
    }
    const sc = getSyntheticScenarioById(id);
    if (!sc) return;
    setActiveStudent(sc.student);
    setLessons(sc.lessons);
    setXp(sc.xp);
    setCompletedExperiments(sc.completedExperiments);
    setDailyChallengeDone(sc.dailyChallengeDone);
    setBaseTodayMinutes(sc.baseTodayMinutes ?? 0);
    setTodayBonusMinutes(0);
  }, []);

  useEffect(() => {
    return () => {
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    };
  }, []);

  const triggerAchievement = useCallback(
    (id, payload) => {
      if (shownAchievementsRef.current.has(id)) return;
      shownAchievementsRef.current.add(id);
      setActiveAchievement(payload);
      if (!isSyntheticStudentId(activeStudent.id)) {
        persistAchievement(activeStudent.id || 'stu_101', id, {
          title: payload.title,
        });
      }
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
      toastTimerRef.current = setTimeout(() => setActiveAchievement(null), 4000);
    },
    [activeStudent.id]
  );

  const selectedLesson = useMemo(
    () => lessons.find((l) => l.id === selectedLessonId) || lessons[0],
    [lessons, selectedLessonId]
  );

  const handleOpenLesson = useCallback((lesson) => {
    setSelectedLessonId(lesson.id);
    setActivePage('lesson-details');
  }, []);

  const handleLaunchExperiment = useCallback((expId) => {
    setSelectedExperimentId(expId);
    setActivePage('concept-lab');
  }, []);

  const handleCompleteExperiment = useCallback(
    (expId, rewardXp) => {
      if (completedExperiments.includes(expId)) return;
      setCompletedExperiments((prev) =>
        prev.includes(expId) ? prev : [...prev, expId]
      );
      setXp((currXp) => currXp + rewardXp);
      setTodayBonusMinutes((m) => m + 10);
      triggerAchievement(`exp-${expId}`, {
        level: 3,
        title: 'Concept Lab Mastered',
        message: 'Excellent! You completed an interactive experiment.',
        xpGain: rewardXp,
      });
    },
    [completedExperiments, triggerAchievement]
  );

  const handleCompleteDailyChallenge = useCallback(
    (rewardXp) => {
      if (dailyChallengeDone) return;
      setDailyChallengeDone(true);
      setXp((currXp) => currXp + rewardXp);
      setTodayBonusMinutes((m) => m + 5);
      triggerAchievement('daily-challenge', {
        level: 2,
        title: 'Daily Challenge Solved',
        message: 'Your practice is paying off! Keep the momentum going.',
        xpGain: rewardXp,
      });
    },
    [dailyChallengeDone, triggerAchievement]
  );

  const handleQuizComplete = useCallback(
    (quizId, accuracyPct, score = 0, totalQuestions = 1) => {
      const sid = activeStudent.id || 'stu_101';
      if (!isSyntheticStudentId(sid)) {
        const attempt = {
          quiz_id: quizId,
          score,
          total_questions: totalQuestions,
          percentage: accuracyPct,
        };
        setQuizAttempts((prev) => [...prev, attempt]);
        Promise.resolve(persistQuizSubmission(sid, attempt)).then(() =>
          getSyncStatus(sid).then(setSyncStatus).catch(() => {})
        );
      }

      if (completedQuizzes.includes(quizId)) return;
      setCompletedQuizzes((prev) => [...prev, quizId]);
      setTodayBonusMinutes((m) => m + 8);
      if (accuracyPct >= 70) {
        const nextXp = xp + 30;
        setXp(nextXp);
        if (!isSyntheticStudentId(sid)) {
          persistSettings(sid, { xp: nextXp, todayBonusMinutes: todayBonusMinutes + 8 });
        }
        triggerAchievement(`quiz-${quizId}`, {
          level: 2,
          title: 'Quiz Completed',
          message: `You scored ${accuracyPct}%! Your practice is paying off!`,
          xpGain: 30,
        });
      }
    },
    [activeStudent.id, completedQuizzes, triggerAchievement, xp, todayBonusMinutes]
  );

  const handleToggleSectionComplete = useCallback(
    (lessonId, sectionId) => {
      const sid = activeStudent.id || 'stu_101';
      setLessons((prev) =>
        prev.map((l) => {
          if (l.id !== lessonId) return l;
          const target = l.sections.find((s) => s.id === sectionId);
          const markingDone = target && !target.completed;
          const updatedSections = l.sections.map((s) =>
            s.id === sectionId ? { ...s, completed: !s.completed } : s
          );
          const doneCount = updatedSections.filter((s) => s.completed).length;
          const progress = Math.round((doneCount / updatedSections.length) * 100);
          const status =
            progress === 100
              ? 'completed'
              : progress > 0
              ? 'in_progress'
              : 'not_started';

          const updatedLesson = {
            ...l,
            sections: updatedSections,
            progress,
            status,
          };

          Promise.resolve(
            persistLessonUpdate(
              sid,
              updatedLesson,
              progress === 100 ? 'lesson_completed' : 'lesson_progress'
            )
          ).then(() => getSyncStatus(sid).then(setSyncStatus).catch(() => {}));

          if (markingDone) {
            setTodayBonusMinutes((m) => m + 5);
            if (progress === 100) {
              setXp((curr) => curr + 20);
              triggerAchievement(`lesson-${lessonId}`, {
                level: 2,
                title: 'Lesson Completed',
                message: 'Nice work! Another Class 8 lesson completed!',
                xpGain: 20,
              });
            } else {
              triggerAchievement(`sec-${lessonId}-${sectionId}`, {
                level: 1,
                title: 'Topic Completed',
                message: "You're making steady progress!",
                xpGain: 0,
              });
            }
          }
          return updatedLesson;
        })
      );
    },
    [activeStudent.id, triggerAchievement]
  );

  const handleMarkLessonComplete = useCallback(
    (lessonId) => {
      const sid = activeStudent.id || 'stu_101';
      setLessons((prev) =>
        prev.map((l) => {
          if (l.id !== lessonId || l.progress === 100) return l;
          const updatedSections = l.sections.map((s) => ({
            ...s,
            completed: true,
          }));
          const updatedLesson = {
            ...l,
            sections: updatedSections,
            progress: 100,
            status: 'completed',
          };
          Promise.resolve(
            persistLessonUpdate(sid, updatedLesson, 'lesson_completed')
          ).then(() => getSyncStatus(sid).then(setSyncStatus).catch(() => {}));
          return updatedLesson;
        })
      );
      setXp((curr) => curr + 20);
      setTodayBonusMinutes((m) => m + 10);
      triggerAchievement(`lesson-${lessonId}`, {
        level: 2,
        title: 'Lesson Completed',
        message: 'Nice work! Keep going on your Class 8 journey!',
        xpGain: 20,
      });
    },
    [activeStudent.id, triggerAchievement]
  );

  const handleSaveSettings = useCallback(
    (updates) => {
      setActiveStudent((prev) => ({
        ...prev,
        ...updates,
        firstName: (updates.name || prev.name).split(' ')[0],
      }));
      const sid = activeStudent.id || 'stu_101';
      if (!isSyntheticStudentId(sid)) {
        persistSettings(sid, {
          ...updates,
          language,
          xp,
          todayBonusMinutes,
        });
      }
    },
    [activeStudent.id, language, xp, todayBonusMinutes]
  );

  const todayMinutes = baseTodayMinutes + todayBonusMinutes;

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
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
          />
        );
      case 'my-learning':
        return (
          <MyLearningPage
            lessons={lessons}
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
          />
        );
      case 'explore':
        return (
          <ExploreLessonsPage
            lessons={lessons}
            language={language}
            onOpenLesson={handleOpenLesson}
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
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
            onToggleSectionComplete={handleToggleSectionComplete}
            onMarkLessonComplete={handleMarkLessonComplete}
          />
        );
      case 'quizzes':
        return (
          <PracticeQuizzesPage
            language={language}
            onQuizComplete={handleQuizComplete}
          />
        );
      case 'ai-assistant':
        return <AIAssistantPage language={language} />;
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
          />
        );
      case 'settings':
        return (
          <SettingsPage
            language={language}
            student={activeStudent}
            onToggleLanguage={setLanguage}
            onSaveSettings={handleSaveSettings}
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
          />
        );
    }
  };

  return (
    <div className="relative flex min-h-screen text-[#172033]">
      <AmbientBackground activePage={activePage} />

      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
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
          onNavigate={setActivePage}
          onOpenAuth={() => setAuthModalOpen(true)}
          isAuthenticated={Boolean(authenticatedStudent)}
          syncStatus={syncStatus}
          onSyncNow={handleSyncNow}
          xp={xp}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Suspense key={`${syntheticId}-${activeStudent.id}`} fallback={<PageLoader />}>
            {renderPage()}
          </Suspense>
        </main>
      </div>

      <AchievementToast
        achievement={activeAchievement}
        onDismiss={() => setActiveAchievement(null)}
      />

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        authenticatedStudent={authenticatedStudent}
        onLoginSuccess={handleLoginSuccess}
        onLogout={handleLogout}
        language={language}
      />

      {import.meta.env.DEV && syntheticScenarios.length > 0 && (
        <div className="fixed bottom-4 left-4 z-50 hidden items-center gap-2 rounded-xl border border-[#EDE9FE] bg-white/95 px-3 py-1.5 text-[11px] shadow-md backdrop-blur-xs lg:flex">
          <span className="font-bold text-[#4338CA]">DEV DATA:</span>
          <select
            aria-label="Synthetic student scenario"
            value={syntheticId}
            onChange={(e) => handleSwitchSynthetic(e.target.value)}
            className="rounded-lg border border-[#EDE9FE] bg-[#F8F7FF] px-2 py-1 text-[11px] font-semibold text-[#172033] focus:outline-none"
          >
            <option value="default">Default (Ananya)</option>
            {syntheticScenarios.map((sc) => (
              <option key={sc.id} value={sc.id}>
                {sc.label}
              </option>
            ))}
          </select>
        </div>
      )}
    </div>
  );
}

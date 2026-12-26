import React, { useState, useCallback, useMemo, lazy, Suspense } from 'react';
import Sidebar from './components/Sidebar';
import TopNav from './components/TopNav';
import AmbientBackground from './components/common/AmbientBackground';
import DashboardPage from './pages/DashboardPage';
import { LESSONS as INITIAL_LESSONS } from './data/mockData';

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
  const [dailyChallengeDone, setDailyChallengeDone] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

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
    },
    [completedExperiments]
  );

  const handleCompleteDailyChallenge = useCallback(
    (rewardXp) => {
      if (dailyChallengeDone) return;
      setDailyChallengeDone(true);
      setXp((currXp) => currXp + rewardXp);
    },
    [dailyChallengeDone]
  );

  const handleToggleSectionComplete = useCallback((lessonId, sectionId) => {
    setLessons((prev) =>
      prev.map((l) => {
        if (l.id !== lessonId) return l;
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
        return { ...l, sections: updatedSections, progress, status };
      })
    );
  }, []);

  const handleMarkLessonComplete = useCallback((lessonId) => {
    setLessons((prev) =>
      prev.map((l) => {
        if (l.id !== lessonId || l.progress === 100) return l;
        const updatedSections = l.sections.map((s) => ({
          ...s,
          completed: true,
        }));
        return {
          ...l,
          sections: updatedSections,
          progress: 100,
          status: 'completed',
        };
      })
    );
  }, []);

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return (
          <DashboardPage
            lessons={lessons}
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
            onLaunchExperiment={handleLaunchExperiment}
            xp={xp}
            completedExperiments={completedExperiments}
            dailyChallengeDone={dailyChallengeDone}
            onCompleteDailyChallenge={handleCompleteDailyChallenge}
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
        return <PracticeQuizzesPage language={language} />;
      case 'ai-assistant':
        return <AIAssistantPage language={language} />;
      case 'progress':
        return (
          <MyProgressPage
            language={language}
            xp={xp}
            completedExperiments={completedExperiments}
          />
        );
      case 'settings':
        return (
          <SettingsPage
            language={language}
            onToggleLanguage={setLanguage}
          />
        );
      default:
        return (
          <DashboardPage
            lessons={lessons}
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
            onLaunchExperiment={handleLaunchExperiment}
            xp={xp}
            completedExperiments={completedExperiments}
            dailyChallengeDone={dailyChallengeDone}
            onCompleteDailyChallenge={handleCompleteDailyChallenge}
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
          onToggleLanguage={setLanguage}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          onNavigate={setActivePage}
          xp={xp}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <Suspense fallback={<PageLoader />}>{renderPage()}</Suspense>
        </main>
      </div>
    </div>
  );
}

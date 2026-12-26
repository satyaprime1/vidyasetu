import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import TopNav from './components/TopNav';
import DashboardPage from './pages/DashboardPage';
import MyLearningPage from './pages/MyLearningPage';
import ExploreLessonsPage from './pages/ExploreLessonsPage';
import LessonDetailsPage from './pages/LessonDetailsPage';
import ConceptLabPage from './pages/ConceptLabPage';
import PracticeQuizzesPage from './pages/PracticeQuizzesPage';
import AIAssistantPage from './pages/AIAssistantPage';
import MyProgressPage from './pages/MyProgressPage';
import SettingsPage from './pages/SettingsPage';
import { LESSONS as INITIAL_LESSONS } from './data/mockData';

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

  const selectedLesson =
    lessons.find((l) => l.id === selectedLessonId) || lessons[0];

  const handleOpenLesson = (lesson) => {
    setSelectedLessonId(lesson.id);
    setActivePage('lesson-details');
  };

  const handleLaunchExperiment = (expId) => {
    setSelectedExperimentId(expId);
    setActivePage('concept-lab');
  };

  const handleCompleteExperiment = (expId, rewardXp) => {
    if (!completedExperiments.includes(expId)) {
      setCompletedExperiments((prev) => [...prev, expId]);
      setXp((prev) => prev + rewardXp);
    }
  };

  const handleCompleteDailyChallenge = (rewardXp) => {
    if (!dailyChallengeDone) {
      setDailyChallengeDone(true);
      setXp((prev) => prev + rewardXp);
    }
  };

  const handleToggleSectionComplete = (lessonId, sectionId) => {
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
  };

  const handleMarkLessonComplete = (lessonId) => {
    setLessons((prev) =>
      prev.map((l) => {
        if (l.id !== lessonId) return l;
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
  };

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
    <div className="flex min-h-screen bg-[#F8F7FF] text-[#172033]">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        language={language}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <TopNav
          language={language}
          onToggleLanguage={setLanguage}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          onNavigate={setActivePage}
          xp={xp}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}

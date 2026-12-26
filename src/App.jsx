import React, { useState } from 'react';
import Sidebar from './components/Sidebar';
import TopNav from './components/TopNav';
import DashboardPage from './pages/DashboardPage';
import MyLearningPage from './pages/MyLearningPage';
import ExploreLessonsPage from './pages/ExploreLessonsPage';
import LessonDetailsPage from './pages/LessonDetailsPage';
import PracticeQuizzesPage from './pages/PracticeQuizzesPage';
import AIAssistantPage from './pages/AIAssistantPage';
import MyProgressPage from './pages/MyProgressPage';
import SettingsPage from './pages/SettingsPage';
import { LESSONS } from './data/mockData';

export default function App() {
  const [activePage, setActivePage] = useState('dashboard');
  const [language, setLanguage] = useState('en');
  const [selectedLesson, setSelectedLesson] = useState(LESSONS[0]);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const handleOpenLesson = (lesson) => {
    setSelectedLesson(lesson);
    setActivePage('lesson-details');
  };

  const renderPage = () => {
    switch (activePage) {
      case 'dashboard':
        return (
          <DashboardPage
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
          />
        );
      case 'my-learning':
        return (
          <MyLearningPage
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
          />
        );
      case 'explore':
        return (
          <ExploreLessonsPage
            language={language}
            onOpenLesson={handleOpenLesson}
          />
        );
      case 'lesson-details':
        return (
          <LessonDetailsPage
            lesson={selectedLesson}
            language={language}
            onBack={() => setActivePage('explore')}
            onNavigate={setActivePage}
          />
        );
      case 'quizzes':
        return <PracticeQuizzesPage language={language} />;
      case 'ai-assistant':
        return <AIAssistantPage language={language} />;
      case 'progress':
        return <MyProgressPage language={language} />;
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
            language={language}
            onNavigate={setActivePage}
            onOpenLesson={handleOpenLesson}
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
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {renderPage()}
        </main>
      </div>
    </div>
  );
}

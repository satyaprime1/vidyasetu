import React, { useState, useMemo } from 'react';
import { Search } from 'lucide-react';
import { LESSONS, UI_TEXT } from '../data/mockData';
import LessonCard from '../components/LessonCard';
import EmptyState from '../components/EmptyState';
import SubjectPieCard from '../components/progress/SubjectPieCard';

const TABS = [
  { id: 'in_progress', label: 'In Progress' },
  { id: 'completed', label: 'Completed' },
  { id: 'saved', label: 'Saved' },
];

export default function MyLearningPage({ lessons = LESSONS, language, onOpenLesson, onNavigate }) {
  const [activeTab, setActiveTab] = useState('in_progress');
  const [query, setQuery] = useState('');
  const t = UI_TEXT[language];

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return lessons.filter((lesson) => {
      const matchesTab =
        activeTab === 'saved' ? lesson.saved : lesson.status === activeTab;
      const matchesQuery =
        !q ||
        lesson.title.toLowerCase().includes(q) ||
        lesson.titleTe.toLowerCase().includes(q) ||
        lesson.subject.toLowerCase().includes(q);
      return matchesTab && matchesQuery;
    });
  }, [lessons, activeTab, query]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {language === 'te' ? 'నా అభ్యాసం' : 'My Learning'}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Track your active, completed, and saved Class 8 lessons across all subjects.
          </p>
        </div>

        {/* Search input */}
        <div className="relative w-full sm:w-72">
          <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t.searchPlaceholder}
            className="w-full rounded-xl border border-[#EDE9FE] bg-white py-2.5 pr-4 pl-10 text-sm text-[#172033] placeholder:text-slate-400 focus:border-[#4338CA] focus:outline-none"
          />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-[#EDE9FE] pb-3">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveTab(tab.id)}
            className={`rounded-xl px-4 py-2 text-xs font-semibold transition-all sm:text-sm ${
              activeTab === tab.id
                ? 'bg-[#4338CA] text-white shadow-xs'
                : 'bg-white text-slate-600 hover:bg-[#EDE9FE] hover:text-[#4338CA]'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Lessons + Combined Subject Pie Chart */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8 xl:col-span-9">
          {filtered.length === 0 ? (
            <EmptyState
              title="No matching lessons"
              description="You don't have any lessons matching this filter yet."
              actionLabel="Explore All Lessons"
              onAction={() => onNavigate('explore')}
            />
          ) : (
            <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
              {filtered.map((lesson) => (
                <LessonCard
                  key={lesson.id}
                  lesson={lesson}
                  language={language}
                  onOpenLesson={onOpenLesson}
                />
              ))}
            </div>
          )}
        </div>

        <aside className="lg:col-span-4 xl:col-span-3">
          <SubjectPieCard lessons={lessons} language={language} />
        </aside>
      </div>
    </div>
  );
}

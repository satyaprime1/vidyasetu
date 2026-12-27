import React, { useState, useMemo } from 'react';
import { Search, SlidersHorizontal, X } from 'lucide-react';
import { LESSONS, UI_TEXT } from '../data/mockData';
import LessonCard from '../components/LessonCard';
import EmptyState from '../components/EmptyState';

const SUBJECTS = ['All', 'Mathematics', 'Science', 'English', 'Social Studies'];
const DIFFICULTIES = ['All', 'Beginner', 'Intermediate', 'Advanced'];

export default function ExploreLessonsPage({
  lessons = LESSONS,
  language,
  onOpenLesson,
  downloadedIds,
  downloadingIds,
  downloadFeedback,
  onDismissDownloadFeedback,
  onDownloadLesson,
}) {
  const [subject, setSubject] = useState('All');
  const [difficulty, setDifficulty] = useState('All');
  const [query, setQuery] = useState('');
  const t = UI_TEXT[language];

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return lessons.filter((lesson) => {
      const matchSubject = subject === 'All' || lesson.subject === subject;
      const matchDiff = difficulty === 'All' || lesson.difficulty === difficulty;
      const matchQuery =
        !q ||
        lesson.title.toLowerCase().includes(q) ||
        lesson.titleTe.toLowerCase().includes(q) ||
        lesson.subject.toLowerCase().includes(q);
      return matchSubject && matchDiff && matchQuery;
    });
  }, [lessons, subject, difficulty, query]);

  const resetFilters = () => {
    setSubject('All');
    setDifficulty('All');
    setQuery('');
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172033]">
          {language === 'te' ? 'పాఠాలు చూడండి' : 'Explore Class 8 Lessons'}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Browse bilingual lessons designed for Class 8 students in English and తెలుగు.
        </p>
      </div>

      {downloadFeedback && (
        <div
          role="status"
          className={`flex items-center justify-between gap-3 rounded-2xl border px-4 py-3 text-xs font-semibold ${
            downloadFeedback.type === 'error'
              ? 'border-red-200 bg-red-50 text-red-700'
              : downloadFeedback.type === 'info'
              ? 'border-indigo-200 bg-[#EDE9FE]/60 text-[#4338CA]'
              : 'border-emerald-200 bg-emerald-50 text-[#16A34A]'
          }`}
        >
          <span>{downloadFeedback.message}</span>
          {onDismissDownloadFeedback && (
            <button
              type="button"
              onClick={onDismissDownloadFeedback}
              aria-label="Dismiss notification"
              className="rounded-lg p-1 hover:bg-black/5"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      )}

      {/* Filters Bar */}
      <div className="rounded-2xl border border-[#EDE9FE] bg-white p-4 shadow-xs">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          {/* Subject Pills */}
          <div className="flex flex-wrap gap-2">
            {SUBJECTS.map((sub) => (
              <button
                key={sub}
                type="button"
                onClick={() => setSubject(sub)}
                className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition-all ${
                  subject === sub
                    ? 'bg-[#4338CA] text-white'
                    : 'bg-[#F8F7FF] text-slate-600 hover:bg-[#EDE9FE] hover:text-[#4338CA]'
                }`}
              >
                {sub}
              </button>
            ))}
          </div>

          {/* Search & Difficulty */}
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative">
              <Search className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t.searchPlaceholder}
                className="w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] py-2 pr-3 pl-9 text-xs text-[#172033] placeholder:text-slate-400 focus:border-[#4338CA] focus:bg-white focus:outline-none sm:w-56"
              />
            </div>

            <div className="flex items-center gap-2">
              <SlidersHorizontal className="h-4 w-4 text-slate-400" />
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                aria-label="Filter by difficulty"
                className="rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-2 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
              >
                {DIFFICULTIES.map((d) => (
                  <option key={d} value={d}>
                    {d === 'All' ? 'All Levels' : d}
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No lessons match your filters"
          description="Try resetting your subject or difficulty filter to see all Class 8 lessons."
          actionLabel="Reset Filters"
          onAction={resetFilters}
        />
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {filtered.map((lesson) => (
            <LessonCard
              key={lesson.id}
              lesson={lesson}
              language={language}
              onOpenLesson={onOpenLesson}
              isDownloaded={Boolean(downloadedIds?.has?.(String(lesson.id)))}
              isDownloading={Boolean(downloadingIds?.has?.(String(lesson.id)))}
              onDownloadLesson={onDownloadLesson}
            />
          ))}
        </div>
      )}
    </div>
  );
}

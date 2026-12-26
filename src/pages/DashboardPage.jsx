import React from 'react';
import { Sparkles, ArrowRight, BookOpenCheck } from 'lucide-react';
import {
  DASHBOARD_STATS,
  LESSONS,
  UI_TEXT,
} from '../data/mockData';
import StatCard from '../components/StatCard';
import LessonCard from '../components/LessonCard';
import ProgressCharts from '../components/ProgressCharts';

export default function DashboardPage({
  language,
  onNavigate,
  onOpenLesson,
}) {
  const t = UI_TEXT[language];
  const continueLessons = LESSONS.filter((l) => l.status === 'in_progress').slice(0, 3);
  const recommendedSubjects = ['Mathematics', 'Science', 'English', 'Social Studies'];
  const recommendedLessons = recommendedSubjects
    .map((subj) => LESSONS.find((l) => l.subject === subj && l.recommended))
    .filter(Boolean);

  return (
    <div className="space-y-8">
      {/* Welcome Section */}
      <section className="relative overflow-hidden rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xs sm:p-8">
        <div className="grid grid-cols-1 items-center gap-6 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
              <BookOpenCheck className="h-3.5 w-3.5" />
              Class 8 • Telugu & English
            </span>

            <h1 className="mt-4 text-2xl font-extrabold tracking-tight text-[#172033] sm:text-3xl">
              {t.welcomeBack}
            </h1>
            <p className="mt-2.5 max-w-2xl text-sm leading-relaxed text-slate-600 sm:text-base">
              {t.welcomeSub}
            </p>

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => onNavigate('my-learning')}
                className="inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-colors hover:bg-[#3730A3]"
              >
                <span>{t.continueLearning}</span>
                <ArrowRight className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate('explore')}
                className="inline-flex items-center gap-2 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-5 py-2.5 text-sm font-semibold text-[#4338CA] transition-colors hover:bg-[#EDE9FE]"
              >
                <span>Explore Class 8</span>
              </button>
            </div>
          </div>

          {/* Clean geometric educational illustration */}
          <div className="hidden lg:col-span-5 lg:flex lg:justify-end">
            <div className="relative flex h-48 w-full max-w-sm items-center justify-center rounded-2xl bg-[#F8F7FF] p-6 border border-[#EDE9FE]">
              <svg
                viewBox="0 0 260 170"
                className="h-full w-full"
                fill="none"
                xmlns="http://www.w3.org/2000/svg"
                aria-hidden="true"
              >
                <rect x="20" y="25" width="140" height="105" rx="14" fill="#FFFFFF" stroke="#DDD6FE" strokeWidth="2" />
                <rect x="34" y="42" width="68" height="10" rx="5" fill="#4338CA" />
                <rect x="34" y="62" width="110" height="8" rx="4" fill="#EDE9FE" />
                <rect x="34" y="78" width="90" height="8" rx="4" fill="#EDE9FE" />
                <rect x="34" y="100" width="52" height="16" rx="8" fill="#16A34A" fillOpacity="0.15" />
                <circle cx="50" cy="108" r="4" fill="#16A34A" />
                <rect x="59" y="105" width="20" height="6" rx="3" fill="#16A34A" />

                <rect x="145" y="55" width="95" height="90" rx="14" fill="#4338CA" />
                <circle cx="172" cy="84" r="14" fill="#8B5CF6" />
                <path d="M167 84L171 88L178 80" stroke="#FFFFFF" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
                <rect x="160" y="108" width="64" height="8" rx="4" fill="#FFFFFF" fillOpacity="0.9" />
                <rect x="160" y="122" width="42" height="6" rx="3" fill="#EDE9FE" fillOpacity="0.7" />
              </svg>
            </div>
          </div>
        </div>
      </section>

      {/* Statistics Cards */}
      <section aria-label="Learning Statistics">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {DASHBOARD_STATS.map((stat) => (
            <StatCard
              key={stat.id}
              id={stat.id}
              label={t[stat.key]}
              value={stat.value}
              subtext={stat.subtext}
              trend={stat.trend}
              color={stat.color}
            />
          ))}
        </div>
      </section>

      {/* Continue Learning */}
      <section>
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-[#172033]">
              {t.continueLearning}
            </h2>
            <p className="text-xs text-slate-500">
              Pick up right where you left off
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('my-learning')}
            className="text-xs font-semibold text-[#4338CA] hover:underline"
          >
            {t.viewAll}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
          {continueLessons.map((lesson) => (
            <LessonCard
              key={lesson.id}
              lesson={lesson}
              language={language}
              onOpenLesson={onOpenLesson}
            />
          ))}
        </div>
      </section>

      {/* Learning Progress Visualization */}
      <section>
        <ProgressCharts language={language} />
      </section>

      {/* Recommended Lessons */}
      <section>
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-bold text-[#172033]">
              {t.recommendedLessons}
            </h2>
            <p className="text-xs text-slate-500">
              Mathematics, Science, English & Social Studies
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate('explore')}
            className="text-xs font-semibold text-[#4338CA] hover:underline"
          >
            {t.viewAll}
          </button>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">
          {recommendedLessons.map((lesson) => (
            <LessonCard
              key={lesson.id}
              lesson={lesson}
              language={language}
              onOpenLesson={onOpenLesson}
              compact
            />
          ))}
        </div>
      </section>

      {/* AI Assistant Promotional Card */}
      <section className="rounded-3xl border border-[#EDE9FE] bg-gradient-to-r from-[#4338CA] to-[#8B5CF6] p-6 text-white shadow-sm sm:p-8">
        <div className="flex flex-col items-start justify-between gap-6 md:flex-row md:items-center">
          <div className="max-w-xl">
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold backdrop-blur-xs">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Telugu & English AI Companion</span>
            </div>
            <h2 className="mt-3 text-xl font-bold sm:text-2xl">
              {t.needHelp}
            </h2>
            <p className="mt-1.5 text-sm text-indigo-100">
              {t.needHelpSub}
            </p>
          </div>

          <button
            type="button"
            onClick={() => onNavigate('ai-assistant')}
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-white px-5 py-3 text-sm font-bold text-[#4338CA] shadow-sm transition-transform hover:scale-[1.02]"
          >
            <Sparkles className="h-4 w-4" />
            <span>{t.exploreAssistant}</span>
          </button>
        </div>
      </section>
    </div>
  );
}

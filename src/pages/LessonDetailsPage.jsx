import React, { useState } from 'react';
import {
  ArrowLeft,
  Clock,
  CheckCircle2,
  Circle,
  Sparkles,
  ClipboardCheck,
  Languages,
} from 'lucide-react';
import { LESSONS } from '../data/mockData';

export default function LessonDetailsPage({
  lesson,
  language,
  onBack,
  onNavigate,
}) {
  const currentLesson = lesson || LESSONS[0];
  const [viewLang, setViewLang] = useState(language);
  const [completedSections, setCompletedSections] = useState(
    currentLesson.sections.filter((s) => s.completed).map((s) => s.id)
  );

  const toggleSection = (id) => {
    setCompletedSections((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const progressPct = Math.round(
    (completedSections.length / currentLesson.sections.length) * 100
  );

  return (
    <div className="space-y-6">
      {/* Top Breadcrumb + Bilingual Toggle */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-2 rounded-xl border border-[#EDE9FE] bg-white px-3.5 py-2 text-xs font-semibold text-[#172033] hover:bg-[#F8F7FF]"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>Back to Lessons</span>
        </button>

        <div className="flex items-center gap-2 rounded-xl border border-[#EDE9FE] bg-white p-1">
          <Languages className="ml-2 h-4 w-4 text-[#4338CA]" />
          <button
            type="button"
            onClick={() => setViewLang('en')}
            className={`rounded-lg px-3 py-1 text-xs font-semibold ${
              viewLang === 'en'
                ? 'bg-[#4338CA] text-white'
                : 'text-slate-600 hover:text-[#172033]'
            }`}
          >
            English Explanation
          </button>
          <button
            type="button"
            onClick={() => setViewLang('te')}
            className={`rounded-lg px-3 py-1 text-xs font-semibold ${
              viewLang === 'te'
                ? 'bg-[#4338CA] text-white'
                : 'text-slate-600 hover:text-[#172033]'
            }`}
          >
            తెలుగు వివరణ
          </button>
        </div>
      </div>

      {/* Lesson Hero Card */}
      <div className="rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xs sm:p-8">
        <div className="flex flex-wrap items-center gap-2 text-xs font-semibold">
          <span className="rounded-full bg-[#EDE9FE] px-3 py-1 text-[#4338CA]">
            {viewLang === 'te' ? currentLesson.subjectTe : currentLesson.subject}
          </span>
          <span className="rounded-full bg-[#F8F7FF] px-3 py-1 text-slate-600">
            {currentLesson.chapter}
          </span>
          <span className="rounded-full bg-[#F8F7FF] px-3 py-1 text-slate-600">
            {currentLesson.difficulty}
          </span>
          <span className="inline-flex items-center gap-1 rounded-full bg-[#F8F7FF] px-3 py-1 text-slate-600">
            <Clock className="h-3.5 w-3.5 text-[#8B5CF6]" />
            {currentLesson.duration}
          </span>
        </div>

        <h1 className="mt-4 text-2xl font-extrabold text-[#172033] sm:text-3xl">
          {viewLang === 'te' ? currentLesson.titleTe : currentLesson.title}
        </h1>
        <p className="mt-1 text-sm font-medium text-[#8B5CF6]">
          {viewLang === 'te' ? currentLesson.title : currentLesson.titleTe}
        </p>

        <p className="mt-4 max-w-3xl text-sm leading-relaxed text-slate-600">
          {viewLang === 'te' ? currentLesson.summaryTe : currentLesson.summaryEn}
        </p>

        {/* Progress Bar */}
        <div className="mt-6 max-w-md">
          <div className="mb-1.5 flex items-center justify-between text-xs font-semibold">
            <span className="text-slate-500">Lesson Completion</span>
            <span className="text-[#16A34A]">{progressPct}%</span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#EDE9FE]">
            <div
              className="h-full rounded-full bg-[#16A34A] transition-all duration-300"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>
      </div>

      {/* Lesson Sections */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 lg:col-span-2">
          {currentLesson.sections.map((sec, idx) => {
            const done = completedSections.includes(sec.id);
            return (
              <div
                key={sec.id}
                className={`rounded-2xl border p-5 transition-all ${
                  done
                    ? 'border-emerald-200 bg-white'
                    : 'border-[#EDE9FE] bg-white'
                }`}
              >
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <span className="text-xs font-bold uppercase tracking-wider text-[#8B5CF6]">
                      Topic {idx + 1}
                    </span>
                    <h2 className="mt-1 text-lg font-bold text-[#172033]">
                      {viewLang === 'te' ? sec.titleTe : sec.title}
                    </h2>
                  </div>

                  <button
                    type="button"
                    onClick={() => toggleSection(sec.id)}
                    className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition-colors ${
                      done
                        ? 'bg-emerald-50 text-[#16A34A]'
                        : 'bg-[#F8F7FF] text-slate-600 hover:bg-[#EDE9FE] hover:text-[#4338CA]'
                    }`}
                  >
                    {done ? (
                      <>
                        <CheckCircle2 className="h-4 w-4" />
                        <span>Completed</span>
                      </>
                    ) : (
                      <>
                        <Circle className="h-4 w-4" />
                        <span>Mark Done</span>
                      </>
                    )}
                  </button>
                </div>

                <p className="mt-3 text-sm leading-relaxed text-slate-600">
                  {viewLang === 'te' ? sec.contentTe : sec.contentEn}
                </p>

                {/* Bilingual Quick Reference */}
                <div className="mt-4 rounded-xl bg-[#F8F7FF] p-3.5 text-xs text-slate-600">
                  <span className="font-semibold text-[#4338CA]">
                    {viewLang === 'te' ? 'English Note: ' : 'తెలుగు సారాంశం: '}
                  </span>
                  {viewLang === 'te' ? sec.contentEn : sec.contentTe}
                </div>
              </div>
            );
          })}
        </div>

        {/* Right Action Sidebar */}
        <div className="space-y-4">
          <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs">
            <h3 className="text-base font-bold text-[#172033]">
              Ready to test yourself?
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-slate-500">
              Practice Class 8 questions on this topic or ask the AI assistant if anything feels unclear.
            </p>

            <div className="mt-4 space-y-2.5">
              <button
                type="button"
                onClick={() => onNavigate('quizzes')}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#4338CA] px-4 py-2.5 text-xs font-semibold text-white hover:bg-[#3730A3]"
              >
                <ClipboardCheck className="h-4 w-4" />
                <span>Take Practice Quiz</span>
              </button>

              <button
                type="button"
                onClick={() => onNavigate('ai-assistant')}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-4 py-2.5 text-xs font-semibold text-[#4338CA] hover:bg-[#EDE9FE]"
              >
                <Sparkles className="h-4 w-4" />
                <span>Ask AI in Telugu / EN</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

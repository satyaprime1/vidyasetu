import React, { useState, useEffect } from 'react';
import {
  ArrowLeft,
  ArrowRight,
  Clock,
  CheckCircle2,
  Circle,
  Sparkles,
  ClipboardCheck,
  Target,
  Lightbulb,
  BookOpen,
  Download,
  Loader2,
  HardDriveDownload,
  Info,
  WifiOff,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import LessonIllustration from '../components/lessons/LessonIllustration';
import LanguageToggle from '../components/common/LanguageToggle';

export default function LessonDetailsPage({
  lesson,
  lessons,
  language,
  onBack,
  onNavigate,
  onOpenLesson,
  onToggleSectionComplete,
  onMarkLessonComplete,
  isDownloaded = false,
  isDownloading = false,
  onDownloadLesson,
  lessonLoadState = null,
  downloadFeedback = null,
}) {
  const currentLesson = lesson || lessons[0];
  const [viewLang, setViewLang] = useState(language);
  const [activeTopicIdx, setActiveTopicIdx] = useState(0);

  useEffect(() => {
    setViewLang(language);
  }, [language]);

  useEffect(() => {
    setActiveTopicIdx(0);
  }, [currentLesson.id]);

  const t = UI_TEXT[viewLang];
  const sections = currentLesson.sections || [];
  const activeTopic = sections[activeTopicIdx] || sections[0];

  const lessonIdx = lessons.findIndex((l) => l.id === currentLesson.id);
  const prevLesson = lessonIdx > 0 ? lessons[lessonIdx - 1] : null;
  const nextLesson = lessonIdx < lessons.length - 1 ? lessons[lessonIdx + 1] : null;

  const isCompleted = currentLesson.progress === 100;
  const objectives =
    viewLang === 'te' ? currentLesson.objectivesTe : currentLesson.objectivesEn;

  return (
    <div className="space-y-6">
      {/* Top Bar: Back + Language Selector */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <button
          type="button"
          onClick={onBack}
          className="inline-flex items-center gap-2 rounded-xl border border-[#EDE9FE] bg-white px-3.5 py-2 text-xs font-semibold text-[#172033] transition-colors hover:bg-[#F8F7FF]"
        >
          <ArrowLeft className="h-4 w-4" />
          <span>{t.backToLessons}</span>
        </button>

        <LanguageToggle
          value={viewLang}
          onChange={setViewLang}
          ariaLabel="Lesson content language"
        />
      </div>

      {/* Offline / Content Notice Banners */}
      {lessonLoadState?.error && (
        <div className="flex items-center gap-2.5 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs font-semibold text-amber-800">
          <WifiOff className="h-4 w-4 shrink-0" />
          <span>{lessonLoadState.error}</span>
        </div>
      )}

      {currentLesson.contentNotice && (
        <div className="flex items-start gap-2.5 rounded-2xl border border-indigo-200 bg-[#EDE9FE]/60 px-4 py-3 text-xs font-medium text-[#4338CA]">
          <Info className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{currentLesson.contentNotice}</span>
        </div>
      )}

      {downloadFeedback && (
        <div
          role="status"
          className={`rounded-2xl border px-4 py-3 text-xs font-semibold ${
            downloadFeedback.type === 'error'
              ? 'border-red-200 bg-red-50 text-red-700'
              : downloadFeedback.type === 'info'
              ? 'border-indigo-200 bg-[#EDE9FE]/60 text-[#4338CA]'
              : 'border-emerald-200 bg-emerald-50 text-[#16A34A]'
          }`}
        >
          {downloadFeedback.message}
        </div>
      )}

      {/* Lesson Hero Header */}
      <div className="vs-card rounded-3xl border border-[#EDE9FE] bg-white p-6 sm:p-8">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-start">
          <div className="max-w-3xl">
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
              {lessonLoadState?.contentSource === 'downloaded' && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-3 py-1 text-[#16A34A]">
                  <HardDriveDownload className="h-3.5 w-3.5" />
                  Downloaded Copy (Offline)
                </span>
              )}
              {lessonLoadState?.contentSource === 'online' && (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#EDE9FE] px-3 py-1 text-[#4338CA]">
                  Online (Latest)
                </span>
              )}
              {lessonLoadState?.contentSource === 'bundled' && (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#F8F7FF] px-3 py-1 text-slate-600">
                  Bundled Content
                </span>
              )}
              {currentLesson.translationGroupId && (
                <span className="rounded-full bg-[#F8F7FF] px-3 py-1 text-slate-500">
                  Group: {currentLesson.translationGroupId}
                </span>
              )}
            </div>

            <h1 className="mt-4 text-2xl font-extrabold leading-snug text-[#172033] sm:text-3xl">
              {viewLang === 'te' ? currentLesson.titleTe : currentLesson.title}
            </h1>
            <p className="mt-1 text-sm font-medium text-[#8B5CF6]">
              {viewLang === 'te' ? currentLesson.title : currentLesson.titleTe}
            </p>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              {viewLang === 'te' ? currentLesson.summaryTe : currentLesson.summaryEn}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            {onDownloadLesson && (
              <button
                type="button"
                onClick={() => onDownloadLesson(currentLesson)}
                disabled={isDownloaded || isDownloading}
                className={`inline-flex shrink-0 items-center gap-2 rounded-xl border px-4 py-2.5 text-xs font-semibold transition-all ${
                  isDownloaded
                    ? 'border-emerald-200 bg-emerald-50 text-[#16A34A] cursor-default'
                    : 'border-[#EDE9FE] bg-[#F8F7FF] text-[#4338CA] hover:bg-[#EDE9FE]'
                }`}
              >
                {isDownloading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : isDownloaded ? (
                  <CheckCircle2 className="h-4 w-4" />
                ) : (
                  <Download className="h-4 w-4" />
                )}
                <span>
                  {isDownloading
                    ? 'Downloading...'
                    : isDownloaded
                    ? 'Downloaded'
                    : 'Download Offline'}
                </span>
              </button>
            )}

            <button
              type="button"
              onClick={() => onMarkLessonComplete(currentLesson.id)}
              className={`inline-flex shrink-0 items-center gap-2 rounded-xl px-4 py-2.5 text-xs font-semibold transition-all ${
                isCompleted
                  ? 'bg-emerald-50 text-[#16A34A] border border-emerald-200'
                  : 'bg-[#4338CA] text-white shadow-xs hover:bg-[#3730A3]'
              }`}
            >
              <CheckCircle2 className="h-4 w-4" />
              <span>
                {isCompleted ? t.lessonCompletedBadge : t.markLessonComplete}
              </span>
            </button>
          </div>
        </div>

        {/* Reading Progress Bar */}
        <div className="mt-6 max-w-lg">
          <div className="mb-1.5 flex items-center justify-between text-xs font-semibold">
            <span className="text-slate-500">{t.readingProgress}</span>
            <span className="text-[#16A34A]">{currentLesson.progress}%</span>
          </div>
          <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#EDE9FE]">
            <div
              className="h-full rounded-full bg-[#16A34A] transition-all duration-300"
              style={{ width: `${currentLesson.progress}%` }}
            />
          </div>
        </div>
      </div>

      {/* Main Viewer Grid: Topic Navigator + Active Topic Content */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Chapter Topics & Learning Objectives */}
        <aside className="space-y-5 lg:col-span-4">
          {/* Topic Navigation */}
          <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#4338CA]" />
              <h2 className="text-sm font-bold text-[#172033]">
                {t.chapterTopics}
              </h2>
            </div>

            <div className="mt-3 space-y-2">
              {sections.map((sec, idx) => {
                const isSelected = idx === activeTopicIdx;
                return (
                  <button
                    key={sec.id}
                    type="button"
                    onClick={() => setActiveTopicIdx(idx)}
                    className={`flex w-full items-start gap-2.5 rounded-xl border p-3 text-left text-xs transition-all ${
                      isSelected
                        ? 'border-[#4338CA] bg-[#EDE9FE]/60 text-[#4338CA]'
                        : 'border-transparent bg-[#F8F7FF]/70 text-[#172033] hover:bg-[#F8F7FF]'
                    }`}
                  >
                    {sec.completed ? (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#16A34A]" />
                    ) : (
                      <Circle className="mt-0.5 h-4 w-4 shrink-0 text-slate-400" />
                    )}
                    <div className="min-w-0">
                      <span className="block font-bold">
                        {idx + 1}. {viewLang === 'te' ? sec.titleTe : sec.title}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Learning Objectives */}
          {objectives && (
            <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs">
              <div className="flex items-center gap-2">
                <Target className="h-4 w-4 text-[#8B5CF6]" />
                <h2 className="text-sm font-bold text-[#172033]">
                  {t.learningObjectives}
                </h2>
              </div>
              <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-600">
                {objectives.map((obj, idx) => (
                  <li key={idx} className="flex items-start gap-2">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#4338CA]" />
                    <span>{obj}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Quick Actions */}
          <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs space-y-2.5">
            <button
              type="button"
              onClick={() => onNavigate('quizzes', currentLesson.id)}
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
        </aside>

        {/* Right: Active Topic Content */}
        <section className="space-y-5 lg:col-span-8">
          {activeTopic && (
            <div
              key={activeTopic.id}
              className="vs-popover-enter rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xs sm:p-8"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-[#8B5CF6]">
                    Topic {activeTopicIdx + 1} of {sections.length}
                  </span>
                  <h2 className="mt-1 text-xl font-extrabold text-[#172033] sm:text-2xl">
                    {viewLang === 'te' ? activeTopic.titleTe : activeTopic.title}
                  </h2>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    onToggleSectionComplete(currentLesson.id, activeTopic.id)
                  }
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition-colors ${
                    activeTopic.completed
                      ? 'bg-emerald-50 text-[#16A34A]'
                      : 'bg-[#F8F7FF] text-slate-700 hover:bg-[#EDE9FE] hover:text-[#4338CA]'
                  }`}
                >
                  {activeTopic.completed ? (
                    <>
                      <CheckCircle2 className="h-4 w-4" />
                      <span>{t.topicCompleted}</span>
                    </>
                  ) : (
                    <>
                      <Circle className="h-4 w-4" />
                      <span>{t.markTopicDone}</span>
                    </>
                  )}
                </button>
              </div>

              {/* Educational Illustration */}
              <div className="mt-5">
                <LessonIllustration subject={currentLesson.subject} />
              </div>

              {/* Main Explanation */}
              <p className="mt-5 text-sm leading-relaxed text-[#172033] sm:text-base">
                {viewLang === 'te' ? activeTopic.contentTe : activeTopic.contentEn}
              </p>

              {/* Bilingual Companion Note */}
              <div className="mt-4 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4 text-xs leading-relaxed text-slate-700 sm:text-sm">
                <span className="font-bold text-[#4338CA]">
                  {viewLang === 'te' ? 'English Summary: ' : 'తెలుగు వివరణ: '}
                </span>
                {viewLang === 'te' ? activeTopic.contentEn : activeTopic.contentTe}
              </div>

              {/* Worked Example */}
              {(activeTopic.exampleEn || activeTopic.exampleTe) && (
                <div className="mt-5 rounded-2xl border border-indigo-100 bg-indigo-50/50 p-4">
                  <p className="text-xs font-bold uppercase tracking-wider text-[#4338CA]">
                    {t.workedExample}
                  </p>
                  <p className="mt-1.5 text-sm leading-relaxed text-[#172033]">
                    {viewLang === 'te'
                      ? activeTopic.exampleTe
                      : activeTopic.exampleEn}
                  </p>
                </div>
              )}

              {/* Key Takeaway */}
              {(activeTopic.takeawayEn || activeTopic.takeawayTe) && (
                <div className="mt-4 flex items-start gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/60 p-4">
                  <Lightbulb className="mt-0.5 h-5 w-5 shrink-0 text-[#16A34A]" />
                  <div>
                    <p className="text-xs font-bold uppercase tracking-wider text-[#16A34A]">
                      {t.keyTakeaway}
                    </p>
                    <p className="mt-0.5 text-sm font-medium text-[#172033]">
                      {viewLang === 'te'
                        ? activeTopic.takeawayTe
                        : activeTopic.takeawayEn}
                    </p>
                  </div>
                </div>
              )}

              {/* Topic Prev / Next */}
              <div className="mt-8 flex items-center justify-between border-t border-slate-100 pt-5">
                <button
                  type="button"
                  disabled={activeTopicIdx === 0}
                  onClick={() => setActiveTopicIdx((i) => Math.max(0, i - 1))}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#EDE9FE] px-4 py-2 text-xs font-semibold text-slate-700 disabled:opacity-40"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  <span>{t.prevTopic}</span>
                </button>

                <button
                  type="button"
                  disabled={activeTopicIdx >= sections.length - 1}
                  onClick={() =>
                    setActiveTopicIdx((i) => Math.min(sections.length - 1, i + 1))
                  }
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#4338CA] px-4 py-2 text-xs font-semibold text-white hover:bg-[#3730A3] disabled:opacity-40"
                >
                  <span>{t.nextTopic}</span>
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          )}

          {/* Previous / Next Lesson Controls */}
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            {prevLesson ? (
              <button
                type="button"
                onClick={() => onOpenLesson(prevLesson)}
                className="flex items-center gap-3 rounded-2xl border border-[#EDE9FE] bg-white px-4 py-3 text-left transition-colors hover:border-[#4338CA]"
              >
                <ArrowLeft className="h-4 w-4 shrink-0 text-[#4338CA]" />
                <div>
                  <span className="block text-[11px] font-semibold text-slate-400">
                    {t.prevLesson}
                  </span>
                  <span className="block text-xs font-bold text-[#172033]">
                    {viewLang === 'te' ? prevLesson.titleTe : prevLesson.title}
                  </span>
                </div>
              </button>
            ) : (
              <div />
            )}

            {nextLesson && (
              <button
                type="button"
                onClick={() => onOpenLesson(nextLesson)}
                className="flex items-center justify-between gap-3 rounded-2xl border border-[#EDE9FE] bg-white px-4 py-3 text-right transition-colors hover:border-[#4338CA]"
              >
                <div>
                  <span className="block text-[11px] font-semibold text-slate-400">
                    {t.nextLesson}
                  </span>
                  <span className="block text-xs font-bold text-[#172033]">
                    {viewLang === 'te' ? nextLesson.titleTe : nextLesson.title}
                  </span>
                </div>
                <ArrowRight className="h-4 w-4 shrink-0 text-[#4338CA]" />
              </button>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

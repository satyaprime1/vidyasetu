import React from 'react';
import {
  Calculator,
  FlaskConical,
  BookText,
  Landmark,
  Clock,
  ArrowRight,
  CheckCircle2,
  Bookmark,
  Download,
  Loader2,
  HardDriveDownload,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';

const SUBJECT_META = {
  Mathematics: {
    icon: Calculator,
    badgeBg: 'bg-[#EDE9FE]',
    badgeText: 'text-[#4338CA]',
    iconBg: 'bg-[#EDE9FE] text-[#4338CA]',
  },
  Science: {
    icon: FlaskConical,
    badgeBg: 'bg-emerald-50',
    badgeText: 'text-[#16A34A]',
    iconBg: 'bg-emerald-50 text-[#16A34A]',
  },
  English: {
    icon: BookText,
    badgeBg: 'bg-violet-50',
    badgeText: 'text-[#8B5CF6]',
    iconBg: 'bg-violet-50 text-[#8B5CF6]',
  },
  'Social Studies': {
    icon: Landmark,
    badgeBg: 'bg-amber-50',
    badgeText: 'text-amber-700',
    iconBg: 'bg-amber-50 text-amber-600',
  },
  Telugu: {
    icon: BookText,
    badgeBg: 'bg-amber-50',
    badgeText: 'text-amber-700',
    iconBg: 'bg-amber-50 text-amber-600',
  },
};

export default function LessonCard({
  lesson,
  language = 'en',
  onOpenLesson,
  compact = false,
  isDownloaded = false,
  isDownloading = false,
  onDownloadLesson,
}) {
  const meta = SUBJECT_META[lesson.subject] || SUBJECT_META.Mathematics;
  const SubjectIcon = meta.icon;
  const t = UI_TEXT[language];

  const isCompleted = lesson.progress === 100;
  const isInProgress = lesson.progress > 0 && lesson.progress < 100;

  const buttonLabel = isCompleted
    ? t.reviewBtn
    : isInProgress
    ? t.continueBtn
    : t.startLesson;

  return (
    <article className="vs-card-interactive group flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-white p-5 hover:border-[#8B5CF6]/40">
      <div>
        {/* Top Row: Subject Icon + Subject Badge + Saved/Chapter */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div
              className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${meta.iconBg}`}
            >
              <SubjectIcon className="h-5 w-5" />
            </div>
            <div>
              <span
                className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${meta.badgeBg} ${meta.badgeText}`}
              >
                {language === 'te' ? lesson.subjectTe : lesson.subject}
              </span>
              <p className="mt-0.5 text-[11px] font-medium text-slate-400">
                {lesson.chapter}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-1.5">
            {isDownloaded && (
              <span
                className="inline-flex items-center gap-1 rounded-lg bg-emerald-50 px-2 py-1 text-[10px] font-bold text-[#16A34A]"
                title="Available offline"
              >
                <HardDriveDownload className="h-3 w-3" />
                <span>Offline</span>
              </span>
            )}
            {lesson.saved && (
              <span
                className="rounded-lg bg-[#F8F7FF] p-1.5 text-[#8B5CF6]"
                title="Saved lesson"
              >
                <Bookmark className="h-3.5 w-3.5 fill-current" />
              </span>
            )}
          </div>
        </div>

        {/* Title & Bilingual Subtitle */}
        <h3 className="mt-4 text-base font-bold leading-snug text-[#172033] group-hover:text-[#4338CA] transition-colors">
          {language === 'te' ? lesson.titleTe : lesson.title}
        </h3>
        <p className="mt-1 text-xs font-medium text-slate-500">
          {language === 'te' ? lesson.title : lesson.titleTe}
        </p>

        {!compact && (
          <p className="mt-2.5 line-clamp-2 text-xs leading-relaxed text-slate-600">
            {language === 'te' ? lesson.summaryTe : lesson.summaryEn}
          </p>
        )}

        {/* Meta pills: Difficulty + Estimated time */}
        <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-slate-500">
          <span className="rounded-lg bg-[#F8F7FF] px-2.5 py-1 font-medium text-[#172033]">
            {lesson.difficulty}
          </span>
          <span className="inline-flex items-center gap-1 rounded-lg bg-[#F8F7FF] px-2.5 py-1 font-medium">
            <Clock className="h-3.5 w-3.5 text-[#8B5CF6]" />
            {lesson.duration}
          </span>
        </div>
      </div>

      {/* Progress & CTA */}
      <div className="mt-5 border-t border-slate-100 pt-4">
        <div className="mb-2 flex items-center justify-between text-xs">
          <span className="font-medium text-slate-500">Progress</span>
          <span
            className={`inline-flex items-center gap-1 font-bold ${
              isCompleted ? 'text-[#16A34A]' : 'text-[#4338CA]'
            }`}
          >
            {isCompleted && <CheckCircle2 className="h-3.5 w-3.5" />}
            {lesson.progress}%
          </span>
        </div>

        <div className="h-2 w-full overflow-hidden rounded-full bg-[#EDE9FE]">
          <div
            className={`h-full rounded-full transition-all duration-300 ${
              isCompleted ? 'bg-[#16A34A]' : 'bg-[#4338CA]'
            }`}
            style={{ width: `${lesson.progress}%` }}
          />
        </div>

        <div className="mt-4 flex items-center gap-2">
          <button
            type="button"
            onClick={() => onOpenLesson(lesson)}
            className={`flex flex-1 items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-xs font-semibold transition-all duration-150 active:scale-[0.98] ${
              isCompleted
                ? 'bg-[#F8F7FF] text-[#172033] hover:bg-[#EDE9FE] hover:text-[#4338CA]'
                : 'bg-[#4338CA] text-white shadow-xs hover:bg-[#3730A3] hover:shadow-sm'
            }`}
          >
            <span>{buttonLabel}</span>
            <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" />
          </button>

          {onDownloadLesson && (
            <button
              type="button"
              onClick={() => onDownloadLesson(lesson)}
              disabled={isDownloaded || isDownloading}
              aria-label={
                isDownloaded
                  ? 'Downloaded for offline'
                  : isDownloading
                  ? 'Downloading lesson'
                  : 'Download lesson for offline'
              }
              title={
                isDownloaded
                  ? 'Already downloaded'
                  : isDownloading
                  ? 'Downloading...'
                  : 'Download for offline'
              }
              className={`inline-flex shrink-0 items-center justify-center gap-1.5 rounded-xl border px-3 py-2.5 text-xs font-semibold transition-all ${
                isDownloaded
                  ? 'border-emerald-200 bg-emerald-50 text-[#16A34A] cursor-default'
                  : isDownloading
                  ? 'border-[#EDE9FE] bg-[#F8F7FF] text-[#4338CA] opacity-80'
                  : 'border-[#EDE9FE] bg-[#F8F7FF] text-[#4338CA] hover:bg-[#EDE9FE]'
              }`}
            >
              {isDownloading ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : isDownloaded ? (
                <CheckCircle2 className="h-3.5 w-3.5" />
              ) : (
                <Download className="h-3.5 w-3.5" />
              )}
              <span className="hidden sm:inline">
                {isDownloading ? 'Saving...' : isDownloaded ? 'Saved' : 'Download'}
              </span>
            </button>
          )}
        </div>
      </div>
    </article>
  );
}

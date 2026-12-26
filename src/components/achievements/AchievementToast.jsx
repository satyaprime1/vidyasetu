import React from 'react';
import { CheckCircle2, Sparkles, Trophy, X } from 'lucide-react';

export default function AchievementToast({ achievement, onDismiss }) {
  if (!achievement) return null;

  const { level = 1, title, message, xpGain } = achievement;

  const Icon = level === 3 ? Trophy : level === 2 ? Sparkles : CheckCircle2;
  const iconBg =
    level === 3
      ? 'bg-amber-50 text-amber-600'
      : level === 2
      ? 'bg-[#EDE9FE] text-[#4338CA]'
      : 'bg-emerald-50 text-[#16A34A]';

  return (
    <div
      role="status"
      aria-live="polite"
      className="vs-toast-enter vs-glass-popover fixed right-4 bottom-4 z-50 w-[calc(100vw-2rem)] max-w-sm rounded-2xl border border-[#EDE9FE] p-4 sm:right-6 sm:bottom-6"
    >
      {/* Tasteful Level 3 confetti stars */}
      {level === 3 && (
        <div aria-hidden="true" className="pointer-events-none absolute top-3 left-6">
          <span
            className="vs-confetti-dot absolute h-2 w-2 rounded-full bg-[#4338CA]"
            style={{ '--tx': '-14px', '--ty': '-16px' }}
          />
          <span
            className="vs-confetti-dot absolute h-2 w-2 rounded-full bg-[#8B5CF6]"
            style={{ '--tx': '14px', '--ty': '-18px', animationDelay: '80ms' }}
          />
          <span
            className="vs-confetti-dot absolute h-1.5 w-1.5 rounded-full bg-[#16A34A]"
            style={{ '--tx': '4px', '--ty': '-22px', animationDelay: '140ms' }}
          />
        </div>
      )}

      <div className="flex items-start gap-3">
        <div
          className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl ${iconBg}`}
        >
          <Icon className="h-5 w-5" />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center justify-between gap-2">
            <p className="truncate text-xs font-extrabold uppercase tracking-wider text-[#4338CA]">
              {title}
            </p>
            {xpGain > 0 && (
              <span className="shrink-0 rounded-full bg-amber-50 px-2 py-0.5 text-[11px] font-bold text-amber-700">
                +{xpGain} XP
              </span>
            )}
          </div>
          <p className="mt-1 text-xs leading-relaxed font-medium text-[#172033]">
            {message}
          </p>
        </div>

        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          className="rounded-lg p-1 text-slate-400 hover:bg-[#F8F7FF] hover:text-[#172033]"
        >
          <X className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  );
}

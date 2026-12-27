import React, { useMemo, useState } from 'react';
import { Star, CheckCircle2 } from 'lucide-react';
import { WEEKLY_ACTIVITY, SUBJECT_PROGRESS, UI_TEXT } from '../data/mockData';

const SUBJECT_META = {
  Mathematics: { subjectTe: 'గణితం', color: '#4338CA' },
  Science: { subjectTe: 'సైన్స్', color: '#8B5CF6' },
  English: { subjectTe: 'ఇంగ్లీష్', color: '#16A34A' },
  'Social Studies': { subjectTe: 'సాంఘిక శాస్త్రం', color: '#6366F1' },
};

export default function ProgressCharts({
  language = 'en',
  lessons,
  todayBonusMinutes = 0,
}) {
  const t = UI_TEXT[language];
  const [hoveredDay, setHoveredDay] = useState(null);

  const weeklyData = useMemo(
    () =>
      WEEKLY_ACTIVITY.map((d, idx) =>
        idx === WEEKLY_ACTIVITY.length - 1
          ? { ...d, minutes: d.minutes + todayBonusMinutes, isToday: true }
          : { ...d, isToday: false }
      ),
    [todayBonusMinutes]
  );

  const maxMinutes = Math.max(...weeklyData.map((d) => d.minutes), 60);
  const peakMinutes = Math.max(...weeklyData.map((d) => d.minutes));
  const totalMinutes = weeklyData.reduce((sum, d) => sum + d.minutes, 0);

  const subjectData = useMemo(() => {
    if (!lessons || lessons.length === 0) return SUBJECT_PROGRESS;
    return Object.entries(SUBJECT_META).map(([subject, meta]) => {
      const subLessons = lessons.filter((l) => l.subject === subject);
      const total = subLessons.length;
      const done = subLessons.filter((l) => l.progress === 100).length;
      const avgPct = total
        ? Math.round(subLessons.reduce((s, l) => s + l.progress, 0) / total)
        : 0;
      return {
        subject,
        subjectTe: meta.subjectTe,
        percent: avgPct,
        color: meta.color,
        doneCount: done,
        totalCount: total,
        lessonsDone: `${done} / ${total}`,
      };
    });
  }, [lessons]);

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* Animated Weekly Activity Bar Chart */}
      <div className="vs-card rounded-2xl border border-[#EDE9FE] bg-white p-5 sm:p-6">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-[#172033]">
              {t.weeklyActivity}
            </h3>
            <p className="text-xs tabular-nums text-slate-500">
              Minutes studied per day (Total: {totalMinutes} mins)
            </p>
          </div>
          <span className="rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
            This Week
          </span>
        </div>

        <div className="mt-6 flex h-48 items-end justify-between gap-2 sm:gap-4">
          {weeklyData.map((item, idx) => {
            const heightPct = Math.round((item.minutes / maxMinutes) * 100);
            const isPeak = item.minutes === peakMinutes;
            const isHovered = hoveredDay === item.day;

            return (
              <div
                key={item.day}
                onMouseEnter={() => setHoveredDay(item.day)}
                onMouseLeave={() => setHoveredDay(null)}
                className="relative flex flex-1 flex-col items-center gap-2"
              >
                {/* Hover Tooltip */}
                {isHovered && (
                  <div className="vs-glass-popover pointer-events-none absolute -top-9 z-10 whitespace-nowrap rounded-lg border border-[#EDE9FE] px-2.5 py-1 text-[11px] font-bold text-[#172033]">
                    {item.day}: {item.minutes} mins
                  </div>
                )}

                <span className="flex items-center gap-0.5 text-[11px] font-semibold tabular-nums text-slate-500">
                  {isPeak && (
                    <Star
                      className="h-3 w-3 fill-amber-400 text-amber-500"
                      aria-label="Highest activity day"
                    />
                  )}
                  {item.minutes}m
                </span>

                <div
                  className={`flex h-32 w-full max-w-[36px] items-end rounded-xl p-1 transition-all duration-200 ${
                    item.isToday
                      ? 'bg-[#EDE9FE]/80 ring-1 ring-[#4338CA]/40'
                      : 'bg-[#F8F7FF]'
                  } ${isHovered ? '-translate-y-0.5 shadow-xs' : ''}`}
                >
                  <div
                    className="vs-bar-grow w-full rounded-lg transition-[height] duration-500 ease-out"
                    style={{
                      height: `${heightPct}%`,
                      animationDelay: `${idx * 55}ms`,
                      background: isPeak
                        ? 'linear-gradient(180deg, #4338CA 0%, #8B5CF6 100%)'
                        : 'linear-gradient(180deg, #8B5CF6 0%, #6366F1 100%)',
                    }}
                  />
                </div>

                <span
                  className={`text-xs font-semibold ${
                    item.isToday ? 'text-[#4338CA] underline underline-offset-4' : 'text-[#172033]'
                  }`}
                >
                  {item.day}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Animated Subject-wise Progress */}
      <div className="vs-card rounded-2xl border border-[#EDE9FE] bg-white p-5 sm:p-6">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-[#172033]">
              {t.subjectProgress}
            </h3>
            <p className="text-xs text-slate-500">
              Live Class 8 curriculum completion
            </p>
          </div>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#16A34A]">
            On Track
          </span>
        </div>

        <div className="mt-6 space-y-4">
          {subjectData.map((sub) => {
            const isComplete = sub.percent === 100;
            const remaining = Math.max(
              0,
              (sub.totalCount ?? 0) - (sub.doneCount ?? 0)
            );

            return (
              <div
                key={sub.subject}
                title={
                  sub.totalCount !== undefined
                    ? `${sub.doneCount} completed, ${remaining} remaining`
                    : `${sub.lessonsDone} lessons`
                }
                className="group"
              >
                <div className="mb-1.5 flex items-center justify-between text-xs">
                  <span className="flex items-center gap-1.5 font-semibold text-[#172033]">
                    {language === 'te' ? sub.subjectTe : sub.subject}
                    {isComplete && (
                      <CheckCircle2 className="h-3.5 w-3.5 text-[#16A34A]" />
                    )}
                  </span>
                  <span className="font-medium tabular-nums text-slate-500">
                    {sub.lessonsDone} lessons •{' '}
                    <strong className="text-[#172033]">{sub.percent}%</strong>
                  </span>
                </div>
                <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#F8F7FF]">
                  <div
                    className="relative h-full rounded-full transition-all duration-700 ease-out"
                    style={{
                      width: `${sub.percent}%`,
                      background: isComplete
                        ? 'linear-gradient(90deg, #16A34A 0%, #22C55E 100%)'
                        : `linear-gradient(90deg, ${sub.color} 0%, #8B5CF6 100%)`,
                      boxShadow:
                        sub.percent > 0
                          ? `0 0 8px ${sub.color}44`
                          : 'none',
                    }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}

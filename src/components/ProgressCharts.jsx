import React from 'react';
import { WEEKLY_ACTIVITY, SUBJECT_PROGRESS, UI_TEXT } from '../data/mockData';

export default function ProgressCharts({ language = 'en' }) {
  const t = UI_TEXT[language];
  const maxMinutes = Math.max(...WEEKLY_ACTIVITY.map((d) => d.minutes), 60);

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* Weekly Activity Bar Chart */}
      <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs sm:p-6">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-[#172033]">
              {t.weeklyActivity}
            </h3>
            <p className="text-xs text-slate-500">
              Minutes studied per day (Total: 365 mins)
            </p>
          </div>
          <span className="rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
            This Week
          </span>
        </div>

        <div className="mt-6 flex h-44 items-end justify-between gap-2 sm:gap-4">
          {WEEKLY_ACTIVITY.map((item) => {
            const heightPct = Math.round((item.minutes / maxMinutes) * 100);
            const isPeak = item.minutes >= 60;
            return (
              <div
                key={item.day}
                className="flex flex-1 flex-col items-center gap-2"
              >
                <span className="text-[11px] font-semibold text-slate-500">
                  {item.minutes}m
                </span>
                <div className="flex h-32 w-full max-w-[36px] items-end rounded-xl bg-[#F8F7FF] p-1">
                  <div
                    className={`w-full rounded-lg transition-all duration-300 ${
                      isPeak ? 'bg-[#4338CA]' : 'bg-[#8B5CF6]/75'
                    }`}
                    style={{ height: `${heightPct}%` }}
                  />
                </div>
                <span className="text-xs font-semibold text-[#172033]">
                  {item.day}
                </span>
              </div>
            );
          })}
        </div>
      </div>

      {/* Subject-wise Progress */}
      <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs sm:p-6">
        <div className="flex items-center justify-between gap-2">
          <div>
            <h3 className="text-base font-bold text-[#172033]">
              {t.subjectProgress}
            </h3>
            <p className="text-xs text-slate-500">
              Class 8 curriculum completion
            </p>
          </div>
          <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#16A34A]">
            On Track
          </span>
        </div>

        <div className="mt-6 space-y-4">
          {SUBJECT_PROGRESS.map((sub) => (
            <div key={sub.subject}>
              <div className="mb-1.5 flex items-center justify-between text-xs">
                <span className="font-semibold text-[#172033]">
                  {language === 'te' ? sub.subjectTe : sub.subject}
                </span>
                <span className="font-medium text-slate-500">
                  {sub.lessonsDone} lessons •{' '}
                  <strong className="text-[#172033]">{sub.percent}%</strong>
                </span>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-[#F8F7FF]">
                <div
                  className="h-full rounded-full transition-all duration-500"
                  style={{
                    width: `${sub.percent}%`,
                    backgroundColor: sub.color,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

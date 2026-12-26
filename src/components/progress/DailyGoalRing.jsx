import React from 'react';
import { Target, CheckCircle2 } from 'lucide-react';

export default function DailyGoalRing({
  minutesToday = 35,
  targetMinutes = 45,
  compact = false,
}) {
  const safeTarget = Math.max(1, targetMinutes);
  const pct = Math.min(100, Math.round((minutesToday / safeTarget) * 100));
  const remaining = Math.max(0, safeTarget - minutesToday);

  const size = compact ? 44 : 112;
  const stroke = compact ? 4.5 : 9;
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (pct / 100) * circumference;

  if (compact) {
    return (
      <div
        className="relative flex items-center justify-center"
        style={{ width: size, height: size }}
        title={`Daily Goal: ${minutesToday}/${safeTarget} mins (${pct}%)`}
      >
        <svg width={size} height={size} className="-rotate-90">
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke="#EDE9FE"
            strokeWidth={stroke}
          />
          <circle
            cx={size / 2}
            cy={size / 2}
            r={radius}
            fill="none"
            stroke={pct >= 100 ? '#16A34A' : '#4338CA'}
            strokeWidth={stroke}
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={offset}
            className="transition-[stroke-dashoffset] duration-700 ease-out"
          />
        </svg>
        <span className="absolute text-[10px] font-extrabold tabular-nums text-[#4338CA]">
          {pct}%
        </span>
      </div>
    );
  }

  return (
    <div className="vs-card flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-white p-5 sm:p-6">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Target className="h-4 w-4 text-[#4338CA]" />
          <h3 className="text-base font-bold text-[#172033]">
            Daily Learning Goal
          </h3>
        </div>
        {pct >= 100 ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-[#16A34A]">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Achieved
          </span>
        ) : (
          <span className="rounded-full bg-[#EDE9FE] px-2.5 py-0.5 text-[11px] font-bold text-[#4338CA]">
            {remaining}m left
          </span>
        )}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-6">
        <div
          className="relative flex shrink-0 items-center justify-center"
          style={{ width: size, height: size }}
        >
          <svg width={size} height={size} className="-rotate-90">
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke="#EDE9FE"
              strokeWidth={stroke}
            />
            <circle
              cx={size / 2}
              cy={size / 2}
              r={radius}
              fill="none"
              stroke={pct >= 100 ? '#16A34A' : '#4338CA'}
              strokeWidth={stroke}
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              className="transition-[stroke-dashoffset] duration-700 ease-out"
            />
          </svg>
          <div className="absolute text-center">
            <span className="block text-xl font-extrabold tabular-nums text-[#172033]">
              {pct}%
            </span>
          </div>
        </div>

        <div className="grid flex-1 grid-cols-2 gap-3 text-xs">
          <div className="rounded-xl bg-[#F8F7FF] p-3">
            <span className="block text-[11px] text-slate-500">Studied Today</span>
            <span className="mt-0.5 block text-base font-extrabold tabular-nums text-[#4338CA]">
              {minutesToday} mins
            </span>
          </div>
          <div className="rounded-xl bg-[#F8F7FF] p-3">
            <span className="block text-[11px] text-slate-500">Daily Target</span>
            <span className="mt-0.5 block text-base font-extrabold tabular-nums text-[#172033]">
              {safeTarget} mins
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}

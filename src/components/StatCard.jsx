import React from 'react';
import { BookCheck, Clock, Award, Flame } from 'lucide-react';

const ICON_MAP = {
  lessons: BookCheck,
  hours: Clock,
  quiz: Award,
  streak: Flame,
};

const COLOR_MAP = {
  indigo: 'bg-[#EDE9FE] text-[#4338CA]',
  violet: 'bg-violet-100 text-[#8B5CF6]',
  green: 'bg-emerald-50 text-[#16A34A]',
  amber: 'bg-amber-50 text-amber-600',
};

export default function StatCard({
  id,
  label,
  value,
  subtext,
  trend,
  color,
  rightSlot,
}) {
  const Icon = ICON_MAP[id] || BookCheck;
  const iconStyle = COLOR_MAP[color] || COLOR_MAP.indigo;

  return (
    <div className="vs-card-interactive group rounded-2xl border border-[#EDE9FE] bg-white p-5">
      <div className="flex items-start justify-between gap-3">
        <div
          className={`flex h-11 w-11 items-center justify-center rounded-xl transition-transform duration-200 group-hover:scale-105 ${iconStyle}`}
        >
          <Icon className="h-5 w-5" />
        </div>
        {rightSlot ? (
          rightSlot
        ) : (
          <span className="rounded-full bg-[#F8F7FF] px-2.5 py-1 text-[11px] font-semibold tabular-nums text-[#16A34A]">
            {trend}
          </span>
        )}
      </div>

      <div className="mt-4">
        <p className="text-2xl font-extrabold tracking-tight tabular-nums text-[#172033]">
          {value}
        </p>
        <p className="mt-0.5 text-sm font-semibold text-slate-700">{label}</p>
        <p className="mt-1 text-xs text-slate-500">{subtext}</p>
      </div>
    </div>
  );
}

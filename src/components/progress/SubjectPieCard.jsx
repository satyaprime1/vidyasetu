import React, { useMemo } from 'react';
import { PieChart } from 'lucide-react';

const SUBJECT_COLORS = {
  Mathematics: '#4338CA',
  Science: '#8B5CF6',
  English: '#16A34A',
  'Social Studies': '#6366F1',
  Telugu: '#F59E0B',
};

export default function SubjectPieCard({ lessons = [], language = 'en' }) {
  const { segments, overallPct, completedCount, totalCount } = useMemo(() => {
    const subjects = Object.keys(SUBJECT_COLORS);
    const items = subjects
      .map((subject) => {
        const subLessons = lessons.filter((l) => l.subject === subject);
        if (subLessons.length === 0) return null;
        const avg = Math.round(
          subLessons.reduce((s, l) => s + l.progress, 0) / subLessons.length
        );
        return {
          subject,
          subjectTe: subLessons[0].subjectTe || subject,
          avg,
          count: subLessons.length,
          done: subLessons.filter((l) => l.progress === 100).length,
          color: SUBJECT_COLORS[subject],
        };
      })
      .filter(Boolean);

    const total = lessons.length || 1;
    const doneAll = lessons.filter((l) => l.progress === 100).length;
    const overall = Math.round(
      lessons.reduce((s, l) => s + l.progress, 0) / total
    );

    const totalWeight = items.reduce((s, it) => s + Math.max(5, it.avg), 0) || 1;
    const radius = 44;
    const circumference = 2 * Math.PI * radius;
    let offsetAcc = 0;

    const segs = items.map((it) => {
      const fraction = Math.max(5, it.avg) / totalWeight;
      const dashLen = fraction * circumference;
      const seg = {
        ...it,
        dashArray: `${dashLen} ${circumference - dashLen}`,
        dashOffset: -offsetAcc,
      };
      offsetAcc += dashLen;
      return seg;
    });

    return {
      segments: segs,
      overallPct: overall,
      completedCount: doneAll,
      totalCount: lessons.length,
    };
  }, [lessons]);

  return (
    <div className="vs-card flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-white p-5">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#EDE9FE] text-[#4338CA]">
            <PieChart className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-[#172033]">
              {language === 'te' ? 'మొత్తం సబ్జెక్టుల పురోగతి' : 'All Subjects Progress'}
            </h2>
            <p className="text-[11px] text-slate-500">
              {completedCount}/{totalCount} lessons completed
            </p>
          </div>
        </div>
      </div>

      {/* Combined Subject Pie / Donut SVG */}
      <div className="my-4 flex items-center justify-center">
        <div className="relative flex h-32 w-32 items-center justify-center">
          <svg viewBox="0 0 110 110" className="h-full w-full -rotate-90">
            <circle
              cx="55"
              cy="55"
              r="44"
              fill="none"
              stroke="#EDE9FE"
              strokeWidth="12"
            />
            {segments.map((seg) => (
              <circle
                key={seg.subject}
                cx="55"
                cy="55"
                r="44"
                fill="none"
                stroke={seg.color}
                strokeWidth="12"
                strokeDasharray={seg.dashArray}
                strokeDashoffset={seg.dashOffset}
                className="transition-all duration-500"
              />
            ))}
          </svg>
          <div className="absolute text-center">
            <span className="block text-xl font-extrabold tabular-nums text-[#172033]">
              {overallPct}%
            </span>
            <span className="block text-[10px] font-semibold text-slate-500">
              Overall
            </span>
          </div>
        </div>
      </div>

      {/* Subject Breakdown Legend */}
      <div className="space-y-2 border-t border-slate-100 pt-3 text-xs">
        {segments.map((seg) => (
          <div key={seg.subject} className="flex items-center justify-between">
            <span className="flex items-center gap-2 font-medium text-[#172033]">
              <span
                className="h-2.5 w-2.5 rounded-full"
                style={{ backgroundColor: seg.color }}
              />
              {language === 'te' ? seg.subjectTe : seg.subject}
            </span>
            <span className="font-bold tabular-nums text-slate-600">
              {seg.avg}%
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}

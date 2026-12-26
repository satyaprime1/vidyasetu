import React from 'react';
import { Award, CheckCircle2, Lock, Trophy } from 'lucide-react';
import { ACHIEVEMENTS, DASHBOARD_STATS, UI_TEXT } from '../data/mockData';
import { LEARNING_ROADMAP } from '../data/conceptLabData';
import StatCard from '../components/StatCard';
import ProgressCharts from '../components/ProgressCharts';

export default function MyProgressPage({
  language,
  xp = 240,
  completedExperiments = [],
}) {
  const t = UI_TEXT[language];

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {language === 'te' ? 'నా పురోగతి' : 'My Learning Progress'}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Review your weekly study consistency, XP, learning roadmap, and subject mastery.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-bold">
          <span className="rounded-xl bg-amber-50 px-3.5 py-2 text-amber-700">
            {xp} Total XP
          </span>
          <span className="rounded-xl bg-[#EDE9FE] px-3.5 py-2 text-[#4338CA]">
            {completedExperiments.length}/4 Concept Labs
          </span>
        </div>
      </div>

      {/* KPI Summary */}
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

      {/* Charts */}
      <ProgressCharts language={language} />

      {/* Student Learning Roadmap */}
      <section className="vs-card rounded-3xl border border-[#EDE9FE] bg-white p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Trophy className="h-5 w-5 text-[#4338CA]" />
            <h2 className="text-lg font-bold text-[#172033]">
              {language === 'te' ? 'మీ అభ్యాస ప్రయాణం' : 'Your Learning Journey'}
            </h2>
          </div>
          <span className="rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
            {completedExperiments.length}/4 Labs Done
          </span>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {LEARNING_ROADMAP.map((node) => (
            <div
              key={node.id}
              className={`rounded-2xl border p-4 ${
                node.status === 'completed'
                  ? 'border-emerald-200 bg-emerald-50/40'
                  : node.status === 'current'
                  ? 'border-[#4338CA] bg-[#EDE9FE]/40'
                  : 'border-[#EDE9FE] bg-[#F8F7FF]/60'
              }`}
            >
              <div className="flex items-center justify-between text-xs font-bold">
                <span className="text-[#4338CA]">Milestone {node.step}</span>
                {node.status === 'completed' && (
                  <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
                )}
              </div>
              <p className="mt-1.5 text-sm font-bold text-[#172033]">
                {language === 'te' ? node.titleTe : node.title}
              </p>
              <p className="mt-0.5 text-xs text-slate-500">{node.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Achievements */}
      <section className="vs-card rounded-3xl border border-[#EDE9FE] bg-white p-6">
        <div className="flex items-center gap-2">
          <Award className="h-5 w-5 text-[#4338CA]" />
          <h2 className="text-lg font-bold text-[#172033]">
            Milestones & Badges
          </h2>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {ACHIEVEMENTS.map((badge) => (
            <div
              key={badge.id}
              className={`rounded-2xl border p-4 ${
                badge.earned
                  ? 'border-[#EDE9FE] bg-[#F8F7FF]'
                  : 'border-slate-200 bg-slate-50 opacity-75'
              }`}
            >
              <div className="flex items-center justify-between">
                <span
                  className={`inline-flex h-9 w-9 items-center justify-center rounded-xl ${
                    badge.earned
                      ? 'bg-[#EDE9FE] text-[#4338CA]'
                      : 'bg-slate-200 text-slate-500'
                  }`}
                >
                  {badge.earned ? (
                    <CheckCircle2 className="h-5 w-5" />
                  ) : (
                    <Lock className="h-4 w-4" />
                  )}
                </span>
                <span
                  className={`text-[11px] font-semibold ${
                    badge.earned ? 'text-[#16A34A]' : 'text-slate-400'
                  }`}
                >
                  {badge.earned ? 'Earned' : 'Locked'}
                </span>
              </div>
              <h3 className="mt-3 text-sm font-bold text-[#172033]">
                {badge.title}
              </h3>
              <p className="mt-1 text-xs text-slate-500">{badge.desc}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

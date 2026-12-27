import React from 'react';
import { Award, CheckCircle2, Lock, Trophy, AlertTriangle } from 'lucide-react';
import { ACHIEVEMENTS, DASHBOARD_STATS, STUDENT_PROFILE, UI_TEXT } from '../data/mockData';
import { LEARNING_ROADMAP } from '../data/conceptLabData';
import StatCard from '../components/StatCard';
import ProgressCharts from '../components/ProgressCharts';
import DailyGoalRing from '../components/progress/DailyGoalRing';

export default function MyProgressPage({
  language,
  lessons = [],
  student = STUDENT_PROFILE,
  xp = 240,
  completedExperiments = [],
  todayMinutes = 35,
  todayBonusMinutes = 0,
  dailyGoalTarget = 45,
  insights = null,
  quizAttempts = [],
}) {
  const t = UI_TEXT[language];
  const completedLessonsCount =
    typeof insights?.completed_lessons === 'number'
      ? insights.completed_lessons
      : lessons.filter((l) => l.progress === 100).length;
  const totalLessonsCount =
    typeof insights?.total_lessons === 'number' && insights.total_lessons > 0
      ? insights.total_lessons
      : lessons.length;
  const quizAttemptsCount =
    typeof insights?.quiz_attempts === 'number'
      ? insights.quiz_attempts
      : quizAttempts.length;
  const computedAvgQuiz =
    quizAttemptsCount > 0 && typeof insights?.average_quiz_score === 'number'
      ? Math.round(insights.average_quiz_score)
      : quizAttempts.length > 0
      ? Math.round(
          quizAttempts.reduce((sum, a) => sum + (Number(a.percentage) || 0), 0) /
            quizAttempts.length
        )
      : null;
  const revisionTopics = Array.isArray(insights?.topics_requiring_revision)
    ? insights.topics_requiring_revision
    : [];

  const dynamicRoadmap = LEARNING_ROADMAP.map((node) => {
    if (node.id === 'r2' && completedExperiments.length >= 1) {
      return { ...node, status: 'completed' };
    }
    if (node.id === 'r3' && completedExperiments.length >= 2) {
      return { ...node, status: 'current' };
    }
    if (node.id === 'r4' && completedExperiments.length >= 4) {
      return { ...node, status: 'completed' };
    }
    return node;
  });

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {language === 'te' ? 'నా పురోగతి' : 'My Learning Progress'}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Review your weekly study consistency, daily goal, XP, and subject mastery.
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs font-bold">
          <span className="rounded-xl bg-amber-50 px-3.5 py-2 tabular-nums text-amber-700">
            {xp} Total XP
          </span>
          <span className="rounded-xl bg-[#EDE9FE] px-3.5 py-2 tabular-nums text-[#4338CA]">
            {completedExperiments.length}/4 Concept Labs
          </span>
        </div>
      </div>

      {/* KPI Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {DASHBOARD_STATS.map((stat) => {
          const val =
            stat.id === 'lessons'
              ? `${completedLessonsCount}/${totalLessonsCount}`
              : stat.id === 'streak'
              ? `${student.streakDays} Days`
              : stat.id === 'quiz' && computedAvgQuiz !== null
              ? `${computedAvgQuiz}%`
              : stat.value;
          const sub =
            stat.id === 'hours'
              ? `${todayMinutes}/${dailyGoalTarget}m today`
              : stat.id === 'quiz' && quizAttemptsCount > 0
              ? `Avg across ${quizAttemptsCount} quiz${quizAttemptsCount === 1 ? '' : 'zes'}`
              : stat.subtext;
          return (
            <StatCard
              key={stat.id}
              id={stat.id}
              label={t[stat.key]}
              value={val}
              subtext={sub}
              trend={stat.trend}
              color={stat.color}
              rightSlot={
                stat.id === 'hours' ? (
                  <DailyGoalRing
                    minutesToday={todayMinutes}
                    targetMinutes={dailyGoalTarget}
                    compact
                  />
                ) : undefined
              }
            />
          );
        })}
      </div>

      {/* Daily Learning Goal */}
      <DailyGoalRing
        minutesToday={todayMinutes}
        targetMinutes={dailyGoalTarget}
      />

      {/* Topics Requiring Revision (from GET /api/insights when available) */}
      {revisionTopics.length > 0 && (
        <div className="vs-card rounded-3xl border border-amber-200 bg-white p-6">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-amber-500" />
            <h2 className="text-base font-bold text-[#172033]">
              {language === 'te' ? 'పునశ్చరణ అవసరమైన అంశాలు' : 'Topics Requiring Revision'}
            </h2>
          </div>
          <div className="mt-4 grid grid-cols-1 gap-3 md:grid-cols-2">
            {revisionTopics.map((topic) => (
              <div
                key={topic.lesson_id}
                className="rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-bold text-[#4338CA]">{topic.subject}</span>
                  {typeof topic.average_score === 'number' && (
                    <span className="rounded-full bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">
                      {topic.average_score}% avg
                    </span>
                  )}
                </div>
                <p className="mt-1 text-sm font-bold text-[#172033]">{topic.title}</p>
                <p className="mt-0.5 text-slate-600">{topic.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Charts */}
      <ProgressCharts
        language={language}
        lessons={lessons}
        todayBonusMinutes={todayBonusMinutes}
      />

      {/* Student Learning Roadmap */}
      <section className="vs-card rounded-3xl border border-[#EDE9FE] bg-white p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Trophy className="h-5 w-5 text-[#4338CA]" />
            <h2 className="text-lg font-bold text-[#172033]">
              {language === 'te' ? 'మీ అభ్యాస ప్రయాణం' : 'Your Learning Journey'}
            </h2>
          </div>
          <span className="rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold tabular-nums text-[#4338CA]">
            {completedExperiments.length}/4 Labs Done
          </span>
        </div>

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {dynamicRoadmap.map((node) => (
            <div
              key={node.id}
              className={`rounded-2xl border p-4 transition-all duration-300 hover:-translate-y-0.5 hover:shadow-sm ${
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
                  <CheckCircle2 className="h-4 w-4 text-[#16A34A] transition-transform duration-300 scale-105" />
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
              className={`rounded-2xl border p-4 transition-all duration-200 hover:-translate-y-0.5 ${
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

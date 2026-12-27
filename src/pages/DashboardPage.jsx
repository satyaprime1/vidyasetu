import React, { useState, useMemo } from 'react';
import {
  Sparkles,
  ArrowRight,
  BookOpenCheck,
  FlaskConical,
  Zap,
} from 'lucide-react';
import {
  DASHBOARD_STATS,
  LESSONS,
  STUDENT_PROFILE,
  UI_TEXT,
} from '../data/mockData';
import { DAILY_CHALLENGE } from '../data/conceptLabData';
import StatCard from '../components/StatCard';
import LessonCard from '../components/LessonCard';
import DailyGoalRing from '../components/progress/DailyGoalRing';

export default function DashboardPage({
  lessons = LESSONS,
  student = STUDENT_PROFILE,
  language,
  onNavigate,
  onOpenLesson,
  xp = 240,
  completedExperiments = [],
  dailyChallengeDone = false,
  onCompleteDailyChallenge,
  todayMinutes = 35,
  dailyGoalTarget = 45,
  downloadedIds,
  downloadingIds,
  onDownloadLesson,
  recommendations = [],
}) {
  const [challengeChoice, setChallengeChoice] = useState(null);
  const [challengeSubmitted, setChallengeSubmitted] = useState(dailyChallengeDone);

  const t = UI_TEXT[language];
  const completedLessonsCount = useMemo(
    () => lessons.filter((l) => l.progress === 100).length,
    [lessons]
  );
  const continueLessons = useMemo(
    () => lessons.filter((l) => l.status === 'in_progress').slice(0, 2),
    [lessons]
  );

  const handleSubmitChallenge = () => {
    if (challengeChoice === null) return;
    setChallengeSubmitted(true);
    if (challengeChoice === DAILY_CHALLENGE.correctIndex) {
      onCompleteDailyChallenge?.(DAILY_CHALLENGE.xpReward);
    }
  };

  return (
    <div className="space-y-7">
      {/* 1. Welcome Hero */}
      <section className="vs-card relative overflow-hidden rounded-3xl border border-[#EDE9FE] bg-white p-6 sm:p-8">
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-center">
          <div className="max-w-2xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
                <BookOpenCheck className="h-3.5 w-3.5" />
                Class 8 • Telugu & English
              </span>
              <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
                <Zap className="h-3.5 w-3.5 text-amber-500" />
                {xp} XP
              </span>
            </div>

            <h1 className="mt-3.5 text-2xl font-extrabold tracking-tight text-[#172033] sm:text-3xl">
              {t.welcomeBack}
            </h1>
            <p className="mt-2 text-sm leading-relaxed text-slate-600 sm:text-base">
              {t.welcomeSub}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3 shrink-0">
            <button
              type="button"
              onClick={() => onNavigate('my-learning')}
              className="inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition-all hover:bg-[#3730A3] active:scale-[0.98]"
            >
              <span>{t.continueLearning}</span>
              <ArrowRight className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => onNavigate('explore')}
              className="inline-flex items-center gap-2 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-5 py-2.5 text-sm font-semibold text-[#4338CA] transition-colors hover:bg-[#EDE9FE]"
            >
              <span>{language === 'te' ? 'పాఠాలు చూడండి' : 'Explore Lessons'}</span>
            </button>
          </div>
        </div>
      </section>

      {/* 2. Key Statistics */}
      <section aria-label="Learning Statistics">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {DASHBOARD_STATS.map((stat, idx) => {
            const val =
              stat.id === 'lessons'
                ? `${completedLessonsCount}/${lessons.length}`
                : stat.id === 'streak'
                ? `${student.streakDays} Days`
                : stat.value;
            return (
              <div
                key={stat.id}
                className="vs-stagger-item"
                style={{ '--stagger-idx': idx }}
              >
                <StatCard
                  id={stat.id}
                  label={t[stat.key]}
                  value={val}
                  subtext={
                    stat.id === 'hours'
                      ? `${todayMinutes}/${dailyGoalTarget}m today`
                      : stat.subtext
                  }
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
              </div>
            );
          })}
        </div>
      </section>

      {/* 3. Continue Learning (Top 2) + Challenge of the Day */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-7">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-[#172033]">
                {t.continueLearning}
              </h2>
              <p className="text-xs text-slate-500">
                Pick up right where you left off
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('my-learning')}
              className="text-xs font-semibold text-[#4338CA] hover:underline"
            >
              {t.viewAll}
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            {continueLessons.map((lesson) => (
              <LessonCard
                key={lesson.id}
                lesson={lesson}
                language={language}
                onOpenLesson={onOpenLesson}
                isDownloaded={Boolean(downloadedIds?.has?.(String(lesson.id)))}
                isDownloading={Boolean(downloadingIds?.has?.(String(lesson.id)))}
                onDownloadLesson={onDownloadLesson}
                compact
              />
            ))}
          </div>
        </div>

        {/* Challenge of the Day */}
        <div className="vs-card flex flex-col justify-between rounded-3xl border border-[#EDE9FE] bg-white p-6 lg:col-span-5">
          <div>
            <div className="flex items-center justify-between">
              <span className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">
                <Zap className="h-3.5 w-3.5 text-amber-500" />
                Challenge of the Day
              </span>
              <span className="text-xs font-bold text-[#4338CA]">
                +{DAILY_CHALLENGE.xpReward} XP
              </span>
            </div>

            <p className="mt-4 text-sm font-bold leading-relaxed text-[#172033]">
              {language === 'te'
                ? DAILY_CHALLENGE.questionTe
                : DAILY_CHALLENGE.questionEn}
            </p>

            <div className="mt-4 grid grid-cols-2 gap-2.5">
              {DAILY_CHALLENGE.options.map((opt, idx) => (
                <button
                  key={opt}
                  type="button"
                  disabled={challengeSubmitted}
                  onClick={() => setChallengeChoice(idx)}
                  className={`rounded-xl border px-3 py-2.5 text-xs font-semibold transition-all ${
                    challengeChoice === idx
                      ? 'border-[#4338CA] bg-[#EDE9FE] text-[#4338CA]'
                      : 'border-[#EDE9FE] bg-[#F8F7FF] text-[#172033]'
                  }`}
                >
                  {opt}
                </button>
              ))}
            </div>
          </div>

          {!challengeSubmitted ? (
            <button
              type="button"
              disabled={challengeChoice === null}
              onClick={handleSubmitChallenge}
              className="mt-5 w-full rounded-xl bg-[#4338CA] py-2.5 text-xs font-semibold text-white transition-all hover:bg-[#3730A3] active:scale-[0.98] disabled:opacity-40"
            >
              Submit & Claim +{DAILY_CHALLENGE.xpReward} XP
            </button>
          ) : (
            <div className="mt-5 rounded-xl bg-emerald-50 p-3 text-xs text-[#172033]">
              <p className="font-bold text-[#16A34A]">
                {challengeChoice === DAILY_CHALLENGE.correctIndex || dailyChallengeDone
                  ? 'Challenge Complete! +50 XP'
                  : 'Reviewed!'}
              </p>
              <p className="mt-0.5 text-slate-600">
                {language === 'te'
                  ? DAILY_CHALLENGE.explanationTe
                  : DAILY_CHALLENGE.explanationEn}
              </p>
            </div>
          )}
        </div>
      </section>

      {/* Recommended for You (from /api/recommendations when available) */}
      {recommendations.length > 0 && (
        <section className="space-y-3" aria-label="Recommended Lessons">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-[#172033]">
                {language === 'te' ? 'మీ కోసం సిఫార్సులు' : 'Recommended for You'}
              </h2>
              <p className="text-xs text-slate-500">
                Personalized Class 8 next steps based on your learning activity
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {recommendations.slice(0, 3).map((rec, idx) => {
              const titleText =
                language === 'te'
                  ? rec.telugu_title || rec.title || rec.topic_name
                  : rec.topic_name || rec.title;
              const matchedLesson = lessons.find(
                (l) =>
                  String(l.id) === String(rec.lesson_id) ||
                  (rec.lesson_code && l.lesson_code === rec.lesson_code) ||
                  (rec.topic_name && l.title === rec.topic_name)
              );
              const priorityBadge =
                rec.priority === 'high'
                  ? 'bg-rose-50 text-rose-700'
                  : rec.priority === 'medium'
                  ? 'bg-amber-50 text-amber-700'
                  : 'bg-[#EDE9FE] text-[#4338CA]';
              return (
                <div
                  key={rec.lesson_id || rec.lesson_code || idx}
                  style={{ '--stagger-idx': idx }}
                  className="vs-card vs-card-interactive vs-stagger-item flex flex-col justify-between rounded-2xl border border-[#EDE9FE] bg-white p-4"
                >
                  <div>
                    <div className="flex items-center justify-between gap-2 text-[11px] font-semibold">
                      <span className="rounded-full bg-[#EDE9FE] px-2.5 py-0.5 text-[#4338CA]">
                        {rec.subject || 'Class 8'}
                      </span>
                      {rec.priority && (
                        <span className={`rounded-full px-2 py-0.5 capitalize ${priorityBadge}`}>
                          {rec.priority}
                        </span>
                      )}
                    </div>
                    <h3 className="mt-2.5 text-sm font-bold text-[#172033]">
                      {titleText}
                    </h3>
                    {(rec.recommendation || rec.reason) && (
                      <p className="mt-1 line-clamp-2 text-xs text-slate-500">
                        {rec.recommendation || rec.reason}
                      </p>
                    )}
                  </div>

                  <button
                    type="button"
                    onClick={() =>
                      matchedLesson
                        ? onOpenLesson?.(matchedLesson)
                        : onNavigate('explore')
                    }
                    className="mt-3 inline-flex items-center gap-1.5 text-xs font-bold text-[#4338CA] hover:underline"
                  >
                    <span>{language === 'te' ? 'పాఠం తెరవండి' : 'Open Lesson'}</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* 4. Quick-Launch Row: Concept Lab + AI Assistant */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Concept Lab Quick Launch */}
        <div className="vs-card flex flex-col justify-between rounded-3xl border border-[#EDE9FE] bg-white p-6">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
              <FlaskConical className="h-3.5 w-3.5" />
              <span>{completedExperiments.length}/4 Labs Completed</span>
            </div>
            <h2 className="mt-3 text-xl font-bold text-[#172033]">
              {language === 'te'
                ? 'విద్యాసేతు కాన్సెప్ట్ ల్యాబ్'
                : 'VidyaSetu Concept Lab'}
            </h2>
            <p className="mt-1.5 text-sm text-slate-600">
              {language === 'te'
                ? 'భిన్నాలు, బీజగణిత త్రాసు, బలం మరియు విద్యుత్ వలయాలను ఇంటరాక్టివ్ ప్రయోగాలతో నేర్చుకోండి.'
                : 'Explore interactive Fractions, Algebra Balance, Force & Motion, and Electric Circuit simulations.'}
            </p>
          </div>

          <button
            type="button"
            onClick={() => onNavigate('concept-lab')}
            className="mt-5 inline-flex w-fit items-center gap-2 rounded-xl bg-[#4338CA] px-5 py-2.5 text-xs font-bold text-white shadow-xs transition-all hover:bg-[#3730A3] active:scale-[0.98]"
          >
            <FlaskConical className="h-4 w-4" />
            <span>Open Concept Lab</span>
          </button>
        </div>

        {/* AI Assistant Promo */}
        <div className="vs-card flex flex-col justify-between rounded-3xl border border-[#EDE9FE] bg-gradient-to-r from-[#4338CA] to-[#8B5CF6] p-6 text-white">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold">
              <Sparkles className="h-3.5 w-3.5" />
              <span>Telugu & English AI Companion</span>
            </div>
            <h2 className="mt-3 text-xl font-bold">{t.needHelp}</h2>
            <p className="mt-1.5 text-sm text-indigo-100">{t.needHelpSub}</p>
          </div>

          <button
            type="button"
            onClick={() => onNavigate('ai-assistant')}
            className="mt-5 inline-flex w-fit items-center gap-2 rounded-xl bg-white px-5 py-2.5 text-xs font-bold text-[#4338CA] shadow-sm transition-transform hover:scale-[1.02] active:scale-[0.98]"
          >
            <Sparkles className="h-4 w-4" />
            <span>{t.exploreAssistant}</span>
          </button>
        </div>
      </section>
    </div>
  );
}

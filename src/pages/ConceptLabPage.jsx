import React, { useState, useEffect } from 'react';
import {
  FlaskConical,
  Search,
  Clock,
  Sparkles,
  CheckCircle2,
  Target,
  HelpCircle,
  Languages,
  BookOpen,
} from 'lucide-react';
import { EXPERIMENTS } from '../data/conceptLabData';
import FractionsVisualizer from '../components/lab/FractionsVisualizer';
import AlgebraBalanceSim from '../components/lab/AlgebraBalanceSim';
import ForceMotionSim from '../components/lab/ForceMotionSim';
import CircuitSimulator from '../components/lab/CircuitSimulator';
import EmptyState from '../components/EmptyState';

const CATEGORIES = ['All', 'Mathematics', 'Science'];

const SIMULATOR_MAP = {
  'exp-fractions': FractionsVisualizer,
  'exp-algebra-balance': AlgebraBalanceSim,
  'exp-force-motion': ForceMotionSim,
  'exp-electric-circuit': CircuitSimulator,
};

export default function ConceptLabPage({
  language,
  completedExperiments = [],
  onCompleteExperiment,
  initialExperimentId,
}) {
  const [category, setCategory] = useState('All');
  const [query, setQuery] = useState('');
  const [activeExpId, setActiveExpId] = useState(
    initialExperimentId || EXPERIMENTS[0].id
  );
  const [labLang, setLabLang] = useState(language);
  const [activeChallengeIdx, setActiveChallengeIdx] = useState(0);
  const [challengeChoices, setChallengeChoices] = useState({});
  const [challengeChecked, setChallengeChecked] = useState({});

  useEffect(() => {
    setLabLang(language);
  }, [language]);

  useEffect(() => {
    if (initialExperimentId) setActiveExpId(initialExperimentId);
  }, [initialExperimentId]);

  useEffect(() => {
    setActiveChallengeIdx(0);
  }, [activeExpId]);

  const filteredExperiments = EXPERIMENTS.filter((exp) => {
    const matchCat = category === 'All' || exp.category === category;
    const q = query.trim().toLowerCase();
    const matchQ =
      !q ||
      exp.title.toLowerCase().includes(q) ||
      exp.titleTe.toLowerCase().includes(q) ||
      exp.category.toLowerCase().includes(q);
    return matchCat && matchQ;
  });

  const activeExp =
    EXPERIMENTS.find((e) => e.id === activeExpId) || EXPERIMENTS[0];
  const SimulatorComponent = SIMULATOR_MAP[activeExp.id] || FractionsVisualizer;
  const isCompleted = completedExperiments.includes(activeExp.id);

  const challenges = activeExp.challenges || [];
  const currentChallenge = challenges[activeChallengeIdx] || challenges[0];
  const chKey = `${activeExp.id}-${currentChallenge?.id}`;
  const selectedOpt = challengeChoices[chKey];
  const isChChecked = Boolean(challengeChecked[chKey]);
  const isChCorrect = selectedOpt === currentChallenge?.correctIndex;

  const handleCheckChallenge = () => {
    if (selectedOpt === undefined || !currentChallenge) return;
    setChallengeChecked((prev) => ({ ...prev, [chKey]: true }));
    if (selectedOpt === currentChallenge.correctIndex) {
      onCompleteExperiment?.(activeExp.id, activeExp.xpReward);
    }
  };

  return (
    <div className="space-y-6">
      {/* Lab Top Header + Switcher */}
      <div className="rounded-3xl border border-[#EDE9FE] bg-white p-5 shadow-xs sm:p-6">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full bg-[#EDE9FE] px-3 py-1 text-xs font-semibold text-[#4338CA]">
              <FlaskConical className="h-3.5 w-3.5" />
              <span>VidyaSetu Virtual Laboratory</span>
            </div>
            <h1 className="mt-2 text-2xl font-extrabold text-[#172033]">
              {labLang === 'te' ? activeExp.titleTe : activeExp.title}
            </h1>
            <p className="mt-0.5 text-xs text-slate-500 sm:text-sm">
              {labLang === 'te' ? activeExp.summaryTe : activeExp.summaryEn}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center gap-1 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] p-1">
              <Languages className="ml-1.5 h-3.5 w-3.5 text-[#4338CA]" />
              <button
                type="button"
                onClick={() => setLabLang('en')}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                  labLang === 'en' ? 'bg-[#4338CA] text-white' : 'text-slate-600'
                }`}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => setLabLang('te')}
                className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                  labLang === 'te' ? 'bg-[#4338CA] text-white' : 'text-slate-600'
                }`}
              >
                తెలుగు
              </button>
            </div>
          </div>
        </div>

        {/* Category Filter + Search + Experiment Tabs */}
        <div className="mt-5 flex flex-col gap-3 border-t border-slate-100 pt-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="flex flex-wrap gap-2">
            {CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setCategory(cat)}
                className={`rounded-xl px-3.5 py-1.5 text-xs font-semibold transition-all ${
                  category === cat
                    ? 'bg-[#4338CA] text-white'
                    : 'bg-[#F8F7FF] text-slate-600 hover:bg-[#EDE9FE]'
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          <div className="relative w-full sm:w-60">
            <Search className="pointer-events-none absolute top-1/2 left-3 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search labs..."
              className="w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] py-1.5 pr-3 pl-8 text-xs text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
            />
          </div>
        </div>

        {filteredExperiments.length === 0 ? (
          <div className="mt-4">
            <EmptyState
              title="No experiments found"
              description="Clear the search filter to view all 4 virtual lab experiments."
              actionLabel="Reset Filter"
              onAction={() => {
                setCategory('All');
                setQuery('');
              }}
            />
          </div>
        ) : (
          <div className="mt-4 grid grid-cols-1 gap-2.5 sm:grid-cols-2 xl:grid-cols-4">
            {filteredExperiments.map((exp) => {
              const selected = exp.id === activeExp.id;
              const done = completedExperiments.includes(exp.id);
              return (
                <button
                  key={exp.id}
                  type="button"
                  onClick={() => setActiveExpId(exp.id)}
                  className={`flex items-center justify-between gap-2 rounded-2xl border px-3.5 py-2.5 text-left transition-all ${
                    selected
                      ? 'border-[#4338CA] bg-[#EDE9FE]/60 shadow-2xs'
                      : 'border-[#EDE9FE] bg-white hover:bg-[#F8F7FF]'
                  }`}
                >
                  <div className="min-w-0">
                    <p className="truncate text-xs font-bold text-[#172033]">
                      {labLang === 'te' ? exp.titleTe : exp.title}
                    </p>
                    <p className="mt-0.5 flex items-center gap-1.5 text-[11px] text-slate-500">
                      <Clock className="h-3 w-3" />
                      <span>{exp.duration} • {exp.difficulty}</span>
                    </p>
                  </div>
                  {done ? (
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-[#16A34A]" />
                  ) : (
                    <span className="shrink-0 rounded-full bg-[#F8F7FF] px-2 py-0.5 text-[10px] font-bold text-[#4338CA]">
                      +{exp.xpReward} XP
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* 3-Panel Lab Workspace: Left (Instructions) | Center+Right (Simulation + Controls) */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Left: Instructions, Objectives & Bilingual Concept Note */}
        <aside className="space-y-4 lg:col-span-3">
          <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs">
            <div className="flex items-center gap-2">
              <BookOpen className="h-4 w-4 text-[#4338CA]" />
              <h2 className="text-sm font-bold text-[#172033]">
                {labLang === 'te' ? 'సూచనలు' : 'Instructions'}
              </h2>
            </div>
            <p className="mt-2.5 text-xs leading-relaxed text-slate-600">
              {labLang === 'te'
                ? activeExp.instructionsTe
                : activeExp.instructionsEn}
            </p>
          </div>

          <div className="rounded-2xl border border-[#EDE9FE] bg-white p-5 shadow-xs">
            <div className="flex items-center gap-2">
              <Target className="h-4 w-4 text-[#8B5CF6]" />
              <h2 className="text-sm font-bold text-[#172033]">
                {labLang === 'te' ? 'అభ్యాస లక్ష్యాలు' : 'Learning Objectives'}
              </h2>
            </div>
            <ul className="mt-3 space-y-2 text-xs leading-relaxed text-slate-600">
              {(labLang === 'te'
                ? activeExp.objectivesTe
                : activeExp.objectivesEn
              ).map((obj, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#4338CA]" />
                  <span>{obj}</span>
                </li>
              ))}
            </ul>

            <div className="mt-4 rounded-xl bg-[#F8F7FF] p-3 text-xs leading-relaxed text-[#172033]">
              <span className="font-bold text-[#4338CA]">
                {labLang === 'te' ? 'సూత్రం: ' : 'Concept: '}
              </span>
              {labLang === 'te'
                ? activeExp.explanationTe
                : activeExp.explanationEn}
            </div>
          </div>
        </aside>

        {/* Center + Right: Simulator Workspace */}
        <section className="rounded-3xl border border-[#EDE9FE] bg-white p-5 shadow-xs lg:col-span-9">
          <SimulatorComponent language={labLang} />
        </section>
      </div>

      {/* Bottom: 3 Interactive Learning Challenges */}
      {currentChallenge && (
        <section className="rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-2">
              <HelpCircle className="h-5 w-5 text-[#4338CA]" />
              <h2 className="text-base font-bold text-[#172033]">
                {labLang === 'te'
                  ? 'ప్రయోగశాల సవాళ్లు (3)'
                  : 'Interactive Learning Challenges (3)'}
              </h2>
            </div>

            <div className="flex items-center gap-2">
              {challenges.map((ch, idx) => {
                const key = `${activeExp.id}-${ch.id}`;
                const done =
                  challengeChecked[key] &&
                  challengeChoices[key] === ch.correctIndex;
                return (
                  <button
                    key={ch.id}
                    type="button"
                    onClick={() => setActiveChallengeIdx(idx)}
                    className={`rounded-xl px-3 py-1.5 text-xs font-bold transition-all ${
                      idx === activeChallengeIdx
                        ? 'bg-[#4338CA] text-white'
                        : done
                        ? 'bg-emerald-50 text-[#16A34A]'
                        : 'bg-[#F8F7FF] text-slate-600'
                    }`}
                  >
                    Challenge {idx + 1}
                  </button>
                );
              })}
              {isCompleted && (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-[#16A34A]">
                  <Sparkles className="h-3.5 w-3.5" />+{activeExp.xpReward} XP
                </span>
              )}
            </div>
          </div>

          <div className="mt-4">
            <p className="text-sm font-bold text-[#172033]">
              {labLang === 'te'
                ? currentChallenge.questionTe
                : currentChallenge.questionEn}
            </p>

            <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {currentChallenge.options.map((opt, idx) => {
                const chosen = selectedOpt === idx;
                return (
                  <button
                    key={opt}
                    type="button"
                    onClick={() =>
                      setChallengeChoices((prev) => ({
                        ...prev,
                        [chKey]: idx,
                      }))
                    }
                    className={`rounded-xl border px-4 py-3 text-left text-xs font-semibold transition-all ${
                      chosen
                        ? 'border-[#4338CA] bg-[#EDE9FE] text-[#4338CA]'
                        : 'border-[#EDE9FE] bg-[#F8F7FF]/70 text-[#172033] hover:bg-white'
                    }`}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>

            <div className="mt-4 flex flex-wrap items-center gap-3">
              <button
                type="button"
                disabled={selectedOpt === undefined}
                onClick={handleCheckChallenge}
                className="rounded-xl bg-[#4338CA] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#3730A3] disabled:opacity-40"
              >
                Check Answer
              </button>

              {isChChecked && (
                <div
                  className={`flex-1 rounded-xl px-4 py-2.5 text-xs ${
                    isChCorrect
                      ? 'bg-emerald-50 text-[#16A34A]'
                      : 'bg-rose-50 text-rose-600'
                  }`}
                >
                  <strong>{isChCorrect ? 'Correct! ' : 'Try again! '}</strong>
                  <span className="text-[#172033]">
                    {labLang === 'te'
                      ? currentChallenge.explanationTe
                      : currentChallenge.explanationEn}
                  </span>
                </div>
              )}
            </div>
          </div>
        </section>
      )}
    </div>
  );
}

import React, { useState, useMemo, useEffect } from 'react';
import {
  CheckCircle2,
  XCircle,
  Clock,
  Trophy,
  RotateCcw,
  ArrowRight,
  ArrowLeft,
  HelpCircle,
} from 'lucide-react';
import { QUIZZES, UI_TEXT } from '../data/mockData';

/**
 * Resolves localized quiz text in Telugu mode with automatic fallback to English
 * when Telugu text is missing or empty, without fabricating translations.
 */
export function getLocalizedQuizText(language, englishText, teluguText) {
  if (language === 'te') {
    const te = typeof teluguText === 'string' ? teluguText.trim() : '';
    if (te) return te;
  }
  return englishText || '';
}

export default function PracticeQuizzesPage({
  language,
  onQuizComplete,
  lessons = [],
  downloadedLessons = [],
  initialLessonId = null,
}) {
  const allQuizzes = useMemo(() => {
    const lessonSources = [...downloadedLessons, ...lessons];
    const seenLessonIds = new Set();
    const lessonQuizzes = [];

    for (const l of lessonSources) {
      const lid = String(l?.id || '');
      if (!lid || seenLessonIds.has(lid)) continue;
      if (!Array.isArray(l.practiceQuestions) || l.practiceQuestions.length === 0) {
        continue;
      }
      seenLessonIds.add(lid);
      lessonQuizzes.push({
        id: `lesson_quiz_${lid}`,
        lessonId: lid,
        subject: l.subject || 'General',
        subjectTe: l.subjectTe || l.subject || 'పాఠం',
        title: `${l.title} – Practice`,
        titleTe: `${l.titleTe || l.title} – అభ్యాసం`,
        difficulty: l.difficulty || 'Beginner',
        duration: `${Math.max(5, l.practiceQuestions.length * 2)} mins`,
        bestScore: '—',
        isLessonQuiz: true,
        questions: l.practiceQuestions,
      });
    }

    return [...lessonQuizzes, ...QUIZZES];
  }, [lessons, downloadedLessons]);

  const [selectedQuiz, setSelectedQuiz] = useState(
    () =>
      (initialLessonId &&
        allQuizzes.find((q) => q.lessonId === String(initialLessonId))) ||
      allQuizzes[0]
  );

  useEffect(() => {
    if (initialLessonId) {
      const match = allQuizzes.find((q) => q.lessonId === String(initialLessonId));
      if (match) {
        setSelectedQuiz(match);
        setCurrentIdx(0);
        setAnswers({});
        setCheckedQuestions({});
        setSubmitted(false);
      }
    }
  }, [initialLessonId, allQuizzes]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [checkedQuestions, setCheckedQuestions] = useState({});
  const [submitted, setSubmitted] = useState(false);

  const t = UI_TEXT[language];
  const questions = selectedQuiz.questions;
  const currentQ = questions[currentIdx];
  const selectedOpt = answers[currentQ.id];
  const isChecked = Boolean(checkedQuestions[currentQ.id]);

  const handleSelectQuiz = (quiz) => {
    setSelectedQuiz(quiz);
    setCurrentIdx(0);
    setAnswers({});
    setCheckedQuestions({});
    setSubmitted(false);
  };

  const handleOptionClick = (optIdx) => {
    if (submitted || isChecked) return;
    setAnswers((prev) => ({ ...prev, [currentQ.id]: optIdx }));
  };

  const handleCheckAnswer = () => {
    if (selectedOpt === undefined) return;
    setCheckedQuestions((prev) => ({ ...prev, [currentQ.id]: true }));
  };

  const score = questions.reduce(
    (acc, q) => (answers[q.id] === q.correctIndex ? acc + 1 : acc),
    0
  );

  const answeredCount = Object.keys(answers).length;
  const accuracyPct = questions.length
    ? Math.round((score / questions.length) * 100)
    : 0;

  const handleRestart = () => {
    setAnswers({});
    setCheckedQuestions({});
    setCurrentIdx(0);
    setSubmitted(false);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172033]">
          {t.quizzesTitle}
        </h1>
        <p className="mt-1 text-sm text-slate-500">{t.quizzesSub}</p>
      </div>

      {/* Quiz Selector Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {allQuizzes.map((quiz) => {
          const active = quiz.id === selectedQuiz.id;
          return (
            <button
              key={quiz.id}
              type="button"
              onClick={() => handleSelectQuiz(quiz)}
              className={`rounded-2xl border p-4 text-left transition-all ${
                active
                  ? 'border-[#4338CA] bg-[#EDE9FE]/50 shadow-xs'
                  : 'border-[#EDE9FE] bg-white hover:border-[#8B5CF6]/50'
              }`}
            >
              <div className="flex items-center justify-between text-xs">
                <span className="rounded-full bg-white px-2.5 py-0.5 font-semibold text-[#4338CA]">
                  {getLocalizedQuizText(language, quiz.subject, quiz.subjectTe)}
                </span>
                <span className="inline-flex items-center gap-1 text-slate-500">
                  <Clock className="h-3.5 w-3.5" />
                  {quiz.duration}
                </span>
              </div>
              <h2 className="mt-3 text-sm font-bold text-[#172033]">
                {getLocalizedQuizText(language, quiz.title, quiz.titleTe)}
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                {quiz.questions.length} Questions • {quiz.difficulty} • Best: {quiz.bestScore}
              </p>
            </button>
          );
        })}
      </div>

      {/* Active Quiz Panel */}
      <div className="rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xs sm:p-8">
        {submitted ? (
          <div className="vs-popover-enter space-y-6">
            {/* Final Score & Performance Summary */}
            <div className="flex flex-col items-center rounded-2xl bg-[#F8F7FF] p-6 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EDE9FE] text-[#4338CA]">
                <Trophy className="h-7 w-7" />
              </div>
              <h2 className="mt-3 text-2xl font-extrabold text-[#172033]">
                {score} / {questions.length} ({accuracyPct}%)
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                {accuracyPct >= 70
                  ? language === 'te'
                    ? 'అద్భుతం! మీరు ఈ క్విజ్‌లో చాలా బాగా రాణించారు.'
                    : 'Great job! You have a strong grasp of this topic.'
                  : language === 'te'
                  ? 'మంచి ప్రయత్నం! వివరణలను చదివి మళ్ళీ ప్రయత్నించండి.'
                  : 'Good effort! Review the explanations below and try again.'}
              </p>

              <div className="mt-4 flex flex-wrap justify-center gap-3 text-xs font-semibold">
                <span className="rounded-full bg-emerald-50 px-3 py-1 text-[#16A34A]">
                  Correct: {score}
                </span>
                <span className="rounded-full bg-rose-50 px-3 py-1 text-rose-600">
                  Incorrect: {questions.length - score}
                </span>
              </div>

              <button
                type="button"
                onClick={handleRestart}
                className="mt-5 inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#3730A3]"
              >
                <RotateCcw className="h-4 w-4" />
                <span>{t.retryQuiz}</span>
              </button>
            </div>

            {/* Answer Review */}
            <div className="space-y-3">
              {questions.map((q, idx) => {
                const chosen = answers[q.id];
                const isCorrect = chosen === q.correctIndex;
                return (
                  <div
                    key={q.id}
                    className="rounded-2xl border border-[#EDE9FE] p-4 text-sm"
                  >
                    <div className="flex items-start gap-2.5">
                      {isCorrect ? (
                        <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#16A34A]" />
                      ) : (
                        <XCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-500" />
                      )}
                      <div className="min-w-0 flex-1">
                        <p className="font-semibold text-[#172033]">
                          Q{idx + 1}.{' '}
                          {getLocalizedQuizText(language, q.question, q.questionTe)}
                        </p>
                        <p className="mt-1 text-xs text-slate-600">
                          Your answer:{' '}
                          <strong className={isCorrect ? 'text-[#16A34A]' : 'text-rose-600'}>
                            {chosen !== undefined ? q.options[chosen] : 'Skipped'}
                          </strong>{' '}
                          • Correct:{' '}
                          <strong className="text-[#16A34A]">
                            {q.options[q.correctIndex]}
                          </strong>
                        </p>
                        <p className="mt-2 rounded-xl bg-[#F8F7FF] p-3 text-xs leading-relaxed text-slate-700">
                          {getLocalizedQuizText(
                            language,
                            q.explanation,
                            q.explanationTe
                          )}
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          <div>
            {/* Question Navigation Pills */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div className="flex flex-wrap items-center gap-2">
                {questions.map((q, idx) => {
                  const isCurrent = idx === currentIdx;
                  const hasAnswer = answers[q.id] !== undefined;
                  const checked = checkedQuestions[q.id];
                  const isRight = checked && answers[q.id] === q.correctIndex;
                  const isWrong = checked && answers[q.id] !== q.correctIndex;

                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => setCurrentIdx(idx)}
                      className={`flex h-8 w-8 items-center justify-center rounded-lg text-xs font-bold transition-all ${
                        isCurrent
                          ? 'bg-[#4338CA] text-white ring-2 ring-[#EDE9FE]'
                          : isRight
                          ? 'bg-emerald-100 text-[#16A34A]'
                          : isWrong
                          ? 'bg-rose-100 text-rose-600'
                          : hasAnswer
                          ? 'bg-[#EDE9FE] text-[#4338CA]'
                          : 'bg-[#F8F7FF] text-slate-500 hover:bg-[#EDE9FE]/60'
                      }`}
                      aria-label={`Question ${idx + 1}`}
                    >
                      {idx + 1}
                    </button>
                  );
                })}
              </div>

              <span className="text-xs font-semibold text-slate-500">
                {answeredCount}/{questions.length} answered
              </span>
            </div>

            <h2 className="mt-5 text-lg font-bold leading-snug text-[#172033] sm:text-xl">
              {getLocalizedQuizText(language, currentQ.question, currentQ.questionTe)}
            </h2>
            {currentQ.questionTe && currentQ.question && (
              <p className="mt-1 text-xs text-slate-500">
                {language === 'te' ? currentQ.question : currentQ.questionTe}
              </p>
            )}

            <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {currentQ.options.map((opt, idx) => {
                const selected = selectedOpt === idx;
                const isCorrectOpt = idx === currentQ.correctIndex;

                let cardStyle =
                  'border-[#EDE9FE] bg-[#F8F7FF]/60 text-[#172033] hover:border-[#8B5CF6]/50 hover:bg-white';

                if (isChecked) {
                  if (isCorrectOpt) {
                    cardStyle = 'border-[#16A34A] bg-emerald-50 text-[#16A34A]';
                  } else if (selected && !isCorrectOpt) {
                    cardStyle = 'border-rose-400 bg-rose-50 text-rose-700';
                  }
                } else if (selected) {
                  cardStyle = 'border-[#4338CA] bg-[#EDE9FE] text-[#4338CA]';
                }

                return (
                  <button
                    key={opt}
                    type="button"
                    disabled={isChecked}
                    onClick={() => handleOptionClick(idx)}
                    className={`flex items-center gap-3 rounded-2xl border p-4 text-left text-sm font-medium transition-all ${cardStyle}`}
                  >
                    <span
                      className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${
                        selected
                          ? 'bg-[#4338CA] text-white'
                          : 'bg-white text-slate-600'
                      }`}
                    >
                      {String.fromCharCode(65 + idx)}
                    </span>
                    <span className="flex-1">{opt}</span>
                  </button>
                );
              })}
            </div>

            {/* Instant Check Answer Feedback */}
            {isChecked && (
              <div
                className={`vs-popover-enter mt-5 rounded-2xl border p-4 text-xs leading-relaxed ${
                  selectedOpt === currentQ.correctIndex
                    ? 'border-emerald-200 bg-emerald-50/70 text-[#172033]'
                    : 'border-rose-200 bg-rose-50/70 text-[#172033]'
                }`}
              >
                <p
                  className={`font-bold ${
                    selectedOpt === currentQ.correctIndex
                      ? 'text-[#16A34A]'
                      : 'text-rose-600'
                  }`}
                >
                  {selectedOpt === currentQ.correctIndex
                    ? t.correctFeedback
                    : t.incorrectFeedback}
                </p>
                <p className="mt-1 text-slate-700">
                  {getLocalizedQuizText(
                    language,
                    currentQ.explanation,
                    currentQ.explanationTe
                  )}
                </p>
              </div>
            )}

            {/* Footer Controls */}
            <div className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-5">
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={currentIdx === 0}
                  onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                  className="inline-flex items-center gap-1.5 rounded-xl border border-[#EDE9FE] px-4 py-2 text-xs font-semibold text-slate-600 disabled:opacity-40"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  <span>{t.prevQuestion}</span>
                </button>

                {!isChecked && (
                  <button
                    type="button"
                    disabled={selectedOpt === undefined}
                    onClick={handleCheckAnswer}
                    className="inline-flex items-center gap-1.5 rounded-xl border border-[#4338CA] bg-white px-4 py-2 text-xs font-semibold text-[#4338CA] hover:bg-[#EDE9FE]/50 disabled:opacity-40"
                  >
                    <HelpCircle className="h-3.5 w-3.5" />
                    <span>{t.checkAnswer}</span>
                  </button>
                )}
              </div>

              {currentIdx < questions.length - 1 ? (
                <button
                  type="button"
                  onClick={() => setCurrentIdx((i) => i + 1)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#4338CA] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#3730A3]"
                >
                  <span>{t.nextQuestion}</span>
                  <ArrowRight className="h-4 w-4" />
                </button>
              ) : (
                <button
                  type="button"
                  disabled={answeredCount === 0}
                  onClick={() => {
                    setSubmitted(true);
                    onQuizComplete?.(
                      selectedQuiz.id,
                      accuracyPct,
                      score,
                      questions.length
                    );
                  }}
                  className="rounded-xl bg-[#16A34A] px-5 py-2.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-40"
                >
                  {t.submitQuiz}
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

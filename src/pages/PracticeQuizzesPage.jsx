import React, { useState } from 'react';
import {
  CheckCircle2,
  XCircle,
  Clock,
  Trophy,
  RotateCcw,
  ArrowRight,
} from 'lucide-react';
import { QUIZZES } from '../data/mockData';

export default function PracticeQuizzesPage({ language }) {
  const [selectedQuiz, setSelectedQuiz] = useState(QUIZZES[0]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [submitted, setSubmitted] = useState(false);

  const questions = selectedQuiz.questions;
  const currentQ = questions[currentIdx];

  const handleSelectQuiz = (quiz) => {
    setSelectedQuiz(quiz);
    setCurrentIdx(0);
    setAnswers({});
    setSubmitted(false);
  };

  const handleOptionClick = (optIdx) => {
    if (submitted) return;
    setAnswers((prev) => ({ ...prev, [currentQ.id]: optIdx }));
  };

  const score = questions.reduce(
    (acc, q) => (answers[q.id] === q.correctIndex ? acc + 1 : acc),
    0
  );

  const handleRestart = () => {
    setAnswers({});
    setCurrentIdx(0);
    setSubmitted(false);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-[#172033]">
          {language === 'te' ? 'అభ్యాసం & క్విజ్‌లు' : 'Practice & Quizzes'}
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Test your Class 8 understanding with instant feedback in English and తెలుగు.
        </p>
      </div>

      {/* Quiz Selector Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {QUIZZES.map((quiz) => {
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
                  {quiz.subject}
                </span>
                <span className="inline-flex items-center gap-1 text-slate-500">
                  <Clock className="h-3.5 w-3.5" />
                  {quiz.duration}
                </span>
              </div>
              <h2 className="mt-3 text-sm font-bold text-[#172033]">
                {language === 'te' ? quiz.titleTe : quiz.title}
              </h2>
              <p className="mt-1 text-xs text-slate-500">
                {quiz.questions.length} Questions • Best: {quiz.bestScore}
              </p>
            </button>
          );
        })}
      </div>

      {/* Active Quiz Panel */}
      <div className="rounded-3xl border border-[#EDE9FE] bg-white p-6 shadow-xs sm:p-8">
        {submitted ? (
          <div className="space-y-6">
            <div className="flex flex-col items-center rounded-2xl bg-[#F8F7FF] p-6 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EDE9FE] text-[#4338CA]">
                <Trophy className="h-7 w-7" />
              </div>
              <h2 className="mt-3 text-xl font-extrabold text-[#172033]">
                You scored {score} out of {questions.length}!
              </h2>
              <p className="mt-1 text-sm text-slate-600">
                {Math.round((score / questions.length) * 100)}% accuracy on{' '}
                {selectedQuiz.title}
              </p>
              <button
                type="button"
                onClick={handleRestart}
                className="mt-4 inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-4 py-2 text-xs font-semibold text-white hover:bg-[#3730A3]"
              >
                <RotateCcw className="h-4 w-4" />
                <span>Retake Quiz</span>
              </button>
            </div>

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
                      <div>
                        <p className="font-semibold text-[#172033]">
                          Q{idx + 1}. {language === 'te' ? q.questionTe : q.question}
                        </p>
                        <p className="mt-1 text-xs text-slate-600">
                          Correct answer:{' '}
                          <strong className="text-[#16A34A]">
                            {q.options[q.correctIndex]}
                          </strong>
                        </p>
                        <p className="mt-1.5 rounded-lg bg-[#F8F7FF] p-2.5 text-xs text-slate-600">
                          {q.explanation}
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
            <div className="flex items-center justify-between text-xs font-semibold text-slate-500">
              <span>
                Question {currentIdx + 1} of {questions.length}
              </span>
              <span className="text-[#4338CA]">{selectedQuiz.subject}</span>
            </div>

            <h2 className="mt-4 text-lg font-bold text-[#172033] sm:text-xl">
              {language === 'te' ? currentQ.questionTe : currentQ.question}
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              {language === 'te' ? currentQ.question : currentQ.questionTe}
            </p>

            <div className="mt-6 grid grid-cols-1 gap-3 sm:grid-cols-2">
              {currentQ.options.map((opt, idx) => {
                const selected = answers[currentQ.id] === idx;
                return (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => handleOptionClick(idx)}
                    className={`flex items-center gap-3 rounded-2xl border p-4 text-left text-sm font-medium transition-all ${
                      selected
                        ? 'border-[#4338CA] bg-[#EDE9FE] text-[#4338CA]'
                        : 'border-[#EDE9FE] bg-[#F8F7FF]/60 text-[#172033] hover:border-[#8B5CF6]/50 hover:bg-white'
                    }`}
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
                    <span>{opt}</span>
                  </button>
                );
              })}
            </div>

            <div className="mt-8 flex items-center justify-between border-t border-slate-100 pt-5">
              <button
                type="button"
                disabled={currentIdx === 0}
                onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                className="rounded-xl border border-[#EDE9FE] px-4 py-2 text-xs font-semibold text-slate-600 disabled:opacity-40"
              >
                Previous
              </button>

              {currentIdx < questions.length - 1 ? (
                <button
                  type="button"
                  onClick={() => setCurrentIdx((i) => i + 1)}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-[#4338CA] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#3730A3]"
                >
                  <span>Next Question</span>
                  <ArrowRight className="h-4 w-4" />
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setSubmitted(true)}
                  className="rounded-xl bg-[#16A34A] px-5 py-2.5 text-xs font-semibold text-white hover:bg-emerald-700"
                >
                  Submit Quiz
                </button>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

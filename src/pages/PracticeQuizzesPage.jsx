import React, { useState, useMemo, useEffect, useCallback } from 'react';
import {
  CheckCircle2,
  XCircle,
  Trophy,
  RotateCcw,
  ArrowRight,
  ArrowLeft,
  HelpCircle,
  Library,
  Sparkles,
  WifiOff,
  Download,
  RefreshCw,
  BookOpen,
} from 'lucide-react';
import { UI_TEXT } from '../data/mockData';
import LanguageToggle from '../components/common/LanguageToggle';
import FormattedMessage from '../components/common/FormattedMessage';
import MathText from '../components/common/MathText';
import {
  fetchTextbooks,
  fetchChapterTest,
  fetchChapterTestsBundle,
  getChapterDownloadUrl,
} from '../services/api';
import { loadQuizDraft, saveQuizDraft } from '../services/draftStorage';
import BUNDLED_OFFLINE_TESTS from '../data/offlineChapterTests.json';

const TEXTBOOK_CACHE_KEY = 'vidyasetu_textbooks_catalog_v1';
const CHAPTER_TESTS_CACHE_KEY = 'vidyasetu_chapter_tests_v1';

const DIFFICULTY_META = {
  easy: {
    label: 'Easy',
    labelTe: 'సులభం',
    target: 10,
    badgeClass: 'bg-emerald-50 text-emerald-700 border-emerald-200',
    navIdleClass: 'border-emerald-300/70 bg-white text-emerald-700 hover:bg-emerald-50',
  },
  medium: {
    label: 'Medium',
    labelTe: 'మధ్యస్థం',
    target: 5,
    badgeClass: 'bg-amber-50 text-amber-700 border-amber-200',
    navIdleClass: 'border-amber-300/70 bg-white text-amber-700 hover:bg-amber-50',
  },
  hard: {
    label: 'Hard',
    labelTe: 'కఠినం',
    target: 5,
    badgeClass: 'bg-rose-50 text-rose-700 border-rose-200',
    navIdleClass: 'border-rose-300/70 bg-white text-rose-700 hover:bg-rose-50',
  },
};

function makeCacheKey(bookId, chapterId, lang) {
  return `${bookId}::${chapterId}::${lang === 'te' ? 'te' : 'en'}`;
}

function readLocalTestsCache() {
  try {
    const raw = localStorage.getItem(CHAPTER_TESTS_CACHE_KEY);
    const parsed = raw ? JSON.parse(raw) : {};
    return parsed && typeof parsed === 'object' ? parsed : {};
  } catch {
    return {};
  }
}

function writeLocalTestsCache(map) {
  try {
    localStorage.setItem(CHAPTER_TESTS_CACHE_KEY, JSON.stringify(map));
  } catch {
    // ignore storage quota errors
  }
}

/**
 * Derives a compact textbook list from bundled offline tests so the sidebar
 * stays populated even on a student's very first offline visit.
 */
function buildBooksFromBundledTests(bundled) {
  const byBook = new Map();
  Object.values(bundled || {}).forEach((t) => {
    if (!t?.book_id || !t?.chapter_id) return;
    if (!byBook.has(t.book_id)) {
      byBook.set(t.book_id, {
        id: t.book_id,
        title: t.book_title || t.book_id,
        subject: t.subject || 'General',
        grade: t.grade || 'Class 8',
        total_chapters: 0,
        chapters: [],
      });
    }
    const book = byBook.get(t.book_id);
    if (!book.chapters.some((c) => c.id === t.chapter_id)) {
      book.chapters.push({
        id: t.chapter_id,
        title: t.chapter_title || t.chapter_id,
        filename: `${t.chapter_id}.pdf`,
        page_count: null,
        topics: [],
      });
      book.total_chapters = book.chapters.length;
    }
  });
  return Array.from(byBook.values());
}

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
  studentId = null,
}) {
  const t = UI_TEXT[language];
  const savedDraft = useMemo(() => loadQuizDraft(studentId), [studentId]);

  const [testLang, setTestLang] = useState(() => savedDraft?.testLang || language || 'en');
  const [textbooks, setTextbooks] = useState(() => {
    try {
      const cached = localStorage.getItem(TEXTBOOK_CACHE_KEY);
      if (cached) {
        const parsed = JSON.parse(cached);
        if (Array.isArray(parsed) && parsed.length > 0) return parsed;
      }
    } catch {
      // ignore
    }
    return buildBooksFromBundledTests(BUNDLED_OFFLINE_TESTS);
  });

  const [selectedBookId, setSelectedBookId] = useState(
    () => savedDraft?.selectedBookId || textbooks[0]?.id || ''
  );
  const [selectedChapterId, setSelectedChapterId] = useState(() => {
    if (savedDraft?.selectedChapterId) return savedDraft.selectedChapterId;
    return textbooks[0]?.chapters?.[0]?.id || '';
  });
  const [difficultyFilter, setDifficultyFilter] = useState('all'); // 'all' | 'easy' | 'medium' | 'hard'
  const [activeTest, setActiveTest] = useState(null);
  const [testSource, setTestSource] = useState(null); // 'live_ai' | 'cached_ai' | 'offline_fallback'
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState('');
  const [currentIdx, setCurrentIdx] = useState(() =>
    typeof savedDraft?.currentIdx === 'number' ? Math.max(0, savedDraft.currentIdx) : 0
  );
  const [answers, setAnswers] = useState(() => savedDraft?.answers || {});
  const [checkedQuestions, setCheckedQuestions] = useState(
    () => savedDraft?.checkedQuestions || {}
  );
  const [submitted, setSubmitted] = useState(() => Boolean(savedDraft?.submitted));
  const [isOnline, setIsOnline] = useState(() =>
    typeof navigator === 'undefined' ? true : navigator.onLine !== false
  );
  const [cachedCount, setCachedCount] = useState(
    () =>
      new Set([
        ...Object.keys(BUNDLED_OFFLINE_TESTS || {}),
        ...Object.keys(readLocalTestsCache()),
      ]).size
  );

  useEffect(() => {
    const onOnline = () => setIsOnline(true);
    const onOffline = () => setIsOnline(false);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  // Load textbooks catalog + sync pre-solved offline test bundle when online
  useEffect(() => {
    let active = true;
    fetchTextbooks().then((res) => {
      if (!active) return;
      if (res.ok && Array.isArray(res.data?.books) && res.data.books.length > 0) {
        setTextbooks(res.data.books);
        try {
          localStorage.setItem(TEXTBOOK_CACHE_KEY, JSON.stringify(res.data.books));
        } catch {
          // ignore
        }
        setSelectedBookId((prev) => prev || res.data.books[0].id);
        setSelectedChapterId((prev) => prev || res.data.books[0].chapters?.[0]?.id || '');
      }
    });
    if (isOnline) {
      fetchChapterTestsBundle().then((res) => {
        if (!active || !res.ok || !res.data?.tests) return;
        const merged = { ...readLocalTestsCache(), ...res.data.tests };
        writeLocalTestsCache(merged);
        setCachedCount(
          new Set([
            ...Object.keys(BUNDLED_OFFLINE_TESTS || {}),
            ...Object.keys(merged),
          ]).size
        );
      });
    }
    return () => {
      active = false;
    };
  }, [isOnline]);

  const selectedBook = textbooks.find((b) => b.id === selectedBookId) || textbooks[0] || null;
  const availableChapters = selectedBook?.chapters || [];
  const selectedChapter =
    availableChapters.find((c) => c.id === selectedChapterId) || availableChapters[0] || null;

  const lookupOfflineFallback = useCallback((bookId, chapterId, lang) => {
    const localMap = readLocalTestsCache();
    const preferredKey = makeCacheKey(bookId, chapterId, lang);
    const altLang = lang === 'te' ? 'en' : 'te';
    const altKey = makeCacheKey(bookId, chapterId, altLang);
    if (localMap[preferredKey]) return localMap[preferredKey];
    if (BUNDLED_OFFLINE_TESTS?.[preferredKey]) return BUNDLED_OFFLINE_TESTS[preferredKey];
    // Graceful fallback to alternate cached language (e.g., Telugu-only First Language chapters or English-only STEM chapters)
    if (localMap[altKey]) return localMap[altKey];
    if (BUNDLED_OFFLINE_TESTS?.[altKey]) return BUNDLED_OFFLINE_TESTS[altKey];
    return null;
  }, []);

  const loadChapterTest = useCallback(
    async (bookId, chapterId, lang, { forceRefresh = false, resetProgress = true } = {}) => {
      if (!bookId || !chapterId) return;
      setLoadError('');

      // Serve cached/bundled copy immediately if not forcing regeneration
      if (!forceRefresh) {
        const offlineCopy = lookupOfflineFallback(bookId, chapterId, lang);
        const exactKey = makeCacheKey(bookId, chapterId, lang);
        const localMap = readLocalTestsCache();
        const hasExact =
          Boolean(localMap[exactKey]) || Boolean(BUNDLED_OFFLINE_TESTS?.[exactKey]);
        const isTeluguOnlyBook = bookId === 'telugu8';

        if (offlineCopy && (hasExact || !isOnline || (isTeluguOnlyBook && offlineCopy.language === 'te'))) {
          setActiveTest(offlineCopy);
          setTestSource('offline_fallback');
          if (resetProgress) {
            setCurrentIdx(0);
            setAnswers({});
            setCheckedQuestions({});
            setSubmitted(false);
          }
          // Still check backend quietly if online & no exact language cache
          if (!isOnline || hasExact || (isTeluguOnlyBook && offlineCopy.language === 'te')) return;
        }
      }

      if (!isOnline) {
        setLoadError(
          lang === 'te'
            ? 'ఈ అధ్యాయానికి ఆఫ్‌లైన్ పరీక్ష ఇంకా సేవ్ చేయబడలేదు. ఇంటర్నెట్‌కు కనెక్ట్ అయ్యి AI తో రూపొందించండి.'
            : 'No offline test is saved for this chapter yet. Connect to the internet to generate it with AI.'
        );
        return;
      }

      setLoading(true);
      try {
        const res = await fetchChapterTest(bookId, chapterId, {
          language: lang,
          forceRefresh,
        });
        if (res.ok && res.data?.test?.questions?.length > 0) {
          const testData = res.data.test;
          const cache = readLocalTestsCache();
          cache[makeCacheKey(bookId, chapterId, lang)] = testData;
          writeLocalTestsCache(cache);
          setCachedCount(
            new Set([
              ...Object.keys(BUNDLED_OFFLINE_TESTS || {}),
              ...Object.keys(cache),
            ]).size
          );
          setActiveTest(testData);
          setTestSource(res.data.source || 'live_ai');
          if (resetProgress) {
            setCurrentIdx(0);
            setAnswers({});
            setCheckedQuestions({});
            setSubmitted(false);
          }
        } else {
          const fallback = lookupOfflineFallback(bookId, chapterId, lang);
          if (fallback) {
            setActiveTest(fallback);
            setTestSource('offline_fallback');
            setLoadError('Live AI unavailable right now — loaded saved offline fallback.');
          } else {
            setLoadError(res.error || 'Could not generate chapter test right now.');
          }
        }
      } finally {
        setLoading(false);
      }
    },
    [isOnline, lookupOfflineFallback]
  );

  // Auto-load test when book / chapter / language changes
  useEffect(() => {
    if (!selectedBook?.id || !selectedChapter?.id) return;
    const isSameSavedDraft =
      savedDraft?.selectedBookId === selectedBook.id &&
      savedDraft?.selectedChapterId === selectedChapter.id &&
      savedDraft?.testLang === testLang;
    void loadChapterTest(selectedBook.id, selectedChapter.id, testLang, {
      forceRefresh: false,
      resetProgress: !isSameSavedDraft,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedBook?.id, selectedChapter?.id, testLang]);

  // Persist draft for lock/unlock & reload resilience
  useEffect(() => {
    if (!studentId || !selectedBook?.id || !selectedChapter?.id) return;
    saveQuizDraft(studentId, {
      selectedBookId: selectedBook.id,
      selectedChapterId: selectedChapter.id,
      testLang,
      currentIdx,
      answers,
      checkedQuestions,
      submitted,
    });
  }, [
    studentId,
    selectedBook?.id,
    selectedChapter?.id,
    testLang,
    currentIdx,
    answers,
    checkedQuestions,
    submitted,
  ]);

  const allQuestions = activeTest?.questions || [];
  const filteredQuestions = useMemo(() => {
    if (difficultyFilter === 'all') return allQuestions;
    return allQuestions.filter((q) => q.difficulty === difficultyFilter);
  }, [allQuestions, difficultyFilter]);

  const safeIdx =
    filteredQuestions.length > 0
      ? Math.min(Math.max(0, currentIdx), filteredQuestions.length - 1)
      : 0;
  const currentQ = filteredQuestions[safeIdx] || null;
  const selectedOpt = currentQ ? answers[currentQ.id] : undefined;
  const isChecked = currentQ ? Boolean(checkedQuestions[currentQ.id]) : false;

  const counts = useMemo(() => {
    const c = { easy: 0, medium: 0, hard: 0 };
    allQuestions.forEach((q) => {
      if (q.difficulty in c) c[q.difficulty] += 1;
    });
    return c;
  }, [allQuestions]);

  const scoreByDifficulty = useMemo(() => {
    const stats = {
      easy: { correct: 0, total: 0 },
      medium: { correct: 0, total: 0 },
      hard: { correct: 0, total: 0 },
    };
    allQuestions.forEach((q) => {
      const bucket = stats[q.difficulty] || stats.easy;
      bucket.total += 1;
      if (answers[q.id] === q.correctIndex) bucket.correct += 1;
    });
    return stats;
  }, [allQuestions, answers]);

  const score = filteredQuestions.reduce(
    (acc, q) => (answers[q.id] === q.correctIndex ? acc + 1 : acc),
    0
  );
  const answeredCount = filteredQuestions.filter((q) => answers[q.id] !== undefined).length;
  const accuracyPct = filteredQuestions.length
    ? Math.round((score / filteredQuestions.length) * 100)
    : 0;

  const handleBookChange = (bookId) => {
    setSelectedBookId(bookId);
    const nextBook = textbooks.find((b) => b.id === bookId);
    setSelectedChapterId(nextBook?.chapters?.[0]?.id || '');
    setDifficultyFilter('all');
  };

  const handleChapterChange = (chapterId) => {
    setSelectedChapterId(chapterId);
    setDifficultyFilter('all');
  };

  const handleFilterChange = (filter) => {
    setDifficultyFilter(filter);
    setCurrentIdx(0);
  };

  const handleSubmitTest = () => {
    setSubmitted(true);
    // Match numeric backend lesson_id when chapter title overlaps a synced lesson
    const matchedLesson = lessons.find(
      (l) =>
        selectedChapter?.title &&
        l.title &&
        selectedChapter.title.toLowerCase().includes(l.title.toLowerCase())
    );
    onQuizComplete?.(
      activeTest?.id || `test_${selectedBook?.id}_${selectedChapter?.id}`,
      accuracyPct,
      score,
      filteredQuestions.length,
      matchedLesson?.id ?? null,
      answers
    );
  };

  const handleRestart = () => {
    setAnswers({});
    setCheckedQuestions({});
    setCurrentIdx(0);
    setSubmitted(false);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {testLang === 'te' ? 'అధ్యాయాల వారీగా పరీక్షలు' : 'Chapter-Wise Practice Tests'}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            {testLang === 'te'
              ? 'ప్రతి అధ్యాయం నుండి 10 సులభం • 5 మధ్యస్థం • 5 కఠినం ప్రశ్నలు (ఆన్‌లైన్ AI + ఆఫ్‌లైన్ బ్యాంక్)'
              : '20 textbook-grounded questions per chapter: 10 Easy • 5 Medium • 5 Hard (Live AI + Offline Fallback).'}
          </p>
        </div>

        <LanguageToggle
          value={testLang}
          onChange={setTestLang}
          enLabel="EN"
          teLabel="తెలుగు"
        />
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Left Sidebar — mirrors AI Learning Assistant textbook selector */}
        <aside className="space-y-4 rounded-3xl border border-[#EDE9FE] bg-white p-5 shadow-xs lg:col-span-4 lg:sticky lg:top-20 lg:self-start">
          <div className="flex items-center gap-2 text-sm font-bold text-[#4338CA]">
            <Library className="h-4 w-4" />
            <span>{testLang === 'te' ? 'పాఠ్యపుస్తక పరీక్షలు' : 'Textbook Chapter Selector'}</span>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-500">
              1. {testLang === 'te' ? 'పాఠ్యపుస్తకం' : 'Textbook'}
            </label>
            <select
              aria-label="Select Textbook"
              value={selectedBook?.id || ''}
              onChange={(e) => handleBookChange(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-2.5 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
            >
              {textbooks.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.title} ({b.total_chapters} ch)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-[11px] font-semibold text-slate-500">
              2. {testLang === 'te' ? 'అధ్యాయం' : 'Chapter'}
            </label>
            <select
              aria-label="Select Chapter"
              value={selectedChapter?.id || ''}
              onChange={(e) => handleChapterChange(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-2.5 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
            >
              {availableChapters.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.title}
                </option>
              ))}
            </select>
          </div>

          {/* Difficulty Filter */}
          <div>
            <p className="mb-1.5 text-[11px] font-semibold text-slate-500">
              3. {testLang === 'te' ? 'స్థాయి ఎంచుకోండి' : 'Difficulty Set'}
            </p>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => handleFilterChange('all')}
                className={`rounded-xl border px-3 py-2 text-xs font-bold transition-colors ${
                  difficultyFilter === 'all'
                    ? 'border-[#4338CA] bg-[#4338CA] text-white'
                    : 'border-[#EDE9FE] bg-[#F8F7FF] text-[#172033] hover:bg-[#EDE9FE]'
                }`}
              >
                All ({allQuestions.length || 20})
              </button>
              {(['easy', 'medium', 'hard']).map((d) => {
                const meta = DIFFICULTY_META[d];
                return (
                  <button
                    key={d}
                    type="button"
                    onClick={() => handleFilterChange(d)}
                    className={`rounded-xl border px-3 py-2 text-xs font-bold transition-colors ${
                      difficultyFilter === d
                        ? 'border-[#4338CA] bg-[#4338CA] text-white'
                        : 'border-[#EDE9FE] bg-[#F8F7FF] text-[#172033] hover:bg-[#EDE9FE]'
                    }`}
                  >
                    {testLang === 'te' ? meta.labelTe : meta.label} ({counts[d] || meta.target})
                  </button>
                );
              })}
            </div>
          </div>

          {/* Source & Offline Status */}
          <div className="rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-3.5 text-xs">
            <div className="flex items-center justify-between gap-2">
              <span className="font-semibold text-slate-500">Answer Source</span>
              {testSource === 'live_ai' ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-bold text-emerald-700">
                  <Sparkles className="h-3 w-3" />
                  Live AI
                </span>
              ) : testSource === 'cached_ai' ? (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#EDE9FE] px-2 py-0.5 text-[10px] font-bold text-[#4338CA]">
                  <Sparkles className="h-3 w-3" />
                  Cached AI
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-bold text-amber-700">
                  <WifiOff className="h-3 w-3" />
                  Offline Fallback
                </span>
              )}
            </div>
            <p className="mt-1.5 text-[11px] leading-relaxed text-slate-500">
              {cachedCount} chapter test{cachedCount === 1 ? '' : 's'} saved for instant offline practice with step-by-step solved explanations.
            </p>
          </div>

          {/* Regenerate with AI + Download Chapter PDF */}
          <div className="space-y-2">
            <button
              type="button"
              disabled={loading || !isOnline || !selectedBook?.id || !selectedChapter?.id}
              onClick={() =>
                loadChapterTest(selectedBook.id, selectedChapter.id, testLang, {
                  forceRefresh: true,
                  resetProgress: true,
                })
              }
              className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#4338CA] px-3 py-2.5 text-xs font-bold text-white transition-colors hover:bg-[#3730A3] disabled:opacity-40"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
              <span>
                {loading
                  ? 'Generating 20 Questions...'
                  : isOnline
                  ? testLang === 'te'
                    ? 'AI తో కొత్త పరీక్ష రూపొందించండి'
                    : 'Generate New Test with AI'
                  : 'Offline Mode (Using Saved Test)'}
              </span>
            </button>

            {selectedChapter?.filename && selectedBook?.id && (
              <a
                href={getChapterDownloadUrl(selectedBook.id, selectedChapter.id)}
                download={selectedChapter.filename}
                className="flex w-full items-center justify-center gap-1.5 rounded-xl border border-[#EDE9FE] bg-white px-3 py-2 text-xs font-semibold text-[#4338CA] transition-colors hover:bg-[#F8F7FF]"
              >
                <Download className="h-3.5 w-3.5" />
                <span>
                  Download Chapter PDF
                  {selectedChapter.page_count ? ` (${selectedChapter.page_count}p)` : ''}
                </span>
              </a>
            )}
          </div>
        </aside>

        {/* Right Panel — Active Chapter Test */}
        <section className="rounded-3xl border border-[#EDE9FE] bg-white p-5 shadow-xs sm:p-7 lg:col-span-8">
          {loadError && (
            <div className="mb-4 rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-xs font-medium text-amber-800">
              {loadError}
            </div>
          )}

          {loading ? (
            <div className="flex min-h-[340px] flex-col items-center justify-center gap-3 text-center">
              <span className="h-8 w-8 animate-spin rounded-full border-3 border-[#EDE9FE] border-t-[#4338CA]" />
              <p className="text-sm font-bold text-[#172033]">
                Creating 10 Easy • 5 Medium • 5 Hard questions with Gemini AI...
              </p>
              <p className="text-xs text-slate-500">
                Grounded in {selectedChapter?.title}. Saved automatically for offline use.
              </p>
            </div>
          ) : !activeTest || filteredQuestions.length === 0 ? (
            <div className="flex min-h-[300px] flex-col items-center justify-center gap-3 text-center">
              <BookOpen className="h-10 w-10 text-[#8B5CF6]" />
              <p className="text-sm font-bold text-[#172033]">
                Select a textbook chapter on the left to start your 20-question test.
              </p>
              <p className="text-xs text-slate-500">
                When online, AI generates and solves fresh questions; when offline, saved chapter tests load instantly.
              </p>
            </div>
          ) : submitted ? (
            <div className="vs-popover-enter space-y-6">
              {/* Score Header */}
              <div className="flex flex-col items-center rounded-2xl bg-[#F8F7FF] p-6 text-center">
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EDE9FE] text-[#4338CA]">
                  <Trophy className="h-7 w-7" />
                </div>
                <h2 className="mt-3 text-2xl font-extrabold text-[#172033]">
                  Score: {score} / {filteredQuestions.length} ({accuracyPct}%)
                </h2>
                <p className="mt-1 text-xs font-medium text-slate-500">
                  {selectedChapter?.title}
                </p>

                {/* Per-difficulty Breakdown */}
                <div className="mt-4 grid w-full max-w-md grid-cols-3 gap-2.5">
                  {(['easy', 'medium', 'hard']).map((d) => {
                    const meta = DIFFICULTY_META[d];
                    const st = scoreByDifficulty[d];
                    return (
                      <div
                        key={d}
                        className={`rounded-xl border px-3 py-2 text-xs ${meta.badgeClass}`}
                      >
                        <span className="block font-bold uppercase">{meta.label}</span>
                        <strong className="mt-0.5 block text-sm tabular-nums">
                          {st.correct}/{st.total}
                        </strong>
                      </div>
                    );
                  })}
                </div>

                <button
                  type="button"
                  onClick={handleRestart}
                  className="mt-5 inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-5 py-2.5 text-xs font-bold text-white hover:bg-[#3730A3]"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  <span>{t.retryQuiz}</span>
                </button>
              </div>

              {/* Full Review with Solved Explanations */}
              <div className="space-y-3">
                <h3 className="text-sm font-bold text-[#172033]">
                  Detailed Solutions ({filteredQuestions.length})
                </h3>
                {filteredQuestions.map((q, idx) => {
                  const userAns = answers[q.id];
                  const isCorrect = userAns === q.correctIndex;
                  const meta = DIFFICULTY_META[q.difficulty] || DIFFICULTY_META.easy;
                  return (
                    <div
                      key={q.id}
                      className={`rounded-2xl border p-4 text-xs ${
                        isCorrect
                          ? 'border-emerald-200 bg-emerald-50/40'
                          : 'border-rose-200 bg-rose-50/40'
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-bold text-[#172033]">
                          Q{idx + 1}.
                        </span>
                        <span
                          className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${meta.badgeClass}`}
                        >
                          {meta.label}
                        </span>
                      </div>
                      <p className="mt-1.5 text-sm font-semibold text-[#172033]">
                        <MathText text={q.question} />
                      </p>
                      <p className="mt-1.5 flex items-center gap-1.5 font-medium">
                        {isCorrect ? (
                          <CheckCircle2 className="h-4 w-4 text-[#16A34A]" />
                        ) : (
                          <XCircle className="h-4 w-4 text-rose-600" />
                        )}
                        <span>
                          Your answer:{' '}
                          <strong>
                            {userAns !== undefined ? <MathText text={q.options[userAns]} /> : 'Not answered'}
                          </strong>
                          {!isCorrect && (
                            <>
                              {' '}• Correct:{' '}
                              <strong className="text-[#16A34A]">
                                <MathText text={q.options[q.correctIndex]} />
                              </strong>
                            </>
                          )}
                        </span>
                      </p>
                      <div className="mt-2 rounded-xl bg-white/80 p-3 text-xs text-slate-700">
                        <FormattedMessage text={q.explanation} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : currentQ ? (
            <div>
              {/* Chapter & Question Navigator */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                <div className="min-w-0">
                  <p className="truncate text-xs font-bold text-[#4338CA]">
                    {selectedChapter?.title}
                  </p>
                  <p className="text-[11px] text-slate-500">
                    Question {safeIdx + 1} of {filteredQuestions.length} • {answeredCount}/{filteredQuestions.length} answered
                  </p>
                </div>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                    (DIFFICULTY_META[currentQ.difficulty] || DIFFICULTY_META.easy).badgeClass
                  }`}
                >
                  {(DIFFICULTY_META[currentQ.difficulty] || DIFFICULTY_META.easy).label}
                </span>
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {filteredQuestions.map((q, idx) => {
                  const isActive = idx === safeIdx;
                  const isAns = answers[q.id] !== undefined;
                  const meta = DIFFICULTY_META[q.difficulty] || DIFFICULTY_META.easy;
                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => setCurrentIdx(idx)}
                      title={`${meta.label} — Q${idx + 1}`}
                      className={`h-7 w-7 rounded-lg border text-[11px] font-bold tabular-nums transition-all ${
                        isActive
                          ? 'border-[#4338CA] bg-[#4338CA] text-white shadow-xs'
                          : isAns
                          ? 'border-[#8B5CF6]/50 bg-[#EDE9FE] text-[#4338CA]'
                          : meta.navIdleClass
                      }`}
                    >
                      {idx + 1}
                    </button>
                  );
                })}
              </div>

              {/* Active Question */}
              <div className="mt-6">
                <h2 className="text-lg font-bold leading-snug text-[#172033]">
                  <MathText text={currentQ.question} />
                </h2>

                <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {currentQ.options.map((opt, idx) => {
                    const isSelected = selectedOpt === idx;
                    const isRight = idx === currentQ.correctIndex;
                    let cls =
                      'border-[#EDE9FE] bg-[#F8F7FF] text-[#172033] hover:border-[#8B5CF6]';
                    if (isChecked) {
                      if (isRight) cls = 'border-emerald-500 bg-emerald-50 text-emerald-900';
                      else if (isSelected) cls = 'border-rose-400 bg-rose-50 text-rose-900';
                    } else if (isSelected) {
                      cls = 'border-[#4338CA] bg-[#EDE9FE] text-[#172033] ring-1 ring-[#4338CA]/30';
                    }
                    return (
                      <button
                        key={idx}
                        type="button"
                        onClick={() => {
                          if (submitted || isChecked) return;
                          setAnswers((prev) => ({ ...prev, [currentQ.id]: idx }));
                        }}
                        className={`flex items-start gap-3 rounded-2xl border p-3.5 text-left text-sm font-medium transition-all ${cls}`}
                      >
                        <span
                          className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-lg text-xs font-bold ${
                            isSelected
                              ? 'bg-[#4338CA] text-white'
                              : 'bg-white text-slate-600'
                          }`}
                        >
                          {String.fromCharCode(65 + idx)}
                        </span>
                        <span className="flex-1">
                          <MathText text={opt} />
                        </span>
                      </button>
                    );
                  })}
                </div>

                {/* Instant Check Answer Feedback & Solved Explanation */}
                {isChecked && (
                  <div
                    className={`vs-popover-enter mt-5 rounded-2xl border p-4 text-xs leading-relaxed ${
                      selectedOpt === currentQ.correctIndex
                        ? 'border-emerald-200 bg-emerald-50/70 text-[#172033]'
                        : 'border-rose-200 bg-rose-50/70 text-[#172033]'
                    }`}
                  >
                    <p
                      className={`mb-1.5 font-bold ${
                        selectedOpt === currentQ.correctIndex
                          ? 'text-[#16A34A]'
                          : 'text-rose-600'
                      }`}
                    >
                      {selectedOpt === currentQ.correctIndex
                        ? t.correctFeedback
                        : t.incorrectFeedback}
                    </p>
                    <FormattedMessage text={currentQ.explanation} />
                  </div>
                )}

                {/* Navigation Controls */}
                <div className="mt-6 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={safeIdx === 0}
                      onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#EDE9FE] bg-white px-3.5 py-2 text-xs font-semibold text-slate-600 hover:bg-[#F8F7FF] disabled:opacity-40"
                    >
                      <ArrowLeft className="h-3.5 w-3.5" />
                      <span>{t.prevQuestion}</span>
                    </button>
                    <button
                      type="button"
                      disabled={selectedOpt === undefined || isChecked}
                      onClick={() =>
                        setCheckedQuestions((prev) => ({ ...prev, [currentQ.id]: true }))
                      }
                      className="inline-flex items-center gap-1.5 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2 text-xs font-semibold text-[#4338CA] hover:bg-[#EDE9FE] disabled:opacity-40"
                    >
                      <HelpCircle className="h-3.5 w-3.5" />
                      <span>{t.checkAnswer}</span>
                    </button>
                  </div>

                  {safeIdx < filteredQuestions.length - 1 ? (
                    <button
                      type="button"
                      onClick={() =>
                        setCurrentIdx((i) => Math.min(filteredQuestions.length - 1, i + 1))
                      }
                      className="inline-flex items-center gap-1.5 rounded-xl bg-[#4338CA] px-4 py-2 text-xs font-bold text-white hover:bg-[#3730A3]"
                    >
                      <span>{t.nextQuestion}</span>
                      <ArrowRight className="h-3.5 w-3.5" />
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={answeredCount === 0}
                      onClick={handleSubmitTest}
                      className="inline-flex items-center gap-1.5 rounded-xl bg-[#16A34A] px-5 py-2 text-xs font-bold text-white hover:bg-emerald-700 disabled:opacity-40"
                    >
                      <Trophy className="h-3.5 w-3.5" />
                      <span>{t.submitQuiz}</span>
                    </button>
                  )}
                </div>
              </div>
            </div>
          ) : null}
        </section>
      </div>
    </div>
  );
}

import React, { useState, useRef, useEffect, useMemo } from 'react';
import {
  Sparkles,
  Send,
  Bot,
  User,
  Trash2,
  BookOpen,
  Download,
  Library,
  Mic,
} from 'lucide-react';
import {
  INITIAL_AI_MESSAGES,
  LESSONS,
  UI_TEXT,
} from '../data/mockData';
import LanguageToggle from '../components/common/LanguageToggle';
import FormattedMessage from '../components/common/FormattedMessage';
import AudioPlayerButton from '../components/common/AudioPlayerButton';
import VoiceInputModal from '../components/common/VoiceInputModal';
import {
  askAssistant,
  fetchTextbooks,
  fetchTextbookTopic,
  getChapterDownloadUrl,
} from '../services/api';
import { isSyntheticStudentId } from '../offline/db';
import { loadAssistantDraft, saveAssistantDraft } from '../services/draftStorage';

const TEXTBOOK_CACHE_KEY = 'vidyasetu_textbooks_catalog_v1';

const CONTEXT_ACTIONS = [
  { id: 'explain', label: 'Explain this concept', labelTe: 'ఈ అంశాన్ని వివరించండి' },
  { id: 'telugu', label: 'Explain in Telugu', labelTe: 'తెలుగులో వివరించండి' },
  { id: 'simplify', label: 'Simplify this explanation', labelTe: 'ఇంకా సులభంగా చెప్పండి' },
  { id: 'example', label: 'Give another example', labelTe: 'మరో ఉదాహరణ ఇవ్వండి' },
  { id: 'questions', label: 'Generate practice questions', labelTe: 'అభ్యాస ప్రశ్నలు ఇవ్వండి' },
];

export default function AIAssistantPage({
  language,
  lessons = LESSONS,
  student = null,
  isAuthenticated = false,
}) {
  const availableLessons = lessons && lessons.length > 0 ? lessons : LESSONS;
  const savedDraft = useMemo(
    () => loadAssistantDraft(student?.id),
    [student?.id]
  );
  const [messages, setMessages] = useState(
    () => savedDraft?.messages || INITIAL_AI_MESSAGES
  );
  const [input, setInput] = useState(() => savedDraft?.input || '');
  const [chatLang, setChatLang] = useState(() => savedDraft?.chatLang || language);
  const [isTyping, setIsTyping] = useState(false);
  const [contextLessonId, setContextLessonId] = useState(
    () => savedDraft?.contextLessonId || availableLessons[0].id
  );
  const [textbooks, setTextbooks] = useState(() => {
    try {
      const cached = localStorage.getItem(TEXTBOOK_CACHE_KEY);
      return cached ? JSON.parse(cached) : [];
    } catch {
      return [];
    }
  });
  const [selectedBookId, setSelectedBookId] = useState(() => savedDraft?.selectedBookId || '');
  const [selectedChapterId, setSelectedChapterId] = useState(() => savedDraft?.selectedChapterId || '');
  const [selectedTopicId, setSelectedTopicId] = useState(() => savedDraft?.selectedTopicId || '');
  const [activeTopicDetail, setActiveTopicDetail] = useState(null);
  const [loadingTopic, setLoadingTopic] = useState(false);
  const [voiceModalOpen, setVoiceModalOpen] = useState(false);
  const bottomRef = useRef(null);
  const replyTimerRef = useRef(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    if (!savedDraft?.chatLang) {
      setChatLang(language);
    }
  }, [language, savedDraft?.chatLang]);

  useEffect(() => {
    if (!student?.id) return;
    saveAssistantDraft(student.id, {
      messages,
      input,
      chatLang,
      contextLessonId,
      selectedBookId,
      selectedChapterId,
      selectedTopicId,
    });
  }, [
    student?.id,
    messages,
    input,
    chatLang,
    contextLessonId,
    selectedBookId,
    selectedChapterId,
    selectedTopicId,
  ]);

  useEffect(() => {
    if (!availableLessons.some((l) => String(l.id) === String(contextLessonId))) {
      setContextLessonId(availableLessons[0].id);
    }
  }, [availableLessons, contextLessonId]);

  useEffect(() => {
    let active = true;
    fetchTextbooks().then((res) => {
      if (!active) return;
      if (res.ok && Array.isArray(res.data?.books)) {
        setTextbooks(res.data.books);
        try {
          localStorage.setItem(
            TEXTBOOK_CACHE_KEY,
            JSON.stringify(res.data.books)
          );
        } catch {
          // ignore storage quota errors
        }
      }
    });
    return () => {
      active = false;
    };
  }, []);

  const selectedBook =
    textbooks.find((b) => b.id === selectedBookId) || null;
  const availableChapters = selectedBook?.chapters || [];
  const selectedChapter =
    availableChapters.find((c) => c.id === selectedChapterId) || null;
  const availableTopics = selectedChapter?.topics || [];
  const selectedTopic =
    availableTopics.find((t) => t.id === selectedTopicId) || null;

  useEffect(() => {
    if (!selectedBookId || !selectedChapterId || !selectedTopicId) {
      setActiveTopicDetail(null);
      return;
    }
    let active = true;
    setLoadingTopic(true);
    fetchTextbookTopic(selectedBookId, selectedChapterId, selectedTopicId).then(
      (res) => {
        if (!active) return;
        setLoadingTopic(false);
        if (res.ok && res.data?.topic) {
          setActiveTopicDetail(res.data.topic);
        } else {
          setActiveTopicDetail(selectedTopic || null);
        }
      }
    );
    return () => {
      active = false;
    };
  }, [selectedBookId, selectedChapterId, selectedTopicId]);

  const handleBookChange = (bookId) => {
    setSelectedBookId(bookId);
    setSelectedChapterId('');
    setSelectedTopicId('');
    setActiveTopicDetail(null);
  };

  const handleChapterChange = (chapterId) => {
    if (!selectedBookId) return;
    setSelectedChapterId(chapterId);
    setSelectedTopicId('');
    setActiveTopicDetail(null);
  };

  const handleTopicChange = (topicId) => {
    if (!selectedBookId || !selectedChapterId) return;
    setSelectedTopicId(topicId);
  };

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      if (replyTimerRef.current) clearTimeout(replyTimerRef.current);
    };
  }, []);

  const t = UI_TEXT[chatLang] || UI_TEXT.en;
  const contextLesson =
    availableLessons.find((l) => String(l.id) === String(contextLessonId)) ||
    availableLessons[0];

  const isOnline =
    typeof navigator === 'undefined' ? true : navigator.onLine !== false;
  const canUseLiveAI = Boolean(
    isAuthenticated &&
      student?.id &&
      !isSyntheticStudentId(student.id) &&
      isOnline
  );

  const buildContextualReply = (actionId) => {
    const usingTextbook = Boolean(selectedBook && selectedChapter);
    if (usingTextbook) {
      const tbTitle = selectedTopic
        ? `${selectedChapter.title} — ${selectedTopic.title}`
        : selectedChapter.title;
      const tbContent =
        activeTopicDetail?.content ||
        selectedTopic?.content ||
        activeTopicDetail?.summary ||
        selectedTopic?.summary ||
        `${selectedBook.title} — ${selectedChapter.title}`;
      const tbSummary =
        activeTopicDetail?.summary || selectedTopic?.summary || tbContent;
      const isTe = chatLang === 'te' || selectedBook.subject === 'Telugu';

      switch (actionId) {
        case 'explain':
          return `${tbTitle}:\n${tbContent}`;
        case 'telugu':
          return isTe
            ? `${tbTitle} (తెలుగు వివరణ):\n${tbContent}`
            : `${tbTitle}:\n${tbContent}\n\n(సైన్ ఇన్ చేసి ఆన్‌లైన్‌లోకి వచ్చినప్పుడు లైవ్ AI పూర్తి తెలుగు అనువాదం & వివరణ ఇస్తుంది.)`;
        case 'simplify':
          return isTe
            ? `సులభమైన మాటల్లో (${tbTitle}):\n${tbSummary}`
            : `In simple words (${tbTitle}):\n${tbSummary}`;
        case 'example':
          return isTe
            ? `${tbTitle} — ముఖ్య అంశం:\n${tbContent}`
            : `Key content from ${tbTitle}:\n${tbContent}`;
        case 'questions':
          return isTe
            ? `${tbTitle} పై 2 అభ్యాస ప్రశ్నలు:\n1) ఈ అంశంలోని ప్రధాన భావం లేదా ఉద్దేశ్యం ఏమిటి?\n2) ఈ పాఠ్యం నుండి ముఖ్యమైన పదం లేదా విషయాన్ని వివరించండి.`
            : `Here are 2 quick practice questions on ${tbTitle}:\n1) Summarize the main idea of "${selectedTopic ? selectedTopic.title : selectedChapter.title}".\n2) Explain one key concept or example from this section in your own words.`;
        default:
          return null;
      }
    }

    const firstSec = contextLesson.sections?.[0];
    const titleTe = contextLesson.titleTe || contextLesson.title;
    const summaryEn = contextLesson.summaryEn || contextLesson.summary || '';
    const summaryTe = contextLesson.summaryTe || summaryEn;
    switch (actionId) {
      case 'explain':
        return `${contextLesson.title}:\n${summaryEn}`;
      case 'telugu':
        return `${titleTe} (తెలుగు వివరణ):\n${summaryTe}\n\n${firstSec?.contentTe || ''}`.trim();
      case 'simplify':
        return chatLang === 'te'
          ? `సులభమైన మాటల్లో (${titleTe}):\n${firstSec?.takeawayTe || summaryTe}`
          : `In simple words (${contextLesson.title}):\n${firstSec?.takeawayEn || summaryEn}`;
      case 'example':
        return chatLang === 'te'
          ? `ఉదాహరణ:\n${firstSec?.exampleTe || summaryTe}`
          : `Here is another example:\n${firstSec?.exampleEn || summaryEn}`;
      case 'questions':
        return chatLang === 'te'
          ? `${titleTe} పై 2 అభ్యాస ప్రశ్నలు:\n1) ఈ పాఠంలోని ముఖ్య సూత్రం ఏమిటి?\n2) నిత్య జీవితంలో దీని ఒక ఉపయోగాన్ని రాయండి.`
          : `Here are 2 quick practice questions on ${contextLesson.title}:\n1) State the main rule from "${firstSec?.title || contextLesson.title}".\n2) Solve or write one real-life example using this concept.`;
      default:
        return null;
    }
  };

  const buildDefaultFallback = () => {
    const usingTextbook = Boolean(selectedBook && selectedChapter);
    if (usingTextbook) {
      const tbTitle = selectedTopic
        ? `${selectedChapter.title} — ${selectedTopic.title}`
        : selectedChapter.title;
      const tbContent =
        activeTopicDetail?.content ||
        selectedTopic?.content ||
        activeTopicDetail?.summary ||
        selectedTopic?.summary ||
        '';
      const isTe = chatLang === 'te' || selectedBook.subject === 'Telugu';
      return isTe
        ? `[ఆఫ్‌లైన్ పాఠ్యపుస్తక సందర్భం: ${tbTitle}]\n${tbContent || 'ఈ పాఠం ఆఫ్‌లైన్‌లో అందుబాటులో ఉంది. పూర్తి AI సమాధానం కోసం సైన్ ఇన్ చేయండి.'}`
        : `[Offline Textbook Context: ${tbTitle}]\n${tbContent || 'This chapter is available offline. Connect to the internet and sign in for live AI guidance.'}`;
    }

    const titleTe = contextLesson.titleTe || contextLesson.title;
    const summaryTe = contextLesson.summaryTe || contextLesson.summaryEn || '';
    const summaryEn = contextLesson.summaryEn || '';
    return chatLang === 'te'
      ? `[ఆఫ్‌లైన్ సందర్భం: ${titleTe}]\n${summaryTe || 'ఈ పాఠం ఆఫ్‌లైన్‌లో అందుబాటులో ఉంది. ఆన్‌లైన్‌లోకి వచ్చినప్పుడు లైవ్ AI పూర్తి సమాధానం ఇస్తుంది.'}`
      : `[Offline Context: ${contextLesson.title}]\n${summaryEn || 'This lesson is available offline. Connect to the internet and sign in for live AI guidance.'}`;
  };

  const sendMessage = async (text, customReply, mode = null) => {
    const trimmed = text.trim();
    if (!trimmed || isTyping) return;

    const userMsg = {
      id: `u-${Date.now()}`,
      sender: 'student',
      text: trimmed,
      time: new Date().toLocaleTimeString([], {
        hour: '2-digit',
        minute: '2-digit',
      }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsTyping(true);

    const fallbackText = customReply || buildDefaultFallback();

    if (canUseLiveAI) {
      try {
        const usingTextbook = Boolean(selectedBook && selectedChapter);
        const textbookContextPayload = usingTextbook
          ? {
              title: selectedTopic
                ? `${selectedChapter.title} — ${selectedTopic.title}`
                : selectedChapter.title,
              telugu_title: selectedBook.title,
              subject: selectedBook.subject,
              summary:
                activeTopicDetail?.content ||
                selectedTopic?.summary ||
                `Textbook: ${selectedBook.title}, Chapter: ${selectedChapter.title}`,
            }
          : {
              title: contextLesson.title,
              telugu_title: contextLesson.titleTe || contextLesson.title,
              subject: contextLesson.subject,
              summary:
                chatLang === 'te'
                  ? contextLesson.summaryTe || contextLesson.summaryEn
                  : contextLesson.summaryEn,
            };

        const res = await askAssistant({
          message: trimmed,
          language: chatLang,
          lesson_id: usingTextbook ? null : contextLesson.id,
          lesson_context: textbookContextPayload,
          subject_context: usingTextbook
            ? selectedBook.subject
            : contextLesson.subject,
          mode,
          student_id: student.id,
        });

        if (!mountedRef.current) return;

        if (res.ok && res.data?.answer && res.data?.source !== 'none') {
          const providerSrc = res.data.source || 'live';
          const isTrueLive =
            providerSrc === 'gemini' ||
            providerSrc === 'live' ||
            providerSrc === 'online';
          const replyMsg = {
            id: `a-${Date.now() + 1}`,
            sender: 'ai',
            text: res.data.answer,
            sourceMode: isTrueLive ? 'live' : 'local',
            providerSource: providerSrc,
            time: new Date().toLocaleTimeString([], {
              hour: '2-digit',
              minute: '2-digit',
            }),
          };
          setMessages((prev) => [...prev, replyMsg]);
          setIsTyping(false);
          return;
        }
      } catch {
        // Fall through to offline fallback
      }
    }

    replyTimerRef.current = setTimeout(() => {
      if (!mountedRef.current) return;
      const replyMsg = {
        id: `a-${Date.now() + 1}`,
        sender: 'ai',
        text: fallbackText,
        sourceMode: 'offline',
        time: new Date().toLocaleTimeString([], {
          hour: '2-digit',
          minute: '2-digit',
        }),
      };
      setMessages((prev) => [...prev, replyMsg]);
      setIsTyping(false);
    }, 350);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <div className="flex flex-col gap-5 lg:h-[calc(100vh-8.5rem)]">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {t.aiTitle}
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">{t.aiSub}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <LanguageToggle
            value={chatLang}
            onChange={setChatLang}
            enLabel="EN"
            teLabel="తెలుగు"
            ariaLabel="Assistant language selector"
          />

          {messages.length > 0 && (
            <button
              type="button"
              onClick={() => setMessages([])}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#EDE9FE] bg-white px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-rose-50 hover:text-rose-600"
            >
              <Trash2 className="h-3.5 w-3.5" />
              <span>{t.clearChat}</span>
            </button>
          )}
        </div>
      </div>

      {/* Main Split: Contextual Lesson Panel + Chat */}
      <div className="grid min-h-0 flex-1 grid-cols-1 gap-5 lg:grid-cols-12">
        {/* Contextual Lesson Panel */}
        <aside className="vs-card rounded-3xl border border-[#EDE9FE] bg-white p-5 lg:col-span-4">
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-[#4338CA]" />
            <h2 className="text-sm font-bold text-[#172033]">
              Contextual Lesson Panel
            </h2>
          </div>

          <label className="mt-3 block text-xs font-semibold text-slate-500">
            Active Class 8 Topic
          </label>
          <select
            value={contextLessonId}
            onChange={(e) => setContextLessonId(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3 py-2 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
          >
            {availableLessons.map((l) => (
              <option key={l.id} value={l.id}>
                {l.subject}: {chatLang === 'te' ? l.titleTe || l.title : l.title}
              </option>
            ))}
          </select>

          {/* Textbook / Chapter / Topic Cascading Selector */}
          <div className="mt-4 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF]/70 p-3.5">
            <div className="flex items-center gap-1.5 text-xs font-bold text-[#4338CA]">
              <Library className="h-3.5 w-3.5" />
              <span>Uploaded Textbooks</span>
            </div>

            <label className="mt-2.5 block text-[11px] font-semibold text-slate-500">
              1. Textbook
            </label>
            <select
              aria-label="Select Textbook"
              value={selectedBookId}
              onChange={(e) => handleBookChange(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-white px-3 py-2 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
            >
              <option value="">-- Choose Textbook --</option>
              {textbooks.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.title} ({b.total_chapters} ch)
                </option>
              ))}
            </select>

            <label className="mt-2.5 block text-[11px] font-semibold text-slate-500">
              2. Chapter
            </label>
            <select
              aria-label="Select Chapter"
              value={selectedChapterId}
              onChange={(e) => handleChapterChange(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-white px-3 py-2 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
            >
              {!selectedBookId ? (
                <option value="">Choose textbook first</option>
              ) : (
                <>
                  <option value="">-- Choose Chapter --</option>
                  {availableChapters.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.title}
                    </option>
                  ))}
                </>
              )}
            </select>

            <label className="mt-2.5 block text-[11px] font-semibold text-slate-500">
              3. Topic
            </label>
            <select
              aria-label="Select Topic"
              value={selectedTopicId}
              onChange={(e) => handleTopicChange(e.target.value)}
              className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-white px-3 py-2 text-xs font-semibold text-[#172033] focus:border-[#4338CA] focus:outline-none"
            >
              {!selectedBookId ? (
                <option value="">Choose textbook first</option>
              ) : !selectedChapterId ? (
                <option value="">Choose chapter first</option>
              ) : (
                <>
                  <option value="">-- Choose Topic --</option>
                  {availableTopics.map((tp) => (
                    <option key={tp.id} value={tp.id}>
                      {tp.title}
                    </option>
                  ))}
                </>
              )}
            </select>

            {selectedChapter && (
              <a
                href={getChapterDownloadUrl(selectedBookId, selectedChapterId)}
                download={selectedChapter.filename}
                className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-[#4338CA] px-3 py-2 text-xs font-semibold text-white transition-colors hover:bg-[#3730A3]"
              >
                <Download className="h-3.5 w-3.5" />
                <span>Download Chapter PDF ({selectedChapter.page_count}p)</span>
              </a>
            )}
          </div>

          <div className="mt-4 rounded-2xl bg-[#F8F7FF] p-3.5 text-xs leading-relaxed text-slate-600">
            {selectedChapter ? (
              <>
                <p className="font-bold text-[#4338CA]">
                  {selectedTopic ? selectedTopic.title : selectedChapter.title}
                </p>
                <p className="mt-1">
                  {loadingTopic
                    ? 'Loading topic context...'
                    : activeTopicDetail?.summary ||
                      selectedTopic?.summary ||
                      `Chapter selected from ${selectedBook?.title}. Select a topic above for focused context.`}
                </p>
              </>
            ) : (
              <>
                <p className="font-bold text-[#4338CA]">
                  {chatLang === 'te'
                    ? contextLesson.titleTe || contextLesson.title
                    : contextLesson.title}
                </p>
                <p className="mt-1">
                  {chatLang === 'te'
                    ? contextLesson.summaryTe || contextLesson.summaryEn
                    : contextLesson.summaryEn}
                </p>
              </>
            )}
          </div>

          <p className="mt-4 text-xs font-bold uppercase tracking-wider text-slate-400">
            Quick Actions
          </p>
          <div className="mt-2 flex flex-col gap-2">
            {CONTEXT_ACTIONS.map((act) => (
              <button
                key={act.id}
                type="button"
                disabled={isTyping}
                onClick={() =>
                  sendMessage(
                    chatLang === 'te' ? act.labelTe : act.label,
                    buildContextualReply(act.id),
                    act.id
                  )
                }
                className="rounded-xl border border-[#EDE9FE] bg-white px-3.5 py-2 text-left text-xs font-semibold text-[#4338CA] transition-colors hover:bg-[#EDE9FE] disabled:opacity-50"
              >
                {chatLang === 'te' ? act.labelTe : act.label}
              </button>
            ))}
          </div>
        </aside>

        {/* Chat Container */}
        <div className="vs-card flex min-h-[440px] flex-col overflow-hidden rounded-3xl border border-[#EDE9FE] bg-white lg:col-span-8">
          <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
            {messages.length === 0 ? (
              <div className="flex h-full flex-col items-center justify-center px-4 text-center">
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-[#EDE9FE] text-[#4338CA]">
                  <Sparkles className="h-7 w-7" />
                </div>
                <h2 className="mt-4 text-base font-bold text-[#172033]">
                  {t.aiEmptyTitle}
                </h2>
                <p className="mt-1 max-w-sm text-xs leading-relaxed text-slate-500">
                  {t.aiEmptyDesc}
                </p>
              </div>
            ) : (
              messages.map((msg) => {
                const isAI = msg.sender === 'ai';
                return (
                  <div
                    key={msg.id}
                    className={`vs-msg-enter flex items-start gap-3 ${
                      isAI ? 'justify-start' : 'justify-end'
                    }`}
                  >
                    {isAI && (
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#EDE9FE] text-[#4338CA]">
                        <Bot className="h-5 w-5" />
                      </div>
                    )}

                    <div
                      className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed sm:max-w-xl ${
                        isAI
                          ? 'bg-[#F8F7FF] text-[#172033]'
                          : 'bg-[#4338CA] text-white'
                      }`}
                    >
                      {isAI ? (
                        <FormattedMessage text={msg.text} />
                      ) : (
                        <p className="whitespace-pre-line">{msg.text}</p>
                      )}
                      <div className="mt-1.5 flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <span
                            className={`text-[10px] ${
                              isAI ? 'text-slate-400' : 'text-indigo-200'
                            }`}
                          >
                            {msg.time}
                          </span>
                          {isAI && (
                            <AudioPlayerButton text={msg.text} language={chatLang} />
                          )}
                        </div>
                        {isAI && msg.sourceMode === 'live' && (
                          <span className="inline-flex items-center rounded-full bg-emerald-50 px-2 py-0.5 text-[10px] font-semibold text-emerald-700">
                            Live AI
                          </span>
                        )}
                        {isAI && msg.sourceMode === 'local' && (
                          <span className="inline-flex items-center rounded-full bg-[#EDE9FE] px-2 py-0.5 text-[10px] font-semibold text-[#4338CA]">
                            Local Lesson AI
                          </span>
                        )}
                        {isAI && msg.sourceMode === 'offline' && (
                          <span className="inline-flex items-center rounded-full bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700">
                            Offline Fallback
                          </span>
                        )}
                      </div>
                    </div>

                    {!isAI && (
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#8B5CF6] text-white">
                        <User className="h-5 w-5" />
                      </div>
                    )}
                  </div>
                );
              })
            )}

            {isTyping && (
              <div className="flex items-start gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#EDE9FE] text-[#4338CA]">
                  <Bot className="h-5 w-5" />
                </div>
                <div className="rounded-2xl bg-[#F8F7FF] px-4 py-3 text-xs font-medium text-slate-500">
                  <div className="flex items-center gap-2">
                    <span className="flex gap-1">
                      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#4338CA]" />
                      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#4338CA] [animation-delay:150ms]" />
                      <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#4338CA] [animation-delay:300ms]" />
                    </span>
                    <span>{t.aiTyping}</span>
                  </div>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={handleSubmit}
            className="flex items-center gap-3 border-t border-[#EDE9FE] bg-white p-3 sm:p-4"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={
                chatLang === 'te'
                  ? 'మీ సందేహాన్ని తెలుగు లేదా ఇంగ్లీషులో అడగండి...'
                  : 'Ask a Class 8 question in English or తెలుగు...'
              }
              className="flex-1 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-4 py-2.5 text-sm text-[#172033] placeholder:text-slate-400 focus:border-[#4338CA] focus:bg-white focus:outline-none"
            />
            <button
              type="button"
              onClick={() => setVoiceModalOpen(true)}
              disabled={isTyping}
              title={chatLang === 'te' ? 'వాయిస్ ద్వారా అడగండి' : 'Ask with voice'}
              aria-label={chatLang === 'te' ? 'వాయిస్ ద్వారా అడగండి' : 'Ask with voice'}
              className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] text-[#4338CA] transition-colors hover:bg-[#EDE9FE] disabled:opacity-40"
            >
              <Mic className="h-4 w-4" />
            </button>
            <button
              type="submit"
              disabled={!input.trim() || isTyping}
              className="inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#3730A3] disabled:opacity-40"
            >
              <Send className="h-4 w-4" />
              <span className="hidden sm:inline">Send</span>
            </button>
          </form>
        </div>
      </div>

      <VoiceInputModal
        isOpen={voiceModalOpen}
        language={chatLang}
        onClose={() => setVoiceModalOpen(false)}
        onSendQuestion={(spoken) => sendMessage(spoken)}
      />
    </div>
  );
}

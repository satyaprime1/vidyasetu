import React, { useState, useRef, useEffect } from 'react';
import {
  Sparkles,
  Send,
  Bot,
  User,
  Trash2,
  BookOpen,
} from 'lucide-react';
import {
  INITIAL_AI_MESSAGES,
  LESSONS,
  UI_TEXT,
} from '../data/mockData';
import { isSyntheticStudentId } from '../offline/db';
import { askAssistant } from '../services/api';
import LanguageToggle from '../components/common/LanguageToggle';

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
  isAuthenticated = false,
  student = null,
}) {
  const availableLessons = lessons?.length ? lessons : LESSONS;
  const [messages, setMessages] = useState(INITIAL_AI_MESSAGES);
  const [input, setInput] = useState('');
  const [chatLang, setChatLang] = useState(language);
  const [isTyping, setIsTyping] = useState(false);
  const [contextLessonId, setContextLessonId] = useState(availableLessons[0].id);
  const bottomRef = useRef(null);
  const replyTimerRef = useRef(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
    };
  }, []);

  useEffect(() => {
    setChatLang(language);
  }, [language]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  useEffect(() => {
    return () => {
      if (replyTimerRef.current) clearTimeout(replyTimerRef.current);
    };
  }, []);

  const t = UI_TEXT[chatLang] || UI_TEXT.en;
  const contextLesson =
    availableLessons.find((l) => String(l.id) === String(contextLessonId)) ||
    availableLessons[0];
  const isOnline = typeof navigator !== 'undefined' ? navigator.onLine !== false : true;
  const canUseLiveAI = Boolean(
    isOnline &&
      isAuthenticated &&
      student?.id &&
      !isSyntheticStudentId(student.id)
  );

  const buildContextualReply = (actionId) => {
    const firstSec = contextLesson.sections?.[0];
    const titleTe = contextLesson.titleTe || contextLesson.title;
    const summaryEn = contextLesson.summaryEn || '';
    const summaryTe = contextLesson.summaryTe || summaryEn;
    switch (actionId) {
      case 'explain':
        return `${contextLesson.title}:\n${summaryEn}`;
      case 'telugu':
        return `${titleTe} (తెలుగు వివరణ):\n${summaryTe}${
          firstSec?.contentTe ? `\n\n${firstSec.contentTe}` : ''
        }`;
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
    const titleTe = contextLesson.titleTe || contextLesson.title;
    const summaryEn = contextLesson.summaryEn || '';
    const summaryTe = contextLesson.summaryTe || summaryEn;
    return chatLang === 'te'
      ? `[ఆఫ్‌లైన్ సందర్భం: ${titleTe}]\n${summaryTe || 'ఈ పాఠం ఆఫ్‌లైన్‌లో అందుబాటులో ఉంది.'}`
      : `[Offline Context: ${contextLesson.title}]\n${summaryEn || 'This lesson is available offline.'}`;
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
        const res = await askAssistant({
          message: trimmed,
          language: chatLang,
          lesson_id: contextLesson.id,
          lesson_context: {
            title: contextLesson.title,
            telugu_title: contextLesson.titleTe || contextLesson.title,
            subject: contextLesson.subject,
            summary:
              chatLang === 'te'
                ? contextLesson.summaryTe || contextLesson.summaryEn
                : contextLesson.summaryEn,
          },
          subject_context: contextLesson.subject,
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
                {l.subject}: {chatLang === 'te' ? l.titleTe : l.title}
              </option>
            ))}
          </select>

          <div className="mt-4 rounded-2xl bg-[#F8F7FF] p-3.5 text-xs leading-relaxed text-slate-600">
            <p className="font-bold text-[#4338CA]">
              {chatLang === 'te' ? contextLesson.titleTe : contextLesson.title}
            </p>
            <p className="mt-1">
              {chatLang === 'te'
                ? contextLesson.summaryTe
                : contextLesson.summaryEn}
            </p>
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
                      className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-line sm:max-w-xl ${
                        isAI
                          ? 'bg-[#F8F7FF] text-[#172033]'
                          : 'bg-[#4338CA] text-white'
                      }`}
                    >
                      <p>{msg.text}</p>
                      <div className="mt-1.5 flex items-center justify-between gap-2">
                        <span
                          className={`text-[10px] ${
                            isAI ? 'text-slate-400' : 'text-indigo-200'
                          }`}
                        >
                          {msg.time}
                        </span>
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
    </div>
  );
}

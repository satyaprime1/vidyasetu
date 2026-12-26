import React, { useState, useRef, useEffect } from 'react';
import {
  Sparkles,
  Send,
  Bot,
  User,
  Trash2,
  Languages,
  BookOpen,
} from 'lucide-react';
import {
  INITIAL_AI_MESSAGES,
  LESSONS,
  UI_TEXT,
} from '../data/mockData';

const CONTEXT_ACTIONS = [
  { id: 'explain', label: 'Explain this concept', labelTe: 'ఈ అంశాన్ని వివరించండి' },
  { id: 'telugu', label: 'Explain in Telugu', labelTe: 'తెలుగులో వివరించండి' },
  { id: 'simplify', label: 'Simplify this explanation', labelTe: 'ఇంకా సులభంగా చెప్పండి' },
  { id: 'example', label: 'Give another example', labelTe: 'మరో ఉదాహరణ ఇవ్వండి' },
  { id: 'questions', label: 'Generate practice questions', labelTe: 'అభ్యాస ప్రశ్నలు ఇవ్వండి' },
];

export default function AIAssistantPage({ language }) {
  const [messages, setMessages] = useState(INITIAL_AI_MESSAGES);
  const [input, setInput] = useState('');
  const [chatLang, setChatLang] = useState(language);
  const [isTyping, setIsTyping] = useState(false);
  const [contextLessonId, setContextLessonId] = useState(LESSONS[0].id);
  const bottomRef = useRef(null);

  useEffect(() => {
    setChatLang(language);
  }, [language]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const t = UI_TEXT[chatLang];
  const contextLesson =
    LESSONS.find((l) => l.id === contextLessonId) || LESSONS[0];

  const buildContextualReply = (actionId) => {
    const firstSec = contextLesson.sections[0];
    switch (actionId) {
      case 'explain':
        return `${contextLesson.title}:\n${contextLesson.summaryEn}`;
      case 'telugu':
        return `${contextLesson.titleTe} (తెలుగు వివరణ):\n${contextLesson.summaryTe}\n\n${firstSec?.contentTe || ''}`;
      case 'simplify':
        return chatLang === 'te'
          ? `సులభమైన మాటల్లో (${contextLesson.titleTe}):\n${firstSec?.takeawayTe || contextLesson.summaryTe}`
          : `In simple words (${contextLesson.title}):\n${firstSec?.takeawayEn || contextLesson.summaryEn}`;
      case 'example':
        return chatLang === 'te'
          ? `ఉదాహరణ:\n${firstSec?.exampleTe || contextLesson.summaryTe}`
          : `Here is another example:\n${firstSec?.exampleEn || contextLesson.summaryEn}`;
      case 'questions':
        return chatLang === 'te'
          ? `${contextLesson.titleTe} పై 2 అభ్యాస ప్రశ్నలు:\n1) ఈ పాఠంలోని ముఖ్య సూత్రం ఏమిటి?\n2) నిత్య జీవితంలో దీని ఒక ఉపయోగాన్ని రాయండి.`
          : `Here are 2 quick practice questions on ${contextLesson.title}:\n1) State the main rule from "${firstSec?.title}".\n2) Solve or write one real-life example using this concept.`;
      default:
        return null;
    }
  };

  const sendMessage = (text, customReply) => {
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

    setTimeout(() => {
      const replyMsg = {
        id: `a-${Date.now() + 1}`,
        sender: 'ai',
        text:
          customReply ||
          (chatLang === 'te'
            ? `[సందర్భం: ${contextLesson.titleTe}] మంచి ప్రశ్న! ఇది ఫ్రంటెండ్ UI ప్రివ్యూ — AI సేవ అనుసంధానమైన తర్వాత ఇక్కడ పూర్తి వివరణ వస్తుంది.`
            : `[Context: ${contextLesson.title}] Great question! This is the frontend UI preview — once connected by the AI team, VidyaSetu AI will answer with full step-by-step guidance.`),
        time: new Date().toLocaleTimeString([], {
          hour: '2-digit',
          minute: '2-digit',
        }),
      };
      setMessages((prev) => [...prev, replyMsg]);
      setIsTyping(false);
    }, 650);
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
          <div className="flex items-center gap-1 rounded-xl border border-[#EDE9FE] bg-white p-1">
            <Languages className="ml-1.5 h-3.5 w-3.5 text-[#4338CA]" />
            <button
              type="button"
              onClick={() => setChatLang('en')}
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                chatLang === 'en' ? 'bg-[#4338CA] text-white' : 'text-slate-600'
              }`}
            >
              EN
            </button>
            <button
              type="button"
              onClick={() => setChatLang('te')}
              className={`rounded-lg px-2.5 py-1 text-xs font-semibold ${
                chatLang === 'te' ? 'bg-[#4338CA] text-white' : 'text-slate-600'
              }`}
            >
              తెలుగు
            </button>
          </div>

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
        <aside className="rounded-3xl border border-[#EDE9FE] bg-white p-5 shadow-xs lg:col-span-4">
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
            {LESSONS.map((l) => (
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
                    buildContextualReply(act.id)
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
        <div className="flex min-h-[440px] flex-col overflow-hidden rounded-3xl border border-[#EDE9FE] bg-white shadow-xs lg:col-span-8">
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
                    className={`flex items-start gap-3 ${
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
                      <span
                        className={`mt-1.5 block text-[10px] ${
                          isAI ? 'text-slate-400' : 'text-indigo-200'
                        }`}
                      >
                        {msg.time}
                      </span>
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

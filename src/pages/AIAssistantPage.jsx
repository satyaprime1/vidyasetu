import React, { useState } from 'react';
import { Sparkles, Send, Bot, User } from 'lucide-react';
import { INITIAL_AI_MESSAGES, SAMPLE_AI_PROMPTS } from '../data/mockData';

export default function AIAssistantPage({ language }) {
  const [messages, setMessages] = useState(INITIAL_AI_MESSAGES);
  const [input, setInput] = useState('');

  const sendMessage = (text, customReply) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    const userMsg = {
      id: `u-${Date.now()}`,
      sender: 'student',
      text: trimmed,
      time: 'Just now',
    };

    const replyMsg = {
      id: `a-${Date.now() + 1}`,
      sender: 'ai',
      text:
        customReply ||
        (language === 'te'
          ? 'మంచి ప్రశ్న! ఇది UI ప్రివ్యూ మోడ్ — మీ జట్టు AI సేవను అనుసంధానించిన తర్వాత ఇక్కడ పూర్తి తెలుగు & ఇంగ్లీష్ సమాధానాలు వస్తాయి.'
          : 'Great question! This is the UI preview — once connected by the AI team, VidyaSetu AI will give a full step-by-step Class 8 explanation here.'),
      time: 'Just now',
    };

    setMessages((prev) => [...prev, userMsg, replyMsg]);
    setInput('');
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage(input);
  };

  return (
    <div className="flex h-[calc(100vh-8.5rem)] min-h-[520px] flex-col gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-[#172033]">
            {language === 'te' ? 'AI లెర్నింగ్ సహాయకుడు' : 'AI Learning Assistant'}
          </h1>
          <p className="mt-0.5 text-sm text-slate-500">
            Friendly Class 8 doubt-solving companion in English and తెలుగు.
          </p>
        </div>

        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EDE9FE] px-3 py-1.5 text-xs font-semibold text-[#4338CA]">
          <Sparkles className="h-3.5 w-3.5" />
          Bilingual UI Preview
        </span>
      </div>

      {/* Main Chat Container */}
      <div className="flex flex-1 flex-col overflow-hidden rounded-3xl border border-[#EDE9FE] bg-white shadow-xs">
        {/* Suggested Prompts */}
        <div className="flex flex-wrap gap-2 border-b border-[#EDE9FE] bg-[#F8F7FF]/70 px-4 py-3">
          {SAMPLE_AI_PROMPTS.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => sendMessage(p.label, p.reply)}
              className="rounded-full border border-[#EDE9FE] bg-white px-3 py-1.5 text-xs font-medium text-[#4338CA] transition-colors hover:bg-[#EDE9FE]"
            >
              {p.label}
            </button>
          ))}
        </div>

        {/* Messages */}
        <div className="flex-1 space-y-4 overflow-y-auto p-4 sm:p-6">
          {messages.map((msg) => {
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
          })}
        </div>

        {/* Input Bar */}
        <form
          onSubmit={handleSubmit}
          className="flex items-center gap-3 border-t border-[#EDE9FE] bg-white p-3 sm:p-4"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={
              language === 'te'
                ? 'మీ సందేహాన్ని తెలుగు లేదా ఇంగ్లీషులో అడగండి...'
                : 'Ask a Class 8 question in English or తెలుగు...'
            }
            className="flex-1 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-4 py-2.5 text-sm text-[#172033] placeholder:text-slate-400 focus:border-[#4338CA] focus:bg-white focus:outline-none"
          />
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-[#4338CA] px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-[#3730A3]"
          >
            <Send className="h-4 w-4" />
            <span className="hidden sm:inline">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}

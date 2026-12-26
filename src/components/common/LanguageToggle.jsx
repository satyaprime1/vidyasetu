import React from 'react';
import { Languages } from 'lucide-react';

export default function LanguageToggle({
  value,
  onChange,
  enLabel = 'English',
  teLabel = 'తెలుగు',
  ariaLabel = 'Language selector',
}) {
  return (
    <div
      className="flex items-center gap-1 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] p-1"
      role="group"
      aria-label={ariaLabel}
    >
      <Languages className="ml-1.5 hidden h-3.5 w-3.5 text-[#4338CA] sm:block" />
      <button
        type="button"
        onClick={() => onChange('en')}
        aria-pressed={value === 'en'}
        className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-colors ${
          value === 'en'
            ? 'bg-[#4338CA] text-white shadow-2xs'
            : 'text-slate-600 hover:text-[#172033]'
        }`}
      >
        {enLabel}
      </button>
      <button
        type="button"
        onClick={() => onChange('te')}
        aria-pressed={value === 'te'}
        className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition-colors ${
          value === 'te'
            ? 'bg-[#4338CA] text-white shadow-2xs'
            : 'text-slate-600 hover:text-[#172033]'
        }`}
      >
        {teLabel}
      </button>
    </div>
  );
}

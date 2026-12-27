import React from 'react';

export default function LessonIllustration({ subject }) {
  if (subject === 'Mathematics') {
    return (
      <div className="flex items-center justify-center rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5">
        <svg viewBox="0 0 320 120" className="h-28 w-full max-w-xs" fill="none" aria-hidden="true">
          {/* Balance scale representing algebraic equation */}
          <line x1="160" y1="20" x2="160" y2="100" stroke="#4338CA" strokeWidth="4" strokeLinecap="round" />
          <line x1="120" y1="100" x2="200" y2="100" stroke="#4338CA" strokeWidth="4" strokeLinecap="round" />
          <line x1="65" y1="36" x2="255" y2="36" stroke="#8B5CF6" strokeWidth="4" strokeLinecap="round" />
          <circle cx="160" cy="36" r="6" fill="#4338CA" />
          {/* Left pan */}
          <rect x="35" y="54" width="76" height="30" rx="8" fill="#FFFFFF" stroke="#4338CA" strokeWidth="2" />
          <text x="73" y="74" textAnchor="middle" fill="#4338CA" fontSize="13" fontWeight="700">2x + 5</text>
          {/* Right pan */}
          <rect x="209" y="54" width="76" height="30" rx="8" fill="#FFFFFF" stroke="#16A34A" strokeWidth="2" />
          <text x="247" y="74" textAnchor="middle" fill="#16A34A" fontSize="13" fontWeight="700">15</text>
          <text x="160" y="24" textAnchor="middle" fill="#172033" fontSize="11" fontWeight="700">LHS = RHS</text>
        </svg>
      </div>
    );
  }

  if (subject === 'Science') {
    return (
      <div className="flex items-center justify-center rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5">
        <svg viewBox="0 0 320 120" className="h-28 w-full max-w-xs" fill="none" aria-hidden="true">
          {/* Force arrow pushing block */}
          <line x1="35" y1="65" x2="115" y2="65" stroke="#4338CA" strokeWidth="4" strokeLinecap="round" />
          <polygon points="115,57 132,65 115,73" fill="#4338CA" />
          <text x="75" y="52" textAnchor="middle" fill="#4338CA" fontSize="11" fontWeight="700">Force (F)</text>
          <rect x="136" y="40" width="72" height="50" rx="10" fill="#FFFFFF" stroke="#8B5CF6" strokeWidth="2.5" />
          <text x="172" y="69" textAnchor="middle" fill="#172033" fontSize="12" fontWeight="700">Area (A)</text>
          <line x1="25" y1="92" x2="295" y2="92" stroke="#CBD5E1" strokeWidth="3" strokeLinecap="round" />
          <text x="255" y="68" textAnchor="middle" fill="#16A34A" fontSize="12" fontWeight="700">P = F / A</text>
        </svg>
      </div>
    );
  }

  if (subject === 'English') {
    return (
      <div className="flex items-center justify-center rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5">
        <svg viewBox="0 0 320 120" className="h-28 w-full max-w-xs" fill="none" aria-hidden="true">
          <rect x="20" y="25" width="115" height="32" rx="8" fill="#4338CA" />
          <text x="77" y="45" textAnchor="middle" fill="#FFFFFF" fontSize="11" fontWeight="700">Subject + Verb</text>
          <path d="M142 41H174" stroke="#8B5CF6" strokeWidth="3" strokeLinecap="round" />
          <polygon points="172,35 184,41 172,47" fill="#8B5CF6" />
          <rect x="188" y="25" width="112" height="32" rx="8" fill="#FFFFFF" stroke="#16A34A" strokeWidth="2" />
          <text x="244" y="45" textAnchor="middle" fill="#16A34A" fontSize="11" fontWeight="700">Object + V3</text>
          <text x="160" y="90" textAnchor="middle" fill="#172033" fontSize="11" fontWeight="600">Active → Passive Voice</text>
        </svg>
      </div>
    );
  }

  return (
    <div className="flex items-center justify-center rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-5">
      <svg viewBox="0 0 320 120" className="h-28 w-full max-w-xs" fill="none" aria-hidden="true">
        <rect x="45" y="24" width="230" height="72" rx="12" fill="#FFFFFF" stroke="#4338CA" strokeWidth="2" />
        <circle cx="90" cy="60" r="18" fill="#EDE9FE" />
        <text x="90" y="64" textAnchor="middle" fill="#4338CA" fontSize="11" fontWeight="700">★</text>
        <rect x="122" y="44" width="128" height="10" rx="5" fill="#4338CA" />
        <rect x="122" y="62" width="96" height="8" rx="4" fill="#8B5CF6" fillOpacity="0.5" />
      </svg>
    </div>
  );
}

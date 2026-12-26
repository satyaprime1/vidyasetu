import React from 'react';

function getVariant(activePage) {
  if (activePage === 'dashboard') return 'dashboard';
  if (activePage === 'concept-lab') return 'concept-lab';
  if (activePage === 'ai-assistant') return 'ai-assistant';
  if (activePage === 'my-learning') return 'my-learning';
  return 'calm';
}

export default function AmbientBackground({ activePage }) {
  const variant = getVariant(activePage);
  const showMarginSTEM = variant !== 'calm';

  const blobOpacity =
    variant === 'concept-lab'
      ? 'opacity-[0.34] dark:opacity-[0.38]'
      : variant === 'dashboard'
      ? 'opacity-[0.28] dark:opacity-[0.32]'
      : variant === 'ai-assistant'
      ? 'opacity-[0.24] dark:opacity-[0.28]'
      : 'opacity-[0.16] dark:opacity-[0.20]';

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden select-none"
    >
      {/* Rising primary ambient blob (left-center) */}
      <div
        className={`ambient-blob-a absolute top-0 left-[18%] h-[28rem] w-[28rem] rounded-full blur-2xl ${blobOpacity}`}
        style={{
          animationDelay: '-6s',
          background:
            'radial-gradient(circle, var(--color-primary) 0%, transparent 70%)',
        }}
      />

      {/* Rising secondary ambient blob (right) */}
      <div
        className={`ambient-blob-b absolute top-0 right-[4%] h-[30rem] w-[30rem] rounded-full blur-2xl ${blobOpacity}`}
        style={{
          animationDelay: '-14s',
          background:
            'radial-gradient(circle, var(--color-secondary) 0%, transparent 70%)',
        }}
      />

      {/* Rising mid-center accent blob */}
      <div
        className={`ambient-blob-a absolute top-0 left-[52%] h-72 w-72 rounded-full blur-2xl ${blobOpacity}`}
        style={{
          animationDuration: '25s',
          animationDelay: '-19s',
          background:
            'radial-gradient(circle, var(--color-secondary) 0%, transparent 72%)',
        }}
      />

      {/* Rising floating particles (Dashboard, Concept Lab & AI Assistant) */}
      {variant !== 'calm' && (
        <>
          <span
            className="ambient-particle absolute top-0 left-[26%] h-2.5 w-2.5 rounded-full bg-[#4338CA]/40 dark:bg-[#818CF8]/50"
            style={{ animationDuration: '12s', animationDelay: '-2s' }}
          />
          <span
            className="ambient-particle absolute top-0 left-[46%] h-3 w-3 rounded-full bg-[#8B5CF6]/40 dark:bg-[#A78BFA]/50"
            style={{ animationDuration: '15s', animationDelay: '-7s' }}
          />
          <span
            className="ambient-particle absolute top-0 left-[70%] h-2 w-2 rounded-full bg-[#4338CA]/40 dark:bg-[#818CF8]/50"
            style={{ animationDuration: '13s', animationDelay: '-10s' }}
          />
          <span
            className="ambient-particle absolute top-0 left-[86%] h-2.5 w-2.5 rounded-full bg-[#8B5CF6]/35 dark:bg-[#A78BFA]/45"
            style={{ animationDuration: '16s', animationDelay: '-4s' }}
          />
        </>
      )}

      {/* Subtle dropping Math, Physics, Chemistry & Biology formulas/icons in side margins */}
      {showMarginSTEM && (
        <div className="hidden md:block">
          {/* LEFT MARGIN GUTTER */}
          <span
            className="ambient-drop absolute top-0 left-[6.5%] font-mono text-xs font-bold tracking-tight text-[#4338CA]/22 dark:text-[#818CF8]/28"
            style={{ animationDuration: '20s', animationDelay: '-3s' }}
          >
            E = mc²
          </span>

          <span
            className="ambient-drop absolute top-0 left-[7.5%] font-mono text-xs font-bold text-[#8B5CF6]/22 dark:text-[#A78BFA]/28"
            style={{ animationDuration: '24s', animationDelay: '-11s' }}
          >
            H₂O
          </span>

          {/* Minimal Textbook SVG */}
          <svg
            viewBox="0 0 36 36"
            className="ambient-drop absolute top-0 left-[7%] h-7 w-7 text-[#4338CA]/20 dark:text-[#818CF8]/26"
            style={{ animationDuration: '26s', animationDelay: '-18s' }}
            fill="none"
          >
            <path
              d="M6 9C11 7 15 8 18 10C21 8 25 7 30 9V27C25 25 21 26 18 28C15 26 11 25 6 27V9Z"
              stroke="currentColor"
              strokeWidth="2"
              strokeLinejoin="round"
            />
            <line x1="18" y1="10" x2="18" y2="28" stroke="currentColor" strokeWidth="1.6" />
          </svg>

          {/* RIGHT MARGIN GUTTER */}
          <span
            className="ambient-drop absolute top-0 right-[1.8%] font-mono text-xs font-bold tracking-tight text-[#4338CA]/22 dark:text-[#818CF8]/28"
            style={{ animationDuration: '21s', animationDelay: '-5s' }}
          >
            v = u + at
          </span>

          <span
            className="ambient-drop absolute top-0 right-[2.5%] font-serif text-base font-bold text-[#8B5CF6]/22 dark:text-[#A78BFA]/28"
            style={{ animationDuration: '19s', animationDelay: '-13s' }}
          >
            π · ∑
          </span>

          {/* Minimal Atom / Biology-Chemistry SVG */}
          <svg
            viewBox="0 0 36 36"
            className="ambient-drop absolute top-0 right-[2%] h-7 w-7 text-[#8B5CF6]/20 dark:text-[#A78BFA]/26"
            style={{ animationDuration: '25s', animationDelay: '-9s' }}
            fill="none"
          >
            <circle cx="18" cy="18" r="2.5" fill="currentColor" />
            <ellipse
              cx="18"
              cy="18"
              rx="13"
              ry="5.5"
              transform="rotate(35 18 18)"
              stroke="currentColor"
              strokeWidth="1.6"
            />
            <ellipse
              cx="18"
              cy="18"
              rx="13"
              ry="5.5"
              transform="rotate(-35 18 18)"
              stroke="currentColor"
              strokeWidth="1.6"
            />
          </svg>

          {/* Minimal Math Triangle SVG */}
          <svg
            viewBox="0 0 32 32"
            className="ambient-drop absolute top-0 right-[2.2%] h-6 w-6 text-[#4338CA]/20 dark:text-[#818CF8]/26"
            style={{ animationDuration: '23s', animationDelay: '-16s' }}
            fill="none"
          >
            <polygon
              points="16,4 28,26 4,26"
              stroke="currentColor"
              strokeWidth="1.8"
              strokeLinejoin="round"
            />
          </svg>
        </div>
      )}
    </div>
  );
}

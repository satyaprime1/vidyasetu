import React from 'react';

function getVariant(activePage) {
  if (activePage === 'dashboard') return 'dashboard';
  if (activePage === 'concept-lab') return 'concept-lab';
  if (activePage === 'ai-assistant') return 'ai-assistant';
  return 'calm';
}

export default function AmbientBackground({ activePage }) {
  const variant = getVariant(activePage);

  const blobOpacity =
    variant === 'concept-lab'
      ? 'opacity-[0.28] dark:opacity-[0.32]'
      : variant === 'dashboard'
      ? 'opacity-[0.22] dark:opacity-[0.26]'
      : variant === 'ai-assistant'
      ? 'opacity-[0.20] dark:opacity-[0.25]'
      : 'opacity-[0.14] dark:opacity-[0.18]';

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 overflow-hidden select-none"
    >
      {/* Top-center primary ambient blob (visible to the right of Sidebar) */}
      <div
        className={`ambient-blob-a absolute -top-24 left-[18%] h-[28rem] w-[28rem] rounded-full blur-2xl transition-opacity duration-700 ${blobOpacity}`}
        style={{
          background:
            'radial-gradient(circle, var(--color-primary) 0%, transparent 70%)',
        }}
      />

      {/* Bottom-right secondary ambient blob */}
      <div
        className={`ambient-blob-b absolute right-[2%] -bottom-24 h-[30rem] w-[30rem] rounded-full blur-2xl transition-opacity duration-700 ${blobOpacity}`}
        style={{
          background:
            'radial-gradient(circle, var(--color-secondary) 0%, transparent 70%)',
        }}
      />

      {/* Mid-right soft accent glow */}
      <div
        className={`ambient-blob-a absolute top-[36%] right-[14%] h-72 w-72 rounded-full blur-2xl transition-opacity duration-700 ${blobOpacity}`}
        style={{
          animationDelay: '-8s',
          background:
            'radial-gradient(circle, var(--color-secondary) 0%, transparent 72%)',
        }}
      />

      {/* Floating particles on Dashboard, Concept Lab & AI Assistant */}
      {variant !== 'calm' && (
        <>
          <span
            className="ambient-particle absolute top-[18%] left-[34%] h-2.5 w-2.5 rounded-full bg-[#4338CA]/35 dark:bg-[#818CF8]/45"
            style={{ animationDuration: '12s' }}
          />
          <span
            className="ambient-particle absolute top-[66%] left-[58%] h-3 w-3 rounded-full bg-[#8B5CF6]/35 dark:bg-[#A78BFA]/45"
            style={{ animationDuration: '16s', animationDelay: '2s' }}
          />
          <span
            className="ambient-particle absolute top-[34%] right-[10%] h-2 w-2 rounded-full bg-[#4338CA]/35 dark:bg-[#818CF8]/45"
            style={{ animationDuration: '14s', animationDelay: '4s' }}
          />
          <span
            className="ambient-particle absolute bottom-[22%] left-[28%] h-2 w-2 rounded-full bg-[#8B5CF6]/30 dark:bg-[#A78BFA]/40"
            style={{ animationDuration: '18s', animationDelay: '1s' }}
          />
        </>
      )}

      {/* Subtle educational motifs on Dashboard & Concept Lab */}
      {variant === 'dashboard' && (
        <svg
          viewBox="0 0 120 120"
          className="ambient-blob-b absolute right-[5%] top-[14%] h-28 w-28 text-[#4338CA]/[0.12] dark:text-[#818CF8]/[0.16]"
          fill="none"
        >
          <path
            d="M20 30C35 24 50 26 60 34C70 26 85 24 100 30V88C85 82 70 84 60 92C50 84 35 82 20 88V30Z"
            stroke="currentColor"
            strokeWidth="2.5"
            strokeLinejoin="round"
          />
          <line x1="60" y1="34" x2="60" y2="92" stroke="currentColor" strokeWidth="2" />
        </svg>
      )}

      {variant === 'concept-lab' && (
        <div className="absolute inset-0 text-[#4338CA]/[0.13] dark:text-[#818CF8]/[0.18]">
          <span className="ambient-blob-a absolute top-[14%] right-[8%] font-serif text-6xl font-bold">
            π
          </span>
          <span className="ambient-blob-b absolute bottom-[16%] left-[24%] font-serif text-5xl font-bold">
            ∑
          </span>
          <svg
            viewBox="0 0 80 80"
            className="ambient-particle absolute top-[50%] right-[8%] h-16 w-16"
            fill="none"
          >
            <polygon
              points="40,10 70,66 10,66"
              stroke="currentColor"
              strokeWidth="2.5"
            />
          </svg>
        </div>
      )}
    </div>
  );
}

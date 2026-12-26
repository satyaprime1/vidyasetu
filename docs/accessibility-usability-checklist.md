# VidyaSetu – Accessibility & Usability Checklist

Use this checklist during Round 2 UI implementation and QA verification to ensure VidyaSetu works reliably on entry-level mobile devices in low-connectivity environments.

## 1. Mobile Viewport Sizing (`360px` – `1280px`)
- [ ] All views (Vault, Lesson Reader, Quiz Runner, AI Assistant, Insights) render without horizontal scrolling at `360px`, `768px`, and `1280px` widths.
- [ ] Interactive touch targets (quiz options, Sync Now button, language toggle, navigation tabs) are at least `44×44 px` with adequate spacing.

## 2. Telugu Font Rendering Checks
- [ ] Telugu lessons and quizzes use a Telugu-capable system/fallback font stack (`Noto Sans Telugu`, `Kohinoor Telugu`, `sans-serif`) bundled or locally available without blocking offline startup.
- [ ] Line height is at least `1.6` on Telugu body text so vowel signs, subscripts (`CO₂`, `H₂O`, `C₆H₁₂O₆`), and conjuncts never overlap or clip.
- [ ] Verify Telugu script renders without tofu boxes (`□`) on both Windows desktop and Android Chrome.

## 3. Color Contrast & Visual Clarity
- [ ] Body text and quiz options meet WCAG 2.1 AA contrast (`>= 4.5:1` for normal text, `>= 3:1` for large headings and UI borders).
- [ ] Never rely on color alone to communicate quiz results or network state—always pair colors with icons and text labels (`✓ Correct`, `✕ Incorrect`).

## 4. Keyboard Navigation
- [ ] All buttons, quiz options, filters, and AI input controls are reachable via `Tab` / `Shift+Tab` in logical reading order.
- [ ] Visible `:focus-visible` outlines appear on every interactive control.
- [ ] Pressing `Enter` or `Space` activates buttons and selects quiz options reliably.

## 5. ARIA & Screen-Reader Labels
- [ ] Set `lang="te"` on Telugu lesson/quiz containers and `lang="en"` on English containers.
- [ ] Use semantic landmarks (`<header>`, `<main>`, `<nav>`, `<section>`) and one `<h1>` per view.
- [ ] Add `aria-label` on icon-only controls and `aria-live="polite"` regions for quiz feedback and sync updates.

## 6. Visible Online / Offline / Syncing Badges & Notices
- [ ] A persistent status badge clearly shows `Online`, `Offline (Saved Mode)`, or `Syncing...` along with the pending queue count.
- [ ] When offline, the AI Assistant displays a friendly fallback notice pointing to cached Key Concepts and Summary.
- [ ] Sample lessons display the `contentNotice` clarifying they are illustrative hackathon samples, not official textbook material.

# VidyaSetu – Accessibility & Usability Checklist

Use this checklist during Round 2 UI implementation and QA verification to ensure VidyaSetu is usable on entry-level mobile devices in low-connectivity environments.

## 1. Mobile Responsiveness (360px+ Viewports)
- [ ] All pages (Vault, Lesson Reader, Quiz Runner, AI Assistant, Insights) render without horizontal scrolling at `360px`, `768px`, and `1280px` widths.
- [ ] Interactive touch targets (quiz options, Sync Now button, language toggle, navigation tabs) are at least `44×44 px` with clear spacing.
- [ ] Telugu text uses comfortable line height (`>= 1.6`) so vowel signs and conjuncts never overlap or clip.

## 2. Screen-Reader Labels & Semantic HTML
- [ ] Set `lang="te"` on Telugu lesson/quiz containers and `lang="en"` on English containers so screen readers switch pronunciation accurately.
- [ ] Use semantic landmarks (`<header>`, `<main>`, `<nav>`, `<section>`) and a single `<h1>` per view.
- [ ] Provide explicit `aria-label` attributes on icon-only controls (e.g., Sync button, Back button, Language switcher).
- [ ] Announce quiz feedback and sync completion messages via `aria-live="polite"` regions.

## 3. Color Contrast & Visual Clarity
- [ ] Body text and quiz options meet WCAG 2.1 AA contrast (`>= 4.5:1` for normal text, `>= 3:1` for large headings/UI borders).
- [ ] Never rely on color alone to indicate quiz correctness or connectivity state—always pair colors with icons and text labels (e.g., `✓ Correct`, `✕ Incorrect`, `Offline Mode`).

## 4. Keyboard Navigation
- [ ] All buttons, quiz radio/option cards, filters, and AI input controls are reachable via `Tab` / `Shift+Tab` in logical reading order.
- [ ] Visible focus outlines (`:focus-visible`) are preserved on every interactive element.
- [ ] Pressing `Enter` or `Space` activates buttons and selects quiz options reliably.

## 5. Offline / Online Status Indicators & Content Notices
- [ ] A persistent, plain-language status badge clearly shows `Online` vs. `Offline (Using Saved Lessons)` and pending sync count.
- [ ] When offline, AI Assistant displays a helpful fallback card pointing to cached Key Concepts and Summary.
- [ ] Each sample lesson displays the `contentNotice` clarifying it is illustrative sample content, not official textbook material.

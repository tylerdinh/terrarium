# 004 — Reduced motion drops movement, not feedback

- **Status**: DONE
- **Commit**: eccaab9
- **Severity**: MEDIUM
- **Category**: Accessibility
- **Estimated scope**: 1 file

## Problem

```css
/* viewer/src/styles.css:704 — current */
@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
```

This removes color and opacity feedback too. Reduced motion should mean fewer and gentler animations, not none.

## Target

```css
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-property: color, background-color, border-color, opacity, filter !important; }
  .follow, .live-bar, .toast, .empty-card, .inspector { animation: fade-in 160ms ease both !important; }
  .legend strong { animation: none !important; }
}
@keyframes fade-in { from { opacity: 0; } to { opacity: 1; } }
```

## Steps

1. Replace the existing reduced-motion block with the target, and add `@keyframes fade-in`.

## Boundaries

- The scene already checks reduced motion in JavaScript (`usePrefersReducedMotion`); leave that alone.

## Verification

- **Feel check**: in DevTools, emulate reduced motion. Pills fade in without scaling, buttons don't scale on press, and hover colors still change.

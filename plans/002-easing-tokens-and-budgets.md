# 002 — Add strong easing tokens and bring UI motion into budget, keeping the bounce

- **Status**: DONE
- **Commit**: eccaab9
- **Severity**: MEDIUM
- **Category**: Easing & duration, Cohesion & tokens
- **Estimated scope**: 1 file, ~30 lines

## Problem

The viewer has two spring tokens and no strong ease-out. UI entrances run 420–520 ms, over the 300 ms budget. The legend count scales to 1.35. Press and release are both slow springs. The owner asked for a bouncy UI, so the springs stay; the timings tighten.

```css
/* viewer/src/styles.css:1-3, 646-666 — current */
--spring: cubic-bezier(0.34, 1.56, 0.64, 1);
.legend strong { animation: count-bump 520ms var(--spring-soft); }   /* 35%: translateY(-4px) scale(1.35) */
.follow, .live-bar, .toast, .empty-card { animation: pop-in 520ms var(--spring-soft) both; }   /* from scale(0.86) */
.inspector { animation: rise-in 480ms var(--spring-soft) both; }
.play { transition: filter 160ms ease-out, transform 420ms var(--spring); }
.play:active { transform: scale(0.86, 0.8); transition-duration: 60ms; }
```

## Target

- New tokens in `:root`: `--ease-out: cubic-bezier(0.23, 1, 0.32, 1);` and `--ease-in-out: cubic-bezier(0.77, 0, 0.175, 1);`
- Pop-in: 280 ms `var(--spring-soft)`, starting from `scale(0.94)`.
- Inspector rise-in: 320 ms `var(--spring-soft)`, starting from `translateY(6px) scale(0.98)`.
- Count bump: 300 ms `var(--spring-soft)`, peaking at `translateY(-2px) scale(1.15)`.
- Press feedback: press is fast (`100ms var(--ease-out)`) and release springs back (`300ms var(--spring)`), so the timing is asymmetric. Play button pressed: `scale(0.92, 0.88)`. Other buttons pressed: `scale(0.96)`.
- Hover color and background changes use `ease`.

## Steps

1. Add the two tokens to `:root`.
2. Update `@keyframes pop-in`, `@keyframes rise-in` and `@keyframes count-bump`, and their animation durations, to the targets.
3. `.play`: `transition: filter 160ms ease, transform 300ms var(--spring);`. `.play:active`: `transform: scale(0.92, 0.88); transition: transform 100ms var(--ease-out);`.
4. For the shared button group and `.segment`, change transitions to `background 160ms ease, border-color 160ms ease, color 160ms ease, transform 300ms var(--spring)`. Their `:active` rules become `transform: scale(0.96); transition: transform 100ms var(--ease-out);`.
5. `.scrubber` thumb: `transition: transform 300ms var(--spring);`.

## Boundaries

- Do NOT remove the spring tokens; the bounce is a deliberate owner request.
- CSS only.

## Verification

- **Mechanical**: typecheck and build pass.
- **Feel check**: pressing Play squishes instantly and springs back with a small overshoot. Pills pop in within about a quarter second. At 10% speed in DevTools' Animations panel, nothing starts from below scale 0.94.
- **Done when**: no UI animation or transition exceeds 320 ms.

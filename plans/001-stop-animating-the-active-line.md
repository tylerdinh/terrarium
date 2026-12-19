# 001 — Stop animating the active transcript line

- **Status**: DONE
- **Commit**: eccaab9
- **Severity**: HIGH
- **Category**: Purpose & frequency
- **Estimated scope**: 1 file, 3 lines

## Problem

The line being spoken in the Activity panel replays a scale-in keyframe every time it changes. During playback that happens every ~2 seconds, and on every scrub tick. Keyframes restart from zero, so scrubbing makes the panel shimmer.

```css
/* viewer/src/styles.css:665 — current */
.line.saying {
  animation: pop-in 420ms var(--spring-soft) both;
}
```

## Target

Delete that rule. The existing transition on `.line` already eases the highlight in. Change its curve to the color-change easing:

```css
.line {
  transition: background 160ms ease, color 160ms ease;
}
```

## Steps

1. In `viewer/src/styles.css`, delete the `.line.saying { animation: … }` block.
2. In the `.line` rule, replace `transition: background 180ms ease-out, color 180ms ease-out;` with `transition: background 160ms ease, color 160ms ease;`.

## Boundaries

- Do NOT touch other rules or markup.

## Verification

- **Mechanical**: `npx tsc --noEmit` and `npx vite build` in `viewer/` succeed.
- **Feel check**: play a run and scrub quickly. The highlighted line changes without scaling or flicker.
- **Done when**: no `animation` applies to `.line`.

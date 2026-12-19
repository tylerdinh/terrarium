# 006 — Ease agent color changes when switching views

- **Status**: DONE
- **Commit**: eccaab9
- **Severity**: LOW (missed opportunity)
- **Category**: Missed opportunities
- **Estimated scope**: 2 files

## Problem

Switching Status ↔ Teams in the legend recolors every agent in a single frame (`viewer/src/scene/Agent.tsx` passes `color={tint}` straight to the materials). It's a jarring teleport, exactly where motion explains what changed.

## Target

A hook `useDampedColor(hex)` in `viewer/src/scene/useDampedColor.ts` returns a stable `THREE.Color`. Each frame it moves toward the target with `lerp(target, 1 - Math.exp(-dt * 10))`, about 300 ms to settle. Body, head and orb core materials use it. Under reduced motion it snaps.

## Steps

1. Create the hook, using `useFrame` and a `useRef(new Color(hex))`.
2. In `Agent.tsx`, use `const shown = useDampedColor(tint, bounce === 0)` for the `color`, `emissive` and `attenuationColor` props.

## Boundaries

- Don't change how colors are chosen, only how they arrive.

## Verification

- **Feel check**: toggling Teams fades each agent to its new color in about a third of a second. Night and day changes are unaffected.

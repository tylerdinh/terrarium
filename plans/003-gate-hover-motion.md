# 003 — Gate hover motion to devices that really hover

- **Status**: DONE
- **Commit**: eccaab9
- **Severity**: MEDIUM
- **Category**: Accessibility
- **Estimated scope**: 1 file

## Problem

Hover transforms (`.play:hover { transform: scale(1.06) }` and the shared `… :hover { transform: translateY(-1px) scale(1.04) }` at `viewer/src/styles.css:282, 683`) fire on tap on touch devices, where they stick.

## Target

Move the hover *transforms* into `@media (hover: hover) and (pointer: fine) { … }`. Color and background hover changes stay where they are.

## Steps

1. Remove `transform` from `.play:hover` and from the shared hover group.
2. Add `@media (hover: hover) and (pointer: fine) { .play:hover { transform: scale(1.06); } .chip:hover, .ghost:hover, .follow button:hover, .live-bar button:hover, .button:hover { transform: translateY(-1px) scale(1.04); } }`.

## Boundaries

- CSS only.

## Verification

- **Mechanical**: build passes.
- **Feel check**: in DevTools device mode (touch), tapping a button doesn't leave it lifted. On desktop, hover still lifts.

# 005 — Make the follow camera independent of frame rate

- **Status**: DONE
- **Commit**: eccaab9
- **Severity**: MEDIUM
- **Category**: Performance, Physicality
- **Estimated scope**: 1 file, 3 lines

## Problem

```ts
// viewer/src/scene/CameraRig.tsx:30 — current
delta.subVectors(target, controls.target).multiplyScalar(0.12);
```

A fixed fraction per frame makes the camera twice as fast at 120 Hz as at 60 Hz, and it stutters when frames drop.

## Target

Exponential damping on frame time: `const k = 1 - Math.exp(-dt * 7.5)`, where `dt` is `useFrame`'s second argument. At 60 fps this is about 0.12 per frame, so the feel is unchanged.

## Steps

1. Change `useFrame(() => {` to `useFrame((_, dt) => {`.
2. Replace `.multiplyScalar(0.12)` with `.multiplyScalar(1 - Math.exp(-dt * 7.5))`.

## Verification

- **Mechanical**: typecheck passes.
- **Feel check**: following an agent glides the same at 60 Hz and 120 Hz (use the Chrome DevTools frame-rate throttle).

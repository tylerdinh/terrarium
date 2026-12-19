# Animation plans

From an improve-animations audit of the viewer at commit eccaab9. Execute in order; none depend on each other except that 004 assumes the keyframes from 002.

| # | Plan | Severity | Status |
|---|---|---|---|
| 001 | [Stop animating the active transcript line](001-stop-animating-the-active-line.md) | HIGH | DONE |
| 002 | [Easing tokens and budgets, keeping the bounce](002-easing-tokens-and-budgets.md) | MEDIUM | DONE |
| 003 | [Gate hover motion](003-gate-hover-motion.md) | MEDIUM | DONE |
| 004 | [Gentler reduced motion](004-gentler-reduced-motion.md) | MEDIUM | DONE |
| 005 | [Frame-rate-independent follow camera](005-frame-rate-independent-camera.md) | MEDIUM | DONE |
| 006 | [Ease agent color changes](006-ease-agent-color-changes.md) | LOW | DONE |

## Notes from execution

- 006: orb cores in the network view switch color immediately (their color is computed per render, and a paused viewer doesn't re-render); bodies, heads and the rest of the agent ease.

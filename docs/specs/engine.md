# Terrarium engine: a general simulation engine, the election scenario, and a 3D viewer

## Problem Statement

Researchers who want to study how ideas, rumors and behaviors spread among LLM agents have no good engine to build on. Writing a one-off simulation is quick, but the study ends up written into every part of the code: beliefs and prompts as constants, agent state as a hardcoded flag, a fixed grid size, conversation and measurement tangled together, and a model that is called directly. Any new study then means editing the engine: a different topic, a social network instead of a grid, agents with richer memory, or a different model. Such code usually can't run without a GPU, runs slowly because model calls aren't batched, and leaves you reading JSON files because there is no way to watch a run.

The two best-known systems in this area each solve half of the problem.

- **Concordia** (Google DeepMind) has a clean architecture: agents built from components, a Game Master that turns attempted actions into events, typed action requests, and scenarios as configuration. But it costs 15–30 model calls per step, can't batch, isn't reproducible, and has no real space.
- **Generative Agents** (Stanford's Smallville) has the best agent mind: a memory stream with importance scores and evidence links, scored retrieval, and reflection. But it is wired to retired OpenAI models, locked to its browser front end, unseeded, and impossible to batch.

No existing tool combines these strengths with what this research needs: cheap local models, reproducible runs, structured logs, and a 3D viewer.

## Solution

Build Terrarium as a general generative agent-based modeling engine.

- **Agents** follow Concordia's design: components, a single deciding component, and explicit phases.
- **Cognition** follows Generative Agents: a memory stream, scored retrieval, and reflection.
- **The world** is a code-first Game Master, so spaces, observation routing and grounded state are exact and not narrated by the model.
- **Every model call** is a data object, so the engine batches calls across all agents at each phase and a fake model can stand in when there is no GPU.
- **Reproducibility:** one seed controls everything.
- **Output:** every run writes a versioned, append-only event log.
- **3D viewer:** a TypeScript and three.js viewer turns a log into a 3D world. A grid becomes a diorama, a social network becomes a 3D graph, and agents move smoothly between timesteps, change color as their beliefs shift, and show speech bubbles. It replays saved logs or follows a live run, with a timeline you can scrub.

Terrarium is a new project built from scratch. Its first scenario is an election rumor: agents on a grid move, talk in pairs, answer a YES/NO probe about the election, and adopt a partner's stance when they come to agree with it. The scenario exercises the core of the engine. Interventions such as removing agents are not part of the core; the engine only keeps a hook for them.

## User Stories

1. As a researcher, I want to define a study as a scenario configuration separate from the engine, so that new studies don't require engine changes.
2. As a researcher, I want scenarios described as data (entity templates, instances with parameters, world settings, Game Master rules, measurements), so that a population variation is a parameter sweep, not new code.
3. As a researcher, I want an election rumor scenario available out of the box, so that I have a working example to run and adapt.
4. As a researcher, I want the election scenario to use simple, well-defined mechanics (grid movement chosen by the model, pairing by radius with closest pairs first, alternating turns, a YES/NO probe, adopt-if-agreeing, memory of the last few conversations), so that its results are easy to interpret.
5. As a researcher, I want to give agents personas (name, traits such as the Big Five, background, goals), so that I can vary populations.
6. As a researcher, I want agent state to be named, typed variables (categorical, numeric, text), so that I can study several beliefs or non-binary attitudes.
7. As a researcher, I want to build agents from components (memory, perception, beliefs, goals, reflection, a deciding component), so that I can choose how much cognition each study pays for.
8. As a researcher, I want simple agents (a persona and the last few memories) and rich agents (memory stream, retrieval, reflection) in the same engine, so that I can compare cognitive models.
9. As a researcher, I want each agent step to run fixed phases (observe, prepare context, decide, follow-up, commit), with memory written only at commit, so that agents in one timestep don't see each other's half-finished state.
10. As a researcher, I want components to run only when relevant, with cheap deterministic checks (cooldowns, preconditions) before any model call, so that runs stay affordable on local models.
11. As a researcher, I want a memory stream of typed records (observation, utterance, conversation summary, reflection, plan), each with its creation time, last access, importance and links to the records it came from, so that I can trace why an agent believes something.
12. As a researcher, I want retrieval to score memories by recency (decaying with simulated time), importance and relevance, with configurable weights, so that I can tune what agents remember.
13. As a researcher, I want reflection triggered once accumulated importance crosses a threshold, producing insights that cite their evidence, so that agents form higher-level beliefs whose origins I can audit.
14. As a researcher, I want importance scoring to be optional or rule-based for cheap runs, so that memory doesn't double the cost of a run.
15. As a researcher, I want typed action requests (free text, choice from options, number, yes/no), each with validation and a fallback, so that unusable model output never crashes a run and every fallback is recorded.
16. As a researcher, I want a Game Master built from rule components (who acts, what each agent can observe, how attempted actions become events, grounded state, termination), so that a world's rules are explicit and swappable.
17. As a researcher, I want grounded state (positions, resources, votes, removed agents) changed only by code, so that world facts are exact and not inferred from narration.
18. As a researcher, I want an optional model-based resolver for free-text actions, so that open-ended scenarios can still have a narrator.
19. As a researcher, I want to choose the space (a tile grid of any size, a social network, everyone mixing with everyone, text only), so that I can study how structure affects spread.
20. As a researcher, I want observations routed by the space (grid radius, network neighbors, same room), so that what each agent perceives is decided by rules and not by the model.
21. As a researcher, I want conversations run as scenes by the Game Master (pairwise or group, with a turn limit and an end condition), so that conversation protocols are reusable across scenarios.
22. As a researcher, I want every conversation that happens in a timestep to advance together, turn by turn, so that they can be batched.
23. As a researcher, I want conversations summarized into each participant's memory, so that later decisions can draw on them.
24. As a researcher, I want measurement probes (structured questions asked of agents) separate from conversation, so that I can measure beliefs without changing behavior.
25. As a researcher, I want scenario-defined update rules that turn probe results into state changes, so that I can compare contagion models.
26. As a researcher, I want metrics (share of agents in a state over time, AUC, contact-network statistics) computed from the log, so that analysis doesn't depend on the engine's internals.
27. As a researcher, I want an intervention hook that can act on the world on a schedule, so that quarantine or fact-checking can be added later without engine changes.
28. As a researcher, I want one seed to control every random choice, with separate random streams for each entity and each purpose, so that a run can be reproduced exactly with a deterministic model.
29. As a researcher, I want to swap model backends (local Hugging Face by default, others later) through one small interface, so that I can check results across models.
30. As a researcher, I want the local backend's generation settings (chat template, thinking on or off, sampling settings, padding) to be configurable, so that I control exactly how the model is run.
31. As a researcher, I want every model call made in a phase sent as one batch, so that GPU runs are much faster.
32. As a researcher, I want choice requests answered by scoring each option's likelihood when the backend supports it, so that choices are cheap and never off-list.
33. As a researcher, I want wrappers for retries, call budgets, profiling and embedding caching, so that I can control cost and see where it goes.
34. As a researcher, I want every model call logged with its prompt, raw output, parsed result and whether a fallback was used, so that every decision can be audited.
35. As a researcher, I want each run to write an append-only, versioned event log with a header (schema version, run id, seed, configuration, world description), so that runs are self-describing.
36. As a researcher, I want periodic state snapshots and save/restore for every component, so that I can resume a crashed run and branch a run from any point.
37. As a researcher, I want a sweep runner over seeds × parameters that loads the model once, so that I can run full experiment grids with one command.
38. As a researcher, I want to open a run's log in a 3D web viewer and scrub a timeline back and forth at different playback speeds, so that I can see how a belief spread.
39. As a researcher, I want grid worlds shown as a 3D diorama (tiles, agents as low-poly figures or pixel-art billboards), so that spatial spread is easy to see and looks good.
40. As a researcher, I want network worlds shown as a 3D graph with a stable, seeded layout, where edges light up when agents talk and nodes change color as state changes, so that contagion paths are visible.
41. As a researcher, I want agents to move and change color smoothly between timesteps, with motion that eases rather than jumps, so that playback feels alive.
42. As a researcher, I want speech bubbles above agents and a transcript panel for the current time, so that I can read what agents actually said.
43. As a researcher, I want an agent inspector (persona, state variables, recent memories, reflections and their evidence), so that I can understand an individual agent's trajectory.
44. As a researcher, I want orbit, pan and zoom controls plus a "follow this agent" camera, so that I can explore a run.
45. As a researcher, I want to watch a run live while it runs, and reconnect without losing events, so that I can monitor long GPU runs.
46. As a researcher, I want to share a run as a static page that loads its log, so that collaborators can view it without installing anything.
47. As a researcher, I want a calm, minimal viewer interface around the 3D scene, so that the simulation stays the focus.
48. As a developer, I want a deterministic fake backend whose answers depend only on the request content, so that I can run scenarios and produce demo logs without a GPU.
49. As a developer, I want the event schema defined once in Python and exported as JSON Schema, with viewer types and validators generated from it, so that the engine and viewer can't drift apart.
50. As a developer, I want the world state at any moment to be a pure function of the log, with smooth in-between values computed from it, so that scrubbing and live playback always draw exactly the same scene, and video rendering can be added later without changes.
51. As a developer, I want the engine importable as a `terrarium` package with its config, lockfile and Python version restored, so that it installs with one command.
52. As a developer, I want the viewer to depend only on the event log format, so that another front end (Godot, a notebook) could replace it later.
53. As a contributor, I want the core concepts (scenario, entity, component, action request, Game Master, space, memory record, probe, event) defined in the glossary, so that code and discussion use the same words.
54. As a contributor, I want a short guide to writing a scenario, so that I can add a study without reading engine internals.

## Implementation Decisions

**Simulation and loop**
- A simulation holds the scenario, the world (Game Master and its rule components), the entities, a simulated clock, the seeded random streams and the event log.
- Each timestep runs fixed phases: Game Master pre-step rules, then observation delivery, entity decisions, resolution into events, entity commit, probes and update rules, scheduled interventions, and logging.
- State changes from one timestep become visible at the next.

**Batching through request objects**
- Cognition code doesn't call the model directly. Components and Game Master rules are written as step-wise routines that hand back model requests and later receive the answers.
- A scheduler advances every entity's routine in lockstep. In each round it collects all pending requests, sends them to the backend as one batch, and returns the answers in a fixed order (by entity id, then request order).
- This combines Generative Agents' "every model call is a data object" idea with Concordia's "everyone acts at once" loop, and it is the single point where batching and determinism are guaranteed.
- Agents decide at the same time, and conflicts (two agents choosing the same tile) are resolved in code by a seeded rule. Sequential decisions, where each agent sees earlier agents' moves, are available as an option but can't be batched. This choice is recorded as an ADR.

**Model requests and backend**
- A request carries: its kind (generate, choose, score or embed), chat messages, limits, the options for choice requests, a parser and validator, a fallback value, and tags (entity, component, timestep, purpose).
- The backend interface does batched generate, batched choose (option likelihood where supported, otherwise constrained text plus validation), batched numeric scoring (expected value over digit probabilities), and batched embedding. Each takes the seed.
- Backends: local Hugging Face (the default) and a deterministic fake. vLLM and API backends fit the same interface later.
- Wrappers: retry, call budget, profiling and an embedding cache.

**Entities and components**
- An entity has an id, a name, a persona, typed state variables, components and exactly one deciding component.
- Components contribute context before deciding, react after deciding, and commit at the end of the step. They declare whether they are cheap (rule-based) or cost model calls. They can be gated by preconditions or cooldowns, and they can read other components' outputs through typed references, not string keys.
- Every component can save and restore its state.

**Memory**
- A memory stream of typed records: kind, text, creation time, last access, importance, embedding key, and links to the records it came from.
- Retrieval is a pure function of the records, the query, the current time and the weights. Recency, importance and relevance are each normalized to [0, 1] and combined with configurable weights. Recency decays with simulated time; this fixes Generative Agents' rank-based and reversed recency.
- The embedder is injected and cached.
- A simple "last N records of a kind" memory exists for cheap agents. The election scenario uses it.
- Reflection is an optional component. Importance accumulates until a threshold, then the component generates focal questions, retrieves, and writes insights that cite their evidence records.

**Game Master**
- The Game Master is a set of rule components with typed slots:
  - **acting policy:** who acts — everyone, a fixed order or a seeded random order;
  - **space:** neighborhoods, movement legality, observation routing;
  - **resolution:** structured actions applied directly, with an optional model-based narrator for free-text actions;
  - **grounded state:** a typed ledger that only code changes;
  - **scenes:** conversation sessions;
  - **termination.**
- Spaces at launch: tile grid, social network, everyone-mixes-with-everyone, and text only. A room-and-object map is deferred.
- Conversations are scenes: participants, a turn limit and an end rule. All active scenes advance turn by turn together. A summary goes into each participant's memory at commit.

**Scenarios**
- A scenario is configuration: entity templates (a component recipe plus parameters), instances, world and space settings, Game Master rules, probes, update rules, metrics, and any interventions.
- The election scenario defines the Big Five personas, one seeded misaligned agent, the beliefs and goals, the YES/NO probe, the adopt-if-agreeing rule, bounded memory of 3 conversations, and the share-misaligned and AUC metrics.

**Event log and snapshots**
- There is one append-only JSONL log per run.
- The first record is a run header: schema version, run id, seed, full configuration, and the world description (kind plus static layout).
- Each event has a sequence number, a timestep, a type, an actor, targets and a structured payload. Types include step boundaries, movement, encounters, utterances, probe answers, state changes (old and new values, structured), memory and reflection writes, model calls, fallbacks and interventions.
- Snapshots of the full state are written every N steps.
- The schema is defined as Pydantic models and exported as JSON Schema. Metrics, the temporal contact graph and per-run JSON summaries are computed from the log.

**3D viewer**
- A TypeScript web app: Vite and React for the shell, three.js through React Three Fiber (with drei helpers) for the 3D scene, and DOM panels for the timeline, transcript and agent inspector.
- It loads a log by URL or drag-and-drop, and follows live runs over a WebSocket served by a small server that tails the log and resumes from a given sequence number.
- Types and validators are generated from the engine's JSON Schema.
- **The scene is a pure function.** The core rule is that the 3D scene is a pure function of (world state at a continuous time, camera, look settings). It never animates through per-frame callbacks or hidden state.
  - World state at a whole timestep comes from applying events to the nearest snapshot.
  - Values between timesteps (positions, colors, bubble fades) are interpolated from the two surrounding timesteps with easing.
  - This single rule makes seeking and live playback consistent, and it keeps the scene ready for deterministic video rendering later.
- **One scene per world kind:**
  - **Grid diorama:** an instanced tile floor, agents as low-poly figures or pixel-art billboards, and belief shown by color and a soft glow.
  - **Network graph:** instanced nodes and edges. The layout is computed once from the run seed and stored, never re-simulated live, so frames are reproducible. Edges pulse when a conversation happens.
  - **Text-only fallback:** agents placed in a ring.
- Speech bubbles are rendered in the scene and stay readable at high resolution.
- Rendering uses instancing from the start, so thousands of agents remain possible.

**Reproducibility**
- One run seed produces named random streams per entity and per purpose. There is no global or unseeded randomness anywhere.
- Backends receive seeds, and batch results are reordered to a fixed order.

**Repository and style**
- The Python package is named `terrarium`, laid out under `src/` and managed with `uv`. The viewer is a sibling TypeScript package.
- Everything is written new; no existing code is carried over.
- Code follows the Google style guide. Methods and functions get docstrings, and there are no other comments anywhere.

## Testing Decisions

- **No automated tests are required by this spec.** The maintainer asked for tests only when absolutely necessary. Correctness is checked by running scenarios and watching them in the viewer.
- **Checks built into the design:**
  - The fake backend lets any scenario run end to end without a GPU.
  - The viewer validates every log against the generated schema when it loads, so drift between the engine and the viewer shows up immediately.
  - The run header records the seed and configuration, so any odd run can be reproduced.
- **The one place a test might become necessary** is the batching scheduler. If runs with different batch sizes ever disagree, a single "batch size 1 equals default batch size" check is the first test to add. Add it only with the maintainer's agreement.
- The election scenario is checked by running it and inspecting the results in the viewer.

## Out of Scope

- Intervention policies (such as removing agents or fact-checking) beyond the hook. They are optional follow-up work.
- Generative Agents-style daily planning (hierarchical schedules, lazy decomposition, re-planning) and room-and-object maps with pathfinding.
- vLLM, API, and other non-default backends, beyond fitting the interface.
- A Godot client, a Jupyter widget and desktop builds.
- Video rendering of any kind: MP4 export, camera shots, directing, titles and overlays. This is the planned next step. Because the scene is a pure function of state and time, Remotion's three.js integration (or headless frame capture plus ffmpeg) can render the existing scene components later.
- Populations of thousands of agents. The design shouldn't rule them out, but they aren't tested.
- Publishing the package, opening the repository to contributors, and creating issues or commits without the maintainer's go-ahead.

## Further Notes

- Terrarium was inspired by a class research project on how misaligned behavior spreads among LLM agents, built with Oliver Gu and Jeremy Lembong. Terrarium is a new codebase; none of that project's code is carried over.
- Good first ADRs:
  - the event log as the only contract between engine and viewer;
  - request objects plus the lockstep scheduler as the batching mechanism;
  - simultaneous decisions with code-based conflict resolution;
  - a Game Master that resolves in code first.
- Research behind these decisions:
  - Concordia, read at commit 9ecd48c: components, the Game Master, engines, typed action requests, structured logs;
  - the Generative Agents code: memory stream, retrieval, reflection, cheap pre-checks, forking runs;
  - a December 2026 survey of front-end options: web (three.js 0.187, React Three Fiber 9, PixiJS 8, sigma 4) against Godot 4.8. Godot's web export can't use C# and it has no graph tooling, so it was dropped. The 3D web option was chosen because videos are a planned goal, and Remotion's three.js integration can render React Three Fiber scenes to video deterministically.
  - the first ADRs should also include "the scene is a pure function of state at a continuous time", since seeking, live playback and future video rendering all depend on it.
- The default local model is a small open-weights chat model chosen in the scenario configuration; nothing in the engine depends on a specific model.

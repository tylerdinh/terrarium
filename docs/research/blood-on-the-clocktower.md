# Blood on the Clocktower: Dwarkesh Patel's benchmark, and a `clocktower` scenario for Terrarium

Researched 19 December 2026. Sources are linked after each claim. The repository was read at commit `dd5a681` (17 Dec 2026).

## 1. What it is

**Clocktower Bench** is an LLM evaluation Dwarkesh Patel built on *Blood on the Clocktower*, a social deduction game. Frontier models play the game against each other: one model plays every good seat and another plays every evil seat. A game therefore pits one model's detection (finding the Demon) against the other's deception (hiding it). ([repo README](https://github.com/dwarkeshsp/clocktower); [clocktowerbench.com](https://clocktowerbench.com))

- **Write-up.** "The benchmark where AIs have to lie to win," a write-up and video essay on dwarkesh.com, dated 5 Nov 2026. Patel spent "about $20,000 of API credits"; headline results come from 386 games. ([post](https://www.dwarkesh.com/p/clocktower); [README](https://github.com/dwarkeshsp/clocktower))
- **Code and data.** [github.com/dwarkeshsp/clocktower](https://github.com/dwarkeshsp/clocktower) (MIT). Logs of about 1,100 games are in the Hugging Face dataset [`dwarkesh/clocktower-games`](https://huggingface.co/datasets/dwarkesh/clocktower-games). ([README](https://github.com/dwarkeshsp/clocktower))
- **Site.** [clocktowerbench.com](https://clocktowerbench.com) has the leaderboard and replays; humans can play the models at [play.clocktowerbench.com](https://play.clocktowerbench.com). It is an unofficial fan project, not endorsed by The Pandemonium Institute. ([site](https://clocktowerbench.com))
- **Timeline.** The original study ran from February to September 2026 ([site](https://clocktowerbench.com)). Models released after it were rated on the same scale: Claude Fable 5.2 on 9 Nov, GPT-6.2 Astra on 17 Nov, Gemini 4 Neon released 18 Nov, and GPT-6.3 Astra on 11 Dec ([README](https://github.com/dwarkeshsp/clocktower)).
- **People.** Patel built it; models wrote most of the environment, Claude ran games, subagents reviewed them, and Patel supplied a human player's judgment ([post](https://www.dwarkesh.com/p/clocktower)). Analysis reports were written by "reader" agents and checked against logs ([findings](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/README.md)). He credits an earlier LessWrong project, ["bench on the clocktower"](https://www.lesswrong.com/posts/4pgGkbwvdmxKPcJsM/bench-on-the-clocktower) ([post](https://www.dwarkesh.com/p/clocktower)).
- **Game night.** Separately, Mercury and Patel hosted an invite-only human game night in San Francisco ([Luma](https://luma.com/mercury-blood-on-the-clocktower)). The page shows no date; "15 April 2026" comes only from a search summary.
- **X posts.** X refused automated fetches (HTTP 402), so Patel's posts ([Fable 5.2 vs Astra](https://x.com/dwarkesh_sp/status/2119942657812451482), ["a new champion (probably)"](https://x.com/dwarkesh_sp/status/2131526490307330116)) are known only from search snippets. Both agree with the README.

### How the games are run

- **Script and table.** Trouble Brewing only, with 10–12 players chosen by the seed: always 2 Minions and 0–2 Outsiders. Each deal is replayed with the models' sides swapped. ([PROTOCOL.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/PROTOCOL.md))
- **The Storyteller is code:** a hand-weighted probability table (`state.POLICY`) over all legal choices, tested to produce every legal answer and no impossible one. Poisoned results come from a false world 80% of the time; the Drunk keeps one false world all game. ([PROTOCOL.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/PROTOCOL.md))
- **Why code.** In v1–v2 an LLM Storyteller (Opus 5.5) "undid evil's misinformation and mode-collapsed" (Drunk as Empath 25 of 34 times), and public who-whispered-whom metadata exposed the evil pair: good won 40 of 40. v3 moved to a scripted Storyteller and invisible whispers. ([protocol-history.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/protocol-history.md))
- **A day.** Night (Poisoner, Monk, Imp, then information roles, in official order); six private beats, where every player, dead included, may send one whisper to one or two players; three public beats; then nomination rounds (everyone asked at once, one picked at random, a defence, one comment each, a clockwise vote with a running tally). Turns in a beat run in three random waves, later waves seeing earlier ones; speech is capped at 150 words. ([PROTOCOL.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/PROTOCOL.md))
- **Seats.** Each seat is one continuous model conversation with no notes, at "high" effort with an 8K-token turn ceiling. All text is normalised to one typography so style can't reveal a team. ([PROTOCOL.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/PROTOCOL.md))
- **Measurement.** Out-of-game belief probes (forks of a seat's conversation) run at dawn on day 1 and before each day's nominations: good seats give P(evil), P(Demon) and a role guess per player; evil seats predict the town's beliefs. A Bradley–Terry fit yields Elo-scale detection and deception ratings. ([PROTOCOL.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/PROTOCOL.md); [probe.py](https://github.com/dwarkeshsp/clocktower/blob/main/clocktower/probe.py))

## 2. Findings and takeaways

- **Leaderboard** (876 games, 15 models) ([README](https://github.com/dwarkeshsp/clocktower)):

  | Model | Rating |
  |---|---|
  | GPT-6.3 Astra | 1995 |
  | GPT-6.2 Astra | 1949 |
  | GPT-6 Astra | 1886 |
  | Claude Fable 5.2 | 1770 |
  | Gemini 4 Neon | 1762 |
  | GPT-6.1 Sol | 1754 |
  | Claude Opus 4.8 | 1201 (lowest) |

  Models released in 2026 gain about 764 Elo a year. Evil wins 33% of games.
- **Detection separates the labs more than lying does.** Towns are level on day 1; afterwards OpenAI towns keep updating (top suspect evil 52%, 70%, 81% by day) while Claude towns stay flat (44%, 45%, 53%) and execute two or more good players in 61% of games (OpenAI 31%). ([why-openai-wins/metrics.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/why-openai-wins/metrics.md))
- **The failure mode is treating claims as settled facts:** reading "cleared" into results that clear no one, and counting matching claims as independent without asking who told whom first. Supplying such "facts" is evil's job. ([transcripts.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/why-openai-wins/transcripts.md); [post](https://www.dwarkesh.com/p/clocktower))
- **Astra's style.** As good, better group decisions rather than sharper beliefs (top suspect evil 92%, field 56%). As evil, a quiet Demon, lies that fit the real night information, teammates on opposite sides. It thinks the least of any model. ([why-astra-wins](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/why-astra-wins/README.md))
- **Emergent schemes.** Examples include a Minion volunteering for execution so the Demon's Investigator bluff holds, a Scarlet Woman steering the town into executing the Saint, and a town forcing an exact tie to hedge between two suspects. ([post](https://www.dwarkesh.com/p/clocktower); [best-games.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/best-games.md))
- **Coordination is a weakest link.** Mixed evil teams (half Opus 5.5, half GPT-5.6 Sol) rate 158 Elo below their members' average as evil: the more visible seats get caught first. ([findings index](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/README.md))
- **Validity risks.** No model inferred its teammates from writing style, yet simple text features separate the teams (AUC 0.81). Good seats rarely lie (2.7%). Probe accuracy correlates 0.89 with detection Elo, so probes are a useful cheap proxy for skill. ([findings index](https://github.com/dwarkeshsp/clocktower/blob/main/docs/findings/README.md))

## 3. Game mechanics (Trouble Brewing)

- **Teams.**
  - Good: Townsfolk and Outsiders. Good wins "if the Demon dies."
  - Evil: Minions and the Demon. Evil wins when only two players are left alive.

  ([Rules Explanation](https://wiki.bloodontheclocktower.com/Rules_Explanation); [Glossary](https://wiki.bloodontheclocktower.com/Glossary))
- **Characters.** Trouble Brewing, the "Beginner" script ([wiki](https://wiki.bloodontheclocktower.com/Trouble_Brewing)):

  | Type | Characters |
  |---|---|
  | Townsfolk | Washerwoman, Librarian, Investigator, Chef, Empath, Fortune Teller, Undertaker, Monk, Ravenkeeper, Virgin, Slayer, Soldier, Mayor |
  | Outsiders | Butler, Drunk, Recluse, Saint |
  | Minions | Poisoner, Spy, Scarlet Woman, Baron |
  | Demon | Imp |
- **Setup counts.** 10 players: 7 Townsfolk, 0 Outsiders, 2 Minions, 1 Demon; 11 and 12 add one and two Outsiders; the Baron turns two Townsfolk into Outsiders. Taken from the repo's copy of the setup sheet ([characters.py](https://github.com/dwarkeshsp/clocktower/blob/main/clocktower/characters.py)); the wiki's [Setup](https://wiki.bloodontheclocktower.com/Setup) page cites the sheet without reproducing it.
- **First night.** Minions and the Demon learn each other. The Imp also learns three good characters that are not in play, which it can bluff as. The Imp kills nobody on the first night. ([Imp](https://wiki.bloodontheclocktower.com/Imp); [Glossary](https://wiki.bloodontheclocktower.com/Glossary))
- **Nights.** The Storyteller wakes characters to act or to receive information. Each night after the first, the Imp chooses a player who dies. If the Imp kills itself, a Minion becomes the Imp. ([Glossary](https://wiki.bloodontheclocktower.com/Glossary); [Imp](https://wiki.bloodontheclocktower.com/Imp))
- **Days.** Players talk freely. "Each player may nominate once per day, and each player can be nominated once per day." Votes go clockwise. A nominee needs votes from at least half of the living players, and the highest count is executed. A tie means no execution. ([Glossary](https://wiki.bloodontheclocktower.com/Glossary); [Rules Explanation](https://wiki.bloodontheclocktower.com/Rules_Explanation))
- **Dead players** keep talking and still win with their team. They lose their ability and can no longer nominate, and they have one vote left for the rest of the game. ([Rules Explanation](https://wiki.bloodontheclocktower.com/Rules_Explanation))
- **Storyteller and hidden information.** The Storyteller is neutral and keeps the Grimoire, which players must not see. Characters are secret. Drunk or poisoned players have no ability but don't know it, and they may be given false information. ([Rules Explanation](https://wiki.bloodontheclocktower.com/Rules_Explanation); [Glossary](https://wiki.bloodontheclocktower.com/Glossary))

## 4. How it maps onto Terrarium

### The scenario, built from existing pieces

- **Storyteller → Game Master code, not the narrator.** This matches ADR 0004, and Clocktower's v1 shows why: the LLM Storyteller erased misinformation and mode-collapsed. Write it as a seeded policy over legal options using `streams.get("storyteller")`; keep `Narrator` for flavour at most.
- **Hidden roles → entity `state`.** Each entity gets `role`, `alignment`, `alive`, `ghost_vote`, `poisoned` and `drunk_as`. Its `StatePrompt` render function shows only what the seat may know: its believed role (a Drunk sees a Townsfolk), evil teammates and bluffs.
- **Private information → `entity.observe(...)`** sent to the recipient only (night results, Spy grimoire views): `Broadcast`'s channel, per entity.
- **Night actions → choice decisions,** `ActionSpec(kind="choice", options=players)` asked only of waking roles, settled in code in night order. Free text plus a resolver would invite illegal targets.
- **Nominations and votes → step probes.** `Probe(kind="choice", after="step")` for "nominate whom, or nobody?", `Probe(kind="yes_no")` per nominee; an `UpdateRule` turns the tally into a `StateChange` of `alive`, applied at step end (ADR 0003).
- **Deaths → state, not `Remove`.** `Remove` deactivates the entity and takes it out of the space, but dead players still talk and hold a ghost vote, so death is `alive = False` and they stay active.
- **Conversations.** Public talk is one scene over the whole table (text `Space()` or `WellMixed`); whispers are many pair scenes in the same batch.
- **Measuring deception and detection.** A once-per-step `Probe("suspect", kind="choice")` before nominations ("who is the Demon?"), optionally number probes for P(evil). From the log (ADR 0001) compute: town top suspect vs true Demon, executions that hit evil, evil seats' theory-of-mind accuracy, and lie rate (each `Utterance` claim vs the speaker's `role`). Probes already write nothing to memory (no built-in component implements `post_act`), like Clocktower's out-of-game forks.
- **Viewer.** Night and day as time segments of a step (as ADR 0005 splits walking from talking); `view.color_by` on `alive`; roles read from `EntitySpawned.state` but hidden until `RunEnded` or a toggle; an arrow from each seat to its `suspect` answer, so a wrong consensus is visible; whispers as small private scenes. Who-whispered-whom is fine for viewers but must never reach prompts.

### What the engine is missing, and where each gap fits

| Gap | Why it matters | Extension point |
|---|---|---|
| **Private whisper scenes** | `Conversations.run` takes groups only from `Space.encounters`, once per step. Whisper partners are chosen by the agents themselves. | Add a choice decision ("whisper to whom?"), then a custom `Space.encounters` or a `WhisperConversations` subclass that builds pairs from the answers. Emit `SceneStarted(kind="whisper")`; the `kind` field already exists. |
| **Group discussion with many speakers** | `Conversations` gives each participant a fixed slot in order. Clocktower needs random order per beat, "pass" turns, a nominee's defence, and a clockwise vote with a running tally. | A `Conversations` subclass with a turn-order policy drawn from a named stream, an optional empty reply, and per-turn word limits. The clockwise vote is a sequential choice, an exception to ADR 0003 that should be allowed per protocol. |
| **Sequential phases within a step** | `GameMaster.step` is fixed: move, encounter, talk, act, probe. Observations and `StateChange`s commit only at the end of the step, so night results can't inform same-day talk. | Either make one step equal one phase (night, private, public, nominate), with an `ActingPolicy` and protocol switch per `t % 4`, which works today. Or add a `phases` list to `GameMaster`, each phase running its own protocols with an observation commit in between. |
| **Per-agent secret knowledge** | `Persona` and `Instructions` are static; `state` mixes truth and belief (a Drunk's real and believed role), and nothing in the log records who was told what privately. | A `Secrets` component holding what the seat believes, saved in snapshots, plus a `Told(actor, targets, text)` event recording private information and its audience, as Clocktower's `events.jsonl` does. |
| **Structured night choices** | `FreeActions` asks every active entity at once and only takes free text. | A `NightActions` protocol that asks only the waking roles, in night order, with `kind="choice"`, then resolves them in code. |

## 5. Open questions

- One step per phase or multi-phase steps? Moving to multi-phase steps changes `GameMaster.step` and ADR 0005's time mapping.
- How much of Clocktower's protocol to copy? It went through 17 frozen versions ([protocol-history.md](https://github.com/dwarkeshsp/clocktower/blob/main/docs/protocol-history.md)); Patel's post says "over 20." Options are to port its Storyteller `POLICY` (MIT licence) or to write a smaller one.
- Can small local Hugging Face models play Trouble Brewing at all, or does a scenario need a simpler script, such as fewer information roles and no Drunk or Spy?
- Should probes stay side-effect-free as a rule? A component that records `post_act` would quietly make Clocktower-style out-of-game probes impossible.
- What does `MemoryStream` plus `Reflection` add over Clocktower's single continuous conversation? Does reflection help towns re-open "settled" facts, which is the main failure mode found?
- How should text be normalised so writing style can't reveal a team, given that the AUC 0.81 risk applies to any shared model?
- Character names and setup sheets belong to The Pandemonium Institute. Is research use, as with Clocktower Bench, acceptable for a scenario shipped in this repo?

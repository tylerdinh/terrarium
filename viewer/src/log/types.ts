export type TerrariumLogRecord =
  | RunHeader
  | StepStarted
  | StepEnded
  | EntitySpawned
  | Placed
  | Moved
  | Encounter
  | PhaseStarted
  | SceneStarted
  | Utterance
  | SceneEnded
  | TurnPassed
  | ProbeAnswered
  | StateChanged
  | MemoryWritten
  | ActionResolved
  | InterventionApplied
  | EntityRemoved
  | Told
  | Announced
  | ToolCalled
  | MessageSent
  | GameEnded
  | SnapshotTaken
  | ModelCall
  | RunEnded;

export interface RunHeader {
  type: "run_header";
  schema_version: string;
  run_id: string;
  scenario: string;
  seed: number;
  steps: number;
  backend: string;
  config: {
    [k: string]: unknown;
  };
  world: WorldSpec;
  view: {
    [k: string]: unknown;
  };
  parent: {
    [k: string]: unknown;
  } | null;
  clock?: ClockSpec | null;
}
export interface WorldSpec {
  kind: "well_mixed" | "grid" | "network" | "text";
  layout: {
    [k: string]: unknown;
  };
}
export interface ClockSpec {
  start: string;
  step: string;
}
export interface StepStarted {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "step_started";
}
export interface StepEnded {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "step_ended";
}
export interface EntitySpawned {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "entity_spawned";
  entity: EntitySpec;
}
export interface EntitySpec {
  id: string;
  name: string;
  persona: {
    [k: string]: unknown;
  };
  state: {
    [k: string]: unknown;
  };
}
export interface Placed {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "placed";
  position: number[];
}
export interface Moved {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "moved";
  choice: string;
  origin: number[];
  position: number[];
  blocked: boolean;
}
export interface Encounter {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "encounter";
  distance: number;
}
export interface PhaseStarted {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "phase_started";
  name: string;
}
export interface SceneStarted {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "scene_started";
  scene_id: string;
  kind: string;
  visibility: "public" | "private";
}
export interface Utterance {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "utterance";
  scene_id: string;
  turn: number;
  text: string;
}
export interface SceneEnded {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "scene_ended";
  scene_id: string;
  turns: number;
}
export interface TurnPassed {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "turn_passed";
  scene_id: string;
  turn: number;
}
export interface ProbeAnswered {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "probe_answered";
  probe: string;
  answer: unknown;
  value: unknown;
  scene_id: string | null;
}
export interface StateChanged {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "state_changed";
  variable: string;
  old: unknown;
  new: unknown;
  cause: string;
}
export interface MemoryWritten {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "memory_written";
  memory_id: number;
  kind: string;
  text: string;
  importance: number;
  evidence: number[];
}
export interface ActionResolved {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "action_resolved";
  attempt: string;
  outcome: string;
  resolver: string;
}
export interface InterventionApplied {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "intervention";
  name: string;
  detail: string;
}
export interface EntityRemoved {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "entity_removed";
  reason: string;
}
export interface Told {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "told";
  text: string;
  source: string;
}
export interface Announced {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "announced";
  text: string;
}
export interface ToolCalled {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "tool_called";
  tool: string;
  arguments: {
    [k: string]: unknown;
  };
  result: string;
  ok: boolean;
  visibility: "public" | "private";
}
export interface MessageSent {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "message_sent";
  channel: string | null;
  sender: string;
  text: string;
  visibility: "public" | "private";
}
export interface GameEnded {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "game_ended";
  winner: string;
  reason: string;
}
export interface SnapshotTaken {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "snapshot";
  file: string;
}
export interface ModelCall {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "model_call";
  purpose: string;
  kind: "generate" | "choose" | "score" | "embed";
  messages: {
    [k: string]: string;
  }[];
  options: string[];
  raw: {
    [k: string]: unknown;
  };
  value: {
    [k: string]: unknown;
  };
  attempts: number;
  fallback: boolean;
  tokens_in?: number | null;
  tokens_out?: number | null;
  seconds?: number | null;
  backend?: string | null;
}
export interface RunEnded {
  seq: number;
  t: number;
  actor: string | null;
  targets: string[];
  type: "run_ended";
  steps_completed: number;
}

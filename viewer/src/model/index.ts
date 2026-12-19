import type { LogEvent, ParsedLog } from "../log/load";
import type { RunHeader } from "../log/types";

export type Vec3 = [number, number, number];

export interface EntityInfo {
  id: string;
  name: string;
  persona: Record<string, unknown>;
  index: number;
}

export interface LineInfo {
  sceneId: string;
  speaker: string;
  text: string;
  turn: number;
  bubble?: string;
}

export interface SceneInfo {
  id: string;
  t: number;
  participants: string[];
  lines: LineInfo[];
  kind: string;
  visibility: "public" | "private";
  phase: string | null;
  offset: number;
  attempt?: string;
  heading?: string;
  call?: string;
  failed?: boolean;
}

export interface NoticeInfo {
  name: string;
  detail: string;
  targets: string[];
}

export interface StepInfo {
  t: number;
  scenes: SceneInfo[];
  turns: number;
  notices: NoticeInfo[];
  phases: string[];
}

export interface ViewValue {
  label: string;
  color: string;
}

export interface ViewHints {
  name: string;
  colorBy: string | null;
  values: Record<string, ViewValue>;
  modes: ViewHints[];
  ghost: { variable: string; value: unknown } | null;
  arrows: { probe: string; label: string } | null;
}

export interface ToldInfo {
  t: number;
  text: string;
}

export interface ArrowView {
  from: string;
  to: string;
  strength: number;
}

export interface StateChangeInfo {
  t: number;
  variable: string;
  old: unknown;
  value: unknown;
  cause: string;
}

export interface ProbeInfo {
  t: number;
  probe: string;
  answer: unknown;
  value: unknown;
  partners: string[];
}

export interface MemoryInfo {
  t: number;
  id: number;
  kind: string;
  text: string;
  importance: number;
  evidence: number[];
}

export type StateMap = Map<string, Record<string, unknown>>;

export interface WorldInfo {
  kind: RunHeader["world"]["kind"];
  width: number;
  height: number;
  extent: number;
  edges: [string, string][];
}

export interface RunIndex {
  header: RunHeader;
  world: WorldInfo;
  entities: EntityInfo[];
  steps: StepInfo[];
  duration: number;
  before: Map<string, Vec3>[];
  after: Map<string, Vec3>[];
  view: ViewHints;
  initialState: StateMap;
  stateAfter: StateMap[];
  changes: Map<string, StateChangeInfo[]>;
  probes: Map<string, ProbeInfo[]>;
  memories: Map<string, MemoryInfo[]>;
  removedAt: Map<string, number>;
  told: Map<string, ToldInfo[]>;
  answers: Map<string, Map<string, string>>[];
  result: { winner: string; reason: string } | null;
  seconds: number[];
}

export const TILE = 1.5;
export const HOP_SETTLE = 1.8;
const NIGHT_WINDOW = 0.22;
const QUIET_STEP_SECONDS = 2.5;
const SECONDS_PER_LINE = 2.2;
export const MONO_DEFAULT = "#8FD3FF";
const MOVE_WINDOW = 0.3;

export interface AgentView {
  id: string;
  name: string;
  position: Vec3;
  home: Vec3;
  talking: number;
  speaking: number;
  hop: number;
  color: string | null;
  state: Record<string, unknown>;
  ghost: boolean;
}

export interface BubbleView {
  agentId: string;
  key: string;
  text: string;
  opacity: number;
  progress: number;
}

export interface LinkView {
  from: string;
  to: string;
  strength: number;
  private: boolean;
}

export interface SceneState {
  time: number;
  t: number;
  phase: number;
  talkPhase: number;
  agents: AgentView[];
  bubbles: BubbleView[];
  links: LinkView[];
  step: StepInfo | null;
  activeLines: LineInfo[];
  nightness: number;
  arrows: ArrowView[];
}

/**
 * Builds the lookup structures the scene needs from a parsed log.
 *
 * @param log The parsed log.
 * @returns Entities in spawn order and, for every step, its conversations.
 */
export function buildIndex(log: ParsedLog): RunIndex {
  const world = worldInfo(log.header);
  const entities: EntityInfo[] = [];
  const current = new Map<string, Vec3>();
  const before: Map<string, Vec3>[] = [];
  const after: Map<string, Vec3>[] = [];
  const state: StateMap = new Map();
  const initialState: StateMap = new Map();
  const stateAfter: StateMap[] = [];
  const changes = new Map<string, StateChangeInfo[]>();
  const probes = new Map<string, ProbeInfo[]>();
  const memories = new Map<string, MemoryInfo[]>();
  const removedAt = new Map<string, number>();
  const told = new Map<string, ToldInfo[]>();
  const answers: Map<string, Map<string, string>>[] = [];
  let result: { winner: string; reason: string } | null = null;
  let phase: string | null = null;
  let last: "scene" | "line" | "action" | null = null;
  let batch = 0;
  let batchPhase: string | null = null;
  const batchActors = new Set<string>();
  const startBatch = (step: StepInfo, kind: "scene" | "action", actor?: string | null) => {
    const again = kind === "action" && last === "action" && (phase !== batchPhase || (!!actor && batchActors.has(actor)));
    if (last === "line" || (kind === "scene" && last === "action") || (kind === "action" && last !== "action") || again) {
      batch = step.turns;
      batchActors.clear();
    }
    last = kind;
    batchPhase = phase;
    if (actor) batchActors.add(actor);
    return batch;
  };
  const addAction = (t: number, scene: Omit<SceneInfo, "t" | "phase" | "offset" | "lines">, speaker: string, text: string, bubble?: string) => {
    const step = stepAt(t);
    const offset = startBatch(step, "action", scene.participants[0]);
    step.scenes.push({ ...scene, t, phase, offset, lines: [{ sceneId: scene.id, speaker, text, turn: offset, bubble }] });
    step.turns = Math.max(step.turns, offset + 1);
  };
  const push = <T,>(map: Map<string, T[]>, key: string, item: T) => {
    const list = map.get(key) ?? [];
    list.push(item);
    map.set(key, list);
  };
  const steps: StepInfo[] = [];
  const scenes = new Map<string, SceneInfo>();
  const stepAt = (t: number): StepInfo => {
    while (steps.length <= t) steps.push({ t: steps.length, scenes: [], turns: 0, notices: [], phases: [] });
    return steps[t];
  };
  log.events.forEach((event: LogEvent) => {
    switch (event.type) {
      case "entity_spawned":
        entities.push({ id: event.entity.id, name: event.entity.name, persona: event.entity.persona, index: entities.length });
        state.set(event.entity.id, { ...event.entity.state });
        initialState.set(event.entity.id, { ...event.entity.state });
        break;
      case "state_changed":
        if (!event.actor) break;
        state.set(event.actor, { ...(state.get(event.actor) ?? {}), [event.variable]: event.new });
        push(changes, event.actor, { t: event.t, variable: event.variable, old: event.old, value: event.new, cause: event.cause });
        break;
      case "action_resolved": {
        if (!event.actor) break;
        addAction(
          event.t,
          { id: `action-${event.seq}`, participants: [event.actor], kind: "action", visibility: "public", attempt: event.attempt },
          event.actor,
          event.outcome,
        );
        break;
      }
      case "tool_called": {
        if (!event.actor) break;
        const args = Object.entries(event.arguments)
          .map(([key, value]) => `${key}=${JSON.stringify(value)}`)
          .join(", ");
        const call = `${event.tool}(${args})`;
        addAction(
          event.t,
          { id: `tool-${event.seq}`, participants: [event.actor], kind: "tool", visibility: event.visibility, call, failed: !event.ok },
          event.actor,
          event.result,
          call,
        );
        break;
      }
      case "message_sent": {
        const names = new Map(entities.map((entity) => [entity.id, entity.name]));
        const to = event.channel ?? event.targets.map((id) => names.get(id) ?? id).join(", ");
        addAction(
          event.t,
          {
            id: `message-${event.seq}`,
            participants: event.actor ? [event.actor] : [],
            kind: "message",
            visibility: event.visibility,
            heading: `${event.sender} to ${to}`,
          },
          event.actor ?? event.sender,
          event.text,
        );
        break;
      }
      case "intervention":
        stepAt(event.t).notices.push({ name: event.name, detail: event.detail, targets: event.targets });
        break;
      case "announced":
        stepAt(event.t).notices.push({ name: "announcement", detail: event.text, targets: event.targets });
        break;
      case "told":
        event.targets.forEach((target) => push(told, target, { t: event.t, text: event.text }));
        break;
      case "game_ended":
        result = { winner: event.winner, reason: event.reason };
        break;
      case "entity_removed":
        if (event.actor) removedAt.set(event.actor, event.t);
        break;
      case "memory_written":
        if (!event.actor) break;
        push(memories, event.actor, {
          t: event.t,
          id: event.memory_id,
          kind: event.kind,
          text: event.text,
          importance: event.importance,
          evidence: event.evidence,
        });
        break;
      case "probe_answered":
        if (!event.actor) break;
        push(probes, event.actor, { t: event.t, probe: event.probe, answer: event.answer, value: event.value, partners: event.targets });
        answers[event.t] ??= new Map();
        if (!answers[event.t].has(event.probe)) answers[event.t].set(event.probe, new Map());
        answers[event.t].get(event.probe)!.set(event.actor, String(event.answer));
        break;
      case "placed":
      case "moved":
        if (event.actor) current.set(event.actor, tileToWorld(world, event.position));
        break;
      case "step_started":
        stepAt(event.t);
        phase = null;
        last = null;
        batch = 0;
        before[event.t] = new Map(current);
        break;
      case "step_ended":
        after[event.t] = new Map(current);
        stateAfter[event.t] = new Map(state);
        break;
      case "phase_started":
        stepAt(event.t).phases.push(event.name);
        phase = event.name;
        break;
      case "scene_started": {
        const step = stepAt(event.t);
        const scene: SceneInfo = {
          id: event.scene_id,
          t: event.t,
          participants: event.targets,
          lines: [],
          kind: event.kind,
          visibility: event.visibility,
          phase,
          offset: startBatch(step, "scene"),
        };
        scenes.set(scene.id, scene);
        step.scenes.push(scene);
        break;
      }
      case "utterance": {
        const scene = scenes.get(event.scene_id);
        if (!scene || !event.actor) break;
        const turn = scene.offset + scene.lines.length;
        scene.lines.push({ sceneId: scene.id, speaker: event.actor, text: event.text, turn });
        const step = stepAt(event.t);
        step.turns = Math.max(step.turns, turn + 1);
        last = "line";
        break;
      }
      default:
        break;
    }
  });
  if (world.kind === "network") {
    const layout = networkLayout(log.header, entities.length);
    entities.forEach((entity) => current.set(entity.id, layout.get(entity.id) ?? [0, 0, 0]));
    world.extent = Math.max(...[...layout.values()].map((p) => Math.hypot(p[0], p[1], p[2])), 3) + 2;
  } else if (world.kind !== "grid") {
    const ring = ringLayout(entities.length);
    entities.forEach((entity) => current.set(entity.id, ring[entity.index]));
    world.extent = Math.max(...ring.map(([x, , z]) => Math.hypot(x, z)), 3) + 2;
  }
  steps.forEach((step) => {
    stateAfter[step.t] ??= new Map(state);
    before[step.t] ??= new Map(current);
    after[step.t] ??= new Map(current);
    if (world.kind !== "grid") {
      before[step.t] = new Map(current);
      after[step.t] = new Map(current);
    }
  });
  const index: RunIndex = {
    header: log.header,
    world,
    entities,
    steps,
    duration: Math.max(steps.length, 1),
    before,
    after,
    view: viewHints(log.header),
    initialState,
    stateAfter,
    changes,
    probes,
    memories,
    removedAt,
    told,
    answers,
    result,
    seconds: [],
  };
  index.seconds = steps.map((step) => stepSeconds(index, step.t));
  return index;
}

/**
 * Reads the scenario's display hints from the run header. Agents without a colored
 * state all share one color.
 *
 * @param header The run header.
 * @returns Which state variable colors agents, and the label and color of each value.
 */
export function viewHints(header: RunHeader): ViewHints {
  interface RawMode {
    name?: string;
    color_by?: string;
    values?: Record<string, ViewValue>;
  }
  const view = header.view as RawMode & {
    modes?: RawMode[];
    ghost?: { variable: string; value: unknown };
    arrows?: { probe: string; label?: string };
  };
  const ghost = view.ghost ?? null;
  const arrows = view.arrows ? { probe: view.arrows.probe, label: view.arrows.label ?? view.arrows.probe } : null;
  const mode = (raw: RawMode, fallback: string): ViewHints => ({
    name: raw.name ?? fallback,
    colorBy: raw.color_by ?? null,
    values: raw.values ?? {},
    modes: [],
    ghost,
    arrows,
  });
  const base = mode(view, "Status");
  base.modes = [base, ...(view.modes ?? []).map((raw, i) => mode(raw, `View ${i + 2}`))];
  return base;
}

/**
 * Returns every entity's state at the start of a step.
 *
 * @param index The run index.
 * @param t The step.
 * @returns State by entity id.
 */
export function stateBefore(index: RunIndex, t: number): StateMap {
  return t > 0 ? (index.stateAfter[t - 1] ?? index.initialState) : index.initialState;
}

/**
 * Mixes two hex colors.
 *
 * @param a The first color, as #rrggbb.
 * @param b The second color, as #rrggbb.
 * @param k How much of the second color, from 0 to 1.
 * @returns The mixed color as #rrggbb.
 */
export function mixColor(a: string, b: string, k: number): string {
  const channel = (hex: string, i: number) => parseInt(hex.slice(1 + i * 2, 3 + i * 2), 16);
  const parts = [0, 1, 2].map((i) => Math.round(channel(a, i) + (channel(b, i) - channel(a, i)) * k));
  return "#" + parts.map((part) => part.toString(16).padStart(2, "0")).join("");
}

/**
 * Returns the display color of a state value, or null when the scenario gives none.
 *
 * @param view The display hints.
 * @param value The state value.
 * @returns The color.
 */
export function colorOf(view: ViewHints, value: unknown): string | null {
  return typeof value === "string" ? (view.values[value]?.color ?? null) : null;
}

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/**
 * Reads an ISO 8601 duration such as PT1H30M or P1DT2H.
 *
 * @param text The duration.
 * @returns Its length in milliseconds, or null when it can't be read.
 */
export function parseDuration(text: string): number | null {
  const match = /^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+(?:\.\d+)?)S)?)?$/.exec(text);
  if (!match) return null;
  const [days, hours, minutes, seconds] = match.slice(1).map((part) => Number(part ?? 0));
  return (((days * 24 + hours) * 60 + minutes) * 60 + seconds) * 1000;
}

/**
 * Returns the simulated time at the start of a step, when the run has a clock. The
 * clock has no time zone, so its wall time is read and written as UTC.
 *
 * @param header The run header.
 * @param t The step.
 * @returns The time, such as "Tue 3 Mar, 14:00", or null without a clock.
 */
export function clockLabel(header: RunHeader, t: number): string | null {
  if (!header.clock) return null;
  const match = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})(?::(\d{2}))?/.exec(header.clock.start);
  const step = parseDuration(header.clock.step);
  if (!match || step === null) return null;
  const [year, month, day, hour, minute, second] = match.slice(1).map((part) => Number(part ?? 0));
  const time = new Date(Date.UTC(year, month - 1, day, hour, minute, second) + step * t);
  const clock = `${String(time.getUTCHours()).padStart(2, "0")}:${String(time.getUTCMinutes()).padStart(2, "0")}`;
  return `${WEEKDAYS[time.getUTCDay()]} ${time.getUTCDate()} ${MONTHS[time.getUTCMonth()]}, ${clock}`;
}

/**
 * Reads the world's kind and size from the run header.
 *
 * @param header The run header.
 * @returns The world's kind, grid size and how far it extends from the center.
 */
export function worldInfo(header: RunHeader): WorldInfo {
  const layout = header.world.layout as { width?: number; height?: number; edges?: [string, string][] };
  const width = layout.width ?? 0;
  const height = layout.height ?? 0;
  const extent = header.world.kind === "grid" ? (Math.max(width, height) * TILE) / 2 : 0;
  return { kind: header.world.kind, width, height, extent, edges: layout.edges ?? [] };
}

/**
 * Scales the engine's stored network layout to world units, centered on the origin.
 *
 * @param header The run header, whose layout holds positions in the unit ball.
 * @param count Number of nodes, which sets the scale.
 * @returns Node id to world position.
 */
export function networkLayout(header: RunHeader, count: number): Map<string, Vec3> {
  const positions = (header.world.layout as { positions?: Record<string, number[]> }).positions ?? {};
  const scale = Math.max(4, Math.sqrt(count) * 1.4);
  return new Map(
    Object.entries(positions).map(([id, [x, y, z]]) => [id, [x * scale, y * scale, z * scale] as Vec3]),
  );
}

/**
 * Converts a grid tile to the center of that tile in world coordinates.
 *
 * @param world The world's size.
 * @param tile The tile as [row, column].
 * @returns The tile center on the floor.
 */
export function tileToWorld(world: WorldInfo, tile: number[]): Vec3 {
  const [row, col] = tile;
  return [(col - (world.width - 1) / 2) * TILE, 0, (row - (world.height - 1) / 2) * TILE];
}

/**
 * Eases a 0-to-1 progress value in and out.
 *
 * @param x The linear progress.
 * @returns The eased progress.
 */
export function easeInOut(x: number): number {
  const k = Math.min(1, Math.max(0, x));
  return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
}

/**
 * Linearly interpolates between two points.
 *
 * @param a The start.
 * @param b The end.
 * @param k How far along, from 0 to 1.
 * @returns The point between.
 */
function lerp3(a: Vec3, b: Vec3, k: number): Vec3 {
  return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k];
}

/**
 * Returns a smooth 0-to-1 ramp between two edges.
 *
 * @param edge0 Where the ramp starts.
 * @param edge1 Where the ramp ends.
 * @param x The input.
 * @returns 0 before edge0, 1 after edge1, and an eased value between.
 */
export function smoothstep(edge0: number, edge1: number, x: number): number {
  const k = Math.min(1, Math.max(0, (x - edge0) / (edge1 - edge0)));
  return k * k * (3 - 2 * k);
}

/**
 * Returns the fixed home position of every entity on a ring.
 *
 * @param count Number of entities.
 * @returns One position per entity index.
 */
export function ringLayout(count: number): Vec3[] {
  const radius = Math.max(4.5, count * 0.95);
  return Array.from({ length: count }, (_, i) => {
    const angle = (i / Math.max(count, 1)) * Math.PI * 2 - Math.PI / 2;
    return [Math.cos(angle) * radius, 0, Math.sin(angle) * radius];
  });
}

/**
 * Computes everything the 3D scene shows at a moment. It is a pure function of the
 * index and the time, so playing, scrubbing and seeking always agree.
 *
 * Step t covers time [t, t + 1). In grid worlds the first part of the step is spent
 * walking from the old tile to the new one. The rest of the step is shared evenly by
 * conversation turns, so turn i of n is shown during the i-th of n equal slots.
 *
 * @param index The run index.
 * @param time Continuous time in steps, from 0 to the run's duration.
 * @returns The scene at that time.
 */
export function sceneAt(index: RunIndex, time: number): SceneState {
  const clamped = Math.min(Math.max(time, 0), index.duration - 1e-6);
  const t = Math.floor(clamped);
  const phase = clamped - t;
  const step = index.steps[t] ?? null;
  const seconds = index.seconds[t] ?? QUIET_STEP_SECONDS;
  const moveWindow = index.world.kind === "grid" ? Math.min(MOVE_WINDOW, 1 / seconds) : 0;
  const nightWindow = step?.phases.includes("night") ? Math.min(NIGHT_WINDOW, 2 / seconds) : 0;
  const walkProgress = moveWindow > 0 ? (phase - nightWindow) / moveWindow : -1;
  const walk = moveWindow > 0 ? easeInOut(walkProgress) : 1;
  const ready = nightWindow + moveWindow;
  const talkPhase = phase < ready ? -1 : (phase - ready) / (1 - ready);
  const nightness = nightWindow > 0 ? smoothstep(0, 0.04, phase) * (1 - smoothstep(nightWindow - 0.06, nightWindow + 0.03, phase)) : 0;
  const before = index.before[t] ?? new Map<string, Vec3>();
  const after = index.after[t] ?? before;
  const homes = new Map<string, Vec3>(
    index.entities.map((entity) => {
      const from = before.get(entity.id) ?? after.get(entity.id) ?? [0, 0, 0];
      const to = after.get(entity.id) ?? from;
      return [entity.id, lerp3(from, to, walk)];
    }),
  );
  const hops = new Map<string, number>(
    index.entities.map((entity) => {
      const from = before.get(entity.id);
      const to = after.get(entity.id);
      const moving = from && to && (from[0] !== to[0] || from[2] !== to[2]);
      return [entity.id, moving && walkProgress >= 0 && walkProgress < HOP_SETTLE ? walkProgress : -1];
    }),
  );
  const startState = stateBefore(index, t);
  const endState = index.stateAfter[t] ?? startState;
  const recolor = smoothstep(0.9, 1, phase);
  const envelope = talkPhase < 0 ? 0 : smoothstep(0, 0.12, talkPhase) * (1 - smoothstep(0.88, 1, talkPhase));
  const partnerCenter = new Map<string, { center: Vec3; weight: number }>();
  const bubbles: BubbleView[] = [];
  const links: LinkView[] = [];
  const activeLines: LineInfo[] = [];
  const speaking = new Map<string, number>();
  const byId = new Map(index.entities.map((entity) => [entity.id, entity]));

  for (const scene of step?.scenes ?? []) {
    const members = scene.participants.map((id) => byId.get(id)).filter((e): e is EntityInfo => !!e);
    if (members.length === 0) continue;
    const center: Vec3 = [0, 0, 0];
    members.forEach((member) => {
      const home = homes.get(member.id) ?? [0, 0, 0];
      center[0] += home[0] / members.length;
      center[2] += home[2] / members.length;
    });
    const turns = Math.max(step?.turns ?? 0, 1);
    const start = scene.offset / turns;
    const end = Math.max(scene.offset + scene.lines.length, scene.offset + 1) / turns;
    const together =
      talkPhase < 0 ? 0 : envelope * smoothstep(start - 0.04, start + 0.04, talkPhase) * (1 - smoothstep(end - 0.04, end + 0.04, talkPhase));
    if (together > 0.01 && members.length <= 3) members.forEach((member) => partnerCenter.set(member.id, { center, weight: together }));
    for (let i = 0; i < members.length && members.length <= 3; i++) {
      for (let j = i + 1; j < members.length; j++) {
        links.push({ from: members[i].id, to: members[j].id, strength: together, private: scene.visibility === "private" });
      }
    }
    if (talkPhase < 0) continue;
    const slot = Math.floor(talkPhase * turns);
    const line = scene.lines.find((candidate) => candidate.turn === slot);
    if (line) {
      const local = talkPhase * turns - slot;
      const opacity = smoothstep(0, 0.12, local) * (1 - smoothstep(0.88, 1, local));
      bubbles.push({ agentId: line.speaker, key: `${line.sceneId}-${line.turn}`, text: line.bubble ?? line.text, opacity, progress: local });
      speaking.set(line.speaker, opacity);
      activeLines.push(line);
    }
  }

  const present = index.entities.filter((entity) => {
    const removed = index.removedAt.get(entity.id);
    return removed === undefined || removed > t || (removed === t && phase < 0.9);
  });
  const agents: AgentView[] = present.map((entity) => {
    const home = homes.get(entity.id) ?? [0, 0, 0];
    const partner = partnerCenter.get(entity.id);
    const center = partner?.center;
    const pull = partner ? (index.world.kind === "grid" ? 0.2 : 0.35) * partner.weight : 0;
    const position: Vec3 = center
      ? [home[0] + (center[0] - home[0]) * pull, 0, home[2] + (center[2] - home[2]) * pull]
      : home;
    return {
      id: entity.id,
      name: entity.name,
      position,
      home,
      talking: partner ? partner.weight : 0,
      speaking: speaking.get(entity.id) ?? 0,
      hop: hops.get(entity.id) ?? -1,
      color: agentColor(index.view, startState.get(entity.id), endState.get(entity.id), recolor),
      state: (recolor < 0.5 ? startState.get(entity.id) : endState.get(entity.id)) ?? {},
      ghost: isGhost(index.view, (recolor < 0.5 ? startState.get(entity.id) : endState.get(entity.id)) ?? {}),
    };
  });

  const arrows: ArrowView[] = [];
  const suspects = index.view.arrows ? index.answers[t]?.get(index.view.arrows.probe) : undefined;
  if (suspects && talkPhase >= 0) {
    const ids = new Map(index.entities.map((entity) => [entity.name, entity.id]));
    const strength = smoothstep(0.7, 0.82, talkPhase);
    suspects.forEach((name, from) => {
      const to = ids.get(name);
      if (to && to !== from && strength > 0.01) arrows.push({ from, to, strength });
    });
  }

  return { time: clamped, t, phase, talkPhase, agents, bubbles, links, step, activeLines, nightness, arrows };
}

/**
 * Returns an agent's color while its state may be changing at the end of a step.
 *
 * @param view The display hints.
 * @param from The agent's state at the start of the step.
 * @param to The agent's state at the end of the step.
 * @param k How far the change has progressed, from 0 to 1.
 * @returns The color, or null when the scenario doesn't color agents.
 */
function agentColor(view: ViewHints, from: Record<string, unknown> | undefined, to: Record<string, unknown> | undefined, k: number): string | null {
  if (!view.colorBy) return null;
  const start = colorOf(view, from?.[view.colorBy]);
  const end = colorOf(view, to?.[view.colorBy]) ?? start;
  if (!start || !end) return start ?? end;
  return k <= 0 ? start : mixColor(start, end, k);
}

/**
 * Returns the steps worth marking on the timeline: a change of state, an announcement
 * or a removal. Ordinary conversations happen nearly every step, so they aren't marked.
 *
 * @param index The run index.
 * @returns Step numbers in order.
 */
export function eventSteps(index: RunIndex): number[] {
  const steps = new Set<number>();
  index.steps.forEach((step) => {
    if (step.notices.length > 0) steps.add(step.t);
  });
  index.changes.forEach((changes) => changes.forEach((change) => steps.add(change.t)));
  index.removedAt.forEach((t) => steps.add(t));
  return [...steps].sort((a, b) => a - b);
}

/**
 * Returns a darker version of a color that stays readable as text on frosted white.
 *
 * @param hex The color.
 * @returns The color mixed toward navy ink.
 */
export function readable(hex: string): string {
  return mixColor(hex, "#12314F", 0.45);
}

/**
 * Returns whether an agent should be drawn as a ghost, such as a dead player.
 *
 * @param view The display hints.
 * @param state The agent's state.
 * @returns True when the agent's state matches the scenario's ghost rule.
 */
function isGhost(view: ViewHints, state: Record<string, unknown>): boolean {
  return view.ghost !== null && state[view.ghost.variable] === view.ghost.value;
}

/**
 * Returns how long a step lasts at 1x playback: long enough to read every line spoken in
 * it, plus time for walking and for night, and never shorter than a quiet step.
 *
 * @param index The run index.
 * @param t The step.
 * @returns Seconds.
 */
export function stepSeconds(index: RunIndex, t: number): number {
  const step = index.steps[t];
  if (!step) return QUIET_STEP_SECONDS;
  const night = step.phases.includes("night") ? 2 : 0;
  const walk = index.world.kind === "grid" ? 1 : 0;
  return Math.max(QUIET_STEP_SECONDS, step.turns * SECONDS_PER_LINE + night + walk);
}

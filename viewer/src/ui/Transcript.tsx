import type { ReactNode } from "react";
import { clockLabel, MONO_DEFAULT, readable, type RunIndex, type SceneInfo, type SceneState } from "../model";

interface TranscriptProps {
  index: RunIndex;
  scene: SceneState;
  children?: ReactNode;
}

const NOTICE_LABELS: Record<string, string> = {
  broadcast: "Announcement",
  announcement: "Announcement",
  remove: "Removed",
};

/**
 * Capitalizes a phase name for display.
 *
 * @param name The phase name from the log.
 * @returns The display label.
 */
function phaseLabel(name: string): string {
  return name.charAt(0).toUpperCase() + name.slice(1);
}

/**
 * Lists the conversations, actions, tool calls and messages of the current step, grouped
 * by phase when the scenario has phases, highlighting the line being spoken and dimming
 * lines not yet said. Whispers, private tool calls, direct messages and private channels
 * are marked as private.
 *
 * @param props The run index, the current scene, and anything to show above the conversations.
 * @returns The transcript panel.
 */
export function Transcript({ index, scene, children }: TranscriptProps) {
  const names = new Map(index.entities.map((entity) => [entity.id, entity.name]));
  const colors = new Map(scene.agents.filter((agent) => agent.color).map((agent) => [agent.id, agent.color as string]));
  const conversations = scene.step?.scenes ?? [];
  const turns = Math.max(scene.step?.turns ?? 0, 1);
  const slot = scene.talkPhase < 0 ? -1 : Math.floor(scene.talkPhase * turns);
  const phases = scene.step?.phases ?? [];
  const groups: { phase: string | null; scenes: SceneInfo[] }[] = [];
  conversations.forEach((conversation) => {
    const current = groups[groups.length - 1];
    if (current && current.phase === conversation.phase) current.scenes.push(conversation);
    else groups.push({ phase: conversation.phase, scenes: [conversation] });
  });
  const active = conversations.find((conversation) => conversation.lines.some((line) => line.turn === slot));
  const now = scene.nightness > 0.5 ? "night" : (active?.phase ?? (phases.length > 0 && scene.talkPhase < 0 ? phases[0] : null));
  const result = index.result && scene.t === index.duration - 1 ? index.result : null;
  const time = clockLabel(index.header, scene.t);
  return (
    <aside className="panel transcript">
      {children}
      <header className="panel-header">
        <h2>Activity</h2>
        <span className="step-meta">
          {now && <span className="phase-now">{phaseLabel(now)}</span>}
          <span className="muted">Step {scene.t + 1}</span>
          {time && <span className="muted">{time}</span>}
        </span>
      </header>
      {(scene.step?.notices ?? []).map((notice, i) => (
        <section key={`notice-${i}`} className="notice">
          <h3>{NOTICE_LABELS[notice.name] ?? phaseLabel(notice.name)}</h3>
          <p>
            {notice.name === "remove" ? notice.targets.map((id) => names.get(id) ?? id).join(", ") || "No one" : notice.detail}
          </p>
        </section>
      ))}
      {result && (
        <section className="notice result">
          <h3>Game over</h3>
          <p>
            {phaseLabel(result.winner)} wins. {result.reason}
          </p>
        </section>
      )}
      {conversations.length === 0 && <p className="empty">Nothing happened this step.</p>}
      {groups.map((group, groupIndex) => (
        <div key={`${group.phase ?? "none"}-${groupIndex}`} className="phase-group">
          {group.phase && <h4 className="phase-title">{phaseLabel(group.phase)}</h4>}
          {group.scenes.map((conversation) => (
            <section
              key={conversation.id}
              className={`conversation ${conversation.kind} ${conversation.visibility}${conversation.failed ? " failed" : ""}`}
            >
              <h3>
                <span>{conversation.heading ?? conversation.participants.map((id) => names.get(id) ?? id).join(" and ")}</span>
                {conversation.visibility === "private" && <span className="private">Private</span>}
              </h3>
              {conversation.attempt && <p className="attempt">Tries: {conversation.attempt}</p>}
              {conversation.call && <p className="attempt call">{conversation.call}</p>}
              {conversation.lines.map((line) => {
                const state = line.turn < slot ? "said" : line.turn === slot ? "saying" : "unsaid";
                return (
                  <p key={line.turn} className={`line ${state}`}>
                    <span className="speaker" style={{ color: readable(colors.get(line.speaker) ?? MONO_DEFAULT) }}>
                      {names.get(line.speaker) ?? line.speaker}
                    </span>
                    {line.text}
                  </p>
                );
              })}
            </section>
          ))}
        </div>
      ))}
    </aside>
  );
}

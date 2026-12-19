import type { ReactNode } from "react";
import { MONO_DEFAULT, readable, type RunIndex, type SceneState } from "../model";

interface TranscriptProps {
  index: RunIndex;
  scene: SceneState;
  children?: ReactNode;
}

/**
 * Lists the conversations of the current step, highlighting the line being spoken
 * and dimming lines that have not been said yet.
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
  return (
    <aside className="panel transcript">
      {children}
      <header className="panel-header">
        <h2>Activity</h2>
        <span className="muted">Step {scene.t + 1}</span>
      </header>
      {(scene.step?.notices ?? []).map((notice, i) => (
        <section key={`notice-${i}`} className="notice">
          <h3>{notice.name === "broadcast" ? "Announcement" : notice.name === "remove" ? "Removed" : notice.name}</h3>
          <p>
            {notice.name === "remove" ? notice.targets.map((id) => names.get(id) ?? id).join(", ") || "No one" : notice.detail}
          </p>
        </section>
      ))}
      {conversations.length === 0 && <p className="empty">Nothing happened this step.</p>}
      {conversations.map((conversation) => (
        <section key={conversation.id} className="conversation">
          <h3>{conversation.participants.map((id) => names.get(id) ?? id).join(" and ")}</h3>
          {conversation.attempt && <p className="attempt">Tries: {conversation.attempt}</p>}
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
    </aside>
  );
}

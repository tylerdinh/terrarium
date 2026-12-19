import { useState } from "react";
import { colorOf, readable, type AgentView, type RunIndex } from "../model";

interface InspectorProps {
  index: RunIndex;
  agent: AgentView;
  time: number;
  onClose: () => void;
}

/**
 * Formats a state value for display, using the scenario's label when it has one.
 *
 * @param index The run index.
 * @param value The value.
 * @returns The text to show.
 */
function label(index: RunIndex, value: unknown): string {
  if (typeof value === "string") return index.view.values[value]?.label ?? value;
  return JSON.stringify(value);
}

/**
 * Darkens a state color for text, or leaves text in the default color.
 *
 * @param color The state color, if any.
 * @returns A readable color, or undefined.
 */
function tone(color: string | null): string | undefined {
  return color ? readable(color) : undefined;
}

/**
 * Shows one agent: persona, current state, and how its state changed up to the current time.
 *
 * @param props The run index, the selected agent, the current time, and the close handler.
 * @returns The inspector section.
 */
export function Inspector({ index, agent, time, onClose }: InspectorProps) {
  const entity = index.entities.find((candidate) => candidate.id === agent.id);
  const traits = (entity?.persona.traits ?? {}) as Record<string, string>;
  const names = new Map(index.entities.map((candidate) => [candidate.id, candidate.name]));
  const history = (index.changes.get(agent.id) ?? []).filter((change) => change.t + 0.95 <= time);
  const probes = (index.probes.get(agent.id) ?? []).filter((probe) => probe.t <= Math.floor(time));
  const told = (index.told.get(agent.id) ?? []).filter((item) => item.t <= Math.floor(time));
  const memories = (index.memories.get(agent.id) ?? []).filter((memory) => memory.t + 0.95 <= time).reverse();
  const [highlight, setHighlight] = useState<number | null>(null);
  const reveal = (id: number) => {
    setHighlight(id);
    document.getElementById(`memory-${agent.id}-${id}`)?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };
  return (
    <section className="inspector">
      <header className="panel-header">
        <h2>{agent.name}</h2>
        <button className="link" onClick={onClose}>
          Close
        </button>
      </header>
      <div className="inspector-body">
        {Object.entries(agent.state).map(([variable, value]) => (
          <div key={variable} className="field">
            <span className="muted">{variable}</span>
            <span style={{ color: tone(colorOf(index.view, value)) }}>{label(index, value)}</span>
          </div>
        ))}
        {Object.entries(traits).map(([trait, level]) => (
          <div key={trait} className="field">
            <span className="muted">{trait}</span>
            <span>{level}</span>
          </div>
        ))}
        {history.length > 0 && (
          <div className="history">
            <h3>Changes</h3>
            {history.map((change, i) => (
              <p key={i}>
                <span className="muted">Step {change.t + 1}</span> became{" "}
                <span style={{ color: tone(colorOf(index.view, change.value)) }}>{label(index, change.value)}</span>
              </p>
            ))}
          </div>
        )}
        {told.length > 0 && (
          <div className="history">
            <h3>Told privately</h3>
            {told.map((item, i) => (
              <p key={i}>
                <span className="muted">Step {item.t + 1}</span> {item.text}
              </p>
            ))}
          </div>
        )}
        {memories.length > 0 && (
          <div className="history">
            <h3>Memories</h3>
            {memories.map((memory) => (
              <div
                key={memory.id}
                id={`memory-${agent.id}-${memory.id}`}
                className={`memory ${memory.kind}${highlight === memory.id ? " highlighted" : ""}`}
              >
                <div className="memory-meta">
                  <span>{memory.kind === "reflection" ? "Reflection" : `Step ${memory.t + 1}`}</span>
                  <span>Importance {memory.importance.toFixed(1)}</span>
                </div>
                <p>{memory.text}</p>
                {memory.kind === "reflection" && memory.evidence.length > 0 && (
                  <div className="evidence">
                    Based on
                    {memory.evidence.map((id) => (
                      <button key={id} className="chip" onClick={() => reveal(id)}>
                        #{id + 1}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
        {probes.length > 0 && (
          <div className="history">
            <h3>Answers</h3>
            {probes.map((probe, i) => (
              <p key={i}>
                <span className="muted">Step {probe.t + 1}</span> {String(probe.answer)}
                {probe.partners.length > 0 && <span className="muted"> after talking with {probe.partners.map((id) => names.get(id) ?? id).join(", ")}</span>}
              </p>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}

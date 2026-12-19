import type { RunIndex, SceneState } from "../model";

interface LegendProps {
  index: RunIndex;
  scene: SceneState;
}

/**
 * Names each colored state value and how many agents hold it right now.
 *
 * @param props The run index and the current scene.
 * @returns The legend, or nothing when the scenario doesn't color agents.
 */
export function Legend({ index, scene }: LegendProps) {
  const { colorBy, values } = index.view;
  if (!colorBy) return null;
  return (
    <div className="legend">
      {Object.entries(values).map(([value, hint]) => {
        const count = scene.agents.filter((agent) => agent.state[colorBy] === value).length;
        return (
          <span key={value} style={{ borderBottomColor: hint.color }}>
            {hint.label} <strong key={count}>{count}</strong>
          </span>
        );
      })}
    </div>
  );
}

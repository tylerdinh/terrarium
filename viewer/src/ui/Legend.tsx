import type { RunIndex, SceneState } from "../model";

interface LegendProps {
  index: RunIndex;
  scene: SceneState;
  mode: number;
  onMode: (mode: number) => void;
  showArrows: boolean;
  onArrows: (show: boolean) => void;
}

/**
 * Names each colored state value and how many agents hold it right now, and offers the
 * scenario's other views (such as revealing teams) and its arrows (such as suspicions).
 *
 * @param props The run index, the current scene, the selected view, and the arrow toggle.
 * @returns The legend, or nothing when the scenario doesn't color agents.
 */
export function Legend({ index, scene, mode, onMode, showArrows, onArrows }: LegendProps) {
  const { colorBy, values, modes, arrows } = index.view;
  if (!colorBy) return null;
  return (
    <div className="legend-block">
      {(modes.length > 1 || arrows) && (
        <div className="legend-controls">
          {modes.length > 1 &&
            modes.map((option, i) => (
              <button key={option.name} className={`segment${i === mode ? " active" : ""}`} onClick={() => onMode(i)}>
                {option.name}
              </button>
            ))}
          {arrows && (
            <button className={`segment${showArrows ? " active" : ""}`} onClick={() => onArrows(!showArrows)}>
              {arrows.label}
            </button>
          )}
        </div>
      )}
      <div className="legend">
        {Object.entries(values).map(([value, hint]) => {
          const count = scene.agents.filter((agent) => String(agent.state[colorBy]) === value).length;
          return (
            <span key={value} style={{ borderBottomColor: hint.color }}>
              {hint.label} <strong key={count}>{count}</strong>
            </span>
          );
        })}
      </div>
    </div>
  );
}

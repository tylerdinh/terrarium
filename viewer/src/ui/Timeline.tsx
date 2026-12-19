import { SPEEDS, type Playback } from "./usePlayback";

interface TimelineProps {
  playback: Playback;
  duration: number;
  onScrub?: () => void;
}

/**
 * Shows play controls, a scrubbable timeline and the playback speed.
 *
 * @param props The playback clock, the run's length in steps, and a callback when the user scrubs.
 * @returns The timeline bar.
 */
export function Timeline({ playback, duration, onScrub }: TimelineProps) {
  const step = Math.min(Math.floor(playback.time), duration - 1);
  return (
    <div className="timeline">
      <button
        className="play"
        onClick={() => {
          if (playback.playing) onScrub?.();
          playback.toggle();
        }}
        aria-label={playback.playing ? "Pause" : "Play"}
      >
        {playback.playing ? (
          <svg viewBox="0 0 16 16" width="14" height="14">
            <rect x="3" y="2" width="3.5" height="12" rx="1" fill="currentColor" />
            <rect x="9.5" y="2" width="3.5" height="12" rx="1" fill="currentColor" />
          </svg>
        ) : (
          <svg viewBox="0 0 16 16" width="14" height="14">
            <path d="M4 2.5v11a.8.8 0 0 0 1.2.7l9-5.5a.8.8 0 0 0 0-1.4l-9-5.5A.8.8 0 0 0 4 2.5Z" fill="currentColor" />
          </svg>
        )}
      </button>
      <span className="step-label">
        Step {step + 1} <span className="muted">of {duration}</span>
      </span>
      <input
        className="scrubber"
        type="range"
        min={0}
        max={duration}
        step={0.001}
        value={playback.time}
        onChange={(event) => {
          onScrub?.();
          playback.setPlaying(false);
          playback.setTime(Number(event.target.value));
        }}
      />
      <select className="speed" value={playback.speed} onChange={(event) => playback.setSpeed(Number(event.target.value))}>
        {SPEEDS.map((speed) => (
          <option key={speed} value={speed}>
            {speed}×
          </option>
        ))}
      </select>
    </div>
  );
}

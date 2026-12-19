import { OrbitControls } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useLiveLog, type LiveStatus } from "./log/live";
import { fetchLog, LogError, parseLog, type ParsedLog } from "./log/load";
import { buildIndex, clockLabel, eventSteps, sceneAt, type RunIndex } from "./model";

const CLEAN = new URLSearchParams(window.location.search).has("clean");
import { CameraOffset } from "./scene/CameraOffset";
import { CameraRig } from "./scene/CameraRig";
import { World } from "./scene/World";
import { Inspector } from "./ui/Inspector";
import { Legend } from "./ui/Legend";
import { Timeline } from "./ui/Timeline";
import { Transcript } from "./ui/Transcript";
import { usePlayback } from "./ui/usePlayback";
import { usePrefersReducedMotion } from "./ui/usePrefersReducedMotion";

/**
 * Turns any thrown value into a message for the user.
 *
 * @param error What was thrown.
 * @returns A readable message.
 */
function describeError(error: unknown): string {
  if (error instanceof LogError) return error.message;
  if (error instanceof Error) return `Could not read the log: ${error.message}`;
  return "Could not read the log.";
}

/**
 * The viewer: loads a run log and replays it in 3D.
 *
 * @returns The application.
 */
export function App() {
  const [liveUrl] = useState(() => {
    const params = new URLSearchParams(window.location.search);
    const run = params.get("live");
    return run ? `${params.get("server") ?? "ws://127.0.0.1:8765"}/${run}` : null;
  });
  const [file, setLog] = useState<ParsedLog | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [dragging, setDragging] = useState(false);
  const live = useLiveLog(liveUrl);
  const log = liveUrl ? live.log : file;
  const index = useMemo(() => (log ? buildIndex(log) : null), [log]);

  useEffect(() => {
    const url = new URLSearchParams(window.location.search).get("log");
    if (!url) return;
    fetchLog(url).then(setLog, (reason) => setError(describeError(reason)));
  }, []);

  const openFile = useCallback(async (file: File) => {
    try {
      setLog(parseLog(await file.text()));
      setError(null);
    } catch (reason) {
      setError(describeError(reason));
    }
  }, []);

  return (
    <div
      className={`app${dragging ? " dragging" : ""}${index?.world.kind === "network" ? " night" : ""}`}
      onDragOver={(event) => {
        event.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(event) => {
        event.preventDefault();
        setDragging(false);
        const file = event.dataTransfer.files[0];
        if (file) void openFile(file);
      }}
    >
      {index ? (
        <Run key={index.header.run_id} index={index} live={liveUrl ? live.status : null} />
      ) : liveUrl ? (
        <div className="empty-state">
          <div className="empty-card">
            <p className="muted">Waiting for the run to start streaming.</p>
          </div>
        </div>
      ) : (
        <Empty onOpen={openFile} />
      )}
      {(error ?? live.error) && (
        <div className="toast" role="alert">
          {error ?? live.error}
          <button onClick={() => setError(null)} aria-label="Dismiss">
            ×
          </button>
        </div>
      )}
    </div>
  );
}

interface EmptyProps {
  onOpen: (file: File) => void;
}

/**
 * Shown before a log is loaded.
 *
 * @param props Called with the file the user picks.
 * @returns The empty state.
 */
function Empty({ onOpen }: EmptyProps) {
  return (
    <div className="empty-state">
      <div className="empty-card">
        <h1>Terrarium</h1>
        <p className="muted">Drop a run log here, or open one.</p>
        <label className="button">
          Open log
          <input
            type="file"
            accept=".jsonl,.json,.log"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) onOpen(file);
            }}
          />
        </label>
        <p className="hint">
          Create one with <code>terrarium run chatter</code>, then drop <code>runs/chatter-seed0/log.jsonl</code>.
        </p>
      </div>
    </div>
  );
}

interface RunProps {
  index: RunIndex;
  live: LiveStatus | null;
}

const PANEL_SHIFT = (360 + 12) / 2;

/**
 * Returns where the camera starts for a world: close around a table, further back over
 * a grid, and level with a network.
 *
 * @param index The run index.
 * @returns The camera position.
 */
function cameraStart(index: RunIndex): [number, number, number] {
  const radius = index.world.extent;
  if (index.world.kind === "network") return [0, radius * 0.5, radius * 2.1];
  if (index.world.kind === "grid") return [0, radius * 2.3, radius * 2.75];
  return [0, radius * 1.75, radius * 2.55];
}

const LIVE_LABELS: Record<LiveStatus, string> = {
  connecting: "Connecting",
  live: "Live",
  reconnecting: "Reconnecting",
  closed: "Disconnected",
};

/**
 * Shows one loaded run: the 3D world, the transcript and the timeline. For a live run it
 * follows the newest step until the user scrubs back, and can jump back to live.
 *
 * @param props The run index and, for live runs, the connection status.
 * @returns The run view.
 */
function Run({ index, live }: RunProps) {
  const [following, setFollowing] = useState(live !== null);
  const [modeIndex, setModeIndex] = useState(0);
  const [showArrows, setShowArrows] = useState(!CLEAN);
  const view = useMemo(
    () => (index.view.modes[modeIndex] ? { ...index, view: { ...index.view.modes[modeIndex], modes: index.view.modes } } : index),
    [index, modeIndex],
  );
  const secondsFor = useCallback((step: number) => index.seconds[step] ?? 2.5, [index]);
  const playback = usePlayback(index.duration, following, secondsFor, CLEAN);
  const { setPlaying: setPlayingLive, setTime: setTimeLive } = playback;
  useEffect(() => {
    if (!following) return;
    setPlayingLive(true);
    if (playback.time < index.duration - 2) setTimeLive(Math.max(index.duration - 1, 0));
  }, [following, index.duration, playback.time, setPlayingLive, setTimeLive]);
  const scene = useMemo(() => sceneAt(view, playback.time), [view, playback.time]);
  const [followId, setFollowId] = useState<string | null>(() => new URLSearchParams(window.location.search).get("agent"));
  const followed = scene.agents.find((agent) => agent.id === followId) ?? null;
  const radius = index.world.extent;
  const reducedMotion = usePrefersReducedMotion();
  const marks = useMemo(() => eventSteps(index), [index]);
  const { setTime, toggle } = playback;

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.target instanceof HTMLInputElement || event.target instanceof HTMLSelectElement) return;
      if (event.code === "Space") {
        event.preventDefault();
        toggle();
      } else if (event.code === "ArrowRight") {
        setTime(Math.floor(playback.time) + 1);
      } else if (event.code === "ArrowLeft") {
        setTime(Math.ceil(playback.time) - 1);
      } else if (event.code === "Escape") {
        setFollowId(null);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [playback.time, setTime, toggle]);

  return (
    <div className={`run${scene.nightness > 0.3 ? " night" : ""}${CLEAN ? " clean" : ""}`}>
      <div className="stage">
        <Canvas
          camera={{ position: cameraStart(index), fov: 38 }}
          dpr={[1, 2]}
        >
          <Suspense fallback={null}>
            <World scene={scene} world={index.world} selectedId={followId} onSelect={setFollowId} reducedMotion={reducedMotion} showArrows={showArrows} />
          </Suspense>
          <OrbitControls
            makeDefault
            enableDamping
            maxPolarAngle={index.world.kind === "network" ? Math.PI : Math.PI / 2.15}
            minDistance={3}
            maxDistance={radius * 5}
          />
          <CameraRig follow={followed?.position ?? null} />
          <CameraOffset pixels={CLEAN ? 0 : PANEL_SHIFT} />
        </Canvas>
        <div className="run-info">
          <h1>{index.header.scenario}</h1>
          <p className="meta">
            <span>Seed {index.header.seed}</span>
            <span>{index.entities.length} agents</span>
            <span>{index.header.backend} model</span>
            {index.header.parent && (
              <span>
                Branched from {String(index.header.parent.run_id)} at step {String(index.header.parent.step)}
              </span>
            )}
          </p>
          <Legend
            index={view}
            scene={scene}
            mode={modeIndex}
            onMode={setModeIndex}
            showArrows={showArrows}
            onArrows={setShowArrows}
          />
        </div>
        {live && (
          <div className="live-bar">
            <span className={`live-status ${live}`}>{LIVE_LABELS[live]}</span>
            {following ? (
              <span className="muted">Following the newest step</span>
            ) : (
              <button onClick={() => setFollowing(true)}>Go live</button>
            )}
          </div>
        )}
        {followed && (
          <div className="follow">
            <span>
              Following <strong>{followed.name}</strong>
            </span>
            <button onClick={() => setFollowId(null)}>Stop</button>
          </div>
        )}
      </div>
      <Transcript index={view} scene={scene}>
        {followed && <Inspector index={view} agent={followed} time={playback.time} onClose={() => setFollowId(null)} />}
      </Transcript>
      <Timeline
        playback={playback}
        duration={index.duration}
        marks={marks}
        onScrub={() => setFollowing(false)}
        clock={(step) => clockLabel(index.header, step)}
      />
    </div>
  );
}

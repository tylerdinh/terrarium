import { useCallback, useEffect, useRef, useState } from "react";

export const SPEEDS = [0.25, 0.5, 1, 2, 4];
const STEPS_PER_SECOND = 0.4;

export interface Playback {
  time: number;
  playing: boolean;
  speed: number;
  setTime: (time: number) => void;
  setPlaying: (playing: boolean) => void;
  setSpeed: (speed: number) => void;
  toggle: () => void;
}

/**
 * Drives the viewer's clock. The clock is the only animated value; the scene is
 * derived from it, so pausing and scrubbing never desynchronize anything.
 *
 * @param duration Length of the run in steps.
 * @param hold Keep playing at the end instead of stopping, for runs that are still growing.
 * @returns The current time and controls.
 */
export function usePlayback(duration: number, hold = false): Playback {
  const [time, setTimeState] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [speed, setSpeed] = useState(1);
  const timeRef = useRef(0);

  const setTime = useCallback(
    (next: number) => {
      const clamped = Math.min(Math.max(next, 0), duration);
      timeRef.current = clamped;
      setTimeState(clamped);
    },
    [duration],
  );

  useEffect(() => {
    if (!playing) return;
    let frame = 0;
    let last = performance.now();
    const tick = (now: number) => {
      const next = timeRef.current + ((now - last) / 1000) * STEPS_PER_SECOND * speed;
      last = now;
      if (next >= duration) {
        setTime(duration);
        if (!hold) {
          setPlaying(false);
          return;
        }
        frame = requestAnimationFrame(tick);
        return;
      }
      setTime(next);
      frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [playing, speed, duration, hold, setTime]);

  const toggle = useCallback(() => {
    if (!playing && timeRef.current >= duration) setTime(0);
    setPlaying((value) => !value);
  }, [playing, duration, setTime]);

  return { time, playing, speed, setTime, setPlaying, setSpeed, toggle };
}

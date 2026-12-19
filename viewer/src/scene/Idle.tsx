import { useFrame } from "@react-three/fiber";
import { useRef, type ReactNode } from "react";
import type { Group } from "three";

interface IdleProps {
  seed: number;
  busy: boolean;
  amount: number;
  kind: "figure" | "node";
  children: ReactNode;
}

/**
 * Keeps an agent gently alive while it isn't doing anything: it breathes, sways, leans,
 * and now and then does a small happy hop. Figures and network orbs get different idles.
 *
 * Idle motion is purely decorative, so it runs on the wall clock and keeps going while
 * playback is paused. It fades out smoothly while the agent hops or speaks, so it never
 * competes with motion that means something, and it is off when amount is 0.
 *
 * @param props A per-agent seed so agents don't move in unison, whether the agent is busy, how much idle motion to use, the agent's shape, and what to animate.
 * @returns A group that animates its children.
 */
export function Idle({ seed, busy, amount, kind, children }: IdleProps) {
  const group = useRef<Group>(null);
  const calm = useRef(busy ? 0 : 1);
  useFrame(({ clock }, delta) => {
    const node = group.current;
    if (!node) return;
    const target = busy ? 0 : amount;
    calm.current += (target - calm.current) * Math.min(1, delta * 6);
    const k = calm.current;
    const t = clock.elapsedTime + seed * 1.7;
    if (kind === "node") {
      node.position.y = k * 0.22 * Math.sin(t * 0.9);
      node.rotation.y = k * 0.4 * Math.sin(t * 0.3);
      const breath = 1 + k * 0.05 * Math.sin(t * 1.6);
      node.scale.setScalar(breath);
      return;
    }
    const cycle = (t * 0.18 + seed * 0.37) % 1;
    const hopping = cycle < 0.07 ? Math.sin((Math.PI * cycle) / 0.07) : 0;
    const breath = 1 + 0.05 * Math.sin(t * 2.3) + 0.12 * hopping;
    node.position.y = k * 0.18 * hopping;
    node.rotation.z = k * 0.08 * Math.sin(t * 1.15);
    node.rotation.x = k * 0.05 * Math.sin(t * 0.8 + 1.3);
    node.rotation.y = k * 0.6 * Math.sin(t * 0.35);
    const stretch = 1 + k * (breath - 1);
    node.scale.set(1 / Math.sqrt(stretch), stretch, 1 / Math.sqrt(stretch));
  });
  return <group ref={group}>{children}</group>;
}

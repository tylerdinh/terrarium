import { useMemo } from "react";
import { SphereGeometry } from "three";
import type { BubbleView, Vec3 } from "../model";

interface EventBubblesProps {
  bubbles: BubbleView[];
  positions: Map<string, Vec3>;
  lift: number;
}

const PER_LINE = 4;

/**
 * Returns a pseudo-random number in [0, 1) from a string and an index, so the same line
 * always produces the same bubbles.
 *
 * @param key The line's key.
 * @param index Which bubble.
 * @returns The number.
 */
function noise(key: string, index: number): number {
  let hash = 2166136261 ^ index;
  for (const char of key) hash = Math.imul(hash ^ char.charCodeAt(0), 16777619);
  return ((hash >>> 0) % 10000) / 10000;
}

/**
 * Releases a few iridescent bubbles from a speaker's head as each line starts. They rise,
 * drift and pop within the first part of the line, driven only by the line's progress,
 * so scrubbing shows exactly the same bubbles.
 *
 * @param props The speech bubbles on screen, where each agent is, and how high the head is.
 * @returns The bubbles' scene graph.
 */
export function EventBubbles({ bubbles, positions, lift }: EventBubblesProps) {
  const geometry = useMemo(() => new SphereGeometry(1, 20, 14), []);
  return (
    <group>
      {bubbles.flatMap((bubble) => {
        const origin = positions.get(bubble.agentId);
        if (!origin) return [];
        return Array.from({ length: PER_LINE }, (_, i) => {
          const delay = noise(bubble.key, i) * 0.2;
          const life = (bubble.progress - delay) / 0.45;
          if (life <= 0 || life >= 1) return null;
          const size = 0.05 + noise(bubble.key, i + 10) * 0.06;
          const angle = noise(bubble.key, i + 20) * Math.PI * 2;
          const spread = 0.3 + noise(bubble.key, i + 30) * 0.25;
          const pop = life > 0.85 ? 1 - (life - 0.85) / 0.15 : 1;
          return (
            <mesh
              key={`${bubble.key}-${i}`}
              geometry={geometry}
              scale={size * (0.6 + 0.4 * Math.min(life * 4, 1)) * (0.6 + 0.4 * pop)}
              position={[
                origin[0] + Math.cos(angle) * spread * life,
                origin[1] + lift - 0.25 + life * 0.45,
                origin[2] + Math.sin(angle) * spread * life,
              ]}
            >
              <meshPhysicalMaterial
                color="#FFFFFF"
                transmission={1}
                roughness={0}
                thickness={0.05}
                iridescence={1}
                iridescenceIOR={1.3}
                iridescenceThicknessMinimum={200}
                iridescenceThicknessMaximum={600}
                transparent
                opacity={0.55 * pop}
              />
            </mesh>
          );
        });
      })}
    </group>
  );
}

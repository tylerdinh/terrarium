import { QuadraticBezierLine } from "@react-three/drei";
import { Quaternion, Vector3 } from "three";
import type { ArrowView, Vec3 } from "../model";

interface ArrowsProps {
  arrows: ArrowView[];
  positions: Map<string, Vec3>;
  lift: number;
}

const COLOR = "#B57250";
const UP = new Vector3(0, 1, 0);

/**
 * Draws an arched arrow from each agent to the agent it named in a probe, such as who it
 * suspects, so a wrong consensus is visible at a glance.
 *
 * @param props The arrows, where each agent is, and how high above the floor arrows start.
 * @returns The arrows' scene graph.
 */
export function Arrows({ arrows, positions, lift }: ArrowsProps) {
  return (
    <group>
      {arrows.map((arrow) => {
        const from = positions.get(arrow.from);
        const to = positions.get(arrow.to);
        if (!from || !to) return null;
        const start = new Vector3(from[0], from[1] + lift, from[2]);
        const end = new Vector3(to[0], to[1] + lift, to[2]);
        const mid = start.clone().add(end).multiplyScalar(0.5);
        mid.y += 0.6 + start.distanceTo(end) * 0.12;
        const direction = end.clone().sub(mid).normalize();
        const tip = end.clone().sub(direction.clone().multiplyScalar(0.32));
        const rotation = new Quaternion().setFromUnitVectors(UP, direction);
        return (
          <group key={`${arrow.from}-${arrow.to}`}>
            <QuadraticBezierLine
              start={start.toArray()}
              end={tip.toArray()}
              mid={mid.toArray()}
              color={COLOR}
              lineWidth={1.4}
              transparent
              opacity={arrow.strength * 0.75}
            />
            <mesh position={tip.toArray()} quaternion={rotation}>
              <coneGeometry args={[0.07, 0.2, 12]} />
              <meshBasicMaterial color={COLOR} transparent opacity={arrow.strength * 0.85} />
            </mesh>
          </group>
        );
      })}
    </group>
  );
}

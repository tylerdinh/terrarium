import { Billboard, Text } from "@react-three/drei";
import { useRef } from "react";
import { Color, type MeshPhysicalMaterial } from "three";
import { HOP_SETTLE, MONO_DEFAULT, type AgentView } from "../model";
import { Idle } from "./Idle";
import { useDampedColor } from "./useDampedColor";
import { theme, type Mood } from "./theme";

const GHOST = "#C9D3DD";

interface AgentProps {
  agent: AgentView;
  time: number;
  selected: boolean;
  onSelect: (id: string) => void;
  shape: "figure" | "node";
  mood: Mood;
  bounce: number;
}

interface Pose {
  lift: number;
  stretch: number;
}

/**
 * Returns a color scaled above 1, so only it passes the bloom threshold.
 *
 * @param hex The base color.
 * @param strength How far above 1 to push it.
 * @returns The boosted color.
 */
function glow(hex: string, strength: number): Color {
  return new Color(hex).multiplyScalar(strength);
}

/**
 * Returns the pose of a hop from one tile to the next, with squash and stretch: a crouch
 * before take-off, a stretched leap, a squash on landing, then a jelly wobble that settles.
 *
 * @param hop Progress through the hop: 0 to 1 is the move, 1 to HOP_SETTLE is the settle; negative means no hop.
 * @returns How high the agent is and how much it is stretched vertically.
 */
export function hopPose(hop: number): Pose {
  if (hop < 0) return { lift: 0, stretch: 1 };
  if (hop < 0.15) return { lift: 0, stretch: 1 - 0.32 * Math.sin((Math.PI * hop) / 0.15) };
  if (hop < 0.9) {
    const k = (hop - 0.15) / 0.75;
    return { lift: 0.75 * Math.sin(Math.PI * k), stretch: 1 + 0.3 * Math.abs(Math.cos(Math.PI * k)) };
  }
  if (hop < 1) return { lift: 0, stretch: 1 - 0.36 * Math.sin((Math.PI * (hop - 0.9)) / 0.2) };
  const k = (hop - 1) / (HOP_SETTLE - 1);
  return { lift: 0, stretch: 1 - 0.36 * Math.exp(-3.8 * k) * Math.cos(4.2 * Math.PI * k) };
}

/**
 * Returns the bounce of an agent that is speaking: quick little hops with a squash each
 * time it touches down.
 *
 * @param speaking How strongly the agent is speaking, from 0 to 1.
 * @param time The scene time in steps.
 * @returns The extra height and vertical stretch.
 */
export function speakPose(speaking: number, time: number): Pose {
  if (speaking <= 0) return { lift: 0, stretch: 1 };
  const beat = Math.abs(Math.sin(time * Math.PI * 7));
  return { lift: speaking * 0.22 * beat, stretch: 1 + speaking * (0.2 * beat - 0.26 * Math.pow(1 - beat, 6)) };
}

/**
 * Draws one agent: on a floor as a jelly figure that hops, squashes and wobbles, or in a
 * network as a glass orb with a glowing core. Agents share one color unless the scenario
 * colors them by state. Motion that means something (hops, speech) is computed from the
 * scene time; an idle animation keeps resting agents alive.
 *
 * @param props The agent's view, the time, selection, click handler, shape, mood, and how much idle motion to use.
 * @returns The agent's scene graph.
 */
export function Agent({ agent, time, selected, onSelect, shape, mood, bounce }: AgentProps) {
  const tint = agent.ghost ? GHOST : (agent.color ?? MONO_DEFAULT);
  const body = useRef<MeshPhysicalMaterial>(null);
  const head = useRef<MeshPhysicalMaterial>(null);
  useDampedColor([body, head], tint, bounce === 0);
  const ghostly = agent.ghost ? { transparent: true, opacity: 0.38, depthWrite: false } : {};
  const offset = (agent.id.charCodeAt(agent.id.length - 1) % 7) * 0.9;
  const hop = hopPose(agent.hop);
  const speak = speakPose(agent.speaking, time);
  const stretch = hop.stretch * speak.stretch;
  const busy = agent.hop >= 0 || agent.speaking > 0.05;
  const squash = 1 / Math.sqrt(stretch);
  const pulse = 1 + agent.speaking * 0.12 * Math.abs(Math.sin(time * Math.PI * 7));
  return (
    <group
      position={agent.position}
      onClick={(event) => {
        event.stopPropagation();
        onSelect(agent.id);
      }}
      onPointerOver={() => (document.body.style.cursor = "pointer")}
      onPointerOut={() => (document.body.style.cursor = "")}
    >
      {shape === "node" ? (
        <Idle seed={offset} busy={busy} amount={bounce} kind="node">
          <group scale={pulse}>
            <mesh>
              <sphereGeometry args={[0.36, 48, 32]} />
              <meshPhysicalMaterial
                color="#FFFFFF"
                transmission={1}
                roughness={0.05}
                thickness={1}
                ior={1.4}
                iridescence={0.35}
                iridescenceIOR={1.3}
                iridescenceThicknessMinimum={100}
                iridescenceThicknessMaximum={400}
                clearcoat={1}
              />
            </mesh>
            <mesh>
              <sphereGeometry args={[0.11, 24, 16]} />
              <meshBasicMaterial color={glow(tint, 1.15 + agent.talking * 0.9)} toneMapped={false} />
            </mesh>
            {selected && (
              <mesh rotation={[Math.PI / 2, 0, 0]}>
                <torusGeometry args={[0.52, 0.018, 12, 64]} />
                <meshBasicMaterial color={glow(theme.selected, 2.2)} toneMapped={false} />
              </mesh>
            )}
          </group>
        </Idle>
      ) : (
        <>
          {selected && (
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]}>
              <ringGeometry args={[0.4, 0.47, 48]} />
              <meshBasicMaterial color={theme.selected} />
            </mesh>
          )}
          <group position={[0, hop.lift + speak.lift + (agent.ghost ? 0.25 : 0), 0]} scale={[squash, stretch, squash]}>
            <Idle seed={offset} busy={busy} amount={bounce} kind="figure">
              <mesh position={[0, 0.5, 0]}>
                <capsuleGeometry args={[0.24, 0.42, 8, 24]} />
                <meshPhysicalMaterial
                  ref={body}
                  transmission={0.6}
                  thickness={0.6}
                  roughness={0.15}
                  ior={1.4}
                  clearcoat={1}
                  clearcoatRoughness={0.05}
                  attenuationDistance={0.5}
                  emissiveIntensity={0.08 + agent.speaking * 0.25}
                  {...ghostly}
                />
              </mesh>
              <mesh position={[0, 1.08, 0]}>
                <sphereGeometry args={[0.2, 32, 24]} />
                <meshPhysicalMaterial
                  ref={head}
                  transmission={0.6}
                  thickness={0.4}
                  roughness={0.12}
                  ior={1.4}
                  clearcoat={1}
                  attenuationDistance={0.6}
                  emissiveIntensity={0.06 + agent.speaking * 0.2}
                  {...ghostly}
                />
              </mesh>
            </Idle>
          </group>
        </>
      )}
      <Billboard position={[0, shape === "node" ? 0.6 : 1.55 + hop.lift + speak.lift, 0]}>
        <Text
          font={theme.font}
          fontSize={0.17}
          color={selected ? (shape === "node" ? "#FFFFFF" : theme.ink) : mood.label}
          fillOpacity={selected ? 1 : agent.ghost ? 0.45 : 0.8}
          anchorX="center"
          anchorY="bottom"
        >
          {agent.name}
        </Text>
      </Billboard>
    </group>
  );
}

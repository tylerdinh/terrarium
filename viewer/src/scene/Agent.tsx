import { Billboard, Text } from "@react-three/drei";
import type { AgentView } from "../model";
import { theme } from "./theme";

interface AgentProps {
  agent: AgentView;
  time: number;
  selected: boolean;
  onSelect: (id: string) => void;
  shape: "figure" | "node";
}

/**
 * Draws one agent, as a small low-poly figure standing on the floor or as a node of a
 * network, with its name above. Figures hop while walking and bob while speaking.
 *
 * @param props The agent's view, the current time, selection, the click handler, and the shape.
 * @returns The agent's scene graph.
 */
export function Agent({ agent, time, selected, onSelect, shape }: AgentProps) {
  const bob = agent.speaking * 0.08 * Math.abs(Math.sin(time * Math.PI * 6)) + agent.walking * 0.22;
  const color = agent.color ?? (agent.talking > 0.5 ? theme.agentTalking : theme.agent);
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
        <>
          <mesh>
            <icosahedronGeometry args={[0.32 + agent.speaking * 0.06, 1]} />
            <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.25 + agent.talking * 0.35} flatShading roughness={0.6} />
          </mesh>
          {selected && (
            <mesh>
              <torusGeometry args={[0.55, 0.035, 8, 48]} />
              <meshBasicMaterial color={theme.selected} />
            </mesh>
          )}
        </>
      ) : (
        <>
          {selected && (
            <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.02, 0]}>
              <ringGeometry args={[0.42, 0.5, 40]} />
              <meshBasicMaterial color={theme.selected} />
            </mesh>
          )}
          <group position={[0, bob, 0]}>
        <mesh position={[0, 0.45, 0]} castShadow>
          <cylinderGeometry args={[0.22, 0.3, 0.9, 7]} />
          <meshStandardMaterial color={color} emissive={color} emissiveIntensity={agent.color ? 0.12 + agent.talking * 0.12 : 0} flatShading roughness={0.8} />
        </mesh>
        <mesh position={[0, 1.08, 0]} castShadow>
          <icosahedronGeometry args={[0.24, 0]} />
          <meshStandardMaterial color={theme.head} flatShading roughness={0.7} />
        </mesh>
          </group>
        </>
      )}
      <Billboard position={[0, shape === "node" ? 0.55 : 1.5, 0]}>
        <Text font={theme.font} fontSize={0.17} color={selected ? theme.selected : theme.label} anchorX="center" anchorY="bottom">
          {agent.name}
        </Text>
      </Billboard>
    </group>
  );
}

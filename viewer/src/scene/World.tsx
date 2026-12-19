import { QuadraticBezierLine } from "@react-three/drei";
import { useMemo } from "react";
import { BufferGeometry, Float32BufferAttribute } from "three";
import type { SceneState, WorldInfo } from "../model";
import { Agent } from "./Agent";
import { Bubble } from "./Bubble";
import { Diorama } from "./Diorama";
import { theme } from "./theme";

interface WorldProps {
  scene: SceneState;
  world: WorldInfo;
  selectedId: string | null;
  onSelect: (id: string) => void;
}

/**
 * Draws the whole world for one moment: floor, agents, conversation links and speech bubbles.
 * It holds no animation state of its own, so the same input always draws the same frame.
 *
 * @param props The scene state, the world's shape, the selected agent and the click handler.
 * @returns The world's scene graph.
 */
export function World({ scene, world, selectedId, onSelect }: WorldProps) {
  const positions = new Map(scene.agents.map((agent) => [agent.id, agent.position]));
  const network = world.kind === "network";
  const edges = useMemo(() => {
    if (!network) return null;
    const home = new Map(scene.agents.map((agent) => [agent.id, agent.home]));
    const points: number[] = [];
    world.edges.forEach(([a, b]) => {
      const from = home.get(a);
      const to = home.get(b);
      if (from && to) points.push(...from, ...to);
    });
    const geometry = new BufferGeometry();
    geometry.setAttribute("position", new Float32BufferAttribute(points, 3));
    return geometry;
  }, [network, world]);
  return (
    <group>
      <ambientLight intensity={0.55} />
      <directionalLight
        position={[world.extent * 0.6, world.extent * 1.6, world.extent * 0.9]}
        intensity={1.6}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-world.extent * 1.3}
        shadow-camera-right={world.extent * 1.3}
        shadow-camera-top={world.extent * 1.3}
        shadow-camera-bottom={-world.extent * 1.3}
      />
      {world.kind === "grid" ? (
        <Diorama world={world} />
      ) : network ? (
        edges && (
          <lineSegments geometry={edges}>
            <lineBasicMaterial color={theme.edge} transparent opacity={0.35} />
          </lineSegments>
        )
      ) : (
        <>
          <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
            <circleGeometry args={[world.extent, 64]} />
            <meshStandardMaterial color={theme.floor} roughness={1} />
          </mesh>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.002, 0]}>
            <ringGeometry args={[world.extent - 0.04, world.extent, 96]} />
            <meshBasicMaterial color={theme.floorEdge} />
          </mesh>
        </>
      )}
      {scene.links.map((link) => {
        const from = positions.get(link.from);
        const to = positions.get(link.to);
        if (!from || !to || link.strength <= 0.01) return null;
        return (
          <QuadraticBezierLine
            key={`${link.from}-${link.to}`}
            start={network ? from : [from[0], 0.05, from[2]]}
            end={network ? to : [to[0], 0.05, to[2]]}
            mid={
              network
                ? [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2, (from[2] + to[2]) / 2]
                : [(from[0] + to[0]) / 2, 0.05 + Math.hypot(to[0] - from[0], to[2] - from[2]) * 0.18, (from[2] + to[2]) / 2]
            }
            color={theme.link}
            lineWidth={network ? 2.5 + link.strength * 1.5 : 1.5}
            transparent
            opacity={link.strength * (network ? 0.95 : 0.8)}
          />
        );
      })}
      {scene.agents.map((agent) => (
        <Agent
          key={agent.id}
          agent={agent}
          time={scene.time}
          selected={agent.id === selectedId}
          onSelect={onSelect}
          shape={network ? "node" : "figure"}
        />
      ))}
      {scene.bubbles.map((bubble) => {
        const position = positions.get(bubble.agentId);
        if (!position || bubble.opacity <= 0.01) return null;
        return <Bubble key={bubble.agentId} position={position} text={bubble.text} opacity={bubble.opacity} lift={network ? 0.85 : 1.95} />;
      })}
    </group>
  );
}

import { QuadraticBezierLine } from "@react-three/drei";
import { Bloom, EffectComposer } from "@react-three/postprocessing";
import { useMemo } from "react";
import { BufferGeometry, Float32BufferAttribute } from "three";
import { mixColor, type SceneState, type WorldInfo } from "../model";
import { Agent } from "./Agent";
import { Atmosphere } from "./Atmosphere";
import { Bubble } from "./Bubble";
import { Diorama } from "./Diorama";
import { EventBubbles } from "./EventBubbles";
import { Arrows } from "./Arrows";
import { blendMood, day, night, theme } from "./theme";

const PRIVATE_LINK = "#B57250";
const NIGHT_FLOOR = "#2B4566";

interface WorldProps {
  scene: SceneState;
  world: WorldInfo;
  selectedId: string | null;
  onSelect: (id: string) => void;
  reducedMotion: boolean;
  showArrows: boolean;
}

/**
 * Draws the whole world for one moment. Grid and text worlds are a daylight diorama;
 * network worlds are a night sky of glass orbs with glowing cores. The scene holds no
 * animation state of its own, so the same input always draws the same frame.
 *
 * @param props The scene state, the world's shape, the selected agent, the click handler, reduced motion, and whether to draw suspicion arrows.
 * @returns The world's scene graph.
 */
export function World({ scene, world, selectedId, onSelect, reducedMotion, showArrows }: WorldProps) {
  const positions = new Map(scene.agents.map((agent) => [agent.id, agent.position]));
  const network = world.kind === "network";
  const mood = network ? night : blendMood(day, night, scene.nightness);
  const lift = network ? 0.45 : 1.3;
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
      <Atmosphere mood={mood} extent={world.extent} floor={!network} />
      {world.kind === "grid" ? (
        <Diorama world={world} />
      ) : network ? (
        edges && (
          <lineSegments geometry={edges}>
            <lineBasicMaterial color={mood.edge} transparent opacity={0.3} />
          </lineSegments>
        )
      ) : (
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.01, 0]}>
          <circleGeometry args={[world.extent, 96]} />
          <meshPhysicalMaterial color={mixColor(theme.tile, NIGHT_FLOOR, scene.nightness)} roughness={0.3} clearcoat={1} clearcoatRoughness={0.08} />
        </mesh>
      )}
      {scene.links.map((link) => {
        const from = positions.get(link.from);
        const to = positions.get(link.to);
        if (!from || !to || link.strength <= 0.01) return null;
        return (
          <QuadraticBezierLine
            key={`${link.from}-${link.to}`}
            start={network ? from : [from[0], 0.06, from[2]]}
            end={network ? to : [to[0], 0.06, to[2]]}
            mid={
              network
                ? [(from[0] + to[0]) / 2, (from[1] + to[1]) / 2, (from[2] + to[2]) / 2]
                : [(from[0] + to[0]) / 2, 0.06 + Math.hypot(to[0] - from[0], to[2] - from[2]) * 0.18, (from[2] + to[2]) / 2]
            }
            color={link.private ? PRIVATE_LINK : mood.link}
            lineWidth={network ? 2 + link.strength * 1.5 : 2}
            dashed={link.private}
            dashSize={0.18}
            gapSize={0.12}
            transparent
            opacity={link.strength * 0.9}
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
          mood={mood}
          bounce={reducedMotion ? 0 : 1}
        />
      ))}
      {showArrows && <Arrows arrows={scene.arrows} positions={positions} lift={network ? 0 : 1.25} />}
      {!reducedMotion && <EventBubbles bubbles={scene.bubbles} positions={positions} lift={lift} />}
      {scene.bubbles.map((bubble) => {
        const position = positions.get(bubble.agentId);
        if (!position || bubble.opacity <= 0.01) return null;
        return (
          <Bubble
            key={bubble.agentId}
            position={position}
            text={bubble.text}
            opacity={bubble.opacity}
            progress={reducedMotion ? 0.5 : bubble.progress}
            lift={network ? 0.9 : 1.85}
          />
        );
      })}
      {network && (
        <EffectComposer>
          <Bloom mipmapBlur luminanceThreshold={1} luminanceSmoothing={0.2} intensity={0.45} />
        </EffectComposer>
      )}
    </group>
  );
}

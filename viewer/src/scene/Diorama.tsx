import { useLayoutEffect, useRef } from "react";
import { Color, Object3D, type InstancedMesh } from "three";
import { TILE, type WorldInfo } from "../model";
import { theme } from "./theme";

interface DioramaProps {
  world: WorldInfo;
}

const GAP = 0.06;
const BASE_HEIGHT = 0.5;

/**
 * Draws a grid world as a diorama: a raised base with one slightly separated tile per cell.
 * Tiles are instanced so large grids stay cheap.
 *
 * @param props The grid's size.
 * @returns The diorama's scene graph.
 */
export function Diorama({ world }: DioramaProps) {
  const tiles = useRef<InstancedMesh>(null);
  const count = world.width * world.height;

  useLayoutEffect(() => {
    const mesh = tiles.current;
    if (!mesh) return;
    const dummy = new Object3D();
    const light = new Color(theme.tile);
    const dark = new Color(theme.tileAlt);
    for (let row = 0; row < world.height; row++) {
      for (let col = 0; col < world.width; col++) {
        const index = row * world.width + col;
        dummy.position.set((col - (world.width - 1) / 2) * TILE, -0.04, (row - (world.height - 1) / 2) * TILE);
        dummy.updateMatrix();
        mesh.setMatrixAt(index, dummy.matrix);
        mesh.setColorAt(index, (row + col) % 2 === 0 ? light : dark);
      }
    }
    mesh.instanceMatrix.needsUpdate = true;
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
  }, [world.width, world.height]);

  const baseWidth = world.width * TILE + 0.5;
  const baseDepth = world.height * TILE + 0.5;
  return (
    <group>
      <mesh position={[0, -0.08 - BASE_HEIGHT / 2, 0]}>
        <boxGeometry args={[baseWidth, BASE_HEIGHT, baseDepth]} />
        <meshPhysicalMaterial color={theme.base} roughness={0.45} clearcoat={0.4} />
      </mesh>
      <instancedMesh ref={tiles} args={[undefined, undefined, count]}>
        <boxGeometry args={[TILE - GAP, 0.08, TILE - GAP]} />
        <meshPhysicalMaterial roughness={0.3} clearcoat={1} clearcoatRoughness={0.08} />
      </instancedMesh>
    </group>
  );
}

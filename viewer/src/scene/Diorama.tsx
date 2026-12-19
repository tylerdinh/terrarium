import { useLayoutEffect, useMemo, useRef } from "react";
import { BufferGeometry, Color, ExtrudeGeometry, Float32BufferAttribute, Object3D, Shape, type InstancedMesh } from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { mixColor, TILE, type WorldInfo } from "../model";
import { theme } from "./theme";

interface DioramaProps {
  world: WorldInfo;
  nightness?: number;
}

const GAP = 0.06;
const TILE_HEIGHT = 0.08;
const BASE_HEIGHT = 0.5;
const NIGHT_TILE = "#2B4566";
const NIGHT_TILE_ALT = "#24405F";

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
        <boxGeometry args={[TILE - GAP, TILE_HEIGHT, TILE - GAP]} />
        <meshPhysicalMaterial roughness={0.3} clearcoat={1} clearcoatRoughness={0.08} />
      </instancedMesh>
    </group>
  );
}

/**
 * Builds one glazed tile shaped like a slice of a ring, lying flat with its top at y = 0.
 *
 * @param inner The slice's inner radius; zero makes a pie slice.
 * @param outer The slice's outer radius.
 * @param start The angle where the slice starts, in radians.
 * @param end The angle where the slice ends, in radians.
 * @param color The tile's color, stored per vertex.
 * @returns The tile's geometry.
 */
function ringTile(inner: number, outer: number, start: number, end: number, color: Color): BufferGeometry {
  const shape = new Shape();
  const segments = Math.max(4, Math.ceil(((end - start) * outer) / 0.25));
  for (let i = 0; i <= segments; i++) {
    const angle = start + ((end - start) * i) / segments;
    const point: [number, number] = [Math.cos(angle) * outer, Math.sin(angle) * outer];
    if (i === 0) shape.moveTo(...point);
    else shape.lineTo(...point);
  }
  if (inner > 0) {
    for (let i = segments; i >= 0; i--) {
      const angle = start + ((end - start) * i) / segments;
      shape.lineTo(Math.cos(angle) * inner, Math.sin(angle) * inner);
    }
  } else {
    shape.lineTo(0, 0);
  }
  return flatTile(shape, color, 1);
}

/**
 * Extrudes a tile outline into a flat tile with its top at y = 0, colored per vertex.
 *
 * @param shape The tile's outline, in the ground plane.
 * @param color The tile's color.
 * @param curveSegments How finely curves in the outline are divided.
 * @returns The tile's geometry.
 */
function flatTile(shape: Shape, color: Color, curveSegments: number): BufferGeometry {
  const geometry = new ExtrudeGeometry(shape, { depth: TILE_HEIGHT, bevelEnabled: false, curveSegments });
  geometry.rotateX(Math.PI / 2);
  geometry.deleteAttribute("uv");
  const colors = new Float32Array(geometry.getAttribute("position").count * 3);
  for (let i = 0; i < colors.length; i += 3) colors.set([color.r, color.g, color.b], i);
  geometry.setAttribute("color", new Float32BufferAttribute(colors, 3));
  return geometry;
}

/**
 * Builds the tiles of a round island: a center disc and rings of near-square tiles in an
 * alternating glaze, with thin gaps where the white base shows through as grout.
 *
 * @param radius The island's radius.
 * @param light The first tile color.
 * @param dark The alternating tile color.
 * @returns One merged geometry for every tile.
 */
function roundTiles(radius: number, light: Color, dark: Color): BufferGeometry {
  const rings = Math.max(2, Math.round(radius / TILE));
  const width = radius / rings;
  const parts = [flatTile(new Shape().absarc(0, 0, width - GAP / 2, 0, Math.PI * 2, false), light, 48)];
  for (let ring = 1; ring < rings; ring++) {
    const inner = ring * width + GAP / 2;
    const outer = (ring + 1) * width - GAP / 2;
    const count = 2 * Math.max(3, Math.round((Math.PI * (inner + outer)) / 2 / width));
    const gap = GAP / ((inner + outer) / 2);
    for (let sector = 0; sector < count; sector++) {
      const start = (sector / count) * Math.PI * 2 + gap / 2 + ring * 0.37;
      const end = ((sector + 1) / count) * Math.PI * 2 - gap / 2 + ring * 0.37;
      parts.push(ringTile(inner, outer, start, end, (sector + ring) % 2 === 0 ? dark : light));
    }
  }
  const merged = mergeGeometries(parts);
  parts.forEach((part) => part.dispose());
  merged.computeVertexNormals();
  return merged;
}

/**
 * Draws a text world as a round island floating in the sky: a white base under rings of
 * glazed tiles, the same materials as the grid diorama. At night the glaze deepens.
 *
 * @param props How far the world extends, and how far into night it is.
 * @returns The island's scene graph.
 */
export function Island({ world, nightness = 0 }: DioramaProps) {
  const radius = Math.max(world.extent - 0.4, TILE * 2);
  const geometry = useMemo(
    () => roundTiles(radius, new Color(theme.tile), new Color(theme.tileAlt)),
    [radius],
  );
  const tint = mixColor("#FFFFFF", NIGHT_TILE, nightness);
  return (
    <group>
      <mesh position={[0, -0.08 - BASE_HEIGHT / 2, 0]}>
        <cylinderGeometry args={[radius + 0.25, radius + 0.1, BASE_HEIGHT, 96]} />
        <meshPhysicalMaterial color={mixColor(theme.base, NIGHT_TILE_ALT, nightness)} roughness={0.45} clearcoat={0.4} />
      </mesh>
      <mesh geometry={geometry}>
        <meshPhysicalMaterial vertexColors color={tint} roughness={0.3} clearcoat={1} clearcoatRoughness={0.08} />
      </mesh>
    </group>
  );
}

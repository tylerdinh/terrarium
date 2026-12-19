import { useFrame } from "@react-three/fiber";
import { useRef, type RefObject } from "react";
import { Color, type MeshPhysicalMaterial } from "three";

const target = new Color();

/**
 * Eases materials' color, emissive and attenuation color toward a target color over about
 * a third of a second instead of jumping, so recoloring reads as a change rather than a cut.
 *
 * The materials must not also receive these colors as props, or every re-render would
 * snap them back. On the first frame the colors are set exactly.
 *
 * @param materials Refs to the materials to recolor.
 * @param hex The color to move toward.
 * @param instant Jump straight to the color, for reduced motion.
 */
export function useDampedColor(materials: RefObject<MeshPhysicalMaterial | null>[], hex: string, instant = false): void {
  const started = useRef(false);
  useFrame((_, dt) => {
    target.set(hex);
    const k = instant || !started.current ? 1 : 1 - Math.exp(-dt * 10);
    for (const ref of materials) {
      const material = ref.current;
      if (!material) continue;
      material.color.lerp(target, k);
      material.emissive.lerp(target, k);
      material.attenuationColor.lerp(target, k);
    }
    started.current = true;
  });
}

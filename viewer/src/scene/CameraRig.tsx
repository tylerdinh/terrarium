import { useFrame, useThree } from "@react-three/fiber";
import { Vector3 } from "three";
import type { Vec3 } from "../model";

interface Controls {
  target: Vector3;
  update: () => void;
}

interface CameraRigProps {
  follow: Vec3 | null;
}

const target = new Vector3();
const delta = new Vector3();

/**
 * Keeps the orbit camera centered on a followed agent, moving the camera with it so
 * the user's chosen angle and distance are kept.
 *
 * @param props The position to follow, or null to leave the camera alone.
 * @returns Nothing visible.
 */
export function CameraRig({ follow }: CameraRigProps) {
  const controls = useThree((state) => state.controls) as Controls | null;
  const camera = useThree((state) => state.camera);
  useFrame((_, dt) => {
    if (!follow || !controls) return;
    target.set(follow[0], follow[1] + 0.6, follow[2]);
    delta.subVectors(target, controls.target).multiplyScalar(1 - Math.exp(-dt * 7.5));
    controls.target.add(delta);
    camera.position.add(delta);
    controls.update();
  });
  return null;
}

import { useThree } from "@react-three/fiber";
import { useEffect } from "react";
import type { PerspectiveCamera } from "three";

interface CameraOffsetProps {
  pixels: number;
}

/**
 * Shifts the picture left by a number of pixels without changing its proportions, so the
 * world centers in the space beside the side panel instead of behind it.
 *
 * @param props How many pixels to shift the view's center to the left.
 * @returns Nothing visible.
 */
export function CameraOffset({ pixels }: CameraOffsetProps) {
  const camera = useThree((state) => state.camera) as PerspectiveCamera;
  const size = useThree((state) => state.size);
  useEffect(() => {
    if (!("filmOffset" in camera) || size.width === 0) return;
    const aspect = size.width / size.height;
    const frustum = 2 * Math.tan((camera.fov * Math.PI) / 360) * aspect;
    camera.filmOffset = (pixels / size.width) * frustum * camera.getFilmWidth();
    camera.updateProjectionMatrix();
  }, [camera, size, pixels]);
  return null;
}

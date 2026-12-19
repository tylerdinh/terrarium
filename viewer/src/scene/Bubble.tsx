import { Billboard, RoundedBox, Text } from "@react-three/drei";
import { useState } from "react";
import type { Vec3 } from "../model";
import { theme } from "./theme";

interface BubbleProps {
  position: Vec3;
  text: string;
  opacity: number;
  progress: number;
  lift: number;
}

/**
 * Returns a springy scale for a bubble over its life: it pops in past full size, settles,
 * then squishes away at the end.
 *
 * @param progress How far through its line the bubble is, from 0 to 1.
 * @returns The scale.
 */
export function popScale(progress: number): number {
  if (progress < 0.16) {
    const k = progress / 0.16;
    return 1 - Math.exp(-6 * k) * Math.cos(2.6 * Math.PI * k) * (1 - k * 0.2);
  }
  if (progress > 0.9) return 1 - 0.7 * Math.pow((progress - 0.9) / 0.1, 2);
  return 1;
}

const PADDING = 0.12;

/**
 * Draws a speech bubble that always faces the camera and sizes itself to its text.
 *
 * @param props Where to anchor the bubble, its text, its opacity, its progress through the line, and how far above the anchor it floats.
 * @returns The bubble's scene graph.
 */
export function Bubble({ position, text, opacity, progress, lift }: BubbleProps) {
  const [size, setSize] = useState<[number, number]>([0, 0]);
  const [width, height] = size;
  return (
    <Billboard position={[position[0], position[1] + lift, position[2]]} scale={Math.max(popScale(progress), 0.01)}>
      {width > 0 && (
        <>
          <RoundedBox
            args={[width + PADDING * 2 + 0.03, height + PADDING * 2 + 0.03, 0.01]}
            radius={0.11}
            smoothness={4}
            position={[0, height / 2, -0.03]}
          >
            <meshBasicMaterial color={theme.bubbleOutline} transparent opacity={opacity * opacity} depthWrite={false} toneMapped={false} />
          </RoundedBox>
          <RoundedBox
            args={[width + PADDING * 2, height + PADDING * 2, 0.02]}
            radius={0.1}
            smoothness={4}
            position={[0, height / 2, -0.02]}
          >
            <meshBasicMaterial color={theme.bubble} transparent opacity={opacity * opacity * 0.94} depthWrite={false} toneMapped={false} />
          </RoundedBox>
        </>
      )}
      <Text
        font={theme.font}
        fontSize={0.15}
        maxWidth={2.2}
        lineHeight={1.3}
        color={theme.bubbleText}
        fillOpacity={opacity}
        anchorX="center"
        anchorY="bottom"
        textAlign="left"
        onSync={(troika) => {
          const bounds = troika.textRenderInfo?.blockBounds as number[] | undefined;
          if (!bounds) return;
          const next: [number, number] = [bounds[2] - bounds[0], bounds[3] - bounds[1]];
          if (Math.abs(next[0] - width) > 1e-3 || Math.abs(next[1] - height) > 1e-3) setSize(next);
        }}
      >
        {text}
      </Text>
    </Billboard>
  );
}

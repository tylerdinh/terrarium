import { Billboard, RoundedBox, Text } from "@react-three/drei";
import { useState } from "react";
import type { Vec3 } from "../model";
import { theme } from "./theme";

interface BubbleProps {
  position: Vec3;
  text: string;
  opacity: number;
  lift: number;
}

const PADDING = 0.12;

/**
 * Draws a speech bubble that always faces the camera and sizes itself to its text.
 *
 * @param props Where to anchor the bubble, its text, its opacity, and how far above the anchor it floats.
 * @returns The bubble's scene graph.
 */
export function Bubble({ position, text, opacity, lift }: BubbleProps) {
  const [size, setSize] = useState<[number, number]>([0, 0]);
  const [width, height] = size;
  return (
    <Billboard position={[position[0], position[1] + lift, position[2]]}>
      {width > 0 && (
        <RoundedBox
          args={[width + PADDING * 2, height + PADDING * 2, 0.02]}
          radius={0.08}
          smoothness={4}
          position={[0, height / 2, -0.02]}
        >
          <meshBasicMaterial color={theme.bubble} transparent opacity={opacity * opacity * 0.96} depthWrite={false} />
        </RoundedBox>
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

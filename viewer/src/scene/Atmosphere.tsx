import { ContactShadows, Environment, Lightformer } from "@react-three/drei";
import { useMemo } from "react";
import { BackSide, Color, ShaderMaterial } from "three";
import { theme, type Mood } from "./theme";

interface AtmosphereProps {
  mood: Mood;
  extent: number;
  floor: boolean;
}

const VERTEX = `
varying vec3 vWorld;
void main() {
  vec4 world = modelMatrix * vec4(position, 1.0);
  vWorld = world.xyz;
  gl_Position = projectionMatrix * viewMatrix * world;
}
`;

const FRAGMENT = `
uniform vec3 top;
uniform vec3 bottom;
varying vec3 vWorld;
void main() {
  float h = clamp(normalize(vWorld).y * 0.5 + 0.5, 0.0, 1.0);
  gl_FragColor = vec4(mix(bottom, top, smoothstep(0.2, 0.8, h)), 1.0);
}
`;

/**
 * Draws the sky dome, fog, lights and the local reflection environment that every
 * glossy material reflects. Nothing is downloaded: reflections come from light panels.
 *
 * @param props The mood (day or night), how far the world extends, and whether there is a floor to shadow.
 * @returns The atmosphere's scene graph.
 */
export function Atmosphere({ mood, extent, floor }: AtmosphereProps) {
  const sky = useMemo(
    () =>
      new ShaderMaterial({
        uniforms: {
          top: { value: new Color() },
          bottom: { value: new Color() },
        },
        vertexShader: VERTEX,
        fragmentShader: FRAGMENT,
        side: BackSide,
        depthWrite: false,
        fog: false,
      }),
    [],
  );
  sky.uniforms.top.value.set(mood.skyTop);
  sky.uniforms.bottom.value.set(mood.skyBottom);
  return (
    <>
      <color attach="background" args={[mood.skyBottom]} />
      <fog attach="fog" args={[mood.fog, extent * 3, extent * 8]} />
      <mesh material={sky} scale={extent * 14} renderOrder={-1}>
        <sphereGeometry args={[1, 48, 24]} />
      </mesh>
      <hemisphereLight args={[mood.hemisphereSky, mood.hemisphereGround, mood.hemisphereIntensity]} />
      <directionalLight position={[extent * 0.6, extent * 2, extent * 0.9]} color={mood.sun} intensity={mood.sunIntensity} />
      <Environment resolution={256} frames={1}>
        <Lightformer form="rect" intensity={2.2} color="#FFFFFF" position={[0, 6, 0]} rotation-x={Math.PI / 2} scale={[12, 12, 1]} />
        <Lightformer form="ring" intensity={1.4} color="#86CAF5" position={[-6, 2, 4]} scale={4} target={[0, 0, 0]} />
        <Lightformer form="rect" intensity={1.6} color="#FFF6E5" position={[6, 3, -4]} scale={[4, 2, 1]} target={[0, 0, 0]} />
        <Lightformer form="rect" intensity={0.6} color={mood.skyTop} position={[0, -4, 0]} rotation-x={-Math.PI / 2} scale={[20, 20, 1]} />
      </Environment>
      {floor && (
        <ContactShadows
          position={[0, 0.002, 0]}
          scale={extent * 2.4}
          resolution={1024}
          far={2}
          blur={2.2}
          opacity={0.35}
          color={theme.shadow}
        />
      )}
    </>
  );
}

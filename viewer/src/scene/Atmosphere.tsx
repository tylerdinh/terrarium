import { Cloud, Clouds, ContactShadows, Environment, Lightformer } from "@react-three/drei";
import { useMemo } from "react";
import { BackSide, Color, ShaderMaterial } from "three";
import { theme, type Mood } from "./theme";

interface AtmosphereProps {
  mood: Mood;
  extent: number;
  floor: boolean;
  clouds?: number;
}

const CLOUD_BANKS: { at: [number, number, number]; seed: number }[] = [
  { at: [-1.25, -0.55, 0.55], seed: 1 },
  { at: [1.3, -0.6, 0.2], seed: 2 },
  { at: [0.2, -0.7, 1.35], seed: 3 },
  { at: [-0.9, -0.35, -1.9], seed: 4 },
  { at: [1.6, -0.3, -1.5], seed: 5 },
];

let cloudTexture: string | null = null;

/**
 * Paints a soft white puff for cloud sprites, so clouds need no downloaded texture.
 *
 * @returns The puff as a data URL, painted once and reused.
 */
function cloudPuff(): string {
  if (cloudTexture) return cloudTexture;
  const size = 256;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  if (!context) return "";
  const puffs: [number, number, number][] = [
    [0.5, 0.55, 0.36],
    [0.36, 0.5, 0.24],
    [0.64, 0.46, 0.26],
    [0.5, 0.38, 0.22],
  ];
  puffs.forEach(([x, y, r]) => {
    const gradient = context.createRadialGradient(x * size, y * size, 0, x * size, y * size, r * size);
    gradient.addColorStop(0, "rgba(255,255,255,0.9)");
    gradient.addColorStop(0.55, "rgba(255,255,255,0.45)");
    gradient.addColorStop(1, "rgba(255,255,255,0)");
    context.fillStyle = gradient;
    context.fillRect(0, 0, size, size);
  });
  cloudTexture = canvas.toDataURL();
  return cloudTexture;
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
 * Daylight worlds float above a few still cloud banks, which thin out toward night.
 *
 * @param props The mood (day or night), how far the world extends, whether there is a floor to shadow,
 *   and how visible the clouds are, from 0 to 1.
 * @returns The atmosphere's scene graph.
 */
export function Atmosphere({ mood, extent, floor, clouds = 0 }: AtmosphereProps) {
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
      {clouds > 0.01 && (
        <Clouds texture={cloudPuff()} limit={160} frustumCulled={false}>
          {CLOUD_BANKS.map(({ at, seed }) => (
            <Cloud
              key={seed}
              seed={seed}
              position={[at[0] * extent, at[1] * extent, at[2] * extent]}
              segments={14}
              bounds={[extent * 0.3, extent * 0.05, extent * 0.18]}
              volume={extent * 0.7}
              smallestVolume={0.7}
              concentrate="inside"
              growth={0}
              speed={0}
              fade={extent * 0.5}
              opacity={0.85 * clouds}
              color="#FFFFFF"
            />
          ))}
        </Clouds>
      )}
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

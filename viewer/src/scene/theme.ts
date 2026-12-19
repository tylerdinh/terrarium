import fontUrl from "@fontsource/selawik/files/selawik-latin-400-normal.woff?url";

export interface Mood {
  skyTop: string;
  skyBottom: string;
  fog: string;
  hemisphereSky: string;
  hemisphereGround: string;
  hemisphereIntensity: number;
  sun: string;
  sunIntensity: number;
  edge: string;
  link: string;
  label: string;
}

export const day: Mood = {
  skyTop: "#3396F4",
  skyBottom: "#D4EAFE",
  fog: "#D4EAFE",
  hemisphereSky: "#D4EAFE",
  hemisphereGround: "#EAF4FB",
  hemisphereIntensity: 1.1,
  sun: "#FFF6E5",
  sunIntensity: 2,
  edge: "#86CAF5",
  link: "#2A8BE0",
  label: "#12314F",
};

export const night: Mood = {
  skyTop: "#245B8E",
  skyBottom: "#0E2A47",
  fog: "#0E2A47",
  hemisphereSky: "#3B78B5",
  hemisphereGround: "#0E2A47",
  hemisphereIntensity: 0.7,
  sun: "#CFE6FF",
  sunIntensity: 0.9,
  edge: "#86CAF5",
  link: "#9AD7FF",
  label: "#D4EAFE",
};

export const theme = {
  tile: "#EAF4FB",
  tileAlt: "#D3E6F6",
  base: "#FFFFFF",
  ink: "#12314F",
  inkMuted: "#5B7A94",
  head: "#F4F9FD",
  bubble: "#FFFFFF",
  bubbleOutline: "#BFE0F5",
  bubbleText: "#12314F",
  selected: "#FFFFFF",
  shadow: "#2A5C8A",
  font: fontUrl,
};

/**
 * Blends two moods, for dusk and dawn transitions.
 *
 * @param a The first mood.
 * @param b The second mood.
 * @param k How much of the second mood, from 0 to 1.
 * @returns The blended mood.
 */
export function blendMood(a: Mood, b: Mood, k: number): Mood {
  if (k <= 0) return a;
  if (k >= 1) return b;
  const color = (x: string, y: string) => {
    const channel = (hex: string, i: number) => parseInt(hex.slice(1 + i * 2, 3 + i * 2), 16);
    return "#" + [0, 1, 2].map((i) => Math.round(channel(x, i) + (channel(y, i) - channel(x, i)) * k).toString(16).padStart(2, "0")).join("");
  };
  const number = (x: number, y: number) => x + (y - x) * k;
  return {
    skyTop: color(a.skyTop, b.skyTop),
    skyBottom: color(a.skyBottom, b.skyBottom),
    fog: color(a.fog, b.fog),
    hemisphereSky: color(a.hemisphereSky, b.hemisphereSky),
    hemisphereGround: color(a.hemisphereGround, b.hemisphereGround),
    hemisphereIntensity: number(a.hemisphereIntensity, b.hemisphereIntensity),
    sun: color(a.sun, b.sun),
    sunIntensity: number(a.sunIntensity, b.sunIntensity),
    edge: k < 0.5 ? a.edge : b.edge,
    link: k < 0.5 ? a.link : b.link,
    label: k < 0.5 ? a.label : b.label,
  };
}

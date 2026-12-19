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

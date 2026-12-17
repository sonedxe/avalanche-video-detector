import { interpolate, spring } from "remotion";

export const C = {
  ink: "#060A12",
  ink2: "#0A1320",
  ink3: "#101C2E",
  panel: "rgba(12, 22, 37, 0.78)",
  panelSoft: "rgba(14, 25, 42, 0.55)",
  line: "rgba(244, 247, 251, 0.13)",
  lineStrong: "rgba(244, 247, 251, 0.26)",
  snow: "#F4F7FB",
  muted: "#9FB0C4",
  dim: "#62748A",
  ice: "#8BD8F7",
  blue: "#38BDF8",
  deep: "#1D4ED8",
  amber: "#F5B942",
  amber2: "#FFD27A",
  red: "#F2545B",
  green: "#4ADE80",
} as const;

export const F = {
  serif: '"Fraunces Variable", Georgia, serif',
  sans: '"Inter Variable", system-ui, -apple-system, sans-serif',
  mono: '"JetBrains Mono Variable", ui-monospace, monospace',
} as const;

export const clamp01 = (x: number) => Math.max(0, Math.min(1, x));
export const easeOut = (x: number) => 1 - Math.pow(1 - clamp01(x), 3);
export const easeInOut = (x: number) => {
  const t = clamp01(x);
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
};

/** Progreso 0..1 entre los frames a y b. */
export const prog = (frame: number, a: number, b: number) =>
  interpolate(frame, [a, b], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

/** Aparición suave con desplazamiento vertical. */
export const appear = (frame: number, start: number, dur = 18, dy = 26) => {
  const p = easeOut(prog(frame, start, start + dur));
  return {
    opacity: p,
    transform: `translateY(${(1 - p) * dy}px)`,
  } as const;
};

/** Aparición con pop tipo spring (para chips, tarjetas, iconos). */
export const pop = (frame: number, fps: number, start: number, damping = 16) => {
  const s = spring({
    frame: frame - start,
    fps,
    config: { damping, mass: 0.65, stiffness: 130 },
  });
  return {
    opacity: clamp01(s),
    transform: `scale(${0.86 + 0.14 * s})`,
  } as const;
};

/** Opacidad de escena con fade-in y fade-out. */
export const sceneFade = (
  frame: number,
  duration: number,
  inFrames = 12,
  outFrames = 12
) =>
  Math.min(
    interpolate(frame, [0, inFrames], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }),
    interpolate(frame, [duration - outFrames, duration], [1, 0], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    })
  );

export const fmtInt = (n: number) => Math.round(n).toLocaleString("es-PE").replace(/,/g, " ").replace(/\u00A0/g, " ");

/** Contador numérico suavizado entre dos valores. */
export const countUp = (frame: number, start: number, dur: number, from: number, to: number, decimals = 0) => {
  const p = easeOut(prog(frame, start, start + dur));
  const v = from + (to - from) * p;
  return decimals === 0 ? fmtInt(v) : v.toFixed(decimals);
};

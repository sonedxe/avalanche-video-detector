import React from "react";
import { C, F } from "../theme";

export const Panel: React.FC<{
  children?: React.ReactNode;
  style?: React.CSSProperties;
  glow?: string;
  padding?: number | string;
  radius?: number;
}> = ({ children, style, glow, padding = 30, radius = 22 }) => (
  <div
    style={{
      position: "relative",
      background: "linear-gradient(160deg, rgba(17,30,49,0.86), rgba(8,15,26,0.86))",
      border: `1px solid ${glow ?? C.line}`,
      borderRadius: radius,
      padding,
      boxShadow: glow
        ? `0 0 0 1px ${glow}, 0 24px 70px rgba(0,0,0,0.45)`
        : "0 22px 60px rgba(0,0,0,0.38)",
      backdropFilter: "blur(10px)",
      overflow: "hidden",
      ...style,
    }}
  >
    {children}
  </div>
);

export const Pill: React.FC<{
  children: React.ReactNode;
  color?: string;
  bg?: string;
  border?: string;
  style?: React.CSSProperties;
}> = ({ children, color = C.ice, bg = "rgba(125,211,252,0.08)", border = "rgba(125,211,252,0.26)", style }) => (
  <span
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 8,
      padding: "7px 14px",
      borderRadius: 999,
      border: `1px solid ${border}`,
      background: bg,
      color,
      fontFamily: F.mono,
      fontSize: 16,
      letterSpacing: 1.2,
      textTransform: "uppercase",
      whiteSpace: "nowrap",
      ...style,
    }}
  >
    {children}
  </span>
);

export const Kicker: React.FC<{ children: React.ReactNode; color?: string; style?: React.CSSProperties }> = ({
  children,
  color = C.ice,
  style,
}) => (
  <div
    style={{
      display: "flex",
      alignItems: "center",
      gap: 14,
      fontFamily: F.mono,
      fontSize: 17,
      letterSpacing: 3,
      textTransform: "uppercase",
      color,
      ...style,
    }}
  >
    <span style={{ width: 34, height: 1.5, background: color, display: "inline-block", opacity: 0.8 }} />
    {children}
  </div>
);

export const Heading: React.FC<{
  children: React.ReactNode;
  size?: number;
  style?: React.CSSProperties;
}> = ({ children, size = 68, style }) => (
  <div
    style={{
      fontFamily: F.serif,
      fontSize: size,
      fontWeight: 520,
      letterSpacing: -1.4,
      lineHeight: 1.02,
      color: C.snow,
      ...style,
    }}
  >
    {children}
  </div>
);

export const SmallLabel: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({
  children,
  style,
}) => (
  <div
    style={{
      fontFamily: F.mono,
      fontSize: 15,
      letterSpacing: 1.8,
      textTransform: "uppercase",
      color: C.dim,
      ...style,
    }}
  >
    {children}
  </div>
);

/** Tarjeta de escena con activación secuencial (borde iluminado). */
export const ActiveCard: React.FC<{
  active: number; // 0..1
  children?: React.ReactNode;
  style?: React.CSSProperties;
  padding?: number | string;
  radius?: number;
}> = ({ active, children, style, padding = 30, radius = 22 }) => (
  <div
    style={{
      position: "relative",
      background: `linear-gradient(160deg, rgba(${18 + 8 * active},${34 + 14 * active},${55 + 18 * active},${0.66 + 0.2 * active}), rgba(8,15,26,${0.68 + 0.2 * active}))`,
      border: `1px solid rgba(${Math.round(120 + 60 * active)},${Math.round(160 + 55 * active)},${Math.round(190 + 45 * active)},${0.12 + 0.34 * active})`,
      borderRadius: radius,
      padding,
      boxShadow: `0 24px 70px rgba(0,0,0,${0.32 + 0.14 * active}), 0 0 ${46 * active}px rgba(56,189,248,${0.14 * active})`,
      backdropFilter: "blur(10px)",
      overflow: "hidden",
      ...style,
    }}
  >
    {children}
  </div>
);

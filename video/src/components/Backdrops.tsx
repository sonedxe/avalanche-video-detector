import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { C, F, clamp01, easeInOut, easeOut, prog } from "../theme";

/** Campo de curvas de nivel topográficas animadas (SVG procedural). */
export const ContourField: React.FC<{
  opacity?: number;
  color?: string;
  drift?: number;
  seed?: number;
}> = ({ opacity = 0.5, color = C.ice, drift = 0.0018, seed = 0 }) => {
  const frame = useCurrentFrame();
  const lines: string[] = [];
  const rows = 26;
  for (let r = 0; r < rows; r++) {
    const baseY = 40 + r * 42;
    const amp = 16 + 12 * Math.sin(r * 0.55 + seed);
    const phase = r * 0.62 + seed + frame * drift;
    const pts: string[] = [];
    for (let x = -80; x <= 2000; x += 70) {
      const y =
        baseY +
        amp * Math.sin(x * 0.0031 + phase) +
        0.45 * amp * Math.cos(x * 0.0074 - r * 0.4 + phase * 0.6) +
        18 * Math.sin(x * 0.0011 + r * 0.23 + seed);
      pts.push(`${x},${y.toFixed(1)}`);
    }
    lines.push(`M ${pts.join(" L ")}`);
  }
  return (
    <svg
      viewBox="0 0 1920 1080"
      style={{ position: "absolute", inset: 0, width: "100%", height: "100%", opacity }}
    >
      <g fill="none" stroke={color} strokeWidth={1.1} strokeOpacity={0.5}>
        {lines.map((d, i) => (
          <path key={i} d={d} />
        ))}
      </g>
    </svg>
  );
};

/** Fondo editorial oscuro con rejilla tenue y resplandores. */
export const EditorialBackdrop: React.FC<{
  glow?: "ice" | "amber" | "dual";
  contours?: boolean;
  seed?: number;
  gridOpacity?: number;
}> = ({ glow = "dual", contours = true, seed = 0, gridOpacity = 0.05 }) => {
  return (
    <AbsoluteFill style={{ background: C.ink, overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(1200px 760px at 12% 0%, rgba(29,78,216,0.16), transparent 60%), radial-gradient(1000px 700px at 92% 12%, rgba(56,189,248,0.10), transparent 62%), radial-gradient(900px 600px at 50% 110%, rgba(245,185,66,0.06), transparent 60%)",
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage:
            "linear-gradient(rgba(244,247,251,0.55) 1px, transparent 1px), linear-gradient(90deg, rgba(244,247,251,0.55) 1px, transparent 1px)",
          backgroundSize: "120px 120px",
          opacity: gridOpacity,
          maskImage: "radial-gradient(ellipse at 50% 45%, black 20%, transparent 78%)",
          WebkitMaskImage: "radial-gradient(ellipse at 50% 45%, black 20%, transparent 78%)",
        }}
      />
      {contours ? <ContourField opacity={0.34} color={glow === "amber" ? C.amber : C.ice} seed={seed} /> : null}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at 50% 48%, rgba(0,0,0,0) 46%, rgba(3,6,12,0.55) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};

const Stars: React.FC<{ frame: number; variant: "night" | "dawn" }> = ({ frame, variant }) => {
  if (variant === "dawn") return null;
  const stars = [];
  for (let i = 0; i < 90; i++) {
    const x = (i * 1973 + 311) % 1960 - 20;
    const y = (i * 911 + 73) % 520;
    const r = 0.7 + ((i * 37) % 13) / 8;
    const tw = 0.45 + 0.45 * Math.sin(frame * 0.035 + i * 1.3);
    stars.push(<circle key={i} cx={x} cy={y} r={r} fill="#DCEBFA" opacity={tw * 0.8} />);
  }
  return <g>{stars}</g>;
};

const snowCap = (x: number, y: number, spread: number, drop: number) =>
  `M ${x} ${y} L ${x - spread * 0.55} ${y + drop * 0.8} L ${x - spread * 0.2} ${y + drop * 0.55} L ${x + spread * 0.05} ${y + drop} L ${x + spread * 0.3} ${y + drop * 0.5} L ${x + spread * 0.62} ${y + drop * 0.86} Z`;

/** Escena de montaña andina ilustrada por código (apertura y cierre). */
export const MountainScene: React.FC<{
  variant: "night" | "dawn";
  durationFrames: number;
  avStart?: number;
  children?: React.ReactNode;
}> = ({ variant, durationFrames, avStart = -1, children }) => {
  const frame = useCurrentFrame();
  const p = clamp01(frame / durationFrames);
  const e = easeInOut(p);
  const scale = 1.035 + 0.055 * e;
  const shiftX = -14 + 26 * e;
  const isDawn = variant === "dawn";

  // Pluma de avalancha (ilustrativa) en la ladera lejana
  const avP = avStart >= 0 ? prog(frame, avStart, avStart + 250) : 0;
  const plume: React.ReactNode[] = [];
  if (avP > 0 && avP < 1) {
    for (let i = 0; i < 28; i++) {
      const delay = (i % 7) * 0.055 + (i % 3) * 0.03;
      const pi = clamp01((avP - delay) / (1 - delay));
      const wob = Math.sin(i * 2.1 + pi * 7) * (8 + pi * 18);
      const x = 1324 + 138 * pi + wob;
      const y = 492 + 176 * Math.pow(pi, 1.18) - 12 * Math.sin(pi * Math.PI) + ((i % 5) - 2) * 7;
      const r = 5 + 26 * pi + (i % 4) * 4;
      const op = Math.sin(Math.PI * Math.pow(pi, 0.85)) * 0.3;
      plume.push(
        <circle key={i} cx={x} cy={y} r={r} fill="url(#powder)" opacity={Math.max(0, op)} />
      );
    }
    // Nube de polvo que se expande al pie de la ladera
    const base = clamp01((avP - 0.32) / 0.68);
    plume.push(
      <ellipse
        key="base"
        cx={1392 + 50 * base}
        cy={630 - 8 * base}
        rx={26 + 112 * base}
        ry={10 + 30 * base}
        fill="url(#powder)"
        opacity={0.34 * Math.sin(Math.PI * Math.pow(base, 0.7))}
      />
    );
  }

  // Nieve/partículas en el aire
  const flakes = [];
  for (let i = 0; i < 70; i++) {
    const sp = 0.45 + (i % 5) * 0.24;
    const x = ((i * 173 + frame * (0.25 + sp * 0.45)) % 2100) - 90;
    const y = ((i * 131 + frame * sp * 1.15) % 1180) - 50;
    const r = 0.9 + ((i * 29) % 10) / 5.5;
    const op = 0.16 + ((i * 13) % 10) / 32;
    flakes.push(<circle key={i} cx={x} cy={y} r={r} fill={isDawn ? "#FFE6C4" : "#DCEEFD"} opacity={op} />);
  }

  // Nubes suaves en HTML (gradientes, sin filtros costosos)
  const cloud1x = -220 + (p * 220 + Math.sin(frame * 0.006) * 26);
  const cloud2x = 620 - p * 180 + Math.cos(frame * 0.005) * 30;
  const cloud3x = 1120 + p * 90;

  return (
    <AbsoluteFill style={{ overflow: "hidden", background: "#03060C" }}>
      <AbsoluteFill
        style={{
          transform: `scale(${scale}) translateX(${shiftX}px)`,
          transformOrigin: "50% 55%",
        }}
      >
        <svg viewBox="0 0 1920 1080" style={{ width: "100%", height: "100%", position: "absolute" }}>
          <defs>
            <linearGradient id={`sky-${variant}`} x1="0" y1="0" x2="0" y2="1">
              {isDawn ? (
                <>
                  <stop offset="0%" stopColor="#050B17" />
                  <stop offset="34%" stopColor="#0E2038" />
                  <stop offset="58%" stopColor="#2C4563" />
                  <stop offset="74%" stopColor="#7A5C63" />
                  <stop offset="84%" stopColor="#D18E62" />
                  <stop offset="92%" stopColor="#5B4A58" />
                  <stop offset="100%" stopColor="#0A1422" />
                </>
              ) : (
                <>
                  <stop offset="0%" stopColor="#02050C" />
                  <stop offset="32%" stopColor="#071322" />
                  <stop offset="62%" stopColor="#0F2A40" />
                  <stop offset="80%" stopColor="#1D4258" />
                  <stop offset="92%" stopColor="#12293B" />
                  <stop offset="100%" stopColor="#071018" />
                </>
              )}
            </linearGradient>
            <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#DFF1FF" stopOpacity="0.55" />
              <stop offset="45%" stopColor="#9DD0F0" stopOpacity="0.16" />
              <stop offset="100%" stopColor="#9DD0F0" stopOpacity="0" />
            </radialGradient>
            <radialGradient id="sunGlow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFD9A3" stopOpacity="0.75" />
              <stop offset="38%" stopColor="#F3A866" stopOpacity="0.28" />
              <stop offset="100%" stopColor="#F3A866" stopOpacity="0" />
            </radialGradient>
            <linearGradient id="mFar" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={isDawn ? "#43607F" : "#33566F"} />
              <stop offset="100%" stopColor={isDawn ? "#1C3048" : "#16293D"} />
            </linearGradient>
            <linearGradient id="mMid" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={isDawn ? "#27405A" : "#1B3A54"} />
              <stop offset="100%" stopColor={isDawn ? "#122236" : "#0F2136"} />
            </linearGradient>
            <linearGradient id="mNear" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={isDawn ? "#122035" : "#0A192B"} />
              <stop offset="100%" stopColor="#050C16" />
            </linearGradient>
            <linearGradient id="fog" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#C7E2F4" stopOpacity="0" />
              <stop offset="50%" stopColor="#C7E2F4" stopOpacity={isDawn ? "0.15" : "0.11"} />
              <stop offset="100%" stopColor="#C7E2F4" stopOpacity="0" />
            </linearGradient>
            <radialGradient id="powder" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stopColor="#FFFFFF" stopOpacity="0.95" />
              <stop offset="45%" stopColor="#DCEFFA" stopOpacity="0.55" />
              <stop offset="100%" stopColor="#DCEFFA" stopOpacity="0" />
            </radialGradient>
          </defs>

          <rect x="0" y="0" width="1920" height="1080" fill={`url(#sky-${variant})`} />
          <Stars frame={frame} variant={variant} />

          {isDawn ? (
            <>
              <circle cx="1390" cy="712" r="360" fill="url(#sunGlow)" />
              <circle cx="1390" cy="712" r="46" fill="#FFE1B4" opacity="0.86" />
            </>
          ) : (
            <>
              <circle cx="1505" cy="208" r="260" fill="url(#moonGlow)" />
              <circle cx="1492" cy="196" r="44" fill="#EAF4FF" opacity="0.92" />
              <circle cx="1508" cy="182" r="9" fill="#C9DFF2" opacity="0.35" />
              <circle cx="1480" cy="212" r="12" fill="#C9DFF2" opacity="0.28" />
            </>
          )}

          {/* Cordillera lejana */}
          <g>
            <path
              d="M -60 704 L 110 612 L 250 652 L 405 552 L 548 642 L 720 532 L 884 628 L 1042 516 L 1180 598 L 1318 482 L 1470 612 L 1628 530 L 1786 620 L 1980 558 L 1980 1080 L -60 1080 Z"
              fill="url(#mFar)"
            />
            <path d={snowCap(405, 552, 96, 46)} fill="#E6F2FB" opacity="0.85" />
            <path d={snowCap(720, 532, 112, 52)} fill="#E6F2FB" opacity="0.88" />
            <path d={snowCap(1042, 516, 104, 48)} fill="#E6F2FB" opacity="0.85" />
            <path d={snowCap(1318, 482, 128, 58)} fill="#EDF6FD" opacity="0.94" />
            <path d={snowCap(1628, 530, 98, 46)} fill="#E6F2FB" opacity="0.82" />
            {/* Sombra de la ladera para dar volumen */}
            <path d="M 1318 482 L 1368 566 L 1350 610 L 1428 668 L 1518 700 L 1470 612 Z" fill="#0B1E30" opacity="0.35" />
            {plume}
          </g>

          {/* Niebla intermedia */}
          <rect x="0" y="560" width="1920" height="230" fill="url(#fog)" />

          {/* Cordillera media */}
          <g>
            <path
              d="M -60 790 L 90 720 L 260 770 L 470 672 L 650 760 L 830 688 L 1010 762 L 1210 676 L 1410 758 L 1580 700 L 1760 768 L 1980 706 L 1980 1080 L -60 1080 Z"
              fill="url(#mMid)"
            />
            <path d={snowCap(470, 672, 124, 54)} fill="#DDECF8" opacity="0.72" />
            <path d={snowCap(830, 688, 112, 46)} fill="#DDECF8" opacity="0.68" />
            <path d={snowCap(1210, 676, 138, 58)} fill="#E8F3FB" opacity="0.82" />
            <path d={snowCap(1580, 700, 108, 46)} fill="#DDECF8" opacity="0.66" />
          </g>

          <rect x="0" y="760" width="1920" height="260" fill="url(#fog)" />

          {/* Cordillera cercana */}
          <g>
            <path
              d="M -60 920 L 160 840 L 390 892 L 610 812 L 840 888 L 1090 822 L 1330 892 L 1580 836 L 1800 894 L 1980 856 L 1980 1080 L -60 1080 Z"
              fill="url(#mNear)"
            />
            <path d={snowCap(610, 812, 148, 62)} fill="#CFE2F2" opacity="0.55" />
            <path d={snowCap(1090, 822, 142, 56)} fill="#CFE2F2" opacity="0.5" />
            <path d={snowCap(1580, 836, 128, 52)} fill="#CFE2F2" opacity="0.48" />
          </g>

          {/* Cresta en primer plano con cámara de monitoreo */}
          <g>
            <path
              d="M -60 1080 L -60 902 L 120 862 L 330 800 L 512 786 L 700 834 L 890 878 L 1120 934 L 1390 986 L 1700 1032 L 1980 1062 L 1980 1080 Z"
              fill="#04090F"
            />
            <path
              d="M -60 902 L 120 862 L 330 800 L 512 786 L 700 834"
              fill="none"
              stroke={isDawn ? "#7A5C52" : "#24425A"}
              strokeWidth="2.5"
              opacity="0.55"
            />
            {/* Poste y cámara */}
            <g>
              <rect x="500" y="612" width="7" height="182" fill="#02060B" />
              <rect x="486" y="792" width="34" height="7" rx="3" fill="#02060B" />
              <g transform="translate(460,554)">
                <rect x="-10" y="-8" width="82" height="14" rx="4" fill="#03070D" />
                <rect x="0" y="0" width="66" height="44" rx="8" fill="#050C15" stroke="#1F3B53" strokeWidth="1.6" />
                <rect x="54" y="9" width="26" height="26" rx="6" fill="#071520" stroke="#35617C" strokeWidth="1.6" />
                <circle cx="67" cy="22" r="7" fill="#0C2538" stroke="#6FB7DA" strokeWidth="1.2" opacity="0.85" />
                <circle cx="13" cy="13" r="3.1" fill="#FF5A60" opacity={0.35 + 0.65 * (Math.sin(frame * 0.14) > 0.1 ? 1 : 0.15)} />
                <path d="M 10 46 L 18 62 L 8 62 Z" fill="#050C15" />
              </g>
              {/* Cable que baja por el poste */}
              <path d="M 486 610 C 470 660, 480 700, 494 760" stroke="#0A1826" strokeWidth="2.4" fill="none" opacity="0.8" />
            </g>
          </g>

          <g>{flakes}</g>
        </svg>

        {/* Nubes suaves en HTML */}
        <div
          style={{
            position: "absolute",
            left: cloud1x,
            top: isDawn ? 520 : 430,
            width: 980,
            height: 210,
            borderRadius: "50%",
            background: isDawn
              ? "radial-gradient(ellipse at center, rgba(255,205,160,0.20), transparent 68%)"
              : "radial-gradient(ellipse at center, rgba(190,220,240,0.17), transparent 68%)",
            filter: "blur(6px)",
          }}
        />
        <div
          style={{
            position: "absolute",
            left: cloud2x,
            top: isDawn ? 400 : 330,
            width: 860,
            height: 180,
            borderRadius: "50%",
            background: isDawn
              ? "radial-gradient(ellipse at center, rgba(220,180,170,0.14), transparent 68%)"
              : "radial-gradient(ellipse at center, rgba(180,215,240,0.13), transparent 68%)",
            filter: "blur(8px)",
          }}
        />
        <div
          style={{
            position: "absolute",
            left: cloud3x,
            top: 120,
            width: 720,
            height: 150,
            borderRadius: "50%",
            background: "radial-gradient(ellipse at center, rgba(210,230,245,0.09), transparent 70%)",
            filter: "blur(8px)",
          }}
        />
      </AbsoluteFill>

      {/* Gradiente de legibilidad */}
      <AbsoluteFill
        style={{
          background: isDawn
            ? "linear-gradient(90deg, rgba(3,7,13,0.86) 0%, rgba(3,7,13,0.52) 42%, rgba(3,7,13,0.05) 72%), linear-gradient(0deg, rgba(3,7,13,0.82) 0%, transparent 45%)"
            : "linear-gradient(90deg, rgba(2,5,11,0.82) 0%, rgba(2,5,11,0.42) 40%, rgba(2,5,11,0.0) 68%), linear-gradient(0deg, rgba(2,5,11,0.78) 0%, transparent 42%)",
        }}
      />
      {children}
    </AbsoluteFill>
  );
};

/** Etiqueta pequeña de transparencia para ilustraciones generadas por código/IA. */
export const IllustrationTag: React.FC<{ text?: string; style?: React.CSSProperties }> = ({
  text = "Ilustración animada · generada con IA",
  style,
}) => (
  <div
    style={{
      position: "absolute",
      left: 76,
      bottom: 92,
      zIndex: 55,
      fontFamily: F.mono,
      fontSize: 14,
      letterSpacing: 1.8,
      textTransform: "uppercase",
      color: "rgba(244,247,251,0.62)",
      padding: "7px 13px",
      borderRadius: 999,
      border: "1px solid rgba(244,247,251,0.18)",
      background: "rgba(4,8,15,0.5)",
      backdropFilter: "blur(8px)",
      ...style,
    }}
  >
    {text}
  </div>
);

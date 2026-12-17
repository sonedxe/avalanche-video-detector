import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { timeline } from "../timeline";
import { C, F, easeOut, prog } from "../theme";

export const Preload: React.FC = () => (
  <>
    <Img src={staticFile("grain.png")} style={{ position: "absolute", width: 1, height: 1, opacity: 0 }} />
    <Img src={staticFile("paper_dark.png")} style={{ position: "absolute", width: 1, height: 1, opacity: 0 }} />
  </>
);

export const Grain: React.FC = () => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        zIndex: 90,
        opacity: 0.085,
        mixBlendMode: "overlay",
        backgroundImage: `url(${staticFile("grain.png")})`,
        backgroundRepeat: "repeat",
        backgroundSize: "460px 460px",
        backgroundPosition: `${(frame * 37) % 460}px ${(frame * 91) % 460}px`,
      }}
    />
  );
};

export const Vignette: React.FC = () => (
  <AbsoluteFill
    style={{
      pointerEvents: "none",
      zIndex: 88,
      background:
        "radial-gradient(ellipse at 50% 46%, rgba(0,0,0,0) 40%, rgba(2,5,10,0.34) 78%, rgba(2,5,10,0.62) 100%)",
    }}
  />
);

export const TopChrome: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const scene =
    timeline.scenes.find((s) => frame >= s.startFrame && frame < s.startFrame + s.durationFrames) ??
    timeline.scenes[timeline.scenes.length - 1];
  const local = frame - scene.startFrame;

  if (scene.id === "creditos") return null;

  let opacity: number;
  if (scene.id === "hook") {
    opacity = prog(local, 250, 285);
  } else {
    opacity = Math.min(
      interpolate(local, [0, 16], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
      interpolate(local, [scene.durationFrames - 16, scene.durationFrames], [1, 0], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    );
  }
  const showHookChrome = scene.id === "hook";
  const totalChapters = timeline.scenes.length - 2; // sin hook ni créditos
  const chapMatch = scene.chapter.match(/^(\d+)\s*·\s*(.*)$/);
  const rightLabel =
    showHookChrome
      ? "Prólogo"
      : chapMatch
      ? `${chapMatch[1]} / ${String(totalChapters).padStart(2, "0")} · ${chapMatch[2]}`
      : scene.chapter;

  return (
    <>
      <div
        style={{
          position: "absolute",
          top: 42,
          left: 74,
          right: 74,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          zIndex: 60,
          opacity: opacity * 0.9,
          fontFamily: F.mono,
          fontSize: 16,
          letterSpacing: 2.6,
          color: "rgba(244,247,251,0.72)",
          textTransform: "uppercase",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: 99,
              background: C.amber,
              boxShadow: `0 0 14px ${C.amber}`,
              display: "inline-block",
            }}
          />
          UNMSM · Tesis de pregrado
        </div>
        <div style={{ color: "rgba(244,247,251,0.82)" }}>{rightLabel}</div>
      </div>
      {/* Línea de progreso general */}
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 0,
          height: 4,
          zIndex: 92,
          background: "rgba(255,255,255,0.06)",
        }}
      >
        <div
          style={{
            height: "100%",
            width: `${(frame / Math.max(1, durationInFrames - 1)) * 100}%`,
            background: `linear-gradient(90deg, ${C.blue}, ${C.ice} 55%, ${C.amber})`,
            opacity: 0.8,
          }}
        />
      </div>
    </>
  );
};

export const Captions: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const t = frame / fps;
  const cap = timeline.captions.find((c) => t >= c.start && t <= c.end);
  if (!cap) return null;
  const inP = easeOut(prog(t, cap.start - 0.08, cap.start + 0.1));
  const outP = 1 - prog(t, cap.end - 0.1, cap.end + 0.04);
  const opacity = Math.min(inP, outP);
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 42,
        display: "flex",
        justifyContent: "center",
        zIndex: 80,
        opacity,
        pointerEvents: "none",
      }}
    >
      <div
        style={{
          maxWidth: 1620,
          padding: "13px 30px 15px",
          borderRadius: 18,
          background: "rgba(4, 8, 15, 0.78)",
          border: "1px solid rgba(244,247,251,0.12)",
          boxShadow: "0 18px 50px rgba(0,0,0,0.45)",
          backdropFilter: "blur(14px)",
          fontFamily: F.sans,
          fontSize: 32,
          lineHeight: 1.32,
          fontWeight: 500,
          letterSpacing: 0.1,
          color: C.snow,
          textAlign: "center",
        }}
      >
        {cap.words.map((w, i) => {
          const active = t >= w.start - 0.04 && t <= w.end + 0.06;
          const spoken = t > w.end + 0.06;
          return (
            <span
              key={i}
              style={{
                color: active ? C.amber2 : spoken ? C.snow : "rgba(244,247,251,0.72)",
                fontWeight: active ? 750 : 500,
                textShadow: active ? `0 0 22px rgba(245,185,66,0.35)` : "none",
              }}
            >
              {w.text}{" "}
            </span>
          );
        })}
      </div>
    </div>
  );
};

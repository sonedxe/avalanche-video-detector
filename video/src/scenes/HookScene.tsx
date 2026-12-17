import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { IllustrationTag, MountainScene } from "../components/Backdrops";
import { C, F, appear, clamp01, easeOut, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

export const HookScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 22, 20);

  const tCam = Math.round((cue(scene, "camaras", 6.3) - 0.15) * FPS);
  const tMirar = Math.round((cue(scene, "Pero alguien", 9.2) - 0.15) * FPS);
  const tTitle = Math.round((cue(scene, "Y si una", 11.8) - 0.3) * FPS);
  const avStart = Math.round((cue(scene, "avalancha", 3.0) - 0.2) * FPS);

  const titleOut = 1 - prog(frame, dur - 36, dur - 16);
  const camOp = Math.min(easeOut(prog(frame, tCam, tCam + 16)), 1 - prog(frame, tMirar - 6, tMirar + 10));
  const mirarOp = Math.min(easeOut(prog(frame, tMirar, tMirar + 16)), 1 - prog(frame, tTitle - 10, tTitle + 6));
  const titleP = appear(frame, tTitle, 26, 40);

  const timecodeTotal = 14 * 3600 + 32 * 60 + 7 + Math.floor(frame / fps);
  const hh = String(Math.floor(timecodeTotal / 3600)).padStart(2, "0");
  const mm = String(Math.floor((timecodeTotal % 3600) / 60)).padStart(2, "0");
  const ss = String(timecodeTotal % 60).padStart(2, "0");

  const line1 = appear(frame, tTitle + 4, 22, 34);
  const line2 = appear(frame, tTitle + 14, 22, 38);
  const sub = appear(frame, tTitle + 30, 22, 20);
  const blink = Math.sin(frame * 0.16) > 0;

  return (
    <AbsoluteFill style={{ opacity }}>
      <MountainScene variant="night" durationFrames={dur} avStart={avStart} />

      {/* Barras cinematográficas */}
      <div style={{ position: "absolute", left: 0, right: 0, top: 0, height: 84, background: "rgba(1,3,7,0.88)", zIndex: 30 }} />
      <div style={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 84, background: "rgba(1,3,7,0.9)", zIndex: 30 }} />

      {/* Kicker inicial */}
      <div
        style={{
          position: "absolute",
          left: 132,
          top: 182,
          ...appear(frame, 18, 26, 18),
          opacity: appear(frame, 18, 26, 18).opacity * (1 - prog(frame, tMirar - 10, tMirar + 6)) * titleOut,
          fontFamily: F.mono,
          fontSize: 18,
          letterSpacing: 3.4,
          color: C.ice,
          textTransform: "uppercase",
          display: "flex",
          alignItems: "center",
          gap: 14,
          zIndex: 35,
        }}
      >
        <span style={{ width: 44, height: 1.5, background: C.ice }} />
        Un video documental · Tesis de pregrado
      </div>

      {/* Chip HUD de cámara */}
      <div
        style={{
          position: "absolute",
          left: 660,
          top: 468,
          zIndex: 35,
          opacity: camOp,
          transform: `translateY(${(1 - camOp) * 14}px)`,
          background: "rgba(4,9,16,0.68)",
          border: "1px solid rgba(139,216,247,0.32)",
          borderRadius: 16,
          padding: "16px 20px",
          backdropFilter: "blur(10px)",
          display: "flex",
          alignItems: "center",
          gap: 16,
          boxShadow: "0 18px 50px rgba(0,0,0,0.45)",
        }}
      >
        <span
          style={{
            width: 10,
            height: 10,
            borderRadius: 99,
            background: C.red,
            boxShadow: blink ? "0 0 16px rgba(242,84,91,0.95)" : "none",
            opacity: blink ? 1 : 0.35,
            display: "inline-block",
          }}
        />
        <div>
          <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2, color: C.ice, textTransform: "uppercase" }}>
            Cámara de montaña · 24/7
          </div>
          <div style={{ fontFamily: F.mono, fontSize: 22, color: C.snow, marginTop: 4, letterSpacing: 1.5 }}>
            {hh}:{mm}:{ss}:{String(frame % 30).padStart(2, "0")}
          </div>
        </div>
        {/* Línea guía hacia la cámara */}
        <svg width="120" height="90" style={{ position: "absolute", left: -112, top: 34, overflow: "visible" }}>
          <path d="M 112 14 L 44 14 L 6 52" stroke="rgba(139,216,247,0.55)" strokeWidth="1.6" fill="none" />
          <circle cx="6" cy="52" r="4" fill="none" stroke={C.ice} strokeWidth="1.6" />
        </svg>
      </div>

      {/* Frase puente */}
      <div
        style={{
          position: "absolute",
          left: 132,
          top: 610,
          zIndex: 36,
          opacity: mirarOp,
          transform: `translateY(${(1 - mirarOp) * 20}px)`,
          fontFamily: F.serif,
          fontStyle: "italic",
          fontWeight: 420,
          fontSize: 64,
          lineHeight: 1.12,
          color: C.snow,
          textShadow: "0 12px 40px rgba(0,0,0,0.65)",
          maxWidth: 860,
        }}
      >
        Alguien tiene que
        <br />
        estar <span style={{ color: C.amber2 }}>mirando.</span>
      </div>

      {/* Título */}
      <div
        style={{
          position: "absolute",
          left: 130,
          top: 254,
          zIndex: 37,
          opacity: titleP.opacity * titleOut,
        }}
      >
        <div
          style={{
            ...appear(frame, tTitle, 20, 16),
            fontFamily: F.mono,
            fontSize: 18,
            letterSpacing: 3.6,
            color: C.ice,
            textTransform: "uppercase",
            display: "flex",
            alignItems: "center",
            gap: 14,
            marginBottom: 22,
          }}
        >
          <span style={{ width: 42, height: 1.5, background: C.ice }} />
          Detección de avalanchas en video · Tesis UNMSM
        </div>
        <div
          style={{
            ...line1,
            fontFamily: F.serif,
            fontSize: 158,
            fontWeight: 430,
            letterSpacing: -4.5,
            lineHeight: 0.9,
            color: C.snow,
            textShadow: "0 22px 60px rgba(0,0,0,0.55)",
          }}
        >
          Cuando la montaña
        </div>
        <div
          style={{
            ...line2,
            fontFamily: F.serif,
            fontStyle: "italic",
            fontSize: 168,
            fontWeight: 460,
            letterSpacing: -4,
            lineHeight: 0.98,
            color: C.amber2,
            textShadow: "0 22px 70px rgba(0,0,0,0.55)",
            marginLeft: 6,
          }}
        >
          se mueve
        </div>
        <div
          style={{
            ...sub,
            display: "flex",
            alignItems: "center",
            gap: 18,
            marginTop: 30,
          }}
        >
          <span style={{ width: 54, height: 1.5, background: "rgba(244,247,251,0.5)" }} />
          <span
            style={{
              fontFamily: F.sans,
              fontSize: 29,
              fontWeight: 400,
              letterSpacing: 0.2,
              color: "rgba(234,241,248,0.9)",
            }}
          >
            Aprender a detectar avalanchas con aprendizaje profundo
          </span>
        </div>
      </div>

      <IllustrationTag style={{ opacity: titleOut }} />
    </AbsoluteFill>
  );
};

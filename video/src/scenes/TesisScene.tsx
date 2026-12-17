import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { EditorialBackdrop } from "../components/Backdrops";
import { Heading, Kicker, Panel, Pill, SmallLabel } from "../components/UI";
import { C, F, appear, clamp01, easeOut, pop, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

const BULLETS = [
  { key: "disenar", n: "01", t: "Un modelo de aprendizaje profundo con transfer learning", c: C.ice },
  { key: "detecte", n: "02", t: "Detectar avalanchas en secuencias de vídeo", c: C.ice },
  { key: "evaluar", n: "03", t: "Medir eventos y reducir las falsas alarmas", c: C.amber },
];

export const TesisScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 14, 14);

  const tSin = Math.round((cue(scene, "Sin asumir", 12.0) - 0.25) * FPS);
  const statement = appear(frame, tSin, 22, 26);
  const rowsDim = 1 - prog(frame, tSin - 12, tSin + 2);

  const titleCard = appear(frame, 22, 26, 30);

  return (
    <AbsoluteFill style={{ opacity }}>
      <EditorialBackdrop seed={1.3} />

      {/* Columna izquierda */}
      <div style={{ position: "absolute", left: 128, top: 168, width: 900 }}>
        <div style={appear(frame, 6, 18, 14)}>
          <Kicker>La pregunta</Kicker>
        </div>
        <div style={{ marginTop: 26 }}>
          {[
            { txt: "¿Puede un modelo", style: { fontStyle: "normal", color: C.snow }, delay: 12 },
            { txt: "aprender a ver", style: { fontStyle: "normal", color: C.snow }, delay: 22 },
            { txt: "una avalancha?", style: { fontStyle: "italic", color: C.amber2 }, delay: 34 },
          ].map((l, i) => (
            <div
              key={i}
              style={{
                ...appear(frame, l.delay, 24, 34),
                fontFamily: F.serif,
                fontSize: 104,
                fontWeight: 480,
                letterSpacing: -3,
                lineHeight: 0.98,
                ...l.style,
              }}
            >
              {l.txt}
            </div>
          ))}
        </div>

        {/* Objetivos */}
        <div style={{ marginTop: 46, display: "flex", flexDirection: "column", gap: 16, opacity: rowsDim }}>
          {BULLETS.map((b, i) => {
            const start = Math.round((cue(scene, b.key, 2.5 + i * 2.2) - 0.15) * FPS);
            const row = appear(frame, start, 18, 18);
            const active = frame >= start && frame < start + 90;
            return (
              <div
                key={b.n}
                style={{
                  ...row,
                  display: "flex",
                  alignItems: "center",
                  gap: 18,
                  padding: "14px 20px",
                  borderRadius: 14,
                  background: active ? "rgba(56,189,248,0.07)" : "rgba(255,255,255,0.02)",
                  border: `1px solid ${active ? "rgba(125,211,252,0.28)" : "rgba(244,247,251,0.06)"}`,
                }}
              >
                <span
                  style={{
                    fontFamily: F.mono,
                    fontSize: 17,
                    color: b.c,
                    letterSpacing: 1.5,
                    minWidth: 30,
                  }}
                >
                  {b.n}
                </span>
                <span style={{ fontFamily: F.sans, fontSize: 27, fontWeight: 450, color: "rgba(244,247,251,0.92)" }}>
                  {b.t}
                </span>
              </div>
            );
          })}
        </div>

        {/* Cita / criterio de honestidad */}
        <div
          style={{
            position: "absolute",
            left: 0,
            top: 512,
            width: 810,
            ...statement,
            padding: "26px 34px 28px",
            borderRadius: 20,
            background: "linear-gradient(135deg, rgba(245,185,66,0.11), rgba(245,185,66,0.03))",
            borderLeft: `4px solid ${C.amber}`,
            borderTop: "1px solid rgba(245,185,66,0.18)",
            borderRight: "1px solid rgba(245,185,66,0.1)",
            borderBottom: "1px solid rgba(245,185,66,0.1)",
            boxShadow: "0 24px 60px rgba(0,0,0,0.35)",
          }}
        >
          <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2.2, color: C.amber, textTransform: "uppercase" }}>
            Criterio del proyecto
          </div>
          <div style={{ marginTop: 10, fontFamily: F.sans, fontSize: 29, color: "rgba(244,247,251,0.72)" }}>
            La mejora no se asume:
          </div>
          <div
            style={{
              fontFamily: F.serif,
              fontStyle: "italic",
              fontSize: 54,
              fontWeight: 460,
              color: C.snow,
              lineHeight: 1.08,
              letterSpacing: -1,
            }}
          >
            se demuestra con experimentos.
          </div>
        </div>
      </div>

      {/* Tarjeta de la tesis */}
      <div
        style={{
          position: "absolute",
          right: 104,
          top: 196,
          width: 720,
          ...titleCard,
          transform: `${titleCard.transform} translateY(${Math.sin(frame * 0.022) * 4}px)`,
        }}
      >
        <div
          style={{
            padding: 1.5,
            borderRadius: 26,
            background: "linear-gradient(145deg, rgba(139,216,247,0.6), rgba(245,185,66,0.35) 48%, rgba(244,247,251,0.08) 100%)",
            boxShadow: "0 34px 90px rgba(0,0,0,0.5)",
          }}
        >
          <Panel radius={25} padding="40px 42px 36px" style={{ background: "linear-gradient(165deg, rgba(14,26,44,0.96), rgba(6,12,22,0.97))" }}>
            <div
              style={{
                position: "absolute",
                right: -26,
                top: -46,
                fontFamily: F.serif,
                fontSize: 240,
                fontWeight: 600,
                color: "rgba(244,247,251,0.035)",
                lineHeight: 1,
                pointerEvents: "none",
              }}
            >
              01
            </div>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <SmallLabel style={{ color: C.ice }}>Formulario de inscripción</SmallLabel>
              <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)" style={{ fontSize: 13, padding: "5px 11px" }}>
                Tesis de pregrado
              </Pill>
            </div>
            <div
              style={{
                marginTop: 26,
                fontFamily: F.serif,
                fontSize: 35,
                fontWeight: 480,
                lineHeight: 1.28,
                letterSpacing: -0.4,
                color: C.snow,
              }}
            >
              Diseño y desarrollo de un modelo de aprendizaje profundo para la detección de avalanchas en
              secuencias de vídeo mediante <span style={{ fontStyle: "italic", color: C.amber2 }}>transfer learning</span>.
            </div>
            <div style={{ height: 1, background: C.line, margin: "30px 0 24px" }} />
            <div style={{ display: "grid", gridTemplateColumns: "150px 1fr", rowGap: 16, columnGap: 18 }}>
              {[
                ["Tesista", "Edson Gutierrez"],
                ["Universidad", "Universidad Nacional Mayor de San Marcos"],
                ["Enfoque", "Transfer learning + información temporal"],
              ].map(([k, v]) => (
                <React.Fragment key={k}>
                  <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 1.6, color: C.dim, textTransform: "uppercase", paddingTop: 3 }}>
                    {k}
                  </div>
                  <div style={{ fontFamily: F.sans, fontSize: 22, fontWeight: 470, color: "rgba(244,247,251,0.9)", lineHeight: 1.3 }}>
                    {v}
                  </div>
                </React.Fragment>
              ))}
            </div>
            <div style={{ display: "flex", gap: 10, marginTop: 28, flexWrap: "wrap" }}>
              <Pill>ResNet50</Pill>
              <Pill>SigLIP</Pill>
              <Pill color={C.amber2} bg="rgba(245,185,66,0.08)" border="rgba(245,185,66,0.28)">
                Histéresis 0.6 / 0.4
              </Pill>
            </div>
            <div style={{ marginTop: 26, fontFamily: F.mono, fontSize: 13, letterSpacing: 1.2, color: "rgba(159,176,196,0.5)" }}>
              FUENTE · docs/Formulario_Inscripcion_…pdf · 2.2 Objetivos
            </div>
          </Panel>
        </div>
      </div>
    </AbsoluteFill>
  );
};

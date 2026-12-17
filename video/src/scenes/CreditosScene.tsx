import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";
import { EditorialBackdrop } from "../components/Backdrops";
import { C, F, appear, easeOut, prog, sceneFade } from "../theme";
import { Scene } from "../timeline";

export const CreditosScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 18, 22);

  const cols = [
    {
      label: "Producción",
      color: C.ice,
      text: "Guion, animación, música y efectos creados con IA (DeepSeek) escribiendo código: Remotion, SVG y NumPy.",
    },
    {
      label: "Voz y subtítulos",
      color: C.amber2,
      text: "Narración sintetizada con edge-tts (es-PE-AlexNeural) y subtítulos sincronizados por palabra.",
    },
    {
      label: "Evidencia y fuentes",
      color: C.green,
      text: "Métricas y clips reales del repositorio de la tesis. Webcam: INAIGEM. Fotos: UIBK (Apache 2.0).",
    },
  ];

  return (
    <AbsoluteFill style={{ opacity }}>
      <EditorialBackdrop seed={7.3} glow="dual" />
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          top: 132,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          textAlign: "center",
          padding: "0 150px",
        }}
      >
        <div style={{ ...appear(frame, 4, 16, 12), fontFamily: F.mono, fontSize: 16, letterSpacing: 3.4, color: C.ice, textTransform: "uppercase" }}>
          Créditos y fuentes
        </div>
        <div
          style={{
            ...appear(frame, 10, 20, 18),
            marginTop: 18,
            fontFamily: F.serif,
            fontStyle: "italic",
            fontSize: 68,
            fontWeight: 470,
            letterSpacing: -1.6,
            color: C.snow,
          }}
        >
          Cuando la montaña se mueve
        </div>
        <div
          style={{
            ...appear(frame, 18, 20, 14),
            marginTop: 20,
            maxWidth: 1340,
            fontFamily: F.sans,
            fontSize: 27,
            fontWeight: 470,
            lineHeight: 1.4,
            color: "rgba(244,247,251,0.88)",
          }}
        >
          Diseño y desarrollo de un modelo de aprendizaje profundo para la detección de avalanchas en secuencias de
          vídeo mediante transfer learning
        </div>
        <div
          style={{
            ...appear(frame, 26, 18, 12),
            marginTop: 18,
            fontFamily: F.mono,
            fontSize: 16.5,
            letterSpacing: 2,
            color: C.muted,
            textTransform: "uppercase",
          }}
        >
          Edson Gutierrez · Universidad Nacional Mayor de San Marcos
        </div>

        <div style={{ width: 240, height: 1, background: C.lineStrong, margin: "34px 0 30px" }} />

        <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 30, width: 1580 }}>
          {cols.map((c, i) => {
            const p = appear(frame, 36 + i * 8, 20, 16);
            return (
              <div
                key={c.label}
                style={{
                  ...p,
                  textAlign: "left",
                  padding: "22px 24px",
                  borderRadius: 18,
                  background: "rgba(11,21,36,0.68)",
                  border: "1px solid rgba(244,247,251,0.1)",
                }}
              >
                <div style={{ fontFamily: F.mono, fontSize: 14.5, letterSpacing: 2.2, color: c.color, textTransform: "uppercase" }}>{c.label}</div>
                <div style={{ marginTop: 12, fontFamily: F.sans, fontSize: 21.5, lineHeight: 1.42, color: "rgba(234,241,248,0.86)", fontWeight: 420 }}>
                  {c.text}
                </div>
              </div>
            );
          })}
        </div>

        <div
          style={{
            ...appear(frame, 66, 18, 12),
            marginTop: 34,
            fontFamily: F.mono,
            fontSize: 15,
            letterSpacing: 1.4,
            color: C.dim,
            lineHeight: 1.7,
          }}
        >
          Los resultados que no mejoraron también se muestran. Todas las cifras provienen de ejecuciones guardadas en el
          repositorio.
          <br />
          Documento fuente: Formulario de inscripción de la tesis · 2026
        </div>
      </div>
      <div
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          bottom: 54,
          textAlign: "center",
          fontFamily: F.mono,
          fontSize: 14,
          letterSpacing: 2.4,
          color: "rgba(98,116,138,0.8)",
          textTransform: "uppercase",
          ...appear(frame, 80, 18, 10),
        }}
      >
        UNMSM · 2026 · 1080p · 30 fps
      </div>
    </AbsoluteFill>
  );
};

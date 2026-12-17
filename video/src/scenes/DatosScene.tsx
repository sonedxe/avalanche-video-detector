import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { EditorialBackdrop } from "../components/Backdrops";
import { ActiveCard, Heading, Pill } from "../components/UI";
import { C, F, appear, clamp01, countUp, easeOut, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

const WEB_FRAMES = [
  { img: "frame_v001_t37.jpg", label: "video_001" },
  { img: "frame_v002_t5.jpg", label: "video_002" },
  { img: "frame_v003_t6.jpg", label: "video_003" },
  { img: "frame_v004_t8.jpg", label: "video_004" },
  { img: "frame_v005_t100.jpg", label: "video_005" },
  { img: "frame_v006_t16.jpg", label: "video_006" },
];

export const DatosScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 14, 14);

  // Tiempos de activación (frames relativos a la escena)
  const fUibk = Math.round((cue(scene, "Partimos", 0.9) - 0.1) * FPS);
  const fUibkNum = Math.round((cue(scene, "cuatro mil noventa", 1.38) - 0.1) * FPS);
  const fVideos = Math.round((cue(scene, "Sumamos", 7.16) - 0.1) * FPS);
  const fVideosNum = Math.round((cue(scene, "seis videos", 7.6) - 0.1) * FPS);
  const fEvents = Math.round((cue(scene, "cinco eventos", 12.2) - 0.1) * FPS);
  const fHard = Math.round((cue(scene, "Y doscientos", 15.36) - 0.1) * FPS);
  const fHardNum = Math.round((cue(scene, "doscientos catorce", 15.5) - 0.1) * FPS);
  const fProto = Math.round((cue(scene, "Como no", 20.48) - 0.1) * FPS);
  const fProtoOwn = Math.round((cue(scene, "creamos", 24.32) - 0.1) * FPS);

  const active = (start: number) => clamp01(prog(frame, start, start + 18));
  const settle = (start: number) => 0.3 + 0.7 * easeOut(prog(frame, start, start + 20));

  const uibkCount = countUp(frame, fUibkNum, 46, 0, 4090);
  const hardCount = countUp(frame, fHardNum, 36, 0, 214);

  const cardIn = (k: number) => ({
    opacity: settle(k),
    transform: `translateY(${(1 - easeOut(prog(frame, k, k + 22))) * 22}px)`,
  });

  return (
    <AbsoluteFill style={{ opacity }}>
      <EditorialBackdrop seed={2.4} glow="dual" />

      {/* Encabezado */}
      <div style={{ position: "absolute", left: 112, top: 108, right: 112, display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
        <div>
          <div style={appear(frame, 4, 16, 14)}>
            <Heading size={68}>Lo que ve el modelo</Heading>
          </div>
          <div
            style={{
              ...appear(frame, 12, 18, 12),
              marginTop: 8,
              fontFamily: F.sans,
              fontSize: 25,
              color: C.muted,
            }}
          >
            Fotos alpinas, webcam andina y negativos diseñados para engañar al ojo.
          </div>
        </div>
        <div style={{ ...appear(frame, 14, 18, 10), paddingBottom: 8 }}>
          <Pill>Dataset del piloto · 1 cámara</Pill>
        </div>
      </div>

      {/* Bento */}
      <div style={{ position: "absolute", left: 112, top: 232, width: 1696, height: 690 }}>
        {/* Card 1: UIBK */}
        <ActiveCard
          active={active(fUibk)}
          style={{ position: "absolute", left: 0, top: 0, width: 842, height: 338, ...cardIn(fUibk) }}
        >
          <div style={{ display: "flex", height: "100%", gap: 22 }}>
            <div style={{ width: 430, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              <div>
                <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2, color: C.ice, textTransform: "uppercase" }}>
                  Fotos etiquetadas por expertos
                </div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 12, marginTop: 8 }}>
                  <span
                    style={{
                      fontFamily: F.serif,
                      fontSize: 128,
                      fontWeight: 520,
                      lineHeight: 0.95,
                      letterSpacing: -3,
                      color: C.snow,
                    }}
                  >
                    {uibkCount}
                  </span>
                  <span style={{ fontFamily: F.mono, fontSize: 18, letterSpacing: 1.5, color: C.dim }}>FOTOS</span>
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 24, color: "rgba(244,247,251,0.86)", fontWeight: 450, marginTop: 4 }}>
                  Universidad de Innsbruck · Alpes austriacos
                </div>
              </div>
              <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                <Pill>UIBK · Apache 2.0</Pill>
                <Pill color={C.amber2} bg="rgba(245,185,66,0.08)" border="rgba(245,185,66,0.26)">
                  + 7 228 regiones
                </Pill>
              </div>
            </div>
            <div style={{ position: "relative", flex: 1, display: "flex", alignItems: "center", justifyContent: "center" }}>
              <div
                style={{
                  width: 340,
                  height: 264,
                  borderRadius: 16,
                  overflow: "hidden",
                  border: "1px solid rgba(244,247,251,0.18)",
                  boxShadow: "0 20px 46px rgba(0,0,0,0.5)",
                  transform: `rotate(-2.2deg) scale(${1.02 + 0.03 * prog(frame, fUibk, fUibk + 200)})`,
                }}
              >
                <Img
                  src={staticFile("evidence/uibk_mosaic.jpg")}
                  style={{ width: "100%", height: "100%", objectFit: "cover" }}
                />
              </div>
              <div
                style={{
                  position: "absolute",
                  bottom: 2,
                  right: 0,
                  fontFamily: F.mono,
                  fontSize: 13,
                  letterSpacing: 1.3,
                  color: "rgba(244,247,251,0.62)",
                  background: "rgba(4,8,15,0.74)",
                  border: "1px solid rgba(244,247,251,0.14)",
                  borderRadius: 8,
                  padding: "5px 9px",
                }}
              >
                muestra real · data/detector
              </div>
            </div>
          </div>
        </ActiveCard>

        {/* Card 2: INAIGEM */}
        <ActiveCard
          active={active(fVideos)}
          style={{ position: "absolute", right: 0, top: 0, width: 830, height: 338, ...cardIn(fVideos) }}
        >
          <div style={{ display: "flex", height: "100%", gap: 22 }}>
            <div style={{ width: 380, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              <div>
                <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2, color: C.ice, textTransform: "uppercase" }}>
                  Webcam andina · INAIGEM
                </div>
                <div style={{ display: "flex", alignItems: "baseline", gap: 22, marginTop: 10 }}>
                  <span style={{ fontFamily: F.serif, fontSize: 120, fontWeight: 520, lineHeight: 0.95, letterSpacing: -3, color: C.snow }}>
                    {frame >= fVideosNum ? "6" : "0"}
                  </span>
                  <div>
                    <div style={{ fontFamily: F.sans, fontSize: 30, fontWeight: 520, color: C.snow }}>videos</div>
                    <div style={{ fontFamily: F.mono, fontSize: 18, color: C.muted, letterSpacing: 1 }}>660 segundos</div>
                  </div>
                </div>
                <div
                  style={{
                    ...appear(frame, fEvents, 18, 12),
                    fontFamily: F.sans,
                    fontSize: 24,
                    color: "rgba(244,247,251,0.86)",
                    fontWeight: 450,
                    marginTop: 8,
                  }}
                >
                  5 eventos anotados segundo a segundo · 1 negativo
                </div>
              </div>
              <div style={{ display: "flex", gap: 10 }}>
                <Pill color={C.amber2} bg="rgba(245,185,66,0.08)" border="rgba(245,185,66,0.26)">
                  Anotación manual
                </Pill>
                <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
                  Uso académico
                </Pill>
              </div>
            </div>
            <div style={{ flex: 1, display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gridTemplateRows: "repeat(2, 1fr)", gap: 10 }}>
              {WEB_FRAMES.map((w, i) => {
                const st = fVideosNum + i * 7;
                const p = easeOut(prog(frame, st, st + 14));
                return (
                  <div
                    key={w.label}
                    style={{
                      position: "relative",
                      borderRadius: 10,
                      overflow: "hidden",
                      border: "1px solid rgba(244,247,251,0.16)",
                      opacity: 0.25 + 0.75 * p,
                      transform: `scale(${0.92 + 0.08 * p})`,
                    }}
                  >
                    <Img src={staticFile(`evidence/${w.img}`)} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
                    <div
                      style={{
                        position: "absolute",
                        left: 0,
                        right: 0,
                        bottom: 0,
                        padding: "9px 7px 4px",
                        background: "linear-gradient(0deg, rgba(3,7,13,0.86), transparent)",
                        fontFamily: F.mono,
                        fontSize: 12,
                        letterSpacing: 0.8,
                        color: "rgba(244,247,251,0.88)",
                        textAlign: "center",
                      }}
                    >
                      {w.label}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </ActiveCard>

        {/* Card 3: Negativos difíciles */}
        <ActiveCard
          active={active(fHard)}
          style={{ position: "absolute", left: 0, top: 358, width: 560, height: 332, ...cardIn(fHard) }}
        >
          <div style={{ display: "flex", gap: 18, height: "100%" }}>
            <div style={{ width: 292, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              <div>
                <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2, color: C.amber, textTransform: "uppercase" }}>
                  Negativos difíciles
                </div>
                <div style={{ fontFamily: F.serif, fontSize: 112, fontWeight: 520, lineHeight: 0.98, letterSpacing: -3, color: C.snow, marginTop: 8 }}>
                  {hardCount}
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 23, color: "rgba(244,247,251,0.84)", lineHeight: 1.3 }}>
                  imágenes que parecen avalancha pero no lo son
                </div>
              </div>
              <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {["niebla", "nubes", "ventisca"].map((t, i) => {
                  const p = easeOut(prog(frame, fHard + 24 + i * 7, fHard + 38 + i * 7));
                  return (
                    <span
                      key={t}
                      style={{
                        opacity: p,
                        transform: `translateY(${(1 - p) * 8}px)`,
                        fontFamily: F.mono,
                        fontSize: 14,
                        letterSpacing: 1.2,
                        textTransform: "uppercase",
                        padding: "6px 10px",
                        borderRadius: 8,
                        color: C.amber2,
                        background: "rgba(245,185,66,0.09)",
                        border: "1px solid rgba(245,185,66,0.22)",
                      }}
                    >
                      {t}
                    </span>
                  );
                })}
              </div>
            </div>
            <div style={{ flex: 1, position: "relative" }}>
              <div
                style={{
                  width: "100%",
                  height: 186,
                  borderRadius: 14,
                  overflow: "hidden",
                  border: "1px solid rgba(244,247,251,0.16)",
                  boxShadow: "0 16px 36px rgba(0,0,0,0.45)",
                  transform: `rotate(2deg) translateY(${4 - 8 * easeOut(prog(frame, fHard, fHard + 40))}px)`,
                }}
              >
                <Img src={staticFile("evidence/distractors_mosaic.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
              <div
                style={{
                  marginTop: 12,
                  fontFamily: F.mono,
                  fontSize: 12,
                  letterSpacing: 1,
                  color: C.dim,
                  textAlign: "right",
                }}
              >
                Zenodo CC-BY · Wikimedia CC
              </div>
            </div>
          </div>
        </ActiveCard>

        {/* Card 4: Protocolo propio */}
        <ActiveCard
          active={active(fProto)}
          style={{ position: "absolute", right: 0, top: 358, width: 1116, height: 332, ...cardIn(fProto) }}
        >
          <div style={{ display: "flex", height: "100%", gap: 30 }}>
            <div style={{ position: "relative", width: 600, height: "100%" }}>
              {/* Bloque A: el vacío */}
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  opacity: 1 - prog(frame, fProtoOwn - 6, fProtoOwn + 6),
                  transform: `translateY(${-10 * prog(frame, fProtoOwn - 6, fProtoOwn + 6)}px)`,
                }}
              >
                <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2, color: C.amber, textTransform: "uppercase" }}>
                  El vacío que encontramos
                </div>
                <div style={{ fontFamily: F.serif, fontSize: 43, fontWeight: 490, lineHeight: 1.12, letterSpacing: -0.8, color: "rgba(244,247,251,0.82)", marginTop: 12 }}>
                  No existía un dataset público con{" "}
                  <span style={{ textDecoration: "line-through", textDecorationColor: "rgba(242,84,91,0.9)", color: "rgba(244,247,251,0.6)" }}>
                    inicio y fin
                  </span>{" "}
                  de cada avalancha.
                </div>
              </div>
              {/* Bloque B: la respuesta */}
              <div
                style={{
                  position: "absolute",
                  inset: 0,
                  display: "flex",
                  flexDirection: "column",
                  justifyContent: "center",
                  ...appear(frame, fProtoOwn, 18, 16),
                }}
              >
                <div style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 2, color: C.green, textTransform: "uppercase" }}>
                  La respuesta
                </div>
                <div style={{ fontFamily: F.serif, fontStyle: "italic", fontSize: 46, color: C.amber2, letterSpacing: -0.6, lineHeight: 1.06, marginTop: 10 }}>
                  Creamos nuestro propio protocolo de anotación.
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 21, color: "rgba(244,247,251,0.82)", marginTop: 10, lineHeight: 1.32 }}>
                  Campos de intervalo y de tramo ambiguo · división por video completo.
                </div>
                <div style={{ display: "flex", gap: 10, marginTop: 14, flexWrap: "wrap" }}>
                  <Pill>annotations/protocol.md</Pill>
                  <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
                    split por video completo
                  </Pill>
                </div>
              </div>
            </div>
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "center", paddingRight: 8 }}>
              <div style={{ fontFamily: F.mono, fontSize: 14, letterSpacing: 1.6, color: C.dim, marginBottom: 14 }}>
                LÍNEA DE TIEMPO ANOTADA · video_002
              </div>
              {/* Barra de anotación */}
              <div style={{ position: "relative", height: 66, borderRadius: 12, background: "rgba(255,255,255,0.045)", border: "1px solid rgba(244,247,251,0.1)", overflow: "hidden" }}>
                <div
                  style={{
                    position: "absolute",
                    left: "5%",
                    top: 0,
                    bottom: 0,
                    width: `${16 * easeOut(prog(frame, fProtoOwn + 6, fProtoOwn + 30))}%`,
                    background: "linear-gradient(90deg, rgba(74,222,128,0.85), rgba(74,222,128,0.55))",
                    display: "flex",
                    alignItems: "center",
                    paddingLeft: 8,
                    fontFamily: F.mono,
                    fontSize: 12.5,
                    fontWeight: 650,
                    color: "#04140A",
                    letterSpacing: 0.2,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                  }}
                >
                  2–8 s
                </div>
                <div
                  style={{
                    position: "absolute",
                    left: "51%",
                    top: 0,
                    bottom: 0,
                    width: `${48 * easeOut(prog(frame, fProtoOwn + 16, fProtoOwn + 40))}%`,
                    background: "repeating-linear-gradient(135deg, rgba(245,185,66,0.32), rgba(245,185,66,0.32) 10px, rgba(245,185,66,0.14) 10px, rgba(245,185,66,0.14) 20px)",
                    display: "flex",
                    alignItems: "center",
                    paddingLeft: 10,
                    fontFamily: F.mono,
                    fontSize: 12.5,
                    fontWeight: 500,
                    color: C.amber2,
                    letterSpacing: 0.4,
                    whiteSpace: "nowrap",
                    overflow: "hidden",
                  }}
                >
                  AMBIGUO · 20–38.5 s
                </div>
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: 12, fontFamily: F.mono, fontSize: 15, color: C.muted }}>
                <span>0 s</span>
                <span style={{ color: C.snow }}>inicio y fin explícitos</span>
                <span>39 s</span>
              </div>
              <div style={{ marginTop: 18, display: "flex", gap: 10 }}>
                <div style={{ flex: 1, padding: "10px 14px", borderRadius: 10, background: "rgba(74,222,128,0.08)", border: "1px solid rgba(74,222,128,0.24)", fontFamily: F.sans, fontSize: 18, color: "rgba(244,247,251,0.9)" }}>
                  <b style={{ color: C.green }}>+</b> intervalo positivo
                </div>
                <div style={{ flex: 1, padding: "10px 14px", borderRadius: 10, background: "rgba(245,185,66,0.07)", border: "1px solid rgba(245,185,66,0.22)", fontFamily: F.sans, fontSize: 18, color: "rgba(244,247,251,0.9)" }}>
                  <b style={{ color: C.amber2 }}>±</b> tramo ambiguo
                </div>
              </div>
            </div>
          </div>
        </ActiveCard>
      </div>
    </AbsoluteFill>
  );
};

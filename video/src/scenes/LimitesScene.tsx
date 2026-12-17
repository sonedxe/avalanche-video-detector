import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { EditorialBackdrop } from "../components/Backdrops";
import { ActiveCard, Heading, Panel, Pill, SmallLabel } from "../components/UI";
import { C, F, appear, clamp01, easeOut, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

const CloudBlob: React.FC<{ dx: number; opacity?: number }> = ({ dx, opacity = 1 }) => (
  <g transform={`translate(${dx},0)`} opacity={opacity}>
    <ellipse cx="150" cy="92" rx="86" ry="34" fill="#E8F2FA" opacity="0.92" />
    <ellipse cx="108" cy="78" rx="46" ry="30" fill="#F4F9FD" />
    <ellipse cx="158" cy="62" rx="52" ry="34" fill="#F4F9FD" />
    <ellipse cx="204" cy="82" rx="42" ry="26" fill="#E8F2FA" />
    <circle cx="70" cy="96" r="10" fill="#E8F2FA" opacity="0.6" />
    <circle cx="244" cy="96" r="8" fill="#E8F2FA" opacity="0.5" />
  </g>
);

export const LimitesScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 14, 14);

  const fAprendio = Math.round((cue(scene, "Aprendio", 4.8) - 0.12) * FPS);
  const fFotos = Math.round((cue(scene, "Y mira", 12.21) - 0.12) * FPS);
  const fConfunde = Math.round((cue(scene, "confunde", 14.76) - 0.1) * FPS);
  const fPorEso = Math.round((cue(scene, "Por eso", 17.71) - 0.12) * FPS);
  const fDos = Math.round((cue(scene, "cero dos", 18.78) - 0.1) * FPS);
  const fSeis = Math.round((cue(scene, "cero seis", 22.62) - 0.1) * FPS);

  const act1 = clamp01(prog(frame, fAprendio, fAprendio + 18));
  const act2 = clamp01(prog(frame, fFotos, fFotos + 18));
  const act3 = clamp01(prog(frame, fPorEso, fPorEso + 18));
  const quoteIn = clamp01(prog(frame, fFotos + 30, fFotos + 52));
  const introIn = easeOut(prog(frame, 18, 40));
  const introOut = 1 - prog(frame, fAprendio - 12, fAprendio + 4);

  const cloudPhase = Math.sin((frame - fFotos) * 0.045);
  const cloudMove = frame >= fFotos ? 26 * cloudPhase + 26 : 0;
  const panelIn = easeOut(prog(frame, fPorEso, fPorEso + 22));

  return (
    <AbsoluteFill style={{ opacity }}>
      <EditorialBackdrop seed={5.2} glow="amber" />

      <div style={{ position: "absolute", left: 112, top: 102, right: 112, display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
        <div>
          <div style={appear(frame, 4, 16, 14)}>
            <Heading size={66}>Por qué todavía falla</Heading>
          </div>
          <div style={{ ...appear(frame, 10, 18, 12), marginTop: 7, fontFamily: F.sans, fontSize: 25, color: C.muted }}>
            Dos causas concretas y verificables, no una excusa.
          </div>
        </div>
        <div style={{ paddingBottom: 8, ...appear(frame, 12, 16, 10) }}>
          <Pill color={C.amber2} bg="rgba(245,185,66,0.08)" border="rgba(245,185,66,0.28)">
            Análisis de errores · OE4
          </Pill>
        </div>
      </div>

      {/* Frase de apertura de la escena */}
      <div
        style={{
          position: "absolute",
          left: 112,
          top: 336,
          width: 1150,
          opacity: introIn * introOut,
          transform: `translateY(${(1 - introIn) * 20}px)`,
          zIndex: 5,
        }}
      >
        <div style={{ fontFamily: F.mono, fontSize: 16, letterSpacing: 2.6, color: C.amber2, textTransform: "uppercase" }}>
          Lo que todavía no se puede afirmar
        </div>
        <div
          style={{
            marginTop: 18,
            fontFamily: F.serif,
            fontStyle: "italic",
            fontSize: 68,
            fontWeight: 470,
            lineHeight: 1.12,
            letterSpacing: -1.4,
            color: C.snow,
            textShadow: "0 14px 45px rgba(0,0,0,0.5)",
          }}
        >
          «Todavía no está listo para vigilar una montaña real.»
        </div>
      </div>

      {/* Columna izquierda */}
      <div style={{ position: "absolute", left: 112, top: 226, width: 930 }}>
        {/* Card 1 */}
        <ActiveCard active={act1} style={{ width: "100%", height: 238, marginBottom: 14, ...appear(frame, fAprendio, 20, 20) }} padding="16px 22px">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
              <span style={{ fontFamily: F.mono, fontSize: 17, color: C.amber, letterSpacing: 1.5 }}>01</span>
              <span style={{ fontFamily: F.serif, fontSize: 36, fontWeight: 500, color: C.snow, letterSpacing: -0.5 }}>
                Aprendió en otro lugar
              </span>
            </div>
            <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)" style={{ fontSize: 12.5 }}>
              cambio de dominio
            </Pill>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 16, marginTop: 12 }}>
            <div style={{ width: 352 }}>
              <div style={{ height: 104, borderRadius: 12, overflow: "hidden", border: "1px solid rgba(125,211,252,0.26)" }}>
                <Img src={staticFile("evidence/uibk_mosaic_wide.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, fontFamily: F.mono, fontSize: 12.5, color: C.muted, letterSpacing: 0.4 }}>
                <span>ALPES · UIBK</span>
                <span style={{ color: C.ice }}>día · despejado</span>
              </div>
            </div>
            <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 4 }}>
              <span style={{ fontFamily: F.mono, fontSize: 11.5, color: C.dim }}>ENTRENA</span>
              <svg width="42" height="18">
                <path d="M 2 9 L 36 9" stroke={C.dim} strokeWidth="2" />
                <path d="M 30 3 L 38 9 L 30 15 Z" fill={C.dim} />
              </svg>
              <span style={{ fontFamily: F.mono, fontSize: 11.5, color: C.dim }}>EVALÚA</span>
            </div>
            <div style={{ flex: 1 }}>
              <div style={{ height: 104, borderRadius: 12, overflow: "hidden", border: "1px solid rgba(245,185,66,0.3)" }}>
                <Img src={staticFile("evidence/frame_v005_t100.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: 6, fontFamily: F.mono, fontSize: 12.5, color: C.muted, letterSpacing: 0.4 }}>
                <span>WEBCAM · INAIGEM</span>
                <span style={{ color: C.amber2 }}>nubes · otra luz</span>
              </div>
            </div>
          </div>
        </ActiveCard>

        {/* Card 2 */}
        <ActiveCard active={act2} style={{ width: "100%", height: 268, marginBottom: 14, ...appear(frame, fFotos, 20, 20) }} padding="16px 22px">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: 14 }}>
              <span style={{ fontFamily: F.mono, fontSize: 17, color: C.amber, letterSpacing: 1.5 }}>02</span>
              <span style={{ fontFamily: F.serif, fontSize: 36, fontWeight: 500, color: C.snow, letterSpacing: -0.5 }}>
                Mira fotos sueltas, no movimiento
              </span>
            </div>
            <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)" style={{ fontSize: 12.5 }}>
              sin contexto temporal
            </Pill>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 18, marginTop: 8 }}>
            <div style={{ position: "relative", width: 258, height: 124, borderRadius: 14, background: "rgba(5,10,18,0.6)", border: "1px solid rgba(244,247,251,0.1)", overflow: "hidden", flexShrink: 0 }}>
              <svg width="258" height="108" viewBox="0 0 300 130">
                <CloudBlob dx={0} />
              </svg>
              <div style={{ position: "absolute", left: 12, top: 7, fontFamily: F.mono, fontSize: 11, color: C.dim, letterSpacing: 1.2 }}>
                UN FOTOGRAMA
              </div>
            </div>
            <div style={{ fontFamily: F.serif, fontSize: 48, color: C.dim }}>=</div>
            <div style={{ position: "relative", width: 258, height: 124, borderRadius: 14, background: "rgba(5,10,18,0.6)", border: "1px solid rgba(244,247,251,0.1)", overflow: "hidden", flexShrink: 0 }}>
              <svg width="258" height="108" viewBox="0 0 300 130">
                <CloudBlob dx={cloudMove * 0.55} opacity={0.95} />
                {[0, 1, 2].map((i) => (
                  <line
                    key={i}
                    x1={22 + i * 14 - ((frame * 0.6) % 14)}
                    y1={58 + i * 20}
                    x2={58 + i * 14 - ((frame * 0.6) % 14)}
                    y2={58 + i * 20}
                    stroke={C.ice}
                    strokeWidth="2"
                    opacity={0.35}
                    strokeLinecap="round"
                  />
                ))}
              </svg>
              <div style={{ position: "absolute", right: 12, top: 7, fontFamily: F.mono, fontSize: 11, color: C.dim, letterSpacing: 1.2 }}>
                SECUENCIA
              </div>
            </div>
            <div style={{ flex: 1, fontFamily: F.sans, fontSize: 19.5, lineHeight: 1.34, color: "rgba(244,247,251,0.86)" }}>
              Una nube de nieve cayendo y una nube quieta se ven{" "}
              <span style={{ color: C.amber2, fontWeight: 620 }}>iguales</span> para el modelo.
            </div>
          </div>
          <div
            style={{
              ...appear(frame, fConfunde, 16, 10),
              marginTop: 8,
              display: "inline-flex",
              alignItems: "center",
              gap: 10,
              padding: "6px 12px",
              borderRadius: 9,
              background: "rgba(242,84,91,0.1)",
              border: "1px solid rgba(242,84,91,0.3)",
              fontFamily: F.mono,
              fontSize: 13.5,
              letterSpacing: 0.6,
              color: "#FFB1B5",
            }}
          >
            ✕ Confunde una nube de polvo con niebla
          </div>
        </ActiveCard>

        {/* Cita Grad-CAM */}
        <div
          style={{
            opacity: quoteIn,
            transform: `translateY(${(1 - easeOut(quoteIn)) * 14}px)`,
            height: 126,
            padding: "14px 24px",
            borderRadius: 18,
            background: "linear-gradient(120deg, rgba(245,185,66,0.08), rgba(8,15,26,0.6))",
            borderLeft: `3px solid ${C.amber}`,
            borderTop: "1px solid rgba(245,185,66,0.14)",
            borderRight: "1px solid rgba(244,247,251,0.07)",
            borderBottom: "1px solid rgba(244,247,251,0.07)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: 18,
          }}
        >
          <div>
            <div style={{ fontFamily: F.serif, fontStyle: "italic", fontSize: 29, color: C.snow, lineHeight: 1.18, letterSpacing: -0.3 }}>
              «Aprendió que hay nieve brillante, no que hay una avalancha cayendo.»
            </div>
            <div style={{ fontFamily: F.mono, fontSize: 12, letterSpacing: 1.3, color: C.dim, marginTop: 4, textTransform: "uppercase" }}>
              Hallazgo de Grad-CAM · docs/INSPECCION.md
            </div>
          </div>
          <div style={{ textAlign: "right", flexShrink: 0 }}>
            <div style={{ fontFamily: F.mono, fontSize: 12.5, color: C.muted }}>zona de atención</div>
            <div style={{ fontFamily: F.sans, fontSize: 19, color: C.amber2, fontWeight: 600 }}>nieve alta y lago</div>
            <div style={{ fontFamily: F.mono, fontSize: 11.5, color: C.dim }}>no la quebrada del evento</div>
          </div>
        </div>
      </div>

      {/* Panel derecho: dónde falla v5 */}
      <div style={{ position: "absolute", left: 1076, top: 226, width: 732, height: 688, opacity: 0.08 + 0.92 * panelIn }}>
        <Panel
          style={{
            width: "100%",
            height: "100%",
            transform: `translateY(${(1 - panelIn) * 24}px)`,
            border: `1px solid ${frame >= fPorEso ? "rgba(245,185,66,0.34)" : C.line}`,
            boxShadow: frame >= fPorEso ? "0 0 44px rgba(245,185,66,0.10), 0 26px 70px rgba(0,0,0,0.45)" : undefined,
          }}
          padding="26px 28px"
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <SmallLabel style={{ color: C.amber2 }}>Dónde falla v5</SmallLabel>
            <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)" style={{ fontSize: 12.5 }}>
              6 videos · 660 s
            </Pill>
          </div>

          {/* Caso video_002 */}
          <div
            style={{
              marginTop: 20,
              ...appear(frame, fDos, 18, 16),
              display: "flex",
              gap: 18,
              padding: "14px",
              borderRadius: 16,
              background: "rgba(5,10,18,0.62)",
              border: "1px solid rgba(242,84,91,0.26)",
            }}
          >
            <div style={{ width: 270, height: 156, borderRadius: 10, overflow: "hidden", border: "1px solid rgba(244,247,251,0.14)", flexShrink: 0 }}>
              <Img src={staticFile("evidence/frame_v002_t5.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
            </div>
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between", padding: "2px 0" }}>
              <div>
                <div style={{ fontFamily: F.mono, fontSize: 13.5, letterSpacing: 1.4, color: C.muted, textTransform: "uppercase" }}>
                  video_002 · real 2–8 s
                </div>
                <div style={{ fontFamily: F.serif, fontSize: 31, fontWeight: 500, color: C.snow, lineHeight: 1.1, marginTop: 4 }}>
                  La avalancha más evidente
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 19, color: C.muted, lineHeight: 1.33, marginTop: 7 }}>
                  Se declara «sin avalancha»: la confunde con niebla.
                </div>
              </div>
              <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontFamily: F.mono, fontSize: 14.5, color: "#FF9BA0", letterSpacing: 0.6 }}>
                <span style={{ width: 20, height: 20, borderRadius: 99, background: "rgba(242,84,91,0.18)", border: "1px solid rgba(242,84,91,0.5)", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 12 }}>
                  ✕
                </span>
                v5: sin alarma · falso negativo
              </div>
            </div>
          </div>

          {/* Caso video_006 */}
          <div
            style={{
              marginTop: 14,
              ...appear(frame, fSeis, 18, 16),
              display: "flex",
              gap: 18,
              padding: "14px",
              borderRadius: 16,
              background: "rgba(5,10,18,0.62)",
              border: "1px solid rgba(242,84,91,0.22)",
            }}
          >
            <div style={{ width: 270, height: 156, borderRadius: 10, overflow: "hidden", border: "1px solid rgba(244,247,251,0.14)", flexShrink: 0 }}>
              <Img src={staticFile("evidence/frame_v006_t16.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
            </div>
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between", padding: "2px 0" }}>
              <div>
                <div style={{ fontFamily: F.mono, fontSize: 13.5, letterSpacing: 1.4, color: C.muted, textTransform: "uppercase" }}>
                  video_006 · real 12–23 s
                </div>
                <div style={{ fontFamily: F.serif, fontSize: 31, fontWeight: 500, color: C.snow, lineHeight: 1.1, marginTop: 4 }}>
                  Se apaga en alta precisión
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 19, color: C.muted, lineHeight: 1.33, marginTop: 7 }}>
                  Solo aparece bajando la exigencia, a cambio de 1 falso positivo.
                </div>
              </div>
              <div style={{ display: "inline-flex", alignItems: "center", gap: 8, fontFamily: F.mono, fontSize: 14.5, color: "#FF9BA0", letterSpacing: 0.6 }}>
                <span style={{ width: 20, height: 20, borderRadius: 99, background: "rgba(242,84,91,0.18)", border: "1px solid rgba(242,84,91,0.5)", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 12 }}>
                  ✕
                </span>
                v5: sin alarma en alta precisión
              </div>
            </div>
          </div>

          {/* Acierto en negativo */}
          <div
            style={{
              marginTop: 16,
              ...appear(frame, fSeis + 16, 18, 12),
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              padding: "14px 18px",
              borderRadius: 14,
              background: "rgba(74,222,128,0.07)",
              border: "1px solid rgba(74,222,128,0.24)",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <span style={{ width: 26, height: 26, borderRadius: 99, background: "rgba(74,222,128,0.16)", border: "1px solid rgba(74,222,128,0.5)", display: "inline-flex", alignItems: "center", justifyContent: "center", color: C.green, fontSize: 15 }}>
                ✓
              </span>
              <div>
                <div style={{ fontFamily: F.sans, fontSize: 21, fontWeight: 560, color: C.snow }}>video_005 · sin avalancha</div>
                <div style={{ fontFamily: F.mono, fontSize: 13, color: C.muted, letterSpacing: 0.6 }}>0 falsas alarmas en el único negativo</div>
              </div>
            </div>
            <span style={{ fontFamily: F.mono, fontSize: 14, color: C.green }}>se calla ✓</span>
          </div>
        </Panel>
      </div>
    </AbsoluteFill>
  );
};

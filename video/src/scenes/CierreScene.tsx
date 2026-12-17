import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame } from "remotion";
import { IllustrationTag, MountainScene } from "../components/Backdrops";
import { Kicker, Panel, Pill } from "../components/UI";
import { C, F, appear, clamp01, easeOut, pop, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

export const CierreScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 18, 26);

  const fSub = Math.round((cue(scene, "es conseguir", 3.74) - 0.12) * FPS);
  const fUno = Math.round((cue(scene, "Veinte", 6.78) - 0.12) * FPS);
  const fDos = Math.round((cue(scene, "negativos", 9.01) - 0.12) * FPS);
  const fTres = Math.round((cue(scene, "entrenar", 10.48) - 0.12) * FPS);
  const fHoy = Math.round((cue(scene, "Hoy", 13.02) - 0.18) * FPS);
  const fMejora = Math.round((cue(scene, "con una mejora", 15.83) - 0.1) * FPS);
  const fVigilante = Math.round((cue(scene, "Todavia", 18.38) - 0.15) * FPS);
  const fMirar = Math.round((cue(scene, "Pero ya", 20.76) - 0.15) * FPS);

  const partA = 1 - prog(frame, fHoy - 10, fHoy + 10);
  const partB = prog(frame, fHoy - 6, fHoy + 16);

  const cards = [
    {
      n: "01",
      title: "Más videos del INAIGEM",
      sub: "Meta: 20–30 eventos con inicio y fin",
      extra: "hoy: 5 eventos · 1 cámara",
      f: fUno,
    },
    {
      n: "02",
      title: "Negativos difíciles",
      sub: "Nube · niebla · ventisca · montaña despejada",
      extra: "214 imágenes ya recopiladas",
      f: fDos,
    },
    {
      n: "03",
      title: "Entrenar la cabeza temporal",
      sub: "Clips de 4 s · ya implementada en el repositorio",
      extra: "sin datos suficientes aún",
      f: fTres,
    },
  ];

  const pulse = 0.5 + 0.5 * Math.sin(frame * 0.07);

  return (
    <AbsoluteFill style={{ opacity }}>
      <MountainScene variant="dawn" durationFrames={dur} />

      {/* Parte A: hoja de ruta */}
      <AbsoluteFill style={{ opacity: partA }}>
        <div style={{ position: "absolute", left: 122, top: 152, width: 880 }}>
          <div style={appear(frame, 10, 18, 14)}>
            <Kicker color={C.amber2}>El siguiente paso</Kicker>
          </div>
          <div style={{ marginTop: 22 }}>
            <div style={{ ...appear(frame, 18, 24, 30), fontFamily: F.serif, fontSize: 92, fontWeight: 470, letterSpacing: -2.6, lineHeight: 0.98, color: C.snow, textShadow: "0 18px 55px rgba(0,0,0,0.55)" }}>
              El siguiente paso
            </div>
            <div style={{ ...appear(frame, 30, 24, 30), fontFamily: F.serif, fontStyle: "italic", fontSize: 88, fontWeight: 460, letterSpacing: -2.2, lineHeight: 1.02, color: C.amber2, textShadow: "0 18px 55px rgba(0,0,0,0.55)" }}>
              no es ajustar umbrales.
            </div>
          </div>
          <div
            style={{
              ...appear(frame, fSub, 20, 18),
              marginTop: 26,
              display: "flex",
              alignItems: "center",
              gap: 18,
              paddingLeft: 22,
              borderLeft: `3px solid ${C.ice}`,
            }}
          >
            <span style={{ fontFamily: F.sans, fontSize: 31, fontWeight: 470, color: "rgba(244,247,251,0.94)", lineHeight: 1.25 }}>
              Es conseguir más datos del <span style={{ color: C.ice, fontWeight: 620 }}>lugar correcto</span>.
            </span>
          </div>
        </div>

        <div style={{ position: "absolute", right: 104, top: 246, width: 790, display: "flex", flexDirection: "column", gap: 18 }}>
          {cards.map((c) => {
            const p = pop(frame, FPS, c.f, 17);
            const active = frame >= c.f && frame < c.f + 100;
            return (
              <div key={c.n} style={{ opacity: clamp01(p.opacity), transform: p.transform }}>
                <Panel
                  padding="22px 26px"
                  style={{
                    border: `1px solid ${active ? "rgba(245,185,66,0.5)" : "rgba(244,247,251,0.13)"}`,
                    background: "linear-gradient(150deg, rgba(11,21,36,0.82), rgba(6,12,22,0.8))",
                    boxShadow: active ? "0 0 36px rgba(245,185,66,0.13), 0 20px 50px rgba(0,0,0,0.42)" : "0 18px 44px rgba(0,0,0,0.36)",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 22 }}>
                    <div
                      style={{
                        width: 62,
                        height: 62,
                        borderRadius: 16,
                        background: "rgba(245,185,66,0.1)",
                        border: "1px solid rgba(245,185,66,0.32)",
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        fontFamily: F.mono,
                        fontSize: 21,
                        fontWeight: 600,
                        color: C.amber2,
                        letterSpacing: 1,
                        flexShrink: 0,
                      }}
                    >
                      {c.n}
                    </div>
                    <div style={{ flex: 1 }}>
                      <div style={{ fontFamily: F.sans, fontSize: 29, fontWeight: 640, color: C.snow, letterSpacing: -0.3 }}>{c.title}</div>
                      <div style={{ fontFamily: F.sans, fontSize: 20.5, color: C.muted, marginTop: 3 }}>{c.sub}</div>
                    </div>
                    <div style={{ fontFamily: F.mono, fontSize: 12.5, color: active ? C.amber2 : C.dim, letterSpacing: 0.4, textAlign: "right", maxWidth: 205, lineHeight: 1.4 }}>
                      {c.extra}
                    </div>
                  </div>
                </Panel>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>

      {/* Parte B: cierre */}
      <AbsoluteFill style={{ opacity: partB }}>
        <AbsoluteFill style={{ background: "radial-gradient(ellipse at 50% 48%, rgba(3,7,13,0.72) 0%, rgba(3,7,13,0.28) 58%, rgba(3,7,13,0.05) 100%)" }} />
        <div
          style={{
            position: "absolute",
            left: 0,
            right: 0,
            top: 218,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            textAlign: "center",
            padding: "0 140px",
          }}
        >
          <div style={appear(frame, fHoy, 18, 14)}>
            <Kicker color={C.ice} style={{ justifyContent: "center" }}>
              Balance honesto
            </Kicker>
          </div>
          <div
            style={{
              ...appear(frame, fHoy + 8, 22, 22),
              marginTop: 26,
              fontFamily: F.serif,
              fontSize: 54,
              fontWeight: 470,
              letterSpacing: -1,
              lineHeight: 1.12,
              color: C.snow,
              textShadow: "0 10px 34px rgba(0,0,0,0.65)",
            }}
          >
            Un prototipo que funciona de principio a fin,
          </div>
          <div
            style={{
              ...appear(frame, fMejora, 20, 16),
              marginTop: 8,
              fontFamily: F.sans,
              fontSize: 31,
              fontWeight: 430,
              color: "rgba(234,241,248,0.86)",
              textShadow: "0 8px 26px rgba(0,0,0,0.65)",
            }}
          >
            con una mejora medida, reproducible y honesta.
          </div>

          <div
            style={{
              ...appear(frame, fVigilante, 20, 28),
              marginTop: 54,
              fontFamily: F.serif,
              fontSize: 88,
              fontWeight: 480,
              letterSpacing: -2,
              lineHeight: 1,
              color: "rgba(244,247,251,0.92)",
              textShadow: "0 18px 55px rgba(0,0,0,0.7)",
            }}
          >
            Todavía no es un vigilante.
          </div>
          <div
            style={{
              ...appear(frame, fMirar, 22, 30),
              marginTop: 14,
              fontFamily: F.serif,
              fontStyle: "italic",
              fontSize: 122,
              fontWeight: 480,
              letterSpacing: -2.8,
              lineHeight: 1,
              color: C.amber2,
              textShadow: `0 22px 70px rgba(0,0,0,0.7), 0 0 ${50 * pulse}px rgba(245,185,66,0.18)`,
            }}
          >
            Pero ya sabe mirar.
          </div>
        </div>
      </AbsoluteFill>

      <IllustrationTag style={{ opacity: partA * 0.8 }} />
    </AbsoluteFill>
  );
};

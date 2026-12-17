import React from "react";
import { AbsoluteFill, OffthreadVideo, staticFile, useCurrentFrame } from "remotion";
import { EditorialBackdrop } from "../components/Backdrops";
import { Heading, Panel, Pill, SmallLabel } from "../components/UI";
import { C, F, appear, clamp01, countUp, easeOut, pop, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

const Sparkline: React.FC<{ frame: number; start: number; color: string }> = ({ frame, start, color }) => {
  const pts = Array.from({ length: 42 }, (_, i) => {
    const t = i / 41;
    const v =
      0.18 +
      0.5 * Math.exp(-Math.pow((t - 0.52) / 0.16, 2)) +
      0.12 * Math.exp(-Math.pow((t - 0.78) / 0.1, 2)) +
      0.05 * Math.sin(i * 1.9);
    return [i * (210 / 41), 46 - clamp01(v) * 42] as const;
  });
  const d = pts.map(([x, y], i) => `${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
  const p = easeOut(prog(frame, start, start + 40));
  return (
    <svg width="176" height="44" viewBox="0 0 210 52" style={{ flexShrink: 0 }}>
      <path d={d} fill="none" stroke={color} strokeWidth="2.4" strokeLinecap="round" strokeDasharray="320" strokeDashoffset={320 * (1 - p)} />
      <line x1="0" x2="210" y1="30" y2="30" stroke="rgba(244,247,251,0.16)" strokeDasharray="4 4" strokeWidth="1" />
    </svg>
  );
};

const cubic = (p0: number, p1: number, p2: number, p3: number, t: number) => {
  const u = 1 - t;
  return u * u * u * p0 + 3 * u * u * t * p1 + 3 * u * t * t * p2 + t * t * t * p3;
};

export const ResultadosScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const fps = FPS;
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 14, 14);

  const fFusion = Math.round((cue(scene, "El salto", 0.9) - 0.05) * fps);
  const fSiglip = Math.round((cue(scene, "SigLIP", 5.3) - 0.1) * fps);
  const fCinco = Math.round((cue(scene, "el modelo de cinco", 8.16) - 0.1) * fps);
  const fResultado = Math.round((cue(scene, "Resultado", 11.94) - 0.25) * fps);
  const fTres = Math.round((cue(scene, "tres de cinco", 12.9) - 0.1) * fps);
  const fIoU = Math.round((cue(scene, "Solapamiento", 17.69) - 0.1) * fps);
  const fTreinta = Math.round((cue(scene, "solo treinta", 20.61) - 0.1) * fps);
  const fCero = Math.round((cue(scene, "cero falsas", 23.84) - 0.1) * fps);

  // Panel derecho: fusión -> estadísticas
  const statsOp = prog(frame, fResultado, fResultado + 18);
  const fusionOp = 1 - prog(frame, fResultado - 8, fResultado + 8);
  const panelReveal = easeOut(prog(frame, fFusion, fFusion + 18));
  const s1On = easeOut(prog(frame, fSiglip, fSiglip + 18));
  const s2On = easeOut(prog(frame, fCinco, fCinco + 18));

  const clipStart = 14; // frame local en que arranca el clip
  const clipFrame = Math.max(0, frame - clipStart);
  const clipSec = 2.5 + Math.min(clipFrame / fps, 11.9); // el clip empieza en t=2.5 s del original
  const trackW = 824;
  const tMax = 15;
  const xT = (t: number) => (t / tMax) * trackW;

  const stats = [
    { big: "3/5", label: "eventos bien delimitados", sub: "v1–v4: solo 1/5", color: C.amber2, start: fTres },
    { big: "0.54", label: "IoU medio de los aciertos", sub: "solapamiento temporal", color: C.ice, start: fIoU },
    { big: "33 s", label: "marcados de 660 s", sub: "v2 marcaba 630 s", color: C.amber2, start: fTreinta },
    { big: "0", label: "falsas alarmas", sub: "video_005 · sin alarma", color: C.green, start: fCero },
  ];

  const dotsP = prog(frame, fTres + 6, fTres + 50);
  const iouVal = countUp(frame, fIoU + 6, 34, 0, 0.54, 2);
  const segP = easeOut(prog(frame, fTreinta, fTreinta + 36));

  return (
    <AbsoluteFill style={{ opacity }}>
      <EditorialBackdrop seed={4.1} glow="dual" />

      <div style={{ position: "absolute", left: 112, top: 102, right: 112, display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
        <div>
          <div style={appear(frame, 4, 16, 14)}>
            <Heading size={66}>La versión cinco</Heading>
          </div>
          <div style={{ ...appear(frame, 10, 18, 12), marginTop: 7, fontFamily: F.sans, fontSize: 25, color: C.muted }}>
            La primera configuración que localiza eventos sin falsas alarmas.
          </div>
        </div>
        <div style={appear(frame, 14, 18, 10)}>
          <Pill color={C.amber2} bg="rgba(245,185,66,0.08)" border="rgba(245,185,66,0.28)">
            v5 · fusión de alta precisión
          </Pill>
        </div>
      </div>

      {/* Columna izquierda: metraje real + timeline */}
      <div style={{ position: "absolute", left: 112, top: 222, width: 880, ...appear(frame, 12, 22, 20) }}>
        <div
          style={{
            position: "relative",
            width: 880,
            height: 495,
            borderRadius: 22,
            overflow: "hidden",
            border: "1px solid rgba(244,247,251,0.18)",
            background: "#050A12",
            boxShadow: "0 30px 80px rgba(0,0,0,0.55)",
          }}
        >
          {frame >= clipStart ? (
            <OffthreadVideo
              src={staticFile("evidence/clip_video_004.mp4")}
              muted
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          ) : (
            <div />
          )}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: "linear-gradient(180deg, rgba(3,7,13,0.5) 0%, transparent 22%, transparent 76%, rgba(3,7,13,0.78) 100%)",
            }}
          />
          <div style={{ position: "absolute", left: 20, top: 18, display: "flex", gap: 10, alignItems: "center" }}>
            <span style={{ width: 9, height: 9, borderRadius: 99, background: C.red, boxShadow: "0 0 12px rgba(242,84,91,0.9)", display: "inline-block" }} />
            <span
              style={{
                fontFamily: F.mono,
                fontSize: 14,
                letterSpacing: 1.8,
                color: C.snow,
                background: "rgba(4,8,15,0.65)",
                border: "1px solid rgba(244,247,251,0.16)",
                padding: "6px 11px",
                borderRadius: 8,
                textTransform: "uppercase",
              }}
            >
              Metraje real · INAIGEM · video_004
            </span>
          </div>
          <div style={{ position: "absolute", right: 20, top: 20, fontFamily: F.mono, fontSize: 15, color: "rgba(244,247,251,0.85)", background: "rgba(4,8,15,0.6)", padding: "6px 10px", borderRadius: 8, letterSpacing: 1 }}>
            {Math.min(clipSec, 14.4).toFixed(1)} s
          </div>
          <div style={{ position: "absolute", left: 22, bottom: 18, display: "flex", alignItems: "center", gap: 12 }}>
            <span style={{ fontFamily: F.serif, fontSize: 32, fontWeight: 500, color: C.snow, textShadow: "0 4px 18px rgba(0,0,0,0.8)" }}>
              video_004
            </span>
            <span style={{ fontFamily: F.mono, fontSize: 14, color: C.green, letterSpacing: 1.2 }}>
              ✓ detectado · IoU 0.80
            </span>
          </div>
        </div>

        {/* Línea de tiempo real vs v5 */}
        <div
          style={{
            marginTop: 14,
            padding: "13px 24px 14px",
            borderRadius: 20,
            background: "rgba(12,22,37,0.78)",
            border: "1px solid rgba(244,247,251,0.12)",
            boxShadow: "0 20px 50px rgba(0,0,0,0.35)",
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 6 }}>
            <span style={{ fontFamily: F.mono, fontSize: 13.5, letterSpacing: 1.7, color: C.muted, textTransform: "uppercase" }}>
              Verdad de campo vs. salida de v5
            </span>
            <span style={{ fontFamily: F.mono, fontSize: 13.5, color: C.dim }}>0 – 15 s</span>
          </div>
          <div style={{ position: "relative", height: 92 }}>
            {/* track */}
            <div style={{ position: "absolute", left: 0, right: 0, top: 10, height: 28, borderRadius: 9, background: "rgba(255,255,255,0.045)", border: "1px solid rgba(244,247,251,0.08)" }} />
            <div style={{ position: "absolute", left: 0, right: 0, top: 50, height: 28, borderRadius: 9, background: "rgba(255,255,255,0.045)", border: "1px solid rgba(244,247,251,0.08)" }} />
            {/* Real 3-13 s */}
            <div
              style={{
                position: "absolute",
                left: xT(3),
                top: 10,
                height: 28,
                width: xT(13) - xT(3),
                borderRadius: 9,
                background: "linear-gradient(90deg, rgba(74,222,128,0.85), rgba(74,222,128,0.6))",
                display: "flex",
                alignItems: "center",
                paddingLeft: 12,
                fontFamily: F.mono,
                fontSize: 13,
                fontWeight: 650,
                color: "#04160B",
                letterSpacing: 0.8,
                opacity: easeOut(prog(frame, 26, 46)),
              }}
            >
              REAL · 3–13 s
            </div>
            {/* v5 4.5-12.5 s */}
            <div
              style={{
                position: "absolute",
                left: xT(4.5),
                top: 50,
                height: 28,
                width: (xT(12.5) - xT(4.5)) * easeOut(prog(frame, fTres - 10, fTres + 20)),
                borderRadius: 9,
                background: "linear-gradient(90deg, rgba(245,185,66,0.95), rgba(245,185,66,0.68))",
                display: "flex",
                alignItems: "center",
                paddingLeft: 12,
                fontFamily: F.mono,
                fontSize: 13,
                fontWeight: 650,
                color: "#1B1203",
                letterSpacing: 0.8,
                whiteSpace: "nowrap",
                overflow: "hidden",
              }}
            >
              v5 · 4.5–12.5 s
            </div>
            {/* playhead */}
            <div
              style={{
                position: "absolute",
                left: xT(Math.min(clipSec, 15)),
                top: 2,
                height: 86,
                width: 2,
                background: C.snow,
                opacity: frame >= clipStart && frame < clipStart + 380 ? 0.75 : 0,
                boxShadow: "0 0 10px rgba(244,247,251,0.7)",
              }}
            />
          </div>
          <div style={{ position: "relative", height: 18, marginTop: 2, fontFamily: F.mono, fontSize: 12.5, color: C.dim }}>
            {[0, 3, 5, 10, 13, 15].map((t) => (
              <span key={t} style={{ position: "absolute", left: xT(t), transform: "translateX(-50%)" }}>
                {t}s
              </span>
            ))}
          </div>
          <div style={{ marginTop: 5, fontFamily: F.sans, fontSize: 19, color: C.muted }}>
            En los 3 aciertos: error medio de <span style={{ color: C.snow }}>2.8 s</span> al inicio y{" "}
            <span style={{ color: C.snow }}>4.2 s</span> al final.
          </div>
        </div>
      </div>

      {/* Columna derecha */}
      <div style={{ position: "absolute", left: 1040, top: 222, width: 768, height: 700 }}>
        {/* Acto fusión */}
        <div style={{ position: "absolute", inset: 0, opacity: fusionOp }}>
          <Panel style={{ width: "100%", height: "100%", ...appear(frame, 18, 24, 22) }} padding="30px 34px">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <SmallLabel style={{ color: C.amber2 }}>v5 · fusión de dos señales</SmallLabel>
              <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
                2 modelos · 1 decisión
              </Pill>
            </div>

            <div style={{ position: "relative", height: 520, marginTop: 14 }}>
              {/* Conectores convergentes */}
              <svg width="700" height="520" viewBox="0 0 700 520" style={{ position: "absolute", left: 0, top: 0 }}>
                <path d="M 522 108 C 588 108, 582 292, 552 322" fill="none" stroke="rgba(139,216,247,0.5)" strokeWidth="2.4" opacity={s1On} />
                <path d="M 522 362 C 582 362, 580 354, 552 348" fill="none" stroke="rgba(245,185,66,0.55)" strokeWidth="2.4" opacity={s2On} />
                {([
                  { del: 0.35, col: C.ice, y0: 108, c1y: 108, c2y: 292, y3: 322, gate: s1On },
                  { del: 0.6, col: C.amber, y0: 362, c1y: 362, c2y: 354, y3: 348, gate: s2On },
                ] as { del: number; col: string; y0: number; c1y: number; c2y: number; y3: number; gate: number }[]).map(({ del, col, y0, c1y, c2y, y3, gate }, i) => {
                  const t = ((frame / 44 + del) % 1 + 1) % 1;
                  const x = cubic(522, 588, 582, 552, t);
                  const y = cubic(y0, c1y, c2y, y3, t);
                  return <circle key={i} cx={x} cy={y} r="4.5" fill={col} opacity={Math.sin(Math.PI * t) * 0.9 * gate} />;
                })}
              </svg>

              {/* Stream 1 */}
              <div
                style={{
                  position: "absolute",
                  left: 0,
                  top: 26,
                  width: 520,
                  padding: "18px 20px",
                  borderRadius: 18,
                  background: "linear-gradient(145deg, rgba(56,189,248,0.11), rgba(8,18,32,0.75))",
                  border: "1px solid rgba(125,211,252,0.3)",
                  zIndex: 2,
                  opacity: panelReveal * (0.2 + 0.8 * s1On),
                  transform: `scale(${0.95 + 0.05 * s1On})`,
                  boxShadow: `0 0 ${34 * s1On}px rgba(56,189,248,${0.14 * s1On})`,
                }}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 10 }}>
                  <div style={{ maxWidth: 280 }}>
                    <div style={{ fontFamily: F.mono, fontSize: 13.5, letterSpacing: 1.6, color: C.ice }}>SEÑAL 1 · SIGLIP ZERO-SHOT</div>
                    <div style={{ fontFamily: F.sans, fontSize: 26, fontWeight: 640, color: C.snow, marginTop: 6 }}>
                      Prominencia temporal
                    </div>
                    <div style={{ fontFamily: F.sans, fontSize: 18.5, color: C.muted, marginTop: 5, lineHeight: 1.28 }}>
                      ¿En qué momento cambia algo dentro del video?
                    </div>
                  </div>
                  <Sparkline frame={frame} start={fSiglip + 6} color={C.ice} />
                </div>
              </div>

              {/* Stream 2 */}
              <div
                style={{
                  position: "absolute",
                  left: 0,
                  top: 288,
                  width: 520,
                  padding: "18px 20px",
                  borderRadius: 18,
                  background: "linear-gradient(145deg, rgba(245,185,66,0.10), rgba(17,14,10,0.72))",
                  border: "1px solid rgba(245,185,66,0.32)",
                  zIndex: 2,
                  opacity: panelReveal * (0.2 + 0.8 * s2On),
                  transform: `scale(${0.95 + 0.05 * s2On})`,
                  boxShadow: `0 0 ${34 * s2On}px rgba(245,185,66,${0.12 * s2On})`,
                }}
              >
                <div style={{ fontFamily: F.mono, fontSize: 13.5, letterSpacing: 1.6, color: C.amber2 }}>
                  SEÑAL 2 · MODELO DE 5 CLASES
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 26, fontWeight: 640, color: C.snow, marginTop: 6 }}>
                  Puerta de apariencia
                </div>
                <div style={{ fontFamily: F.sans, fontSize: 18.5, color: C.muted, marginTop: 5 }}>
                  Solo acepta si P(avalancha) &gt; 0.6
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 12 }}>
                  {["avalancha", "niebla", "hielo", "deslizamiento", "nieve"].map((cl, i) => (
                    <span
                      key={cl}
                      style={{
                        fontFamily: F.mono,
                        fontSize: 11.5,
                        letterSpacing: 0.5,
                        padding: "4px 8px",
                        borderRadius: 7,
                        color: i === 0 ? C.amber2 : C.muted,
                        background: i === 0 ? "rgba(245,185,66,0.14)" : "rgba(255,255,255,0.04)",
                        border: `1px solid ${i === 0 ? "rgba(245,185,66,0.36)" : "rgba(255,255,255,0.1)"}`,
                        textTransform: "uppercase",
                      }}
                    >
                      {cl}
                    </span>
                  ))}
                </div>
              </div>

              {/* Nodo de fusión */}
              <div
                style={{
                  position: "absolute",
                  right: 0,
                  top: 260,
                  width: 168,
                  height: 168,
                  borderRadius: 99,
                  background: "radial-gradient(circle at 35% 30%, rgba(245,185,66,0.28), rgba(14,22,34,0.95) 70%)",
                  border: "1.6px solid rgba(245,185,66,0.62)",
                  boxShadow: `0 0 ${38 + 12 * Math.sin(frame * 0.07)}px rgba(245,185,66,0.22)`,
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  zIndex: 3,
                  opacity: panelReveal,
                  transform: `scale(${0.86 + 0.14 * panelReveal})`,
                }}
              >
                <div style={{ fontFamily: F.mono, fontSize: 12.5, letterSpacing: 2, color: C.amber2 }}>FUSIÓN</div>
                <div style={{ fontFamily: F.serif, fontSize: 58, fontWeight: 560, color: C.snow, lineHeight: 1 }}>v5</div>
                <div style={{ fontFamily: F.mono, fontSize: 11, letterSpacing: 1.1, color: C.muted, marginTop: 4 }}>alta precisión</div>
              </div>
            </div>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 2 }}>
              <Pill color={C.green} bg="rgba(74,222,128,0.08)" border="rgba(74,222,128,0.24)">
                estable en 6 combinaciones de umbral
              </Pill>
              <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
                SigLIP + modelo de 5 clases
              </Pill>
            </div>
          </Panel>
        </div>

        {/* Acto métricas */}
        <div style={{ position: "absolute", inset: 0, opacity: statsOp }}>
          <Panel style={{ width: "100%", height: "100%" }} padding="26px 28px">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
              <SmallLabel style={{ color: C.amber2 }}>Resultado medido · 6 videos</SmallLabel>
              <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
                v1 → v5
              </Pill>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gridTemplateRows: "1fr 1fr", gap: 16, marginTop: 20, height: 590 }}>
              {stats.map((st, i) => {
                const on = clamp01(prog(frame, st.start, st.start + 20));
                const e = easeOut(on);
                const activeNow = frame >= st.start && (i === stats.length - 1 || frame < stats[i + 1].start);
                return (
                  <div
                    key={st.label}
                    style={{
                      borderRadius: 18,
                      padding: "22px 22px 18px",
                      background: activeNow
                        ? `linear-gradient(155deg, ${st.color}1F, rgba(10,18,31,0.82))`
                        : "linear-gradient(155deg, rgba(18,31,51,0.62), rgba(8,15,26,0.72))",
                      border: `1px solid ${activeNow ? st.color + "77" : "rgba(244,247,251,0.1)"}`,
                      opacity: 0.2 + 0.8 * e,
                      transform: `translateY(${(1 - e) * 18}px) scale(${0.97 + 0.03 * e})`,
                      boxShadow: activeNow ? `0 0 34px ${st.color}22, 0 18px 44px rgba(0,0,0,0.35)` : "0 14px 36px rgba(0,0,0,0.28)",
                      display: "flex",
                      flexDirection: "column",
                      justifyContent: "space-between",
                    }}
                  >
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
                      <div>
                        <div
                          style={{
                            fontFamily: F.serif,
                            fontSize: i === 0 ? 88 : 82,
                            fontWeight: 560,
                            letterSpacing: -2.5,
                            lineHeight: 0.95,
                            color: i === 1 ? C.snow : st.color,
                          }}
                        >
                          {i === 1 ? iouVal : st.big}
                        </div>
                        <div style={{ fontFamily: F.sans, fontSize: 22, fontWeight: 540, color: C.snow, marginTop: 10, lineHeight: 1.18 }}>
                          {st.label}
                        </div>
                      </div>
                      <span style={{ fontFamily: F.mono, fontSize: 13, color: C.dim, marginTop: 4 }}>0{i + 1}</span>
                    </div>

                    {/* Visual extra por tile */}
                    {i === 0 ? (
                      <div>
                        <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
                          {[0, 1, 2, 3, 4].map((k) => {
                            const filled = k < 3 && dotsP > (k + 0.3) / 3.4;
                            return (
                              <span
                                key={k}
                                style={{
                                  flex: 1,
                                  height: 9,
                                  borderRadius: 99,
                                  background: filled ? st.color : "rgba(244,247,251,0.12)",
                                  boxShadow: filled ? `0 0 10px ${st.color}88` : "none",
                                }}
                              />
                            );
                          })}
                        </div>
                        <div style={{ fontFamily: F.mono, fontSize: 14, color: C.muted }}>{st.sub}</div>
                      </div>
                    ) : i === 1 ? (
                      <div>
                        <div style={{ height: 8, borderRadius: 99, background: "rgba(244,247,251,0.1)", overflow: "hidden", marginBottom: 8 }}>
                          <div style={{ width: `${parseFloat(iouVal) * 100}%`, height: "100%", background: `linear-gradient(90deg, ${C.blue}, ${C.ice})` }} />
                        </div>
                        <div style={{ fontFamily: F.mono, fontSize: 14, color: C.muted }}>{st.sub}</div>
                      </div>
                    ) : i === 2 ? (
                      <div>
                        <div style={{ height: 8, borderRadius: 99, background: "rgba(244,247,251,0.1)", overflow: "hidden", marginBottom: 8, display: "flex" }}>
                          <div style={{ width: `${(33 / 660) * 100 * segP}%`, minWidth: 3, height: "100%", background: C.amber }} />
                        </div>
                        <div style={{ fontFamily: F.mono, fontSize: 14, color: C.muted }}>{st.sub}</div>
                      </div>
                    ) : (
                      <div style={{ display: "flex", alignItems: "center", gap: 8, fontFamily: F.mono, fontSize: 14, color: C.green }}>
                        <span>✓</span>
                        <span style={{ color: C.muted }}>{st.sub}</span>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </Panel>
        </div>
      </div>
    </AbsoluteFill>
  );
};



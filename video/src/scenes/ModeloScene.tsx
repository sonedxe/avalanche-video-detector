import React from "react";
import { AbsoluteFill, Img, staticFile, useCurrentFrame } from "remotion";
import { EditorialBackdrop } from "../components/Backdrops";
import { Heading, Panel, Pill, SmallLabel } from "../components/UI";
import { C, F, appear, clamp01, countUp, easeInOut, easeOut, pop, prog, sceneFade } from "../theme";
import { FPS, Scene, cue } from "../timeline";

// F1 de validación por época (outputs/train/baseline-a/log.csv)
const VAL_F1 = [0.3447, 0.6913, 0.6758, 0.7041, 0.7045, 0.7021, 0.7113, 0.7624, 0.7126, 0.6989, 0.7297, 0.7349];

const TrainingCurve: React.FC<{ frame: number; start: number }> = ({ frame, start }) => {
  const W = 548;
  const H = 148;
  const padL = 34;
  const padR = 16;
  const padT = 16;
  const padB = 26;
  const x = (i: number) => padL + (i / (VAL_F1.length - 1)) * (W - padL - padR);
  const y = (v: number) => padT + (1 - (v - 0.25) / 0.6) * (H - padT - padB);
  const p = easeOut(prog(frame, start, start + 65));
  const pts = VAL_F1.map((v, i) => [x(i), y(v)] as const);
  const path = pts.map(([px, py], i) => `${i === 0 ? "M" : "L"} ${px.toFixed(1)} ${py.toFixed(1)}`).join(" ");
  const drawn = Math.max(0, p * (pts.length - 1));
  const idx = Math.floor(drawn);
  const frac = drawn - idx;
  const headX = pts[Math.min(idx + 1, pts.length - 1)][0] * frac + pts[idx][0] * (1 - frac);
  const headY = pts[Math.min(idx + 1, pts.length - 1)][1] * frac + pts[idx][1] * (1 - frac);
  return (
    <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
      {[0.4, 0.6, 0.8].map((g) => (
        <g key={g}>
          <line x1={padL} x2={W - padR} y1={y(g)} y2={y(g)} stroke="rgba(244,247,251,0.09)" strokeWidth={1} />
          <text x={padL - 8} y={y(g) + 4} textAnchor="end" fontFamily={F.mono} fontSize={10} fill={C.dim}>
            {g.toFixed(1)}
          </text>
        </g>
      ))}
      {VAL_F1.map((_, i) => (
        <text key={i} x={x(i)} y={H - 7} textAnchor="middle" fontFamily={F.mono} fontSize={9.5} fill="rgba(159,176,196,0.65)">
          {i + 1}
        </text>
      ))}
      <path
        d={path}
        fill="none"
        stroke={C.ice}
        strokeWidth={2.6}
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray={900}
        strokeDashoffset={900 * (1 - p)}
      />
      {/* Mejor época: 8 */}
      <circle cx={x(7)} cy={y(VAL_F1[7])} r={5} fill={C.amber} opacity={prog(frame, start + 40, start + 55)} />
      <text x={x(7) + 8} y={y(VAL_F1[7]) - 10} fontFamily={F.mono} fontSize={11.5} fill={C.amber2} opacity={prog(frame, start + 44, start + 60)}>
        mejor 0.762 · época 8
      </text>
      <circle cx={headX} cy={headY} r={4} fill={C.snow} opacity={p > 0 && p < 1 ? 1 : 0} />
    </svg>
  );
};

const PulseDot: React.FC<{ frame: number; x1: number; x2: number; y: number; color: string; delay?: number }> = ({
  frame,
  x1,
  x2,
  y,
  color,
  delay = 0,
}) => {
  const t = ((frame / 38 + delay) % 1 + 1) % 1;
  const x = x1 + (x2 - x1) * t;
  return <circle cx={x} cy={y} r={4.2} fill={color} opacity={Math.sin(Math.PI * t) * 0.95} />;
};

export const ModeloScene: React.FC<{ scene: Scene }> = ({ scene }) => {
  const frame = useCurrentFrame();
  const fps = FPS;
  const dur = scene.durationFrames;
  const opacity = sceneFade(frame, dur, 14, 14);

  // Tiempos (frames relativos)
  const fResnet = Math.round((cue(scene, "ResNet", 3.23) - 0.1) * fps);
  const fFoto = Math.round((cue(scene, "una sola vez", 2.5) - 0.05) * fps);
  const fBackbone = Math.round((cue(scene, "cuerpo congelado", 5.79) - 0.1) * fps);
  const fHead = Math.round((cue(scene, "cabeza entrenable", 6.9) - 0.1) * fps);
  const fTras = Math.round((cue(scene, "Tras doce", 8.82) - 0.1) * fps);
  const fF1 = Math.round((cue(scene, "cero coma", 11.95) - 0.05) * fps);
  const fOcho = Math.round((cue(scene, "acierta", 15.07) - 0.1) * fps);
  const act2 = Math.round((cue(scene, "El video", 17.78) - 0.32) * fps);
  const fMuestreo = Math.round((cue(scene, "muestrea", 18.45) - 0.1) * fps);
  const fPuntua = Math.round((cue(scene, "se puntua", 20.61) - 0.1) * fps);
  const fUmbrales = Math.round((cue(scene, "umbrales", 21.86) - 0.1) * fps);
  const fMarcan = Math.round((cue(scene, "marcan", 23.11) - 0.1) * fps);
  const fFin = Math.round((cue(scene, "fin", 23.95) - 0.1) * fps);
  const fCabeza = Math.round((cue(scene, "La cabeza temporal", 25.14) - 0.1) * fps);

  const act1Op = 1 - prog(frame, act2 - 4, act2 + 12);
  const act2Op = prog(frame, act2, act2 + 16);

  // Diagrama acto 1
  const f1Val = countUp(frame, fF1, 42, 0, 0.803, 3);
  const gaugeVal = countUp(frame, fOcho, 34, 0, 0.79, 2);
  const gaugeP = parseFloat(gaugeVal) / 1;
  const gaugeR = 62;
  const gaugeCirc = 2 * Math.PI * gaugeR;

  // Pipeline
  const pipeline = [
    { n: "01", title: "Video local", sub: "mp4 / webm · cámara fija", f: act2 + 8, color: C.ice },
    { n: "02", title: "Muestreo 1 FPS", sub: "fotogramas + timestamps", f: fMuestreo, color: C.ice },
    { n: "03", title: "ResNet50 score", sub: "P(avalancha) por frame", f: fPuntua, color: C.ice },
    { n: "04", title: "Histéresis", sub: "entra 0.6 · sale 0.4", f: fUmbrales, color: C.amber },
    { n: "05", title: "Refinamiento", sub: "5 FPS · ±3 s del candidato", f: fMarcan, color: C.amber },
    { n: "06", title: "Intervalos", sub: "JSON + CSV", f: fFin, color: C.green },
  ];
  const currentPipe = pipeline.reduce((acc, p, i) => (frame >= p.f ? i : acc), -1);

  // Curva de histéresis esquemática
  const smooth = (x: number) => {
    const t = clamp01(x);
    return t * t * (3 - 2 * t);
  };
  const scoreAt = (t: number) => {
    const rise = smooth((t - 7.5) / 4.2);
    const fall = smooth((t - 20.0) / 4.2);
    const base = 0.22 + 0.05 * Math.sin(t * 0.9) + 0.03 * Math.sin(t * 2.3 + 0.6);
    const plateau = 0.86 + 0.035 * Math.sin(t * 2.6) + 0.02 * Math.sin(t * 5.1);
    return clamp01(base * (1 - rise) + plateau * rise * (1 - fall) + base * fall + 0.015 * fall * Math.sin(t * 1.8));
  };
  const chartW = 900;
  const chartH = 318;
  const cL = 50;
  const cR = 26;
  const cT = 24;
  const cB = 40;
  const cX = (t: number) => cL + (t / 30) * (chartW - cL - cR);
  const cY = (v: number) => cT + (1 - v) * (chartH - cT - cB);
  const curvePts = Array.from({ length: 121 }, (_, i) => {
    const t = (i / 120) * 30;
    return [cX(t), cY(scoreAt(t))] as const;
  });
  const curvePath = curvePts.map(([px, py], i) => `${i === 0 ? "M" : "L"} ${px.toFixed(1)} ${py.toFixed(1)}`).join(" ");
  const curveDraw = easeInOut(prog(frame, act2 + 34, fUmbrales + 30));
  // Cruces reales de la curva sintética (t inicio ~11.0, t fin ~22.6)
  const startT = 10.95;
  const endT = 22.8;
  const detectP = prog(frame, fMarcan - 4, fMarcan + 26);
  const playT = (prog(frame, act2 + 34, fUmbrales + 60) * 30) % 30;
  const playX = cX(playT);
  const playY = cY(scoreAt(playT));

  return (
    <AbsoluteFill style={{ opacity }}>
      <EditorialBackdrop seed={3.7} glow="dual" />

      {/* ACTO 1 */}
      <AbsoluteFill style={{ opacity: act1Op }}>
        <div style={{ position: "absolute", left: 112, top: 108 }}>
          <div style={appear(frame, 4, 16, 14)}>
            <Heading size={64}>Transfer learning y umbrales</Heading>
          </div>
          <div style={{ ...appear(frame, 12, 18, 12), marginTop: 8, fontFamily: F.sans, fontSize: 25, color: C.muted }}>
            Una arquitectura fijada una sola vez para toda la tesis.
          </div>
        </div>

        {/* Panel izquierdo */}
        <Panel style={{ position: "absolute", left: 112, top: 226, width: 614, height: 700, ...appear(frame, 10, 22, 20) }} padding="30px 32px">
          <SmallLabel style={{ color: C.ice }}>Arquitectura fija</SmallLabel>
          <div style={{ fontFamily: F.serif, fontSize: 37, fontWeight: 490, lineHeight: 1.13, color: C.snow, marginTop: 10, letterSpacing: -0.5 }}>
            ResNet50 preentrenado en <span style={{ fontStyle: "italic", color: C.amber2 }}>ImageNet</span>
          </div>

          <div style={{ marginTop: 20, display: "flex", flexDirection: "column", gap: 12 }}>
            <div
              style={{
                ...appear(frame, fBackbone, 18, 14),
                display: "flex",
                alignItems: "center",
                gap: 14,
                padding: "13px 16px",
                borderRadius: 14,
                background: "rgba(125,211,252,0.07)",
                border: "1px solid rgba(125,211,252,0.24)",
              }}
            >
              <span style={{ fontSize: 23, color: C.ice }}>❄</span>
              <div>
                <div style={{ fontFamily: F.sans, fontSize: 23, fontWeight: 600, color: C.snow }}>Backbone congelado</div>
                <div style={{ fontFamily: F.mono, fontSize: 14, color: C.muted, letterSpacing: 0.6 }}>features genéricas de ImageNet</div>
              </div>
            </div>
            <div
              style={{
                ...appear(frame, fHead, 18, 14),
                display: "flex",
                alignItems: "center",
                gap: 14,
                padding: "13px 16px",
                borderRadius: 14,
                background: "rgba(245,185,66,0.08)",
                border: "1px solid rgba(245,185,66,0.28)",
              }}
            >
              <span style={{ width: 12, height: 12, borderRadius: 99, background: C.amber, boxShadow: `0 0 14px ${C.amber}` }} />
              <div style={{ flex: 1 }}>
                <div style={{ fontFamily: F.sans, fontSize: 23, fontWeight: 600, color: C.snow }}>Cabeza entrenable</div>
                <div style={{ fontFamily: F.mono, fontSize: 14, color: C.muted, letterSpacing: 0.6 }}>clasificador de avalancha</div>
              </div>
              <span style={{ fontFamily: F.mono, fontSize: 15, color: C.amber2, letterSpacing: 1 }}>SE ENTRENA</span>
            </div>
          </div>

          <div style={{ height: 1, background: C.line, margin: "22px 0 16px" }} />

          <div style={appear(frame, fTras, 18, 12)}>
            <SmallLabel>Test · 478 fotos nunca vistas</SmallLabel>
            <div style={{ display: "flex", alignItems: "flex-end", gap: 18, marginTop: 4 }}>
              <div style={{ fontFamily: F.serif, fontSize: 112, fontWeight: 540, lineHeight: 0.92, letterSpacing: -3, color: C.snow }}>
                {f1Val}
              </div>
              <div style={{ paddingBottom: 12 }}>
                <div style={{ fontFamily: F.mono, fontSize: 19, color: C.amber2, letterSpacing: 1.4 }}>F1 TEST</div>
                <div style={{ ...appear(frame, fOcho, 18, 10), fontFamily: F.sans, fontSize: 22, color: "rgba(244,247,251,0.88)", marginTop: 4 }}>
                  ≈ 8 de cada 10 aciertos
                </div>
              </div>
            </div>
          </div>

          <div style={{ marginTop: 14, display: "flex", gap: 10, flexWrap: "wrap", ...appear(frame, fTras + 12, 16, 10) }}>
            <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
              12 épocas · GPU
            </Pill>
            <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
              parada temprana
            </Pill>
          </div>

          <div style={{ marginTop: 16, padding: "12px 14px 8px", borderRadius: 14, background: "rgba(5,10,18,0.55)", border: "1px solid rgba(244,247,251,0.08)" }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 2 }}>
              <span style={{ fontFamily: F.mono, fontSize: 12.5, letterSpacing: 1.2, color: C.dim, textTransform: "uppercase" }}>
                F1 validación por época
              </span>
              <span style={{ fontFamily: F.mono, fontSize: 12.5, color: C.ice }}>0.34 → 0.76</span>
            </div>
            <TrainingCurve frame={frame} start={Math.round((cue(scene, "doce epocas", 9.1) - 0.1) * fps)} />
          </div>
        </Panel>

        {/* Panel derecho: diagrama */}
        <Panel style={{ position: "absolute", left: 752, top: 226, width: 1056, height: 700, ...appear(frame, 16, 24, 22) }} padding="28px 34px">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <SmallLabel style={{ color: C.ice }}>De la imagen a la probabilidad</SmallLabel>
            <Pill color={C.muted} bg="rgba(255,255,255,0.03)" border="rgba(255,255,255,0.14)">
              backbone fijo
            </Pill>
          </div>

          <div style={{ position: "relative", height: 388, marginTop: 12 }}>
            <svg width="988" height="388" viewBox="0 0 988 388" style={{ position: "absolute", inset: 0 }}>
              <defs>
                <marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse">
                  <path d="M 0 1 L 9 5 L 0 9 z" fill="rgba(159,176,196,0.7)" />
                </marker>
              </defs>
              {/* conectores */}
              <line x1="244" y1="152" x2="306" y2="152" stroke="rgba(159,176,196,0.45)" strokeWidth="2" markerEnd="url(#arr)" />
              <line x1="520" y1="152" x2="582" y2="152" stroke="rgba(159,176,196,0.45)" strokeWidth="2" markerEnd="url(#arr)" />
              <line x1="762" y1="152" x2="820" y2="152" stroke="rgba(159,176,196,0.45)" strokeWidth="2" markerEnd="url(#arr)" />
              <PulseDot frame={frame} x1={246} x2={300} y={152} color={C.ice} />
              <PulseDot frame={frame} x1={522} x2={576} y={152} color={C.amber} delay={0.4} />
              <PulseDot frame={frame} x1={764} x2={814} y={152} color={C.amber2} delay={0.75} />

              <text x="270" y="142" textAnchor="middle" fontFamily={F.mono} fontSize="11" fill={C.dim}>foto</text>
              <text x="551" y="142" textAnchor="middle" fontFamily={F.mono} fontSize="11" fill={C.dim}>features</text>
              <text x="792" y="142" textAnchor="middle" fontFamily={F.mono} fontSize="11" fill={C.dim}>score</text>
            </svg>

            {/* Entrada (foto real UIBK) */}
            <div
              style={{
                position: "absolute",
                left: 0,
                top: 62,
                width: 232,
                padding: 10,
                borderRadius: 16,
                background: "rgba(5,10,18,0.7)",
                border: "1px solid rgba(244,247,251,0.14)",
                ...pop(frame, fps, Math.round((cue(scene, "La arquitectura", 0.9)) * fps), 18),
              }}
            >
              <div style={{ borderRadius: 10, overflow: "hidden", height: 132 }}>
                <Img src={staticFile("evidence/uibk_sample_pos.jpg")} style={{ width: "100%", height: "100%", objectFit: "cover" }} />
              </div>
              <div style={{ display: "flex", justifyContent: "space-between", marginTop: 8, padding: "0 2px" }}>
                <span style={{ fontFamily: F.mono, fontSize: 12, color: C.muted, letterSpacing: 1 }}>FOTO REAL · UIBK</span>
                <span style={{ fontFamily: F.mono, fontSize: 12, color: C.green }}>avalancha</span>
              </div>
            </div>

            {/* Backbone ResNet50: slabs */}
            <div style={{ position: "absolute", left: 318, top: 22, width: 216, height: 300 }}>
              {[0, 1, 2, 3].map((i) => {
                const p = easeOut(prog(frame, fResnet + i * 5, fResnet + 18 + i * 5));
                return (
                  <div
                    key={i}
                    style={{
                      position: "absolute",
                      left: 20 + i * 16,
                      top: 22 + i * 20,
                      width: 168,
                      height: 218,
                      borderRadius: 14,
                      background: `linear-gradient(150deg, rgba(56,189,248,${0.11 + i * 0.02}), rgba(10,24,42,0.7))`,
                      border: `1.2px solid rgba(125,211,252,${0.34 + i * 0.14})`,
                      boxShadow: "inset 0 0 30px rgba(56,189,248,0.05)",
                      opacity: p,
                      transform: `translateX(${(1 - p) * -18}px)`,
                    }}
                  />
                );
              })}
              <div
                style={{
                  position: "absolute",
                  left: 34,
                  top: 108,
                  width: 170,
                  textAlign: "center",
                  ...appear(frame, fResnet + 12, 18, 10),
                }}
              >
                <div style={{ fontFamily: F.mono, fontSize: 13, letterSpacing: 1.6, color: C.ice }}>BACKBONE</div>
                <div style={{ fontFamily: F.serif, fontSize: 33, fontWeight: 520, color: C.snow, letterSpacing: -0.6 }}>ResNet50</div>
                <div style={{ marginTop: 10, ...appear(frame, fBackbone, 18, 10) }}>
                  <Pill style={{ fontSize: 13, padding: "6px 11px" }}>❄ Congelado</Pill>
                </div>
              </div>
              <div style={{ position: "absolute", left: 20, top: 330, width: 200, textAlign: "center", fontFamily: F.mono, fontSize: 12.5, color: C.dim, letterSpacing: 1, whiteSpace: "nowrap", zIndex: 5 }}>
                features fijas · sin reentrenar
              </div>
            </div>

            {/* Cabeza entrenable */}
            <div
              style={{
                position: "absolute",
                left: 592,
                top: 58,
                width: 166,
                height: 212,
                borderRadius: 18,
                background: "linear-gradient(160deg, rgba(245,185,66,0.16), rgba(26,20,10,0.65))",
                border: "1.4px solid rgba(245,185,66,0.52)",
                boxShadow: `0 0 ${34 + 10 * Math.sin(frame * 0.08)}px rgba(245,185,66,0.13)`,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                gap: 14,
                ...pop(frame, fps, fHead, 18),
              }}
            >
              <div style={{ display: "flex", gap: 7 }}>
                {[0.45, 0.85, 0.62, 0.95].map((h, i) => (
                  <div key={i} style={{ width: 10, height: 42, borderRadius: 4, background: "rgba(245,185,66,0.14)", display: "flex", alignItems: "flex-end" }}>
                    <div
                      style={{
                        width: "100%",
                        height: `${h * 100 * easeOut(prog(frame, fHead + i * 5, fHead + 22 + i * 5))}%`,
                        borderRadius: 4,
                        background: `linear-gradient(180deg, ${C.amber2}, ${C.amber})`,
                      }}
                    />
                  </div>
                ))}
              </div>
              <div style={{ textAlign: "center" }}>
                <div style={{ fontFamily: F.mono, fontSize: 12.5, letterSpacing: 1.5, color: C.amber2 }}>CABEZA</div>
                <div style={{ fontFamily: F.sans, fontSize: 22, fontWeight: 650, color: C.snow, lineHeight: 1.15 }}>Lineal</div>
                <div style={{ fontFamily: F.sans, fontSize: 16, color: C.muted, marginTop: 2 }}>entrenable</div>
              </div>
            </div>

            {/* Salida: gauge */}
            <div style={{ position: "absolute", left: 836, top: 34, width: 150, height: 270 }}>
              <svg width="150" height="210" viewBox="0 0 150 210">
                <circle cx="75" cy="108" r={gaugeR} fill="none" stroke="rgba(244,247,251,0.1)" strokeWidth="12" />
                <circle
                  cx="75"
                  cy="108"
                  r={gaugeR}
                  fill="none"
                  stroke={C.amber}
                  strokeWidth="12"
                  strokeLinecap="round"
                  strokeDasharray={gaugeCirc}
                  strokeDashoffset={gaugeCirc * (1 - gaugeP)}
                  transform="rotate(-90 75 108)"
                />
                <text x="75" y="102" textAnchor="middle" fontFamily={F.mono} fontSize="12" fill={C.muted} letterSpacing="1.2">
                  P(avalancha)
                </text>
                <text x="75" y="136" textAnchor="middle" fontFamily={F.serif} fontSize="38" fontWeight="540" fill={C.snow}>
                  {gaugeVal}
                </text>
              </svg>
              <div style={{ textAlign: "center", marginTop: 4 }}>
                <Pill color={C.green} bg="rgba(74,222,128,0.08)" border="rgba(74,222,128,0.26)" style={{ fontSize: 13 }}>
                  score del frame
                </Pill>
              </div>
            </div>
          </div>

          <div style={{ display: "flex", gap: 14, marginTop: 22 }}>
            {[
              ["3 071", "fotos de entrenamiento", C.ice],
              ["541", "fotos de validación", C.ice],
              ["478", "fotos de prueba · F1 0.803", C.amber2],
            ].map(([num, lab, col]) => (
              <div
                key={lab}
                style={{
                  flex: 1,
                  padding: "14px 18px",
                  borderRadius: 14,
                  background: "rgba(255,255,255,0.035)",
                  border: "1px solid rgba(244,247,251,0.09)",
                }}
              >
                <div style={{ fontFamily: F.serif, fontSize: 34, fontWeight: 560, color: col, letterSpacing: -0.5 }}>{num}</div>
                <div style={{ fontFamily: F.sans, fontSize: 18, color: C.muted, marginTop: 1 }}>{lab}</div>
              </div>
            ))}
          </div>
        </Panel>
      </AbsoluteFill>

      {/* ACTO 2 */}
      <AbsoluteFill style={{ opacity: act2Op }}>
        <div style={{ position: "absolute", left: 112, top: 108, right: 112, display: "flex", justifyContent: "space-between", alignItems: "flex-end" }}>
          <div>
            <div style={appear(frame, act2 + 4, 16, 14)}>
              <Heading size={64}>Del fotograma al intervalo</Heading>
            </div>
            <div style={{ ...appear(frame, act2 + 10, 18, 12), marginTop: 8, fontFamily: F.sans, fontSize: 25, color: C.muted }}>
              Seis pasos: del video local a los tramos con inicio y fin.
            </div>
          </div>
          <div style={{ paddingBottom: 8 }}>
            <Pill>Pipeline MVP · ejecutado</Pill>
          </div>
        </div>

        {/* Pipeline */}
        <div style={{ position: "absolute", left: 112, top: 236, width: 1696, height: 168 }}>
          {pipeline.map((p, i) => {
            const x = i * (256 + 32);
            const on = frame >= p.f;
            const isCurrent = currentPipe === i;
            const sc = pop(frame, fps, p.f, 17);
            return (
              <React.Fragment key={p.n}>
                <div
                  style={{
                    position: "absolute",
                    left: x,
                    top: 0,
                    width: 256,
                    height: 150,
                    borderRadius: 18,
                    padding: "18px 20px",
                    background: on ? "linear-gradient(155deg, rgba(17,31,51,0.9), rgba(8,15,27,0.9))" : "rgba(10,18,31,0.45)",
                    border: `1px solid ${isCurrent ? p.color : on ? "rgba(244,247,251,0.18)" : "rgba(244,247,251,0.07)"}`,
                    boxShadow: isCurrent ? `0 0 38px ${p.color}33, 0 20px 50px rgba(0,0,0,0.4)` : "0 14px 40px rgba(0,0,0,0.28)",
                    opacity: on ? 0.35 + 0.65 * clamp01(sc.opacity) : 0.22,
                    transform: on ? `translateY(${(1 - clamp01(sc.opacity)) * 16}px)` : "translateY(10px)",
                    overflow: "hidden",
                  }}
                >
                  <div style={{ position: "absolute", left: 0, top: 0, bottom: 0, width: 4, background: p.color, opacity: on ? 0.9 : 0.25 }} />
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontFamily: F.mono, fontSize: 15, letterSpacing: 1.8, color: p.color }}>{p.n}</span>
                    {isCurrent ? <span style={{ width: 9, height: 9, borderRadius: 99, background: p.color, boxShadow: `0 0 12px ${p.color}` }} /> : null}
                  </div>
                  <div style={{ fontFamily: F.sans, fontSize: 25, fontWeight: 640, color: C.snow, marginTop: 10, letterSpacing: -0.3 }}>{p.title}</div>
                  <div style={{ fontFamily: F.mono, fontSize: 13.5, color: on ? C.muted : C.dim, marginTop: 5 }}>{p.sub}</div>
                </div>
                {i < pipeline.length - 1 ? (
                  <svg width="32" height="150" style={{ position: "absolute", left: x + 256, top: 0 }}>
                    <line x1="2" y1="75" x2="28" y2="75" stroke="rgba(159,176,196,0.35)" strokeWidth="2" />
                    <path d="M 22 69 L 30 75 L 22 81 Z" fill="rgba(159,176,196,0.55)" />
                    <PulseDot frame={frame} x1={2} x2={28} y={75} color={p.color} delay={i * 0.17} />
                  </svg>
                ) : null}
              </React.Fragment>
            );
          })}
        </div>

        {/* Panel histéresis */}
        <Panel
          style={{ position: "absolute", left: 112, top: 438, width: 1024, height: 478, ...appear(frame, act2 + 14, 22, 18) }}
          padding="24px 30px 20px"
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <SmallLabel style={{ color: C.amber2 }}>Histéresis · dos umbrales</SmallLabel>
            <div style={{ display: "flex", gap: 16, fontFamily: F.mono, fontSize: 13.5 }}>
              <span style={{ color: C.amber }}>● entra si supera 0.6</span>
              <span style={{ color: C.ice }}>● sale si cae bajo 0.4</span>
            </div>
          </div>
          <svg width="960" height="382" viewBox="0 0 960 382" style={{ marginTop: 6 }}>
            <defs>
              <clipPath id="curveReveal">
                <rect x="0" y="0" width={cL + (chartW - cL - cR) * curveDraw} height={chartH + 40} />
              </clipPath>
              <linearGradient id="detectFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={C.amber} stopOpacity="0.22" />
                <stop offset="100%" stopColor={C.amber} stopOpacity="0.02" />
              </linearGradient>
            </defs>
            {/* marco */}
            <line x1={cL} y1={cT} x2={cL} y2={chartH - cB} stroke="rgba(244,247,251,0.2)" strokeWidth="1.4" />
            <line x1={cL} y1={chartH - cB} x2={chartW - cR} y2={chartH - cB} stroke="rgba(244,247,251,0.2)" strokeWidth="1.4" />
            {[0, 0.25, 0.5, 0.75, 1.0].map((v) => (
              <g key={v}>
                <line x1={cL} x2={chartW - cR} y1={cY(v)} y2={cY(v)} stroke="rgba(244,247,251,0.07)" strokeWidth="1" />
                <text x={cL - 10} y={cY(v) + 4} textAnchor="end" fontFamily={F.mono} fontSize="12" fill={C.dim}>
                  {v.toFixed(2)}
                </text>
              </g>
            ))}
            {[0, 5, 10, 15, 20, 25, 30].map((t) => (
              <text key={t} x={cX(t)} y={chartH - cB + 22} textAnchor="middle" fontFamily={F.mono} fontSize="12" fill={C.dim}>
                {t}s
              </text>
            ))}
            {/* umbrales */}
            <line x1={cL} x2={chartW - cR} y1={cY(0.6)} y2={cY(0.6)} stroke={C.amber} strokeWidth="1.8" strokeDasharray="7 7" opacity="0.85" />
            <line x1={cL} x2={chartW - cR} y1={cY(0.4)} y2={cY(0.4)} stroke={C.ice} strokeWidth="1.8" strokeDasharray="7 7" opacity="0.75" />
            <text x={chartW - cR - 4} y={cY(0.6) - 9} textAnchor="end" fontFamily={F.mono} fontSize="13.5" fill={C.amber2}>
              umbral de entrada · 0.6
            </text>
            <text x={chartW - cR - 4} y={cY(0.4) - 9} textAnchor="end" fontFamily={F.mono} fontSize="13.5" fill={C.ice}>
              umbral de salida · 0.4
            </text>

            {/* zona detectada */}
            <rect
              x={cX(startT)}
              y={cT}
              width={(cX(endT) - cX(startT)) * easeOut(detectP)}
              height={chartH - cT - cB}
              fill="url(#detectFill)"
              opacity={detectP}
            />
            {detectP > 0.1 ? (
              <>
                <line x1={cX(startT)} x2={cX(startT)} y1={cT} y2={chartH - cB} stroke={C.amber} strokeWidth="1.2" opacity={0.6 * detectP} />
                <line x1={cX(endT)} x2={cX(endT)} y1={cT} y2={chartH - cB} stroke={C.ice} strokeWidth="1.2" opacity={0.6 * detectP} />
                <text
                  x={(cX(startT) + cX(endT)) / 2}
                  y={cT + 15}
                  textAnchor="middle"
                  fontFamily={F.mono}
                  fontSize="13"
                  letterSpacing="1.2"
                  fill={C.amber2}
                  opacity={detectP}
                >
                  EVENTO DETECTADO · inicio y fin
                </text>
              </>
            ) : null}

            {/* curva */}
            <g clipPath="url(#curveReveal)">
              <path d={curvePath} fill="none" stroke={C.snow} strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
            </g>
            {curveDraw > 0.02 ? (
              <>
                <circle cx={playX} cy={playY} r="6.5" fill={C.snow} opacity={0.95} />
                <circle cx={playX} cy={playY} r="13" fill="none" stroke={C.snow} strokeWidth="1.5" opacity={0.35} />
              </>
            ) : null}
            <text x={cL} y={chartH - 2} fontFamily={F.mono} fontSize="12" fill={C.dim}>
              score del modelo en el tiempo (esquema)
            </text>
          </svg>
        </Panel>

        {/* Cabeza temporal */}
        <Panel
          style={{
            position: "absolute",
            left: 1160,
            top: 438,
            width: 648,
            height: 478,
            ...appear(frame, act2 + 20, 22, 18),
            opacity: 0.28 + 0.72 * easeOut(prog(frame, fCabeza, fCabeza + 22)),
            border: `1px dashed ${frame >= fCabeza ? "rgba(245,185,66,0.55)" : "rgba(244,247,251,0.18)"}`,
            transform: `translateY(${Math.sin(frame * 0.03) * (frame >= fCabeza ? 2.5 : 0)}px)`,
          }}
          padding="28px 30px"
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <SmallLabel style={{ color: frame >= fCabeza ? C.amber2 : C.dim }}>Cabeza temporal · segunda parte del OE2</SmallLabel>
            <span style={{ fontFamily: F.mono, fontSize: 13, color: C.dim }}>04 s</span>
          </div>
          <div style={{ fontFamily: F.serif, fontSize: 42, fontWeight: 490, color: C.snow, lineHeight: 1.12, marginTop: 14, letterSpacing: -0.6 }}>
            Mirar la <span style={{ fontStyle: "italic", color: C.amber2 }}>secuencia</span>, no solo la foto.
          </div>

          {/* tira de 4 segundos */}
          <div style={{ display: "flex", gap: 8, marginTop: 24 }}>
            {[0, 1, 2, 3].map((i) => (
              <div
                key={i}
                style={{
                  flex: 1,
                  height: 92,
                  borderRadius: 12,
                  background: `linear-gradient(150deg, rgba(56,189,248,${0.12 - i * 0.015}), rgba(8,16,28,0.7))`,
                  border: "1px solid rgba(125,211,252,0.24)",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                  justifyContent: "center",
                  gap: 4,
                  opacity: 0.5 + 0.5 * easeOut(prog(frame, fCabeza + i * 4, fCabeza + 16 + i * 4)),
                }}
              >
                <span style={{ fontFamily: F.mono, fontSize: 13, color: C.ice }}>t+{i}s</span>
                <span style={{ width: 26, height: 3, borderRadius: 4, background: "rgba(139,216,247,0.5)" }} />
              </div>
            ))}
          </div>

          <div style={{ marginTop: 24, display: "flex", flexDirection: "column", gap: 11 }}>
            {[
              "Clips de 4 segundos con cabeza recurrente",
              "Excluye los tramos ambiguos de la anotación",
              "División por video completo, sin fuga",
            ].map((t, i) => (
              <div key={t} style={{ display: "flex", alignItems: "center", gap: 12, fontFamily: F.sans, fontSize: 22, color: "rgba(244,247,251,0.86)" }}>
                <span style={{ width: 7, height: 7, borderRadius: 99, background: C.amber, display: "inline-block" }} />
                {t}
              </div>
            ))}
          </div>

          <div style={{ marginTop: 24, display: "flex", gap: 10, flexWrap: "wrap", ...appear(frame, fCabeza + 8, 18, 10) }}>
            <Pill style={{ fontSize: 13.5 }}>Implementada</Pill>
            <Pill color={C.amber2} bg="rgba(245,185,66,0.09)" border="rgba(245,185,66,0.3)" style={{ fontSize: 13.5 }}>
              Pendiente de entrenar
            </Pill>
          </div>
        </Panel>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

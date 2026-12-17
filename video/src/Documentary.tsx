import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile } from "remotion";
import { Captions, Grain, Preload, TopChrome, Vignette } from "./components/Chrome";
import { C } from "./theme";
import { SCENES } from "./timeline";
import { HookScene } from "./scenes/HookScene";
import { TesisScene } from "./scenes/TesisScene";
import { DatosScene } from "./scenes/DatosScene";
import { ModeloScene } from "./scenes/ModeloScene";
import { ResultadosScene } from "./scenes/ResultadosScene";
import { LimitesScene } from "./scenes/LimitesScene";
import { CierreScene } from "./scenes/CierreScene";
import { CreditosScene } from "./scenes/CreditosScene";

const SceneSwitch: React.FC<{ id: string; scene: (typeof SCENES)[number] }> = ({ id, scene }) => {
  switch (id) {
    case "hook":
      return <HookScene scene={scene} />;
    case "tesis":
      return <TesisScene scene={scene} />;
    case "datos":
      return <DatosScene scene={scene} />;
    case "modelo":
      return <ModeloScene scene={scene} />;
    case "resultados":
      return <ResultadosScene scene={scene} />;
    case "limites":
      return <LimitesScene scene={scene} />;
    case "cierre":
      return <CierreScene scene={scene} />;
    case "creditos":
      return <CreditosScene scene={scene} />;
    default:
      return null;
  }
};

export const Documentary: React.FC = () => {
  return (
    <AbsoluteFill style={{ background: C.ink }}>
      <Preload />
      <Audio src={staticFile("audio/final_audio.wav")} />
      {SCENES.map((scene) => (
        <Sequence key={scene.id} from={scene.startFrame} durationInFrames={scene.durationFrames} name={scene.id}>
          <SceneSwitch id={scene.id} scene={scene} />
        </Sequence>
      ))}
      <TopChrome />
      <Captions />
      <Grain />
      <Vignette />
    </AbsoluteFill>
  );
};

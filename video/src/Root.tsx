import React from "react";
import { Composition } from "remotion";
import { Documentary } from "./Documentary";
import { timeline } from "./timeline";

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Documental"
      component={Documentary}
      durationInFrames={timeline.totalFrames}
      fps={timeline.fps}
      width={timeline.width}
      height={timeline.height}
    />
  );
};

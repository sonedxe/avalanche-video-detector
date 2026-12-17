import raw from "./timeline.json";

export type Word = { text: string; start: number; end: number };
export type Scene = {
  id: string;
  chapter: string;
  title: string;
  startFrame: number;
  durationFrames: number;
  startSec: number;
  durationSec: number;
  voStartSec: number | null;
  voDurationSec: number;
  leadIn: number;
  text: string;
  wordCount: number;
  words: Word[];
};
export type Caption = { start: number; end: number; text: string; words: Word[] };
export type Timeline = {
  fps: number;
  width: number;
  height: number;
  totalFrames: number;
  totalSec: number;
  scenes: Scene[];
  captions: Caption[];
};

export const timeline = raw as unknown as Timeline;
export const FPS = timeline.fps;
export const SCENES = timeline.scenes;
export const SCENE_BY_ID = Object.fromEntries(timeline.scenes.map((s) => [s.id, s])) as Record<string, Scene>;

export const norm = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]/g, "");

/**
 * Devuelve el tiempo (en segundos, relativo al inicio de la escena) en que se
 * pronuncia una palabra o frase del guion. Si no la encuentra, devuelve fallback.
 */
export const cue = (scene: Scene, phrase: string, fallback = 0, occurrence = 0): number => {
  const parts = phrase.split(/\s+/).map(norm).filter(Boolean);
  const toks = scene.words.map((w) => norm(w.text));
  let hits = 0;
  for (let i = 0; i <= toks.length - parts.length; i++) {
    let ok = true;
    for (let j = 0; j < parts.length; j++) {
      if (toks[i + j] !== parts[j]) {
        ok = false;
        break;
      }
    }
    if (ok) {
      if (hits === occurrence) return Math.max(0, scene.words[i].start - scene.startSec);
      hits++;
    }
  }
  return fallback;
};

export const cueFrame = (scene: Scene, phrase: string, fallback = 0, occurrence = 0): number =>
  Math.round(cue(scene, phrase, fallback, occurrence) * FPS);

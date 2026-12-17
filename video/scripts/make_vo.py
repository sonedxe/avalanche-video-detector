"""Genera la voz en off (edge-tts, español Perú) y la línea de tiempo por palabra.

Salidas:
  video/public/audio/vo/<scene>.mp3 / .wav
  video/data/vo.json        (duraciones + palabras por escena)
  video/data/timeline.json  (escenas, palabras globales y líneas de subtítulos)
  video/src/timeline.json   (copia para importar desde Remotion)
"""
import asyncio
import json
import math
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
PUB = ROOT / "public" / "audio" / "vo"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 30


async def synth_scene(scene, voice, rate, pitch):
    out_mp3 = PUB / f"{scene['id']}.mp3"
    out_wav = PUB / f"{scene['id']}.wav"
    comm = edge_tts.Communicate(
        scene["text"], voice, rate=rate, pitch=pitch, boundary="WordBoundary"
    )
    words = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                dur = chunk["duration"] / 1e7
                text = (chunk.get("text") or "").strip()
                if text:
                    words.append({"text": text, "start": round(start, 3), "end": round(start + dur, 3)})
    # Los tokens de WordBoundary vienen sin puntuación. Si coinciden en número
    # con las palabras del guion, restauramos la grafía original (tildes y signos).
    script_tokens = scene["text"].split()
    if len(script_tokens) == len(words):
        for w, tok in zip(words, script_tokens):
            w["text"] = tok
    # Convertir a WAV 48 kHz mono para duración exacta y mezcla posterior
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(out_mp3),
         "-ar", "48000", "-ac", "1", str(out_wav)],
        check=True,
    )
    with wave.open(str(out_wav), "rb") as w:
        duration = w.getnframes() / w.getframerate()
    return {"mp3": str(out_mp3), "wav": str(out_wav), "duration": round(duration, 3), "words": words}


def build_captions(global_words):
    """Agrupa palabras en líneas legibles de 4-8 palabras."""
    lines = []
    cur = []
    for i, w in enumerate(global_words):
        cur.append(w)
        text_so_far = " ".join(x["text"] for x in cur)
        tok = w["text"]
        hard_end = tok.endswith((".", "?", "!", "…", "»"))
        soft_end = tok.endswith((",", ";", ":"))
        n = len(cur)
        too_long = n >= 7 or len(text_so_far) >= 46
        if hard_end or (soft_end and n >= 3) or too_long or n >= 8:
            lines.append(cur)
            cur = []
    if cur:
        lines.append(cur)
    out = []
    for idx, ws in enumerate(lines):
        start = max(0.0, ws[0]["start"] - 0.06)
        end = ws[-1]["end"] + 0.28
        if idx + 1 < len(lines):
            end = min(end, lines[idx + 1][0]["start"] - 0.06)
        out.append({"start": round(start, 3), "end": round(end, 3), "text": " ".join(w["text"] for w in ws), "words": ws})
    return out


async def main():
    cfg = json.loads((DATA / "script.json").read_text(encoding="utf-8"))
    PUB.mkdir(parents=True, exist_ok=True)
    voice, rate, pitch, fps = cfg["voice"], cfg["rate"], cfg["pitch"], cfg.get("fps", FPS)

    scenes_out = []
    cursor_sec = 0.0
    cursor_frame = 0
    global_words = []

    for scene in cfg["scenes"]:
        print(f"[tts] {scene['id']} ...", flush=True)
        r = await synth_scene(scene, voice, rate, pitch)
        vo_dur = r["duration"]
        raw_dur = max(scene["minDuration"], scene["leadIn"] + vo_dur + scene["tail"])
        dur_frames = math.ceil(raw_dur * fps)
        dur_sec = dur_frames / fps
        start_sec = cursor_frame / fps
        words_abs = []
        for w in r["words"]:
            wa = {
                "text": w["text"],
                "start": round(start_sec + scene["leadIn"] + w["start"], 3),
                "end": round(start_sec + scene["leadIn"] + w["end"], 3),
            }
            words_abs.append(wa)
            global_words.append(wa)
        scenes_out.append({
            "id": scene["id"],
            "chapter": scene["chapter"],
            "title": scene["title"],
            "startFrame": cursor_frame,
            "durationFrames": dur_frames,
            "startSec": round(start_sec, 3),
            "durationSec": round(dur_sec, 3),
            "voStartSec": round(start_sec + scene["leadIn"], 3),
            "voDurationSec": vo_dur,
            "leadIn": scene["leadIn"],
            "text": scene["text"],
            "wordCount": len(words_abs),
            "words": words_abs,
        })
        print(f"       vo={vo_dur:.2f}s  scene={dur_sec:.2f}s  frames={dur_frames}  words={len(words_abs)}", flush=True)
        cursor_frame += dur_frames
        cursor_sec = cursor_frame / fps

    # Escena de créditos (sin voz)
    credits_frames = cfg.get("creditsFrames", 240)
    scenes_out.append({
        "id": "creditos",
        "chapter": "CRÉDITOS",
        "title": "Créditos y fuentes",
        "startFrame": cursor_frame,
        "durationFrames": credits_frames,
        "startSec": round(cursor_frame / fps, 3),
        "durationSec": round(credits_frames / fps, 3),
        "voStartSec": None,
        "voDurationSec": 0,
        "leadIn": 0,
        "text": "",
        "wordCount": 0,
        "words": [],
    })
    cursor_frame += credits_frames
    total_frames = cursor_frame
    total_sec = total_frames / fps

    captions = build_captions(global_words)
    timeline = {
        "fps": fps,
        "width": cfg.get("width", 1920),
        "height": cfg.get("height", 1080),
        "totalFrames": total_frames,
        "totalSec": round(total_sec, 3),
        "scenes": scenes_out,
        "captions": captions,
    }
    (DATA / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    (ROOT / "src" / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    (DATA / "vo.json").write_text(json.dumps({"voice": voice, "rate": rate, "pitch": pitch, "scenes": scenes_out}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTOTAL: {total_sec:.2f}s ({total_frames} frames @ {fps}fps) | captions={len(captions)}")
    for s in scenes_out:
        print(f"  {s['id']:<10} {s['startSec']:6.2f}s  dur={s['durationSec']:5.2f}s  vo={s['voDurationSec']:5.2f}s")


if __name__ == "__main__":
    asyncio.run(main())

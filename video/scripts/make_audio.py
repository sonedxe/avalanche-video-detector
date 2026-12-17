"""Mezcla final de audio: narración + música original sintetizada + sfx + masterizado.

Todo se sintetiza con numpy/scipy (sin samples ni librerías de terceros).
Salida: video/public/audio/final_audio.wav (48 kHz, estéreo, ~-15 LUFS)
"""
import json
import re
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy import signal
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
TL = json.loads((ROOT / "data" / "timeline.json").read_text(encoding="utf-8"))
SR = 48000
FPS = TL["fps"]
TOTAL = TL["totalFrames"] / FPS
N = int(round(TOTAL * SR))
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
rng = np.random.default_rng(2026)

# Frecuencias de acordes (Hz)
DM = [73.42, 110.00, 146.83, 174.61, 220.00, 329.63]          # Re menor add9
BB = [58.27, 116.54, 146.83, 174.61, 233.08, 293.66]          # Si bemol maj7
FF = [87.31, 130.81, 174.61, 220.00, 261.63, 329.63]          # Fa maj7
CC = [65.41, 98.00, 130.81, 164.81, 196.00, 293.66]           # Do add9
DEND = [73.42, 110.00, 146.83, 185.00, 220.00, 293.66, 369.99]  # Re mayor (cierre)

MOTIFS = {
    "dm": [293.66, 440.00, 349.23, 523.25, 440.00, 329.63],
    "bb": [293.66, 466.16, 349.23, 587.33, 466.16, 440.00],
    "f": [261.63, 440.00, 523.25, 698.46, 523.25, 440.00],
    "c": [261.63, 392.00, 523.25, 659.25, 587.33, 392.00],
    "dend": [293.66, 440.00, 369.99, 587.33, 739.99, 587.33],
}


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR, path
        raw = w.readframes(w.getnframes())
        data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        if w.getnchannels() == 2:
            data = data.reshape(-1, 2).mean(axis=1)
    return data


def write_wav(path, stereo):
    x = np.clip(stereo, -1.0, 1.0)
    pcm = (x * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def add_mono(buf, start_s, sig, gain=1.0, pan=0.0):
    """buf estéreo (N,2), sig mono. pan en [-1,1]."""
    i0 = int(round(start_s * SR))
    if i0 >= len(buf):
        return
    if i0 < 0:
        sig = sig[-i0:]
        i0 = 0
    n = min(len(sig), len(buf) - i0)
    if n <= 0:
        return
    left = np.sqrt(0.5 * (1 - pan))
    right = np.sqrt(0.5 * (1 + pan))
    buf[i0:i0 + n, 0] += sig[:n] * gain * left
    buf[i0:i0 + n, 1] += sig[:n] * gain * right


def make_reverb_ir(seconds=2.8, cutoff=3800.0):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, (n, 2)).astype(np.float32)
    sos = signal.butter(2, cutoff, "low", fs=SR, output="sos")
    noise = signal.sosfilt(sos, noise, axis=0)
    decay = np.exp(-t * 2.4)
    ir = (noise * decay[:, None]).astype(np.float32)
    ir /= np.sqrt((ir ** 2).sum(axis=0, keepdims=True))
    return ir


def tilted_noise_sweep(dur, f0=250, f1=3200, f2=900):
    """Whoosh: ruido con envolvente y barrido de banda (procesado por bloques)."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.normal(0, 1, n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    block = 2048
    hop = 1024
    window = np.hanning(block).astype(np.float32)
    for i in range(0, max(1, n - block), hop):
        frac = i / max(1, n - block)
        if frac < 0.55:
            fc = f0 + (f1 - f0) * (frac / 0.55) ** 1.6
        else:
            fc = f1 + (f2 - f1) * ((frac - 0.55) / 0.45)
        seg = noise[i:i + block] * window[: len(noise[i:i + block])]
        sos = signal.butter(2, [max(40, fc * 0.55), min(SR / 2 - 100, fc * 1.8)], "bandpass", fs=SR, output="sos")
        filt = signal.sosfilt(sos, seg)
        out[i:i + len(filt)] += filt * 0.65
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 2 * (1 - np.clip(t / dur, 0, 1)) ** 0.4
    out *= env
    out /= max(1e-6, np.abs(out).max())
    return out.astype(np.float32)


def main():
    print("== 1. Narración ==")
    vo = np.zeros(N, dtype=np.float32)
    for s in TL["scenes"]:
        if not s["voStartSec"]:
            continue
        wav = read_wav(ROOT / "public" / "audio" / "vo" / f"{s['id']}.wav")
        i0 = int(round(s["voStartSec"] * SR))
        n = min(len(wav), N - i0)
        vo[i0:i0 + n] += wav[:n]
        print(f"  {s['id']:<10} +{s['voStartSec']:6.2f}s  dur={n / SR:5.2f}s")

    # 2. Pads / sub / piano
    print("== 2. Música ==")
    pads = np.zeros((N, 2), dtype=np.float32)
    subs = np.zeros(N, dtype=np.float32)
    piano = np.zeros((N, 2), dtype=np.float32)
    pulse = np.zeros(N, dtype=np.float32)

    schedule = []
    i = 0
    t0 = 0.0
    while t0 < TOTAL + 4:
        if t0 < 152:
            ch = [("dm", DM), ("bb", BB), ("f", FF), ("c", CC)][i % 4]
        elif t0 < 160:
            ch = ("f", FF)
        elif t0 < 168:
            ch = ("c", CC)
        else:
            ch = ("dend", DEND)
        schedule.append((t0, ch))
        t0 += 8.0
        i += 1

    for seg_i, (tstart, (name, chord)) in enumerate(schedule):
        if tstart > TOTAL:
            break
        dur = 10.5 if name != "dend" else 13.0
        n = int(dur * SR)
        tt = np.arange(n) / SR
        att, rel = 2.4, 3.0
        env = smoothstep(tt / att) * smoothstep((dur - tt) / rel)
        start_s = tstart - 0.9
        # Pad: notas medias/altas
        for k, f in enumerate(chord[:6]):
            amp = 0.020 if k < 3 else 0.013
            for ch_i, det in ((0, 0.9985), (1, 1.0015)):
                ph = rng.uniform(0, 2 * np.pi)
                w = 2 * np.pi * f * det * tt
                sig = (np.sin(w + ph) + 0.22 * np.sin(2 * w + ph * 0.7) + 0.07 * np.sin(3 * w + ph * 1.3))
                trem = 1 + 0.12 * np.sin(2 * np.pi * (0.09 + 0.02 * k) * tt + k)
                i0 = int(round(start_s * SR))
                off = max(0, -i0)
                dst = max(0, i0)
                m = min(n - off, N - dst)
                if m > 0:
                    pads[dst:dst + m, ch_i] += (sig * env * trem * amp)[off:off + m].astype(np.float32)
        # Shimmer agudo
        top_f = chord[-1] * 2
        i0 = int(round(start_s * SR))
        off = max(0, -i0)
        dst = max(0, i0)
        sh = np.sin(2 * np.pi * top_f * tt) * env * (0.5 + 0.5 * np.sin(2 * np.pi * 0.14 * tt)) * 0.0045
        m = min(n - off, N - dst)
        if m > 0:
            pads[dst:dst + m, 0] += sh[off:off + m].astype(np.float32) * 0.7
            pads[dst:dst + m, 1] += sh[off:off + m].astype(np.float32) * 0.9
        # Sub
        sub_f = chord[0]
        ses = np.sin(2 * np.pi * sub_f * tt) * env * 0.050
        ses = np.tanh(ses * 9) / 9
        i0 = int(round(tstart * SR))
        if 0 <= i0 < N:
            m = min(len(ses), N - i0)
            subs[i0:i0 + m] += ses[:m].astype(np.float32)
        # Piano motif (más denso desde resultados hasta cierre)
        if tstart < TOTAL - 1.5:
            notes = MOTIFS[name]
            times = [0.55, 1.95, 3.35, 4.95, 6.35, 7.55]
            vel_base = 0.034
            if 94.0 <= tstart + 8 <= 150:
                vel_base = 0.042
            if tstart > 166:
                vel_base = 0.040
            for j, (f, dt) in enumerate(zip(notes, times)):
                if tstart + dt > TOTAL - 1.0:
                    continue
                pdur = 2.4
                pn = int(pdur * SR)
                pt = np.arange(pn) / SR
                sig = np.zeros(pn)
                for h, (harm, tau) in enumerate([(1, 1.25), (2, 0.80), (3, 0.52), (4, 0.38), (5, 0.28)], start=1):
                    sig += harm * np.sin(2 * np.pi * f * h * pt + rng.uniform(0, 0.4)) * np.exp(-pt / tau)
                sig *= (1 - np.exp(-pt / 0.006))
                vel = vel_base * (1.0 + 0.18 * rng.uniform(-1, 1)) * (0.85 if j % 2 else 1.0)
                pan = 0.28 if j % 2 else -0.22
                add_mono(piano, tstart + dt + rng.uniform(-0.015, 0.015), (sig * vel).astype(np.float32), 1.0, pan)

    # Pulso suave (corazón) desde datos hasta final de límites
    beat = 60.0 / 72.0 * 2
    t = 36.2 + 0.6
    while t < 147.0:
        fade = min(1.0, (t - 36.2) / 4.0, (147.0 - t) / 4.0)
        d = 0.55
        n = int(d * SR)
        tt = np.arange(n) / SR
        freq = 78 * np.exp(-tt * 6) + 46
        ph = 2 * np.pi * np.cumsum(freq) / SR
        sig = np.sin(ph) * np.exp(-tt / 0.14) * 0.060 * fade
        i0 = int(round(t * SR))
        m = min(n, N - i0)
        pulse[i0:i0 + m] += sig[:m].astype(np.float32)
        t += beat

    # 3. SFX (whooshes/impactos/campanas)
    print("== 3. SFX ==")
    sfx = np.zeros((N, 2), dtype=np.float32)
    impacts = np.zeros(N, dtype=np.float32)
    for s in TL["scenes"][1:]:
        ts = s["startSec"]
        wsh = tilted_noise_sweep(1.1)
        add_mono(sfx, ts - 0.62, wsh, gain=0.050, pan=-0.15)
        wsh2 = tilted_noise_sweep(1.1)[::-1].copy() * 0.5
        add_mono(sfx, ts - 0.30, wsh2, gain=0.028, pan=0.35)
        n = int(1.2 * SR)
        tt = np.arange(n) / SR
        freq = 58 * np.exp(-tt * 3.2) + 36
        ph = 2 * np.pi * np.cumsum(freq) / SR
        imp = np.sin(ph) * np.exp(-tt / 0.32) * 0.085
        i0 = int(round(ts * SR))
        if i0 < N:
            m = min(n, N - i0)
            impacts[i0:i0 + m] += imp[:m].astype(np.float32)
        print(f"  transición -> {s['id']} @ {ts:.2f}s")

    # Campanas suaves en hitos
    def bell(tstart, freqs, gain=0.024, dur=3.2, pan=0.0):
        n = int(dur * SR)
        tt = np.arange(n) / SR
        sig = np.zeros(n)
        for f in freqs:
            sig += np.sin(2 * np.pi * f * tt) * np.exp(-tt / 1.1) * (1 - np.exp(-tt / 0.004))
            sig += 0.3 * np.sin(2 * np.pi * f * 2.01 * tt) * np.exp(-tt / 0.5)
        add_mono(piano, tstart, (sig * gain).astype(np.float32), 1.0, pan)

    bell(TL["scenes"][4]["startSec"] + 12.85, [587.33, 880.0, 1174.66], gain=0.018, pan=0.15)
    bell(TL["scenes"][6]["startSec"] + 20.72, [587.33, 739.99, 880.0], gain=0.022, pan=-0.1)
    bell(TL["scenes"][6]["startSec"] + 0.5, [293.66, 440.0], gain=0.016, pan=0.2)

    # 4. Reverb para pads+piano+sfx
    print("== 4. Reverb y mezcla ==")
    ir = make_reverb_ir(2.8, 3600.0)
    wet_src = pads + piano + sfx * 0.6
    wet = np.zeros_like(wet_src)
    for c in range(2):
        conv = signal.fftconvolve(wet_src[:, c], ir[:, c], mode="full")[:N]
        wet[:, c] = conv.astype(np.float32)

    music_bus = pads + 0.95 * wet + piano * 0.80 + subs[:, None] + (pulse + impacts)[:, None] + sfx * 0.8
    # Ecualización suave (high-pass 28 Hz) para quitar rumble
    sos_hp = signal.butter(2, 28, "high", fs=SR, output="sos")
    music_bus = signal.sosfilt(sos_hp, music_bus, axis=0).astype(np.float32)
    vo_st = np.repeat(vo[:, None], 2, axis=1)

    # Envolvente de ducking a partir de la voz (convoluciones por FFT, rápidas)
    abs_vo = np.abs(vo)
    win = int(0.08 * SR)
    env = signal.fftconvolve(abs_vo, np.ones(win, dtype=np.float32) / win, mode="same")
    sigma = 0.16 * SR
    k = int(sigma * 3)
    ker = np.exp(-0.5 * (np.arange(-k, k + 1) / sigma) ** 2).astype(np.float32)
    ker /= ker.sum()
    env = signal.fftconvolve(env, ker, mode="same")
    gate = smoothstep(np.clip(env / 0.035, 0, 1)).astype(np.float32)
    duck = 1.0 - 0.62 * gate

    # Niveles relativos
    active = np.abs(vo) > 0.005
    rms_vo = float(np.sqrt(np.mean(vo[active] ** 2))) if active.any() else 0.05
    ducked_music = music_bus * duck[:, None]
    rms_m = float(np.sqrt(np.mean(ducked_music ** 2)))
    target_under_voice = rms_vo * 10 ** (-13.5 / 20)
    music_gain = target_under_voice / max(1e-6, rms_m)
    music_bus *= music_gain
    ducked_gap_rms = float(np.sqrt(np.mean((music_bus * (1 - gate)[:, None]) ** 2)))
    print(f"  rms_vo(activo)={rms_vo:.4f}  rms_música_duck={float(np.sqrt(np.mean((music_bus * duck[:, None]) ** 2))):.4f}  rms_música_pausas={ducked_gap_rms:.4f}  gain={music_gain:.2f}")

    mix = vo_st * 1.0 + music_bus * duck[:, None]

    # Fundido inicial/final
    n_in = int(0.8 * SR)
    mix[:n_in] *= np.linspace(0, 1, n_in, dtype=np.float32)[:, None] ** 1.5
    n_out = int(1.4 * SR)
    mix[-n_out:] *= np.linspace(1, 0, n_out, dtype=np.float32)[:, None] ** 1.3

    raw_path = ROOT / "out" / "audio_mix_raw.wav"
    write_wav(raw_path, mix)

    # 5. Masterizado: medir LUFS con ffmpeg loudnorm, aplicar ganancia y limitar
    print("== 5. Masterizado ==")

    def measure(path):
        r = subprocess.run(
            [FFMPEG, "-hide_banner", "-i", str(path), "-af", "loudnorm=I=-15:TP=-1.3:LRA=9:print_format=json", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="ignore",
        )
        txt = r.stderr
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", txt, re.S)
        data = json.loads(m.group(0))
        return float(data["input_i"]), float(data.get("input_tp", -99)), float(data.get("input_lra", 0))

    i_before, tp_before, lra_before = measure(raw_path)
    print(f"  antes: I={i_before} LUFS  TP={tp_before} dBTP  LRA={lra_before}")
    gain = 10 ** ((-15.3 - i_before) / 20)
    mastered = mix * gain
    # Limitador suave para asegurar true peak <= -1.2 dBTP aprox
    limit = 0.86
    over = np.abs(mastered) > limit * 0.82
    mastered = np.where(over, np.sign(mastered) * (limit * 0.82 + (limit - limit * 0.82) * np.tanh((np.abs(mastered) - limit * 0.82) / (limit - limit * 0.82))), mastered)
    final_path = ROOT / "public" / "audio" / "final_audio.wav"
    write_wav(final_path, mastered)
    i_after, tp_after, lra_after = measure(final_path)
    print(f"  después: I={i_after} LUFS  TP={tp_after} dBTP  LRA={lra_after}  -> {final_path}")
    print(f"  duración={TOTAL:.2f}s  muestras={N}")


if __name__ == "__main__":
    main()

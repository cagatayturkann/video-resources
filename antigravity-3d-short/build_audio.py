"""Mix free cinematic SFX + Atlantic ocean ambience + Edge TTS voiceover into short-mix.wav (0 TL).

Uses only Python stdlib + local CC0 Kenney WAVs + FFmpeg loudnorm (-14.5 LUFS, TP <= -1.5 dBTP).
"""
import array
import json
import math
import random
import subprocess
import tempfile
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIMING = json.loads((HERE / "short-timing.json").read_text(encoding="utf-8"))
VO_WAV = HERE / "short-vo.wav"
SFX_DIR = HERE / "sfx"  # 2 Kenney CC0 impact sounds, shipped next to this file
OUT_WAV = HERE / "short-mix.wav"
SR = 48000


def read_wav_mono(path: Path) -> list[float]:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp = Path(tf.name)
    try:
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-i", str(path), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", str(tmp)],
            check=True,
        )
        with wave.open(str(tmp), "rb") as w:
            raw = w.readframes(w.getnframes())
        arr = array.array("h")
        arr.frombytes(raw)
        return [s / 32768.0 for s in arr]
    finally:
        tmp.unlink(missing_ok=True)


def write_wav_mono(path: Path, samples: list[float]) -> None:
    arr = array.array("h", (max(-32767, min(32767, int(s * 32767.0))) for s in samples))
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(arr.tobytes())


def lowpass(samples: list[float], cutoff_hz: float) -> list[float]:
    rc = 1.0 / (2.0 * math.pi * cutoff_hz)
    dt = 1.0 / SR
    a = dt / (rc + dt)
    out = [0.0] * len(samples)
    y = 0.0
    for i, x in enumerate(samples):
        y += a * (x - y)
        out[i] = y
    return out


def add_at(buf: list[float], clip: list[float], t_sec: float, gain: float = 1.0) -> None:
    start = int(t_sec * SR)
    n = len(buf)
    for i, s in enumerate(clip):
        j = start + i
        if 0 <= j < n:
            buf[j] += s * gain


def synth_sub_boom(dur_s: float, f0: float, f1: float, gain: float = 0.45) -> list[float]:
    n = int(dur_s * SR)
    out = [0.0] * n
    phase = 0.0
    for i in range(n):
        u = i / n
        f = f0 + (f1 - f0) * (u ** 0.7)
        phase += 2.0 * math.pi * f / SR
        env = min(1.0, i / (0.015 * SR)) * ((1.0 - u) ** 2.2)
        out[i] = math.sin(phase) * env * gain
    return out


def synth_ping(dur_s: float = 0.75, freq: float = 880.0, gain: float = 0.16) -> list[float]:
    n = int(dur_s * SR)
    out = [0.0] * n
    for i in range(n):
        u = i / n
        env = min(1.0, i / (0.008 * SR)) * math.exp(-u * 6.5)
        t = i / SR
        out[i] = (math.sin(2 * math.pi * freq * t) + 0.35 * math.sin(2 * math.pi * freq * 1.5 * t)) * env * gain
    return out


def synth_water_surge(dur_s: float, cutoff: float, gain: float, seed: int = 7) -> list[float]:
    rng = random.Random(seed)
    n = int(dur_s * SR)
    raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    filt = lowpass(lowpass(raw, cutoff), cutoff * 1.1)
    for i in range(n):
        u = i / n
        env = min(1.0, u / 0.12) * min(1.0, (1.0 - u) / 0.18)
        mod = 0.75 + 0.25 * math.sin(2.0 * math.pi * 0.65 * (i / SR))
        filt[i] *= env * mod * gain
    return filt


def main() -> None:
    dur = float(TIMING["duration"])
    beats = {b["id"]: (b["start"], b["end"]) for b in TIMING["beats"]}
    t1s, t1e = beats["b1_hook"]
    t2s, t2e = beats["b2_four_safe"]
    t3s, t3e = beats["b3_edeck_flaw"]
    t4s, t4e = beats["b4_spillover"]
    t5s, t5e = beats["b5_sinking"]

    n = int(math.ceil(dur * SR))
    sfx_bed = [0.0] * n

    # 1. Subtle deep Atlantic ocean & cinematic low drone bed throughout
    rng = random.Random(42)
    ocean_raw = [rng.uniform(-1.0, 1.0) for _ in range(n)]
    ocean = lowpass(lowpass(ocean_raw, 280.0), 220.0)
    for i in range(n):
        t = i / SR
        fade_in = min(1.0, t / 0.6)
        fade_out = min(1.0, max(0.0, (dur - t) / 1.2))
        tension = 1.0 + 0.45 * max(0.0, min(1.0, (t - t4s) / 6.0))
        drone = 0.022 * math.sin(2.0 * math.pi * 55.0 * t) + 0.012 * math.sin(2.0 * math.pi * 82.4 * t)
        sfx_bed[i] += (ocean[i] * 0.14 + drone) * fade_in * fade_out * tension

    # 2. Beat 1: Iceberg scrape & heavy underwater sub impact
    add_at(sfx_bed, synth_sub_boom(1.3, 62.0, 28.0, gain=0.38), t1s + 1.2, 1.0)
    glass_wav = SFX_DIR / "kenney-impact-impactglass-heavy-000.wav"
    bell_wav = SFX_DIR / "kenney-impact-impactbell-heavy-000.wav"
    if glass_wav.is_file():
        add_at(sfx_bed, lowpass(read_wav_mono(glass_wav), 1800.0), t1s + 1.25, 0.24)
    if bell_wav.is_file():
        add_at(sfx_bed, lowpass(read_wav_mono(bell_wav), 900.0), t2s + 0.15, 0.18)

    # 3. Beat 2: Pressurized seawater flooding into compartments 1-4
    add_at(sfx_bed, synth_water_surge(t2e - t2s + 1.5, cutoff=520.0, gain=0.22, seed=11), t2s, 1.0)

    # 4. Beat 3: Engineering flaw reveal (subtle metallic ping + tension swell)
    add_at(sfx_bed, synth_ping(0.8, 740.0, gain=0.14), t3s + 0.1, 1.0)
    add_at(sfx_bed, synth_sub_boom(0.9, 78.0, 42.0, gain=0.20), t3s + 0.05, 1.0)

    # 5. Beat 4: 5th compartment waterfall spillover climax!
    add_at(sfx_bed, synth_sub_boom(1.4, 72.0, 30.0, gain=0.40), t4s + 0.35, 1.0)
    add_at(sfx_bed, synth_water_surge(t5e - t4s, cutoff=920.0, gain=0.28, seed=23), t4s + 0.4, 1.0)

    # 6. Beat 5: Stern lift & final sinking deep hull boom
    add_at(sfx_bed, synth_sub_boom(2.2, 48.0, 24.0, gain=0.36), t5s + 0.3, 1.0)
    if bell_wav.is_file():
        add_at(sfx_bed, lowpass(read_wav_mono(bell_wav), 650.0), t5s + 0.4, 0.14)

    with tempfile.TemporaryDirectory() as td:
        bed_wav = Path(td) / "sfx_bed.wav"
        write_wav_mono(bed_wav, sfx_bed)
        # Mix voiceover (clean front) + SFX bed (subtle beneath) -> -14.5 LUFS master
        subprocess.run(
            [
                "ffmpeg", "-loglevel", "error", "-y",
                "-i", str(VO_WAV),
                "-i", str(bed_wav),
                "-filter_complex",
                "[0:a]volume=1.0[vo];[1:a]volume=0.82[fx];[vo][fx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,loudnorm=I=-14.5:TP=-1.5:LRA=7[out]",
                "-map", "[out]", "-ar", "48000", "-ac", "2", str(OUT_WAV),
            ],
            check=True,
        )

    # Verify loudness & duration
    probe = subprocess.run(
        ["ffmpeg", "-i", str(OUT_WAV), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    ).stderr
    for line in probe.splitlines():
        if "mean_volume" in line or "max_volume" in line:
            print(line.strip())
    print("Wrote", OUT_WAV)


if __name__ == "__main__":
    main()

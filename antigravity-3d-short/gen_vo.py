"""Generate free Turkish voiceover (Edge TTS tr-TR-AhmetNeural) + word/beat timings for the 3D Titanic Short."""
import asyncio
import json
import subprocess
import tempfile
from pathlib import Path

import edge_tts

OUT_DIR = Path(__file__).resolve().parent
VOICE = "tr-TR-AhmetNeural"
RATE = "+14%"
LEAD, GAP, TAIL = 0.20, 0.18, 0.65
TICK = 1e-7

BEATS = [
    {
        "id": "b1_hook",
        "text": "Titanik, ilk 4 bölmesi tamamen su dolsa bile batmayacak şekilde tasarlanmıştı.",
        "say": "Titanik, ilk dört bölmesi tamamen su dolsa bile batmayacak şekilde tasarlanmıştı.",
    },
    {
        "id": "b2_four_safe",
        "text": "Buzdağı su altından 5 bölmeyi yırtınca ilk 4 bölme doldu ama gemi dengede kaldı.",
        "say": "Buzdağı su altından beş bölmeyi yırtınca ilk dört bölme doldu ama gemi dengede kaldı.",
    },
    {
        "id": "b3_edeck_flaw",
        "text": "Ancak kritik bir tasarım kusuru vardı; su geçirmez perdeler üst güverteye ulaşmıyor, E güvertesinde bitiyordu.",
        "say": "Ancak kritik bir tasarım kusuru vardı; su geçirmez perdeler üst güverteye ulaşmıyor, E güvertesinde bitiyordu.",
    },
    {
        "id": "b4_spillover",
        "text": "5. bölme tavana vurduğu anda su, üstteki boşluktan 6. bölmeye şelale gibi taştı.",
        "say": "Beşinci bölme tavana vurduğu anda su, üstteki boşluktan altıncı bölmeye şelale gibi taştı.",
    },
    {
        "id": "b5_sinking",
        "text": "Pruva ağırlaşıp daldıkça her bölme doldu, ışıklar söndü ve dev gemi 2 saat 40 dakikada battı.",
        "say": "Pruva ağırlaşıp daldıkça her bölme doldu, ışıklar söndü ve dev gemi iki saat kırk dakikada battı.",
    },
]


async def speak_one(text: str, mp3: Path) -> list[dict]:
    words = []
    with mp3.open("wb") as f:
        async for chunk in edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary").stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                s = chunk["offset"] * TICK
                words.append({"w": chunk["text"], "start": round(s, 3), "end": round(s + chunk["duration"] * TICK, 3)})
    return words


def dur(p: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(out.strip())


async def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        wavs = []
        beats_out = []
        all_words = []
        cursor = LEAD

        # Lead silence
        lead_wav = tmp / "lead.wav"
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=mono", "-t", str(LEAD), str(lead_wav)],
            check=True,
        )
        wavs.append(lead_wav)

        for idx, b in enumerate(BEATS):
            mp3 = tmp / f"b{idx}.mp3"
            wav = tmp / f"b{idx}.wav"
            words = await speak_one(b["say"], mp3)
            # Trim tiny leading/trailing silence so pacing stays tight
            subprocess.run(
                [
                    "ffmpeg", "-loglevel", "error", "-y", "-i", str(mp3),
                    "-af", "silenceremove=start_periods=1:start_threshold=-45dB:detection=peak",
                    "-ar", "48000", "-ac", "1", str(wav),
                ],
                check=True,
            )
            d = dur(wav)
            # Offset words proportionally if trimmed
            raw_d = dur(mp3)
            trim_shift = max(0.0, raw_d - d)
            b_words = []
            for w in words:
                ws = max(0.0, w["start"] - trim_shift)
                we = max(ws + 0.05, w["end"] - trim_shift)
                entry = {"w": w["w"], "start": round(cursor + ws, 3), "end": round(cursor + we, 3)}
                b_words.append(entry)
                all_words.append(entry)
            beats_out.append({
                "id": b["id"],
                "text": b["text"],
                "start": round(cursor, 3),
                "end": round(cursor + d, 3),
                "words": b_words,
            })
            wavs.append(wav)
            cursor += d
            if idx < len(BEATS) - 1:
                gap_wav = tmp / f"gap{idx}.wav"
                subprocess.run(
                    ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", str(GAP), str(gap_wav)],
                    check=True,
                )
                wavs.append(gap_wav)
                cursor += GAP

        tail_wav = tmp / "tail.wav"
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", str(TAIL), str(tail_wav)],
            check=True,
        )
        wavs.append(tail_wav)
        cursor += TAIL

        concat_txt = tmp / "list.txt"
        concat_txt.write_text("\n".join(f"file '{w}'" for w in wavs), encoding="utf-8")
        raw_join = tmp / "raw.wav"
        subprocess.run(
            ["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_join)],
            check=True,
        )
        vo_wav = OUT_DIR / "short-vo.wav"
        subprocess.run(
            [
                "ffmpeg", "-loglevel", "error", "-y", "-i", str(raw_join),
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=7",
                "-ar", "48000", "-ac", "1", str(vo_wav),
            ],
            check=True,
        )
        total_dur = dur(vo_wav)
        timing = {
            "voice": VOICE,
            "rate": RATE,
            "duration": round(total_dur, 3),
            "fps": 30,
            "total_frames": int(round(total_dur * 30)),
            "beats": beats_out,
            "words": all_words,
        }
        (OUT_DIR / "short-timing.json").write_text(json.dumps(timing, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({
            "duration": timing["duration"],
            "total_frames": timing["total_frames"],
            "beats": [(b["id"], b["start"], b["end"]) for b in beats_out],
        }, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())

"""Synthesize Danish audio for every course item with Piper; one mp3 sprite per unit + offsets in index.html."""
import json, re, subprocess, wave, sys
from pathlib import Path
import numpy as np
from piper import PiperVoice, SynthesisConfig
HERE = Path(__file__).parent; ROOT = HERE.parent; OUT = ROOT / "audio"; OUT.mkdir(exist_ok=True)
voice = PiperVoice.load(str(HERE / "da_DK-talesyntese-medium.onnx"))
cfg = SynthesisConfig(length_scale=1.1)
units = json.loads((HERE / "items.json").read_text())
spr = {}
for u in units:
    parts, t, sr = [], 0.0, 22050
    for it in u["items"]:
        text = it["da"] if re.search(r"[.!?]$", it["da"]) else it["da"] + "."
        chunks = list(voice.synthesize(text, syn_config=cfg))
        a = np.concatenate([c.audio_int16_array for c in chunks]); sr = chunks[0].sample_rate
        d = len(a) / sr
        spr[it["id"]] = [round(t, 2), round(d + 0.15, 2)]
        gap = np.zeros(int(sr * 0.7), dtype=np.int16)
        parts += [a, gap]; t += d + 0.7
    wav = HERE / f"{u['id']}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.concatenate(parts).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "48k", str(OUT / f"{u['id']}.mp3")], check=True)
    wav.unlink(); print(u["id"], round(t, 1), "s", file=sys.stderr)
p = ROOT / "index.html"; h = p.read_text(encoding="utf-8")
h2 = re.sub(r"const SPR=.*?;/\*SPR\*/", lambda m: "const SPR=" + json.dumps(spr, separators=(",", ":")) + ";/*SPR*/", h, count=1)
assert h2 != h; p.write_text(h2, encoding="utf-8"); print(len(spr), "items")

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
    parts, t, sr = [np.zeros(22050, dtype=np.int16)], 1.0, 22050  # 1 s lead-in so playback can start early
    for it in u["items"]:
        text = it["da"] if re.search(r"[.!?]$", it["da"]) else it["da"] + "."
        chunks = list(voice.synthesize(text, syn_config=cfg))
        a = np.concatenate([c.audio_int16_array for c in chunks]); sr = chunks[0].sample_rate
        d = len(a) / sr
        spr[it["id"]] = [round(t, 2), round(d + 0.15, 2)]
        gap = np.zeros(int(sr * 1.2), dtype=np.int16)
        parts += [a, gap]; t += d + 1.2
    wav = HERE / f"{u['id']}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(np.concatenate(parts).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "48k", str(OUT / f"{u['id']}.mp3")], check=True)
    wav.unlink(); print(u["id"], round(t, 1), "s", file=sys.stderr)
# Per-word recordings for slow, word-by-word reading of sentences: 120 words per file (_w0.mp3, _w1.mp3, ...).
words = sorted({w.lower() for u in units for it in u["items"] if it["k"] == "s" for w in re.sub(r"[.,!?]", "", it["da"]).split(" ") if w})
tok = {}
for f, i in enumerate(range(0, len(words), 120)):
    parts, t, sr = [np.zeros(22050, dtype=np.int16)], 1.0, 22050  # 1 s lead-in so playback can start early
    for w in words[i:i + 120]:
        chunks = list(voice.synthesize(w + ".", syn_config=cfg))
        a = np.concatenate([c.audio_int16_array for c in chunks]); sr = chunks[0].sample_rate
        d = len(a) / sr
        tok[w] = [f, round(t, 2), round(d + 0.1, 2)]
        parts += [a, np.zeros(int(sr * 1.2), dtype=np.int16)]; t += d + 1.2
    wav = HERE / f"_w{f}.wav"
    with wave.open(str(wav), "wb") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(sr); w_.writeframes(np.concatenate(parts).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-b:a", "48k", str(OUT / f"_w{f}.mp3")], check=True)
    wav.unlink()
p = ROOT / "index.html"; h = p.read_text(encoding="utf-8")
h = re.sub(r"const TOK=.*?;/\*TOK\*/", lambda m: "const TOK=" + json.dumps(tok, separators=(",", ":"), ensure_ascii=False) + ";/*TOK*/", h, count=1)
h2 = re.sub(r"const SPR=.*?;/\*SPR\*/", lambda m: "const SPR=" + json.dumps(spr, separators=(",", ":")) + ";/*SPR*/", h, count=1)
p.write_text(h2, encoding="utf-8"); print(len(spr), "items", len(tok), "words")

"""Transcribe + translate the source talk with MLX Whisper (Apple Silicon).

Steps (reproducible):
  1. Extract audio from the video (any ffmpeg, e.g. imageio_ffmpeg):
       ffmpeg -i From-Bottleneck-To-SnapYT.App.mp4 -ar 16000 -ac 1 talk.wav
  2. Run this script (uses the mlx-community/whisper-large-v3-turbo model):
       python transcribe.py
"""
import os
import time
import mlx_whisper

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIO = os.path.join(HERE, "talk.wav")
MODEL = "mlx-community/whisper-large-v3-turbo"

print("=== Pass 1: transcribe (auto-detect language) ===", flush=True)
t0 = time.time()
res = mlx_whisper.transcribe(AUDIO, path_or_hf_repo=MODEL, task="transcribe",
                             language=None, verbose=True)
lang = res.get("language")
print("Detected language:", lang, flush=True)
with open(os.path.join(HERE, "transcript-original.txt"), "w") as f:
    f.write(res["text"].strip() + "\n")
with open(os.path.join(HERE, "transcript-original-segments.txt"), "w") as f:
    for s in res.get("segments", []):
        f.write(f"[{s['start']:7.2f} - {s['end']:7.2f}] {s['text'].strip()}\n")
print(f"Pass 1 done in {time.time() - t0:.1f}s", flush=True)

print("=== Pass 2: translate to English ===", flush=True)
t0 = time.time()
res2 = mlx_whisper.transcribe(AUDIO, path_or_hf_repo=MODEL, task="translate",
                              language=lang if (lang and lang != "en") else None,
                              verbose=True)
with open(os.path.join(HERE, "transcript-en.txt"), "w") as f:
    f.write(res2["text"].strip() + "\n")
with open(os.path.join(HERE, "transcript-en-segments.txt"), "w") as f:
    for s in res2.get("segments", []):
        f.write(f"[{s['start']:7.2f} - {s['end']:7.2f}] {s['text'].strip()}\n")
print(f"Pass 2 done in {time.time() - t0:.1f}s", flush=True)

print("ALL DONE", flush=True)
print("Note: the clean, curated English rendering of the talk is talk-english.md")

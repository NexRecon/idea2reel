"""Transcribe audio with word timestamps.
usage: asr.py <file> <en|ar>              -> JSON list of words on stdout
       asr.py --batch <list.json> <en|ar> -> JSON list (one word list per file) on stdout
"""
import json
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

model = WhisperModel("small", device="cpu", compute_type="int8")


def words(path, lang, prompt=None):
    # decode with ffmpeg (avoids PyAV version issues)
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    segments, _ = model.transcribe(audio, language=lang, word_timestamps=True, beam_size=5, vad_filter=False,
                                   initial_prompt=prompt)
    return [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for seg in segments for w in seg.words]


if sys.argv[1] == "--batch":
    items = json.load(open(sys.argv[2]))
    json.dump([words(it["file"], sys.argv[3]) for it in items], sys.stdout, ensure_ascii=False)
else:
    json.dump(words(sys.argv[1], sys.argv[2]), sys.stdout, ensure_ascii=False)

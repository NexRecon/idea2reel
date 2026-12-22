"""Transcribe an audio/video file with word timestamps. Usage: asr.py <file> <en|ar> -> JSON on stdout."""
import json
import subprocess
import sys

import numpy as np

from faster_whisper import WhisperModel

path, lang = sys.argv[1], sys.argv[2]
model = WhisperModel("small", device="cpu", compute_type="int8")
# decode with ffmpeg (avoids PyAV version issues)
pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
audio = np.frombuffer(pcm, dtype=np.float32)
segments, _ = model.transcribe(audio, language=lang, word_timestamps=True, beam_size=5, vad_filter=False)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for seg in segments for w in seg.words]
json.dump(words, sys.stdout, ensure_ascii=False)

# -*- coding: utf-8 -*-
"""Transcribe un audio con faster-whisper en la GPU. Uso: python3.11 whisper_gpu.py <audio>
Carga las DLL de CUDA de las ruedas nvidia (sin esto: 'cublas64_12.dll is not found')."""
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
for base in sys.path:
    nv = os.path.join(base, "nvidia")
    if os.path.isdir(nv):
        for sub in os.listdir(nv):
            binp = os.path.join(nv, sub, "bin")
            if os.path.isdir(binp):
                os.add_dll_directory(binp)
                os.environ["PATH"] = binp + os.pathsep + os.environ["PATH"]

from faster_whisper import WhisperModel

modelo = WhisperModel("small", device="cuda", compute_type="int8")
segmentos, _ = modelo.transcribe(sys.argv[1], vad_filter=True)
print(" ".join(s.text for s in segmentos))

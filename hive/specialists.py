"""Specialist activation tests that run on this machine's CPU (no GPU), recorded like any recruit.

Speech round trip: Piper (rhasspy/piper-voices, MIT) speaks a sentence, Faster-Whisper (Systran, MIT)
transcribes it. Both pass only if the words come back: one test proves both models really run.

  python -m hive.specialists speech
  python -m hive.specialists kokoro   # Kokoro-82M (hexgrad, Apache-2.0) via kokoro-onnx, checked by Faster-Whisper
GPU-only categories (image, video, 3D, large TTS) wait for a free GPU: see docs/recruitment/gpu-plan.md.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
import time
import wave
from pathlib import Path

SENTENCE = "The hive tested this voice on the cloud machine before the morning meeting."
VOICE = ("rhasspy/piper-voices", "en/en_US/lessac/medium/en_US-lessac-medium.onnx")


def words(s: str) -> list[str]:
    return re.findall(r"[a-z]+", s.lower())


def speech_roundtrip(whisper_size: str = "small") -> dict:
    import os
    os.environ.setdefault("HF_TOKEN", "proxy-injected")
    from huggingface_hub import hf_hub_download
    onnx = hf_hub_download(VOICE[0], VOICE[1])
    hf_hub_download(VOICE[0], VOICE[1] + ".json")
    from piper import PiperVoice
    t0 = time.time()
    voice = PiperVoice.load(onnx)
    with tempfile.TemporaryDirectory() as d:
        wav = Path(d) / "say.wav"
        with wave.open(str(wav), "wb") as w:
            voice.synthesize_wav(SENTENCE, w)
        with wave.open(str(wav)) as w:
            audio_s = w.getnframes() / w.getframerate()
        tts_s = time.time() - t0
        from faster_whisper import WhisperModel
        t1 = time.time()
        model = WhisperModel(whisper_size, device="cpu", compute_type="int8")
        # Hand Whisper the samples directly (16 kHz float): faster-whisper's own file decoder (PyAV) is
        # incompatible with the installed `av` version (recorded as a finding).
        import numpy as np
        with wave.open(str(wav)) as w:
            rate = w.getframerate()
            pcm = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
        pcm16 = np.interp(np.arange(0, len(pcm), rate / 16000), np.arange(len(pcm)), pcm).astype(np.float32)
        segs, _ = model.transcribe(pcm16, language="en")
        heard = " ".join(s.text for s in segs).strip()
        asr_s = time.time() - t1
    want, got = words(SENTENCE), words(heard)
    match = sum(1 for w in want if w in got) / len(want)
    return {"said": SENTENCE, "heard": heard, "word_match": round(match, 3), "passed": match >= 0.9,
            "audio_seconds": round(audio_s, 1), "tts_seconds": round(tts_s, 1), "asr_seconds": round(asr_s, 1),
            "models": {"tts": f"{VOICE[0]}:{VOICE[1]}", "asr": f"Systran/faster-whisper-{whisper_size}"}}


KOKORO_DIR = Path.home() / "models" / "kokoro-onnx"  # kokoro-v1.0.onnx + voices-v1.0.bin (kokoro-onnx release)
KOKORO_SENTENCE = ("Tap to jump, collect the golden coins, and avoid the red spikes. "
                   "Your best score is saved on this phone.")


def _transcribe(samples, rate: int, whisper_size: str = "small") -> str:
    import numpy as np
    from faster_whisper import WhisperModel
    pcm = np.asarray(samples, dtype=np.float32)
    pcm16 = np.interp(np.arange(0, len(pcm), rate / 16000), np.arange(len(pcm)), pcm).astype(np.float32)
    segs, _ = WhisperModel(whisper_size, device="cpu", compute_type="int8").transcribe(pcm16, language="en")
    return " ".join(x.text for x in segs).strip()


def kokoro_roundtrip(voice: str = "af_heart") -> dict:
    from kokoro_onnx import Kokoro
    t0 = time.time()
    k = Kokoro(str(KOKORO_DIR / "kokoro-v1.0.onnx"), str(KOKORO_DIR / "voices-v1.0.bin"))
    samples, rate = k.create(KOKORO_SENTENCE, voice=voice, speed=1.0, lang="en-us")
    tts_s = time.time() - t0
    t1 = time.time()
    heard = _transcribe(samples, rate)
    want, got = words(KOKORO_SENTENCE), words(heard)
    match = sum(1 for w in want if w in got) / len(want)
    return {"said": KOKORO_SENTENCE, "heard": heard, "word_match": round(match, 3), "passed": match >= 0.9,
            "audio_seconds": round(len(samples) / rate, 1), "tts_seconds": round(tts_s, 1),
            "asr_seconds": round(time.time() - t1, 1), "voice": voice,
            "models": {"tts": "hexgrad/Kokoro-82M (kokoro-onnx v1.0)", "asr": "Systran/faster-whisper-small"}}


def record_kokoro(result: dict):
    from memory.ledger import default_ledger
    from hive import seats
    from hive.recruit import OUT, load
    data = load()
    summary = (f"speech round trip {result['word_match'] * 100:.0f}% words back; {result['audio_seconds']} s of speech "
               f"made in {result['tts_seconds']} s on CPU")
    rec = {"passed": result["passed"], "summary": summary, "strict": True, "date": time.strftime("%Y-%m-%d"),
           "path": str(KOKORO_DIR / "kokoro-v1.0.onnx"), "test": result,
           "tests": [{"prompt": "speech round trip", "passed": result["passed"]}]}
    data.setdefault("activations", {})["hexgrad/Kokoro-82M"] = rec
    OUT.write_text(json.dumps(data, indent=1))
    led = default_ledger()
    e = led.add("evidence", f"Activation test Kokoro-82M: {summary}", division="training", actor="hive.specialists",
                actor_type="system", status="executed", data=result)
    seats.seat_after_test(led, "hexgrad/Kokoro-82M", rec, e.id)
    led.close()


def record(result: dict):
    from memory.ledger import default_ledger
    from hive.recruit import OUT, load
    data = load()
    summary = f"speech round trip {result['word_match'] * 100:.0f}% words back, CPU"
    for key, repo in (("tts", "rhasspy/piper-voices"), ("asr", f"Systran/faster-whisper-small")):
        data.setdefault("activations", {})[repo] = {"passed": result["passed"], "summary": summary, "strict": True,
                                                     "date": time.strftime("%Y-%m-%d"), "test": result}
    OUT.write_text(json.dumps(data, indent=1))
    led = default_ledger()
    e = led.add("evidence", f"Activation test Piper TTS + Faster-Whisper: {summary}", division="training", actor="hive.specialists",
                actor_type="system", status="executed", data=result)
    if result["passed"]:
        for repo in ("rhasspy/piper-voices", "Systran/faster-whisper-small"):
            led.grant_seat(repo, "observer", f"Specialist recruited: speech round trip passed (entry #{e.id}); "
                           "tool seat for voice and transcription work")
    led.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["kokoro"]:
        r = kokoro_roundtrip()
        print(json.dumps(r, indent=1))
        record_kokoro(r)
    if sys.argv[1:] == ["speech"]:
        r = speech_roundtrip()
        print(json.dumps(r, indent=1))
        record(r)

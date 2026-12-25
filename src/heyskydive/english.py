"""Offline English listening on Windows machines without English desktop SAPI."""

import json
import sys
from pathlib import Path

from . import speech

MODEL_NAME = "vosk-model-small-en-us-0.15"
MODEL_PATH = (
    Path(sys._MEIPASS)
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[2] / "local"
) / MODEL_NAME
RATE = 16000
FRAMES = 1280
GRAMMAR = json.dumps(
    [
        "hey skydive",
        "hey sky diving",
        "hey sky diver",
        *(phrase.lower() for phrase in speech.CONFUSABLES),
        "[unk]",
    ]
)


def result_score(result):
    if result.get("text") != "hey skydive":
        return None
    words = result.get("result", [])
    if len(words) != 2:
        return None
    confidence = min(word["conf"] for word in words)
    if confidence >= 0.92:
        return 1
    if confidence >= 0.85:
        return 0
    if confidence >= 0.75:
        return -1
    return None


class Detector:
    def __init__(self):
        if not (MODEL_PATH / "am" / "final.mdl").is_file():
            raise speech.EnglishRecognizerMissing()
        import vosk

        vosk.SetLogLevel(-1)
        # Always pass a verified local directory. Never ask Vosk to find or download a model.
        self.model = vosk.Model(model_path=str(MODEL_PATH))
        self.recognizer = vosk.KaldiRecognizer(self.model, RATE, GRAMMAR)
        self.recognizer.SetWords(True)

    def process(self, pcm):
        if self.recognizer.AcceptWaveform(pcm):
            return result_score(json.loads(self.recognizer.Result()))
        return None


def input_index(token, audio):
    if not token:
        return None
    name = speech.devices().get(token)
    # SAPI and PortAudio use the same Windows MME device names. Never silently
    # switch a disconnected or ambiguous selection to another microphone.
    matches = [
        i
        for i, device in enumerate(audio.query_devices())
        if device["max_input_channels"]
        and device["name"] == name
        and audio.query_hostapis(device["hostapi"])["name"] == "MME"
    ]
    if len(matches) != 1:
        raise OSError("Selected microphone unavailable")
    return matches[0]


def listen(device, emit, stop, ready):
    import sounddevice as sd

    detector = Detector()
    if stop.is_set():
        return
    with sd.RawInputStream(
        samplerate=RATE,
        channels=1,
        dtype="int16",
        blocksize=FRAMES,
        device=input_index(device, sd),
    ) as mic:
        ready()
        while not stop.is_set():
            block, overflow = mic.read(FRAMES)
            if overflow:
                detector.recognizer.Reset()
                continue
            score = detector.process(bytes(block))
            if score is not None and not stop.is_set():
                emit(score)

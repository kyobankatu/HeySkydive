"""Optional source backend. No downloads or training during listening."""

from pathlib import Path

import numpy as np
import sounddevice as sd
from openwakeword.utils import AudioFeatures

MODELS = Path(__file__).resolve().parents[2] / "local"
CLASSIFIER = MODELS / "hey_skydive_en.npz"
BLOCK = 1280


def features():
    return AudioFeatures(
        str(MODELS / "melspectrogram.onnx"), str(MODELS / "embedding_model.onnx")
    )


def devices():
    return {
        str(i): d["name"]
        for i, d in enumerate(sd.query_devices())
        if d["max_input_channels"] > 0
    }


class Detector:
    def __init__(self):
        self.encoder = features()
        with np.load(CLASSIFIER, allow_pickle=False) as model:
            self.weights = model["weights"]
            self.bias = model["bias"]
        self.frames = 0

    def process(self, block):
        self.encoder(block)
        self.frames += 1
        if self.frames < 16:
            return None
        value = self.encoder.get_features().ravel() @ self.weights + self.bias
        if value >= 3:
            return 1
        if value >= 1.5:
            return 0
        if value >= 0:
            return -1
        return None


def listen(device, emit, stop, ready):
    detector = Detector()
    with sd.RawInputStream(
        samplerate=16000,
        channels=1,
        dtype="int16",
        device=int(device) if device else None,
        blocksize=BLOCK,
    ) as mic:
        ready()
        while not stop.is_set():
            data, overflow = mic.read(BLOCK)
            if not overflow:
                score = detector.process(np.frombuffer(data, dtype=np.int16))
                if score is not None:
                    emit(score)

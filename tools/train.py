"""Train a local classifier on synthetic speech with held-out speaking rates."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from synthetic import synthetic

from heyskydive.neural import BLOCK, CLASSIFIER, Detector, features
from heyskydive.speech import CONFUSABLES, PHRASES

NEGATIVE = CONFUSABLES + (
    "Hello",
    "Good morning",
    "What is the weather tomorrow",
    "Set a timer",
    "I like skydiving",
    "",
)
rng = np.random.default_rng(27)


def sample(text, rate, speed=1.0, shift=0):
    stream = synthetic(text, rate)
    raw = np.frombuffer(stream.GetData(), dtype=np.int16)
    active = np.flatnonzero(np.abs(raw) > 150)
    end = int(active[-1]) if len(active) else 16000
    if speed != 1.0:
        raw = np.interp(np.arange(0, end, speed), np.arange(len(raw)), raw)
        end = len(raw)
    audio = np.pad(raw[:end], (32000 + shift, 16000))
    audio = audio * rng.uniform(0.5, 1.5) + rng.normal(
        0, rng.uniform(0, 180), len(audio)
    )
    return audio.clip(-32768, 32767).astype(np.int16)


def training_clips():
    for rate in (-3, -1, 0, 2, 4):
        for text in PHRASES + NEGATIVE:
            yield sample(text, rate), text in PHRASES
        # Mix speaking speeds and alignments relative to the 80 ms frame boundary.
        for text in PHRASES:
            for speed in (0.92, 0.96, 1.04, 1.08):
                yield sample(text, rate, speed, int(rng.integers(BLOCK))), True


def train():
    encoder = features()
    x, y = [], []
    for audio, positive in training_clips():
        encoder.reset()
        for i in range(0, len(audio) - BLOCK, BLOCK):
            encoder(audio[i : i + BLOCK])
            if i < 21 * BLOCK:
                continue
            offset = i + BLOCK - (len(audio) - 16000)
            if positive and (offset < -1200 or offset > 6000):
                continue
            x.append(encoder.get_features().ravel())
            y.append(int(positive))
    model = LogisticRegression(max_iter=1500, C=0.01, class_weight="balanced").fit(x, y)
    np.savez(CLASSIFIER, weights=model.coef_[0], bias=model.intercept_[0])
    for rate in (-2, 1, 3):
        hits = [0, 0]
        for text in PHRASES + NEGATIVE:
            detector = Detector()
            audio = sample(text, rate)
            scores = [
                detector.process(audio[i : i + BLOCK])
                for i in range(0, len(audio) - BLOCK, BLOCK)
            ]
            hits[int(text in PHRASES)] += any(s is not None and s >= 0 for s in scores)
        print(
            rate,
            "positive",
            hits[1],
            "/",
            len(PHRASES),
            "false",
            hits[0],
            "/",
            len(NEGATIVE),
        )


if __name__ == "__main__":
    train()

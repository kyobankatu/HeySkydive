"""Train a local classifier on synthetic speech with held-out speaking rates."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from synthetic import synthetic

from heyskydive.neural import BLOCK, MODELS, Detector, features
from heyskydive.speech import PHRASES

NEGATIVE = (
    "こんにちは",
    "ヘイ",
    "スカイダイブ",
    "ヘイ スカイプ",
    "ヘイ スカイ",
    "明日の天気",
    "スカイダイビング",
    "ヘイ タイマー",
    "おはようございます",
    "はい ただいま",
    "ヘイ タクシー",
    "",
)
rng = np.random.default_rng(27)


def sample(text, rate):
    stream = synthetic(text, rate)
    raw = np.frombuffer(stream.GetData(), dtype=np.int16)
    active = np.flatnonzero(np.abs(raw) > 150)
    end = int(active[-1]) if len(active) else 16000
    audio = np.pad(raw[:end], (32000, 16000))
    audio = audio * rng.uniform(0.5, 1.5) + rng.normal(
        0, rng.uniform(0, 180), len(audio)
    )
    return audio.clip(-32768, 32767).astype(np.int16)


def train():
    encoder = features()
    x, y = [], []
    for rate in (-3, -1, 0, 2, 4):
        for text in PHRASES + NEGATIVE:
            audio = sample(text, rate)
            encoder.reset()
            for i in range(0, len(audio) - BLOCK, BLOCK):
                encoder(audio[i : i + BLOCK])
                if i < 21 * BLOCK:
                    continue
                offset = i + BLOCK - (len(audio) - 16000)
                if text in PHRASES and (offset < -2200 or offset > 6000):
                    continue
                x.append(encoder.get_features().ravel())
                y.append(int(text in PHRASES))
    model = LogisticRegression(max_iter=1500, C=0.001).fit(x, y)
    np.savez(
        MODELS / "hey_skydive.npz", weights=model.coef_[0], bias=model.intercept_[0]
    )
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

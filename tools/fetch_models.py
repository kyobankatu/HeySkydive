"""Download only the two shared openWakeWord feature models."""

import hashlib
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1] / "local"
ROOT.mkdir(exist_ok=True)
for name, digest in {
    "embedding_model": "70d164290c1d095d1d4ee149bc5e00543250a7316b59f31d056cff7bd3075c1f",
    "melspectrogram": "ba2b0e0f8b7b875369a2c89cb13360ff53bac436f2895cced9f479fa65eb176f",
}.items():
    url = (
        f"https://github.com/dscripka/openWakeWord/releases/download/v0.5.1/{name}.onnx"
    )
    with urlopen(url, timeout=60) as response:
        data = response.read()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(name)
    (ROOT / f"{name}.onnx").write_bytes(data)

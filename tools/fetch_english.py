"""Prepare the verified US English model for the one-file Windows build."""

import hashlib
from io import BytesIO
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from heyskydive.model import MODEL_NAME as MODEL

LOCAL = Path(__file__).resolve().parents[1] / "local"
URL = f"https://alphacephei.com/vosk/models/{MODEL}.zip"
SHA256 = "30f26242c4eb449f948e42cb302dd7a686cb29a3423a8367f99ff41780942498"


def main():
    LOCAL.mkdir(exist_ok=True)
    archive = LOCAL / f"{MODEL}.zip"
    if archive.exists():
        data = archive.read_bytes()
    else:
        with urlopen(URL, timeout=120) as response:
            data = response.read()

    if hashlib.sha256(data).hexdigest() != SHA256:
        raise ValueError(
            f"SHA256 mismatch for {MODEL}. Remove {archive} if cached and retry."
        )
    if not archive.exists():
        archive.write_bytes(data)

    with ZipFile(BytesIO(data)) as model:
        # PyInstaller includes the entire directory, including any unrelated files.
        expected = set(model.namelist())
        for path in (LOCAL / MODEL).rglob("*"):
            if path.is_file() and path.relative_to(LOCAL).as_posix() not in expected:
                raise ValueError(f"Unexpected file in model directory: {path}")
        model.extractall(LOCAL)


if __name__ == "__main__":
    main()

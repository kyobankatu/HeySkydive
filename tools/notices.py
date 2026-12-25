"""Bundle component notices and editable pystray sources alongside the exe."""

import sys
from importlib.metadata import distribution
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

base = Path(sys.base_prefix)
with ZipFile("dist/Notices.zip", "w", ZIP_DEFLATED) as bundle:
    for path in (
        "LICENSE",
        "README.md",
        *sorted(Path("licenses").glob("*.txt")),
    ):
        bundle.write(path)
    bundle.write(
        "local/vosk-model-small-en-us-0.15/README", "vosk-model-small-en-us-0.15/README"
    )
    bundle.write(base / "LICENSE.txt", "Python/LICENSE.txt")
    for path in (base / "tcl").glob("*/license.terms"):
        bundle.write(path, path.relative_to(base))
    for name in (
        "pywin32",
        "comtypes",
        "Pillow",
        "six",
        "pystray",
        "pyinstaller",
        "sounddevice",
        "cffi",
        "pycparser",
        "srt",
        "tqdm",
        "colorama",
        "websockets",
        "requests",
        "certifi",
        "charset-normalizer",
        "idna",
        "urllib3",
    ):
        package = distribution(name)
        for path in package.files:
            if (
                name == "pystray"
                and path.suffix == ".py"
                or ".dist-info/" in str(path)
                and path.stem.lower() in {"license", "licence", "copying", "notice"}
            ):
                bundle.write(
                    package.locate_file(path), f"{name}-{package.version}/{path}"
                )

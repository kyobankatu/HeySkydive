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
        "licenses/gpl-3.0.txt",
        "licenses/lgpl-3.0.txt",
    ):
        bundle.write(path)
    bundle.write(base / "LICENSE.txt", "Python/LICENSE.txt")
    for path in (base / "tcl").glob("*/license.terms"):
        bundle.write(path, path.relative_to(base))
    for name in ("pywin32", "Pillow", "six", "pystray", "pyinstaller"):
        package = distribution(name)
        for path in package.files:
            if (
                name == "pystray"
                and path.suffix == ".py"
                or ".dist-info/" in str(path)
                and path.stem.lower() in {"license", "copying"}
            ):
                bundle.write(
                    package.locate_file(path), f"{name}-{package.version}/{path}"
                )

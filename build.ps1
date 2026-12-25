$ErrorActionPreference = "Stop"
python -c "from heyskydive.app import icon; icon().save('assets/mic.ico')"
if ($LASTEXITCODE) { throw "Icon build failed" }
python -m PyInstaller --log-level ERROR --noconfirm --clean --windowed --onefile --name HeySkydive --icon assets/mic.ico --exclude-module numpy --exclude-module heyskydive.neural --paths src src/heyskydive/__main__.py
if ($LASTEXITCODE) { throw "Build failed" }
python tools/notices.py
if ($LASTEXITCODE) { throw "License collection failed" }

$ErrorActionPreference = "Stop"
$model = python -c "from heyskydive.model import MODEL_NAME; print(MODEL_NAME)"
if ($LASTEXITCODE) { throw "Unable to resolve the speech model" }
python tools/fetch_english.py
if ($LASTEXITCODE) { throw "English model preparation failed" }
python -c "from heyskydive.app import icon; icon().save('assets/mic.ico')"
if ($LASTEXITCODE) { throw "Icon build failed" }
python -c "import comtypes.client; comtypes.client.GetModule('UIAutomationCore.dll')"
if ($LASTEXITCODE) { throw "UI Automation bindings failed" }
python -m PyInstaller --log-level ERROR --noconfirm --clean --windowed --onefile --name HeySkydive --icon assets/mic.ico `
    --hidden-import comtypes.gen.UIAutomationClient --hidden-import vosk --collect-binaries vosk `
    --hidden-import sounddevice --hidden-import _sounddevice_data --collect-binaries _sounddevice_data `
    --hidden-import _cffi_backend `
    --add-data "local/${model}:${model}" `
    --exclude-module numpy --exclude-module heyskydive.neural --paths src src/heyskydive/__main__.py
if ($LASTEXITCODE) { throw "Build failed" }
python tools/notices.py
if ($LASTEXITCODE) { throw "License collection failed" }
(Get-FileHash dist/HeySkydive.exe -Algorithm SHA256).Hash + '  HeySkydive.exe' | Set-Content dist/SHA256SUMS.txt -Encoding ascii

$ErrorActionPreference = "Stop"
$model = python -c "from heyskydive.model import MODEL_NAME; print(MODEL_NAME)"
if ($LASTEXITCODE) { throw "Unable to resolve the speech model" }
python tools/fetch_english.py
if ($LASTEXITCODE) { throw "English model preparation failed" }
python -c "from heyskydive.app import icon; icon().save('assets/mic.ico')"
if ($LASTEXITCODE) { throw "Icon build failed" }
python -c "import comtypes.client; comtypes.client.GetModule('UIAutomationCore.dll')"
if ($LASTEXITCODE) { throw "UI Automation bindings failed" }
python -m PyInstaller --log-level ERROR --noconfirm --clean --windowed --onedir --uac-admin --distpath build/payload --name HeySkydive --icon assets/mic.ico `
    --hidden-import comtypes.gen.UIAutomationClient --hidden-import vosk --collect-binaries vosk `
    --hidden-import sounddevice --hidden-import _sounddevice_data --collect-binaries _sounddevice_data `
    --hidden-import _cffi_backend `
    --add-data "local/${model}:${model}" `
    --exclude-module numpy --exclude-module heyskydive.neural --paths src src/heyskydive/__main__.py
if ($LASTEXITCODE) { throw "Build failed" }
New-Item -ItemType Directory -Force dist | Out-Null
python -c "import shutil; shutil.make_archive('build/runtime', 'zip', 'build/payload', 'HeySkydive')"
if ($LASTEXITCODE) { throw "Runtime packaging failed" }
python -c "from heyskydive.__main__ import FLAGS; from pathlib import Path; Path('build/flags.txt').write_text(' '.join(FLAGS), encoding='ascii')"
if ($LASTEXITCODE) { throw "Launcher flags failed" }
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /codepage:65001 /target:winexe /platform:x64 `
    /win32manifest:tools\launcher.manifest /win32icon:assets\mic.ico /resource:build\runtime.zip,runtime `
    /reference:System.IO.Compression.dll /reference:System.IO.Compression.FileSystem.dll `
    /resource:build\flags.txt,flags /out:dist\HeySkydive.exe tools\Launcher.cs
if ($LASTEXITCODE) { throw "Launcher build failed" }
python tools/verify_elevation.py dist/HeySkydive.exe build/payload/HeySkydive/HeySkydive.exe
if ($LASTEXITCODE) { throw "Administrator manifest verification failed" }
python tools/notices.py
if ($LASTEXITCODE) { throw "License collection failed" }
(Get-FileHash dist/HeySkydive.exe -Algorithm SHA256).Hash + '  HeySkydive.exe' | Set-Content dist/SHA256SUMS.txt -Encoding ascii

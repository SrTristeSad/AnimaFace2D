$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
New-Item -ItemType Directory -Force desktop/native | Out-Null
cl /nologo /EHsc /O2 /std:c++17 /fp:precise /DAF_STANDALONE /LD src/animaface2d/engine/native/face.cpp native/files.cpp /Fo:desktop/native/ /link comdlg32.lib user32.lib /OUT:desktop/native/af_face.dll /IMPLIB:desktop/native/af_face.lib
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

param([string]$Python = "python", [string]$ModelDir = "build/models/vosk-model-small-pt-0.3")
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe terminou com código $LASTEXITCODE" }
}
$ModelDir = (Resolve-Path $ModelDir).Path
Invoke-Checked $Python @("setup.py","build_ext","--inplace")
$previousPythonPath=$env:PYTHONPATH
try {
    $env:PYTHONPATH="src"
    Invoke-Checked $Python @("-c","from animaface2d.engine.warp import FaceMesh; from animaface2d.core.face import FaceRig; assert FaceMesh(FaceRig(), backend='native').backend == 'native'")
} finally { $env:PYTHONPATH=$previousPythonPath }
Invoke-Checked $Python @("-m","PyInstaller","--noconfirm","--clean","--onedir","--windowed","--noupx","--name","AnimaFace2D","--paths","src","--paths","packaging","--hidden-import","animaface2d.engine._face_native","--collect-all","vosk","--collect-all","pocketsphinx","--exclude-module","phonemizer","--exclude-module","espeakng_loader","--add-data","$ModelDir;models/vosk-model-small-pt-0.3","packaging/entry.py")
Invoke-Checked $Python @("packaging/collect_notices.py","dist/AnimaFace2D/licenses")
& $Python -m pip freeze | Set-Content "dist/AnimaFace2D/licenses/installed-versions.txt" -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw "Falha no inventário de versões" }
Copy-Item "THIRD_PARTY_NOTICES.md","WINDOWS_DISTRIBUTION.md" "dist/AnimaFace2D/"
Copy-Item "packaging/license-texts/*" "dist/AnimaFace2D/licenses/"
$env:QT_QPA_PLATFORM="offscreen"
$report=Join-Path (Resolve-Path "dist").Path "frozen-smoke.json"
if (Test-Path $report) { Remove-Item $report }
$p=Start-Process -FilePath (Resolve-Path "dist/AnimaFace2D/AnimaFace2D.exe") -ArgumentList "--self-test", "`"$report`"" -Wait -PassThru
if ($p.ExitCode -ne 0 -or !(Test-Path $report)) { throw "Smoke congelado falhou ($($p.ExitCode))" }
$iscc = Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6/ISCC.exe"
if (!(Test-Path $iscc)) { throw "Inno Setup 6 não instalado" }
Invoke-Checked $iscc @("packaging/AnimaFace2D.iss")
$installer = (Resolve-Path "dist/installer/*-Setup.exe").Path
$testDir=Join-Path $env:TEMP ("AnimaFace2D-QA-"+[Guid]::NewGuid().ToString("N"))
$p=Start-Process -FilePath $installer -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART","/DIR=`"$testDir`"" -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Instalador falhou ($($p.ExitCode))" }
try {
    $report=Join-Path (Resolve-Path "dist").Path "installed-smoke.json"
    if (Test-Path $report) { Remove-Item $report }
    $p=Start-Process -FilePath (Join-Path $testDir "AnimaFace2D.exe") -ArgumentList "--self-test","`"$report`"" -Wait -PassThru
    if ($p.ExitCode -ne 0 -or !(Test-Path $report)) { throw "Smoke instalado falhou" }
} finally {
    $uninstaller=Get-ChildItem $testDir -Filter "unins*.exe" | Select-Object -First 1
    if (!$uninstaller) { throw "Desinstalador não encontrado" }
    $p=Start-Process -FilePath $uninstaller.FullName -ArgumentList "/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART" -Wait -PassThru
    if ($p.ExitCode -ne 0 -or (Test-Path (Join-Path $testDir "AnimaFace2D.exe"))) { throw "Desinstalação falhou" }
}
$hash=(Get-FileHash $installer -Algorithm SHA256).Hash.ToLower()
"$hash  $(Split-Path $installer -Leaf)" | Set-Content "dist/installer/SHA256SUMS.txt" -Encoding ascii

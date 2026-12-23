param([Parameter(Mandatory=$true)][string]$Runtime)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$runtimePath = (Resolve-Path $Runtime).Path
$root = $pwd.Path
$stage=Join-Path $root 'build-lua-stage'
$dist=Join-Path $root 'dist-lua'
if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
if (Test-Path $dist) { Remove-Item $dist -Recurse -Force }
New-Item -ItemType Directory $stage,$dist,(Join-Path $dist 'native') | Out-Null
Copy-Item desktop/main.lua,desktop/conf.lua,desktop/af,desktop/tests -Destination $stage -Recurse
Copy-Item "$runtimePath/*" $dist -Recurse
Copy-Item desktop/native/af_face.dll (Join-Path $dist 'native')
Copy-Item THIRD_PARTY_NOTICES.md $dist
$zip=Join-Path $root 'build-lua-game.zip'
Compress-Archive -Path "$stage/*" -DestinationPath $zip -Force
$exe=Join-Path $dist 'AnimaFace2D.exe'
Copy-Item (Join-Path $runtimePath 'love.exe') $exe
$stream=[System.IO.File]::Open($exe,[System.IO.FileMode]::Append)
try { $inputStream=[System.IO.File]::OpenRead($zip); try {$inputStream.CopyTo($stream)} finally {$inputStream.Dispose()} } finally {$stream.Dispose()}
# Retain all runtime DLLs and license notices, but remove unneeded generic launchers.
Remove-Item (Join-Path $dist 'love.exe'),(Join-Path $dist 'lovec.exe') -ErrorAction SilentlyContinue
Write-Host "Portable executable: $exe"

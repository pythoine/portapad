Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$AppVersion = "1.1.2"
$Root = Split-Path -Parent $PSScriptRoot
$Build = Join-Path $Root "build\windows"
$Venv = Join-Path $Build "venv"
$Dist = Join-Path $Root "dist"
$PyInstallerWork = Join-Path $Build "pyinstaller-work"
$PyInstallerSpec = Join-Path $Root "packaging\pyinstaller\portapad.spec"
$Source = Join-Path $Root "portapad.py"
$Requirements = Join-Path $PSScriptRoot "build-requirements.txt"
$RuntimeRequirements = Join-Path $Root "requirements.txt"
$PdfJoinRequirements = Join-Path $Root "requirements-optional-pdf-join.txt"
$PdfJoinSource = Join-Path $Root "pdf_join.py"
$RuntimeIcon = Join-Path $Root "assets\icons\portapad.png"
$ExecutableIcon = Join-Path $Root "assets\icons\portapad.ico"
$Readme = Join-Path $Root "README.md"
$License = Join-Path $Root "LICENSE"
$ReleaseCheck = Join-Path $Root "qa\release_check.py"
$LockFile = Join-Path $Dist "Portapad-$AppVersion-windows-build-python-lock.txt"

foreach ($RequiredFile in @($Source, $Requirements, $RuntimeRequirements, $PdfJoinRequirements, $PdfJoinSource, $RuntimeIcon, $ExecutableIcon, $Readme, $License, $ReleaseCheck, $PyInstallerSpec)) {
  if (-not (Test-Path -LiteralPath $RequiredFile -PathType Leaf)) {
    throw "Missing required file: $RequiredFile"
  }
}

if (-not (Select-String -LiteralPath $Source -SimpleMatch "APP_VERSION = `"$AppVersion`"" -Quiet)) {
  throw "Canonical source is not version $AppVersion."
}

Write-Host "Running source-release checks"
py -3 $ReleaseCheck
if ($LASTEXITCODE -ne 0) { throw "Portapad release checks failed." }

Remove-Item $Build -Recurse -Force -ErrorAction SilentlyContinue
Remove-Item (Join-Path $Dist "Portapad") -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $Build, $Dist | Out-Null

py -3 -m venv $Venv
if ($LASTEXITCODE -ne 0) { throw "Could not create the Python virtual environment." }

$Python = Join-Path $Venv "Scripts\python.exe"
$PyInstaller = Join-Path $Venv "Scripts\pyinstaller.exe"

& $Python -m pip install --upgrade pip wheel setuptools
if ($LASTEXITCODE -ne 0) { throw "Could not update the build tools." }

& $Python -m pip install -r $Requirements -r $RuntimeRequirements -r $PdfJoinRequirements
if ($LASTEXITCODE -ne 0) { throw "Could not install the build/runtime requirements." }

& $Python -m py_compile $Source
if ($LASTEXITCODE -ne 0) { throw "Portapad source compilation failed." }

& $Python -m pip check
if ($LASTEXITCODE -ne 0) { throw "Python dependency consistency check failed." }

$ResolvedPackages = & $Python -m pip freeze --all
if ($LASTEXITCODE -ne 0) { throw "Could not record the resolved Python dependencies." }
$ResolvedPackages | Set-Content -Encoding UTF8 $LockFile

& $Python -m PyInstaller `
  --noconfirm `
  --clean `
  --distpath $Dist `
  --workpath $PyInstallerWork `
  $PyInstallerSpec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed to build Portapad." }

$PortableFolder = Join-Path $Dist "Portapad"
$Executable = Join-Path $PortableFolder "Portapad.exe"
if (-not (Test-Path -LiteralPath $Executable -PathType Leaf)) {
    throw "The expected executable was not created: $Executable"
}

Copy-Item -LiteralPath $Readme -Destination (Join-Path $PortableFolder "README.md") -Force
Copy-Item -LiteralPath $License -Destination (Join-Path $PortableFolder "LICENSE") -Force

$PdfJoinOutput = (& $Executable --portapad-pdf-join-self-test | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or -not $PdfJoinOutput.StartsWith("PDF join self-test passed")) {
    throw "Built executable PDF join self-test failed. Output: $PdfJoinOutput"
}

$OldQtQpaPlatform = $env:QT_QPA_PLATFORM
try {
    $env:QT_QPA_PLATFORM = "offscreen"
    $GuiSmokeOutput = (& $Executable --portapad-smoke-test | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or -not $GuiSmokeOutput.Contains("GUI smoke test passed.")) {
        throw "Built executable GUI smoke test failed. Output: $GuiSmokeOutput"
    }
}
finally {
    if ($null -eq $OldQtQpaPlatform) { Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue }
    else { $env:QT_QPA_PLATFORM = $OldQtQpaPlatform }
}

$VersionOutput = (& $Executable --version | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $VersionOutput -ne "Portapad $AppVersion") {
    throw "Built executable smoke test failed. Output: $VersionOutput"
}

Write-Host "Portable folder created in $PortableFolder"
Write-Host "Resolved Python dependency lock: $LockFile"
Write-Host "GUI smoke test: $GuiSmokeOutput"
Write-Host "Version smoke test: $VersionOutput"
Write-Host "PDF join self-test: $PdfJoinOutput"

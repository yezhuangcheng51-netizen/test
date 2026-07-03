param(
    [switch]$Installer
)

$ErrorActionPreference = "Stop"

function Find-InnoSetupCompiler {
    $command = Get-Command iscc -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }

    $candidates = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 5\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 5\ISCC.exe"
    )

    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path $candidate)) {
            return $candidate
        }
    }

    return $null
}

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$DistRoot = Join-Path $Root "05_outputs\deliverables\gui_dist"
$WorkRoot = Join-Path $Root "05_outputs\deliverables\gui_build"
$InstallerRoot = Join-Path $Root "05_outputs\deliverables\installers"
$Entry = Join-Path $Root "02_src\scripts\shenlun_desktop.py"
$Modules = Join-Path $Root "02_src\modules"
$Configs = Join-Path $Root "02_src\configs"
$CliScript = Join-Path $Root "02_src\scripts\shenlun.py"

New-Item -ItemType Directory -Force -Path $DistRoot, $WorkRoot, $InstallerRoot | Out-Null

$running = Get-Process -Name "ShenlunKB" -ErrorAction SilentlyContinue
if ($running) {
    $processList = ($running | ForEach-Object { "PID=$($_.Id) Path=$($_.Path)" }) -join [Environment]::NewLine
    throw @"
ShenlunKB is currently running, so PyInstaller cannot replace the old build files.

Close the GUI first, or stop these processes, then rerun this script:
$processList
"@
}

python -m PyInstaller `
  --noconfirm `
  --clean `
  --onedir `
  --windowed `
  --name "ShenlunKB" `
  --paths "$Modules" `
  --hidden-import "shenlun_gui.app" `
  --hidden-import "shenlun_gui.config" `
  --hidden-import "shenlun_gui.scheduler" `
  --hidden-import "shenlun_gui.secrets" `
  --hidden-import "shenlun_gui.services" `
  --hidden-import "shenlun_harness.agent" `
  --hidden-import "shenlun_harness.config" `
  --hidden-import "shenlun_harness.models" `
  --hidden-import "shenlun_harness.policy" `
  --hidden-import "shenlun_harness.registry" `
  --hidden-import "shenlun_harness.store" `
  --hidden-import "project_skills.dashscope_embedding.skill" `
  --hidden-import "project_skills.deepseek_extract.skill" `
  --hidden-import "project_skills.feedback_evolve.skill" `
  --hidden-import "project_skills.hybrid_search.skill" `
  --hidden-import "project_skills.obsidian_export.skill" `
  --hidden-import "project_skills.people_daily_discover.skill" `
  --hidden-import "project_skills.people_daily_ingest.skill" `
  --add-data "$Configs;02_src\configs" `
  --add-data "$CliScript;02_src\scripts" `
  --distpath "$DistRoot" `
  --workpath "$WorkRoot" `
  "$Entry"

if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller build failed with exit code $LASTEXITCODE. Installer generation was skipped."
}

if ($Installer) {
    $Iscc = Find-InnoSetupCompiler
    if (-not $Iscc) {
        throw @"
Inno Setup compiler was not found.

PyInstaller exe has already been generated at:
$DistRoot\ShenlunKB\ShenlunKB.exe

To generate a Windows installer, install Inno Setup 6 first:
https://jrsoftware.org/isdl.php

Then rerun:
powershell -ExecutionPolicy Bypass -File 02_src\scripts\build_gui_exe.ps1 -Installer
"@
    }
    $Iss = Join-Path $Root "02_src\packaging\shenlun_kb.iss"
    & $Iscc $Iss
    if ($LASTEXITCODE -ne 0) {
        throw "Inno Setup compiler failed with exit code $LASTEXITCODE."
    }
}

Write-Host "GUI build output: $DistRoot"
if ($Installer) {
    Write-Host "Installer output: $InstallerRoot"
}

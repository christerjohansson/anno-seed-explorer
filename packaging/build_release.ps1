#Requires -Version 5.1
<#
.SYNOPSIS
    Bygger en komplett release av Anno 1800 Map Seed Explorer:
      1. PyInstaller onedir-build  -> dist\Anno1800SeedExplorer\
      2. Portabel ZIP              -> release\Anno1800SeedExplorer-Portable-<version>.zip
      3. Installationsprogram      -> release\Anno1800SeedExplorer-Setup-<version>.exe (Inno Setup)
      4. SHA256-kontrollsummor     -> release\SHA256SUMS-<version>.txt

.EXAMPLE
    .\packaging\build_release.ps1
    .\packaging\build_release.ps1 -Version 1.1.0
    .\packaging\build_release.ps1 -SkipInstaller   # bara exe + portabel zip

.NOTES
    Krav (engångsinstallation):
      .venv\Scripts\python.exe -m pip install -r requirements-build.txt
      winget install JRSoftware.InnoSetup
#>
[CmdletBinding()]
param(
    [string]$Version = "",
    [switch]$SkipPyInstaller,
    [switch]$SkipPortable,
    [switch]$SkipInstaller
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root

# ---------- Version ----------
$versionFile = Join-Path $Root "VERSION"
if (-not $Version) {
    $Version = (Get-Content $versionFile -Raw).Trim()
}
if ($Version -notmatch '^\d+\.\d+\.\d+$') {
    throw "Ogiltig version '$Version' (format: X.Y.Z, t.ex. 1.0.0)."
}
if ($Version -ne (Get-Content $versionFile -Raw).Trim()) {
    Write-Host "==> Uppdaterar VERSION till $Version"
    [System.IO.File]::WriteAllText($versionFile, "$Version`n", (New-Object System.Text.UTF8Encoding($false)))
}

$python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    # T.ex. i GitHub Actions dar Python redan finns i PATH och ingen .venv skapas.
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { $python = $cmd.Source }
    else { throw "Hittar inte .venv\Scripts\python.exe eller python i PATH. Skapa miljön med: py -m venv .venv" }
}

$distDir = Join-Path $Root "dist\Anno1800SeedExplorer"
$releaseDir = Join-Path $Root "release"
New-Item -ItemType Directory -Force -Path $releaseDir | Out-Null

Write-Host ""
Write-Host "=============================================================="
Write-Host "  Anno 1800 Map Seed Explorer - release $Version"
Write-Host "=============================================================="

# ---------- 1. PyInstaller (onedir, windowed) ----------
if (-not $SkipPyInstaller) {
    & $python -c "import PyInstaller" 2>$null
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller saknas i .venv. Kor: .venv\Scripts\python.exe -m pip install -r requirements-build.txt"
    }
    Get-ChildItem -Path (Join-Path $Root "seedfinder_data") -Recurse -Directory -Filter "__pycache__" -ErrorAction SilentlyContinue |
        Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

    Write-Host "==> [1/3] Bygger Anno1800SeedExplorer.exe med PyInstaller..."
    & $python -m PyInstaller --noconfirm --clean `
        --distpath (Join-Path $Root "dist") `
        --workpath (Join-Path $Root "build\pyinstaller") `
        (Join-Path $Root "packaging\Anno1800SeedExplorer.spec")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller misslyckades." }
}

$exePath = Join-Path $distDir "Anno1800SeedExplorer.exe"
if (-not (Test-Path $exePath)) { throw "Hittar inte det byggda programmet: $exePath" }

# ---------- 2. Portabel ZIP ----------
if (-not $SkipPortable) {
    Write-Host "==> [2/3] Skapar portabel ZIP..."
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $portableName = "Anno1800SeedExplorer-Portable-$Version"
    $stageRoot = Join-Path $Root "build\portable"
    $stage = Join-Path $stageRoot $portableName
    if (Test-Path $stageRoot) { Remove-Item -Recurse -Force $stageRoot }
    New-Item -ItemType Directory -Force -Path $stage | Out-Null
    Copy-Item -Path (Join-Path $distDir "*") -Destination $stage -Recurse
    Copy-Item -Path (Join-Path $Root "packaging\portable.flag") -Destination (Join-Path $stage "portable.flag")

    $portableReadme = @"
Anno 1800 Map Seed Explorer $Version - Portable
================================================

Start:
  Double-click Anno1800SeedExplorer.exe. The app opens in your web browser.

Stang appen:
  Right-click the compass icon in the system tray (next to the clock) and choose "Avsluta".

Sparade data:
  Your collection, screenshots and map cache are stored in the "user_data"
  folder next to the exe (portable mode), so you can move the whole folder
  to another PC or USB drive.

  Do not delete portable.flag if you want to keep portable mode.
"@
    [System.IO.File]::WriteAllText((Join-Path $stage "README.txt"), $portableReadme, (New-Object System.Text.UTF8Encoding($false)))

    $zipPath = Join-Path $releaseDir "$portableName.zip"
    if (Test-Path $zipPath) { Remove-Item -Force $zipPath }
    [System.IO.Compression.ZipFile]::CreateFromDirectory(
        $stage, $zipPath, [System.IO.Compression.CompressionLevel]::Optimal, $true
    )
}

# ---------- 3. Installationsprogram (Inno Setup) ----------
if (-not $SkipInstaller) {
    $isccCandidates = @(
        (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
        (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
        (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe")
    )
    $iscc = $isccCandidates | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
    if (-not $iscc) {
        $cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
        if ($cmd) { $iscc = $cmd.Source }
    }
    if (-not $iscc) {
        throw "Inno Setup (ISCC.exe) hittades inte. Installera med: winget install JRSoftware.InnoSetup"
    }

    Write-Host "==> [3/3] Bygger installationsprogram med Inno Setup..."
    & $iscc "/DMyAppVersion=$Version" "/O$releaseDir" "/FAnno1800SeedExplorer-Setup-$Version" (Join-Path $Root "packaging\installer.iss")
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup misslyckades." }
}

# ---------- Checksums + sammanfattning ----------
$artifacts = Get-ChildItem $releaseDir -File |
    Where-Object { $_.Name -match "^Anno1800SeedExplorer-(Setup|Portable)-$([regex]::Escape($Version))" } |
    Sort-Object Name
if ($artifacts) {
    $lines = foreach ($f in $artifacts) {
        $hash = (Get-FileHash $f.FullName -Algorithm SHA256).Hash.ToLower()
        "$hash *$($f.Name)"
    }
    [System.IO.File]::WriteAllLines((Join-Path $releaseDir "SHA256SUMS-$Version.txt"), [string[]]$lines, (New-Object System.Text.ASCIIEncoding))
}

Write-Host ""
Write-Host "Klart! Filer i release\:"
Get-ChildItem $releaseDir -File | Where-Object { $_.Name -match "$([regex]::Escape($Version))" -or $_.Name -like "Anno1800SeedExplorer-*" } |
    Sort-Object Name |
    ForEach-Object { "  {0,-50} {1,8:N1} MB" -f $_.Name, ($_.Length / 1MB) }
Write-Host ""

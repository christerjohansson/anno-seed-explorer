#Requires -Version 5.1
<#
.SYNOPSIS
    Snabb funktionstest av appen (anvands av GitHub Actions och kan koras lokalt).
    Startar servern mot en tillfallig datamapp pa en egen port och testar
    metadata, galleri, seed-analys, kartrendering samt att spara/lasa/radera i samlingen.

.EXAMPLE
    .\packaging\smoke_test.ps1 -Python .venv\Scripts\python.exe
#>
param(
    [string]$Python = "python",
    [int]$Port = 8131
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path

if (Test-Path $Python) {
    $Python = (Resolve-Path $Python).Path
} else {
    $cmd = Get-Command $Python -ErrorAction SilentlyContinue
    if (-not $cmd) { throw "Hittar inte Python: $Python" }
    $Python = $cmd.Source
}

$dataDir = Join-Path ([System.IO.Path]::GetTempPath()) ("anno_smoke_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $dataDir | Out-Null

$env:ANNO_EXPLORER_DATA_DIR = $dataDir
$env:ANNO_EXPLORER_PORT = "$Port"
$env:NO_BROWSER = "1"
$base = "http://127.0.0.1:$Port"

$proc = Start-Process -FilePath $Python -ArgumentList "run.py" -WorkingDirectory $Root -PassThru -WindowStyle Hidden
$failed = $null
try {
    $ready = $false
    for ($i = 0; $i -lt 100; $i++) {
        Start-Sleep -Milliseconds 400
        try {
            $meta = Invoke-RestMethod "$base/api/meta?lang=sv" -TimeoutSec 2
            if ($meta.maptypes) { $ready = $true; break }
        } catch { }
        if ($proc.HasExited) { break }
    }
    if (-not $ready) { throw "API:et svarade inte pa port $Port" }

    $g = Invoke-RestMethod "$base/api/gallery?mode=top&limit=2&lang=en"
    if ($g.items.Count -lt 1) { throw "Galleriet returnerade inga seeds" }

    $s = Invoke-RestMethod "$base/api/seed/975?lang=sv&mapsize=Large&islandsize=Large&difficulty=Normal&gamemode=SandboxSingleplayer&dlc12=true"
    if (-not $s.regions.old.title) { throw "Seed-analysen saknar regioner" }

    $img = Invoke-WebRequest "$base/api/render/old/975.png?size=300&view=diamond&labels=false&lang=en" -UseBasicParsing
    if ($img.StatusCode -ne 200 -or $img.RawContentLength -lt 5000) { throw "Kartrenderingen misslyckades" }

    $cfg = @{
        maptype = "Corners"; mapsize = "Large"; islandsize = "Large"; difficulty = "Normal"
        gamemode = "SandboxSingleplayer"; dlc12 = $true
        oldworldnpcs = 2; oldworldpirate = 1; newworldnpcs = 1; newworldpirate = 1
    }
    $payload = @{
        seed = 12345; title = "Smoke test"; rating = 5; tags = @("Test"); notes = ""; config = $cfg
    } | ConvertTo-Json -Depth 5
    $created = Invoke-RestMethod "$base/api/collection?lang=en" -Method Post -ContentType "application/json" -Body $payload
    $id = $created.item.id
    if (-not $id) { throw "Kunde inte spara i samlingen" }

    $listed = Invoke-RestMethod "$base/api/collection?lang=sv"
    if (-not ($listed.items | Where-Object { $_.id -eq $id })) { throw "Den sparade posten listas inte" }

    $null = Invoke-RestMethod "$base/api/collection/$([uri]::EscapeDataString($id))?lang=en" -Method Delete
    Write-Host "Smoke test OK: meta, galleri, seed-analys, kartrendering och samling fungerar."
}
catch {
    $failed = $_
    Write-Host "Smoke test MISSLYCKADES: $($_.Exception.Message)"
}
finally {
    if ($proc -and -not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }
    Start-Sleep -Milliseconds 500
    Remove-Item -Recurse -Force $dataDir -ErrorAction SilentlyContinue
    Remove-Item Env:ANNO_EXPLORER_DATA_DIR, Env:ANNO_EXPLORER_PORT, Env:NO_BROWSER -ErrorAction SilentlyContinue
}

if ($failed) { exit 1 }
exit 0

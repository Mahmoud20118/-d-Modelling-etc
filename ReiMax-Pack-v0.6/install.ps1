# Rei Max community pack installer (Windows, PowerShell 5.1+).
# Run from the unzipped ReiMax-Pack-v0.6 folder:  powershell -ExecutionPolicy Bypass -File .\install.ps1
# Copies whatever parts you unzipped. Anything already installed is backed up first, never deleted.
$ErrorActionPreference = 'Stop'
$Pack  = $PSScriptRoot
$Home_ = $env:USERPROFILE
$Stamp = Get-Date -Format 'yyyyMMdd-HHmmss'

function Install-Folder([string]$From, [string]$To) {
    if (-not (Test-Path $From)) { Write-Host "  skipped (not unzipped): $From"; return $false }
    if (Test-Path $To) {
        $Backup = "$To.backup-$Stamp"
        Move-Item $To $Backup
        Write-Host "  old copy kept at $Backup"
    }
    New-Item -ItemType Directory -Force (Split-Path $To) | Out-Null
    Copy-Item $From $To -Recurse
    Write-Host "  installed -> $To"
    return $true
}

Write-Host "`n[1/5] Checking Node.js and Python"
$node = Get-Command node -ErrorAction SilentlyContinue
$py   = Get-Command python -ErrorAction SilentlyContinue
if (-not $node) { Write-Warning "Node.js not found. Install it from https://nodejs.org (LTS), then run this again." }
if (-not $py)   { Write-Warning "Python not found. Install Python 3.11+ from https://python.org (tick 'Add to PATH'), then run this again." }

Write-Host "`n[2/5] Rei Max skill"
Install-Folder "$Pack\skill\rei-max" "$Home_\.claude\skills\rei-max" | Out-Null

Write-Host "`n[3/5] AI models (TEED edges, Depth Anything V2, DINOv2)"
Install-Folder "$Pack\ai-models" "$Home_\rei-briefs\models" | Out-Null

Write-Host "`n[4/5] Forma (modified fork) + MCP server"
$formaOk = Install-Folder "$Pack\forma" "$Home_\ReiMax\forma"
Install-Folder "$Pack\mcp\forma-code-mode" "$Home_\.claude\mcp\forma-code-mode" | Out-Null
New-Item -ItemType Directory -Force "$Home_\Documents\RoReiExport" | Out-Null
$claude = Get-Command claude -ErrorAction SilentlyContinue
$server = "$Home_\.claude\mcp\forma-code-mode\server.mjs"
if ($formaOk -and $claude -and $node) {
    try { & claude mcp remove forma-code-mode -s user 2>$null | Out-Null } catch {}
    & claude mcp add forma-code-mode -s user -- node "$server"
    Write-Host "  registered MCP server 'forma-code-mode' for Claude Code"
} else {
    Write-Host "  Register it yourself in Claude Code (the name must be exactly forma-code-mode):"
    Write-Host "    claude mcp add forma-code-mode -s user -- node `"$server`""
}

Write-Host "`n[5/5] Python packages"
if ($py) { & python -m pip install --user -r "$Pack\requirements.txt" }

Write-Host "`nDone. Restart Claude Code, then ask: 'use rei-max to build a creature from this sheet'."
Write-Host "Blender (optional, for animation and Roblox export): install it and set REI_BLENDER to blender.exe if it is not on PATH."

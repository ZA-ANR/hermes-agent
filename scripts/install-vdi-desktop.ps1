<#
.SYNOPSIS
    Builds and installs Hermes Desktop (GenAI.mil fork) as a native Windows
    application with Start Menu and Desktop shortcuts (no terminal window,
    no dev server, no Azure Code Signing required).

.PARAMETER NoPack
    Skip electron-builder packaging (Hermes.exe) and instead build the
    production bundle (pnpm --filter hermes build) and point shortcuts at the
    local electron.exe runtime.

.PARAMETER NoLaunch
    Install shortcuts and exit without launching Hermes immediately.

.EXAMPLE
    powershell -ExecutionPolicy Bypass -File scripts\install-vdi-desktop.ps1
#>
[CmdletBinding()]
param(
    [switch]$NoPack,
    [switch]$NoLaunch
)

$ErrorActionPreference = 'Stop'

$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$DesktopDir = Join-Path $RepoRoot 'apps\desktop'
$VenvPython = Join-Path $RepoRoot '.venv\Scripts\python.exe'
$IconPath = Join-Path $DesktopDir 'assets\icon.ico'

Write-Host ""
Write-Host "=== Hermes Desktop (GenAI.mil) - Windows App Installer ===" -ForegroundColor Cyan
Write-Host "Repo root : $RepoRoot"

# 1. Verify Python venv
if (-not (Test-Path $VenvPython)) {
    Write-Error @"
Python virtual environment not found at: $VenvPython
Create it first from the repo root:
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -e .
"@
    exit 1
}

# 2. Verify node & pnpm
if (-not (Get-Command node -ErrorAction SilentlyContinue)) {
    Write-Error "Node.js ('node') was not found on PATH."
    exit 1
}
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
    Write-Error "pnpm was not found on PATH. Install with: npm install -g pnpm@12.15.0"
    exit 1
}

Push-Location $RepoRoot
try {
    # 3. Ensure Electron runtime binary is unpacked
    Write-Host "`n[1/4] Verifying Electron runtime..." -ForegroundColor Yellow
    & node (Join-Path $RepoRoot 'scripts\build\electron-runtime.mjs') --source $RepoRoot
    if ($LASTEXITCODE -ne 0) {
        throw "electron-runtime.mjs failed with exit code $LASTEXITCODE"
    }

    # 4. Build standalone Hermes.exe (or production dist if -NoPack)
    $TargetExe = $null
    $TargetArgs = ''

    if (-not $NoPack) {
        Write-Host "`n[2/4] Building standalone Hermes.exe (unsigned local pack)..." -ForegroundColor Yellow
        & pnpm --filter hermes pack
        if ($LASTEXITCODE -eq 0) {
            $Candidates = @(
                (Join-Path $DesktopDir 'release\win-unpacked\Hermes.exe'),
                (Join-Path $DesktopDir 'release\win-arm64-unpacked\Hermes.exe')
            )
            foreach ($Candidate in $Candidates) {
                if (Test-Path $Candidate) {
                    $TargetExe = $Candidate
                    break
                }
            }
        } else {
            Write-Warning "pnpm --filter hermes pack exited with code $LASTEXITCODE; falling back to production build + local electron.exe."
        }
    }

    if (-not $TargetExe) {
        Write-Host "`n[2/4] Building production desktop bundle..." -ForegroundColor Yellow
        & pnpm --filter hermes build
        if ($LASTEXITCODE -ne 0) {
            throw "pnpm --filter hermes build failed with exit code $LASTEXITCODE"
        }

        $ElectronPkg = Join-Path $DesktopDir 'node_modules\electron\package.json'
        $ElectronDir = Split-Path -Parent (Resolve-Path $ElectronPkg).Path
        $TargetExe = Join-Path $ElectronDir 'dist\electron.exe'
        if (-not (Test-Path $TargetExe)) {
            throw "Electron executable not found at $TargetExe"
        }
        $TargetArgs = "`"$DesktopDir`""
    }

    # 5. Persist User environment variables so Hermes.exe always finds this repo & .venv
    Write-Host "`n[3/4] Configuring User environment (HERMES_DESKTOP_HERMES_ROOT / HERMES_DESKTOP_PYTHON)..." -ForegroundColor Yellow
    [Environment]::SetEnvironmentVariable('HERMES_DESKTOP_HERMES_ROOT', $RepoRoot, 'User')
    [Environment]::SetEnvironmentVariable('HERMES_DESKTOP_PYTHON', $VenvPython, 'User')
    $env:HERMES_DESKTOP_HERMES_ROOT = $RepoRoot
    $env:HERMES_DESKTOP_PYTHON = $VenvPython

    # 6. Create Start Menu and Desktop shortcuts
    Write-Host "`n[4/4] Creating Start Menu & Desktop shortcuts..." -ForegroundColor Yellow
    $WshShell = New-Object -ComObject WScript.Shell

    $StartMenuPrograms = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'
    $DesktopFolder = [Environment]::GetFolderPath('Desktop')
    $ShortcutPaths = @(
        (Join-Path $StartMenuPrograms 'Hermes.lnk'),
        (Join-Path $DesktopFolder 'Hermes.lnk')
    )

    foreach ($ShortcutPath in $ShortcutPaths) {
        $ParentDir = Split-Path -Parent $ShortcutPath
        if (-not (Test-Path $ParentDir)) {
            New-Item -ItemType Directory -Path $ParentDir -Force | Out-Null
        }
        $Shortcut = $WshShell.CreateShortcut($ShortcutPath)
        $Shortcut.TargetPath = $TargetExe
        if ($TargetArgs) {
            $Shortcut.Arguments = $TargetArgs
        }
        $Shortcut.WorkingDirectory = $RepoRoot
        $Shortcut.Description = 'Hermes Desktop (GenAI.mil)'
        if (Test-Path $IconPath) {
            $Shortcut.IconLocation = "$IconPath,0"
        }
        $Shortcut.Save()
        Write-Host "  Created: $ShortcutPath" -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "Installation complete!" -ForegroundColor Green
    Write-Host "  App binary : $TargetExe"
    Write-Host "  Start Menu : Search for 'Hermes' (right-click -> Pin to taskbar)"
    Write-Host "  Desktop    : Double-click 'Hermes'"
    Write-Host ""

    if (-not $NoLaunch) {
        Write-Host "Launching Hermes Desktop..." -ForegroundColor Cyan
        if ($TargetArgs) {
            Start-Process -FilePath $TargetExe -ArgumentList $TargetArgs -WorkingDirectory $RepoRoot
        } else {
            Start-Process -FilePath $TargetExe -WorkingDirectory $RepoRoot
        }
    }
} finally {
    Pop-Location
}

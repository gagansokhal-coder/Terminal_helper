#Requires -Version 5.1
<#
.SYNOPSIS
    Read-only installation and daemon check for Terminal_helper (ggnmem) on Windows.
.DESCRIPTION
    Checks whether ggnmem.exe and ggnmem-daemon.exe are installed, inspects
    configuration/database paths, and checks daemon IPC availability.
    Never downloads binaries, installs software, modifies files, or alters PATH.
.NOTES
    Exit codes:
      0 - ggnmem is installed and daemon is running
      1 - ggnmem is not installed
      2 - ggnmem is installed, but daemon is not running
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Continue"

$installRoot = Join-Path $env:LOCALAPPDATA "ggnmem"
$defaultBinDir = Join-Path $installRoot "bin"
$defaultCli = Join-Path $defaultBinDir "ggnmem.exe"
$defaultDaemon = Join-Path $defaultBinDir "ggnmem-daemon.exe"
$configFile = Join-Path (Join-Path $env:APPDATA "ggnmem") "config.toml"
$dbFile = Join-Path (Join-Path $installRoot "data") "ggnmem.db"
$pidFile = Join-Path $installRoot "daemon.pid"

Write-Output "=== Terminal_helper (ggnmem) Environment Check (Windows) ==="
Write-Output "OS:           Windows ($([System.Environment]::OSVersion.VersionString))"
Write-Output "Arch:         $env:PROCESSOR_ARCHITECTURE"

$cmdCli = Get-Command ggnmem -ErrorAction SilentlyContinue
$inPath = $null -ne $cmdCli
$cliBin = if ($inPath) { $cmdCli.Source } elseif (Test-Path $defaultCli) { $defaultCli } else { $null }

$cmdDaemon = Get-Command ggnmem-daemon -ErrorAction SilentlyContinue
$daemonBin = if ($null -ne $cmdDaemon) { $cmdDaemon.Source } elseif (Test-Path $defaultDaemon) { $defaultDaemon } else { $null }

if (-not $cliBin) {
    Write-Output "CLI binary:   [MISSING] ggnmem.exe not found in PATH or $defaultBinDir"
    Write-Output "Daemon bin:   $(if ($daemonBin) { $daemonBin } else { '[MISSING]' })"
    Write-Output ""
    Write-Output "Next steps (user action required):"
    Write-Output "  See references/installation.md to install ggnmem on Windows x86_64."
    exit 1
}

Write-Output "CLI binary:   [OK] $cliBin (in PATH: $inPath)"
if ($daemonBin) {
    Write-Output "Daemon bin:   [OK] $daemonBin"
} else {
    Write-Output "Daemon bin:   [WARN] ggnmem-daemon.exe not found in PATH or $defaultBinDir"
}

$versionOut = & $cliBin version 2>&1
$versionFirst = ($versionOut | Select-Object -First 1)
Write-Output "Version:      $versionFirst"

if (Test-Path $configFile) {
    Write-Output "Config:       [OK] $configFile"
} else {
    Write-Output "Config:       [WARN] $configFile not found (using defaults)"
}

if (Test-Path $dbFile) {
    Write-Output "Database:     [OK] $dbFile"
} else {
    Write-Output "Database:     [WARN] $dbFile not created yet"
}

Write-Output "Shell hooks:  [INFO] Live shell hooks (ggnmem init) are Unix bash/zsh only; Windows requires import or manual usage."

$statusOut = & $cliBin status 2>&1
$statusExit = $LASTEXITCODE
if ($statusExit -eq 0) {
    Write-Output "Daemon IPC:   [OK] running (Named Pipe)"
    foreach ($line in $statusOut) {
        Write-Output "              $line"
    }
    $daemonRunning = $true
} else {
    Write-Output "Daemon IPC:   [STOPPED] $($statusOut -join ' ')"
    if (Test-Path $pidFile) {
        Write-Output "PID file:     $pidFile exists (run 'ggnmem logs' or 'ggnmem doctor' to inspect)"
    }
    $daemonRunning = $false
}

$aiOut = & $cliBin ai status 2>&1
if ($LASTEXITCODE -eq 0) {
    $aiLines = $aiOut | Where-Object { $_ -match 'ai_enabled|semantic_search|active model|index progress' }
    if ($aiLines) {
        Write-Output "AI status:"
        foreach ($line in $aiLines) {
            Write-Output "             $line"
        }
    }
}

if ($daemonRunning) {
    exit 0
}

Write-Output ""
Write-Output "Troubleshooting:"
Write-Output "  - Start the daemon (with user approval): ggnmem start"
Write-Output "  - Run full diagnostics:                  ggnmem doctor"
Write-Output "  - Daemon-free commands still work:       ggnmem semantic, ggnmem explain, ggnmem ask"
exit 2

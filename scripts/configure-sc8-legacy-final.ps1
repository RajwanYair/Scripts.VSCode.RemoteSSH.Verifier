#!/usr/bin/env pwsh
# Comprehensive VSCode Settings Configuration for SC8 Legacy Server
# This script ensures VSCode uses the legacy server and prevents automatic downloads

param(
    [string]$CommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2",
    [string]$ServerPath = "/nfs/site/disks/ryair_wa/.vscode-server/bin"
)

$settingsPath = "$env:APPDATA\Code\User\settings.json"
$backupPath = "$env:APPDATA\Code\User\settings.json.backup.$(Get-Date -Format 'yyyyMMdd-HHmmss')"

Write-Host "=== Comprehensive VSCode Settings Configuration for SC8 ===" -ForegroundColor Cyan
Write-Host "Target: Legacy server with Node.js v18.15.0 and GLIBC 2.22 compatibility" -ForegroundColor Yellow
Write-Host ""

# Create timestamped backup
if (Test-Path $settingsPath) {
    Copy-Item $settingsPath $backupPath -Force
    Write-Host "✓ Backup created: $backupPath" -ForegroundColor Green
} else {
    Write-Host "⚠ No existing settings file found, creating new one" -ForegroundColor Yellow
}

# Read existing settings or create new
$settings = @{}
if (Test-Path $settingsPath) {
    try {
        $content = Get-Content $settingsPath -Raw
        if ($content.Trim()) {
            $settings = $content | ConvertFrom-Json -AsHashtable
        }
    } catch {
        Write-Host "⚠ Could not parse existing settings, creating new ones" -ForegroundColor Yellow
        $settings = @{}
    }
}

# Ensure required nested objects exist
$requiredKeys = @(
    "remote.SSH.serverInstallPath",
    "remote.SSH.remotePlatform"
)

foreach ($key in $requiredKeys) {
    if (-not $settings.ContainsKey($key)) {
        $settings[$key] = @{}
    }
}

# Core SC8 configuration
Write-Host "Configuring SC8 server settings..." -ForegroundColor Cyan

# Server path configuration
$settings["remote.SSH.serverInstallPath"]["SC8"] = "$ServerPath/$CommitId"

# Platform configuration
$settings["remote.SSH.remotePlatform"]["SC8"] = "linux"

# Disable automatic downloads and updates
$settings["remote.SSH.localServerDownload"] = "off"
$settings["remote.SSH.downloadExtensionsLocally"] = $true
$settings["extensions.autoUpdate"] = $false
$settings["extensions.autoCheckUpdates"] = $false

# Server connection optimizations
$settings["remote.SSH.connectTimeout"] = 60
$settings["remote.SSH.enableDynamicForwarding"] = $false
$settings["remote.SSH.enableX11Forwarding"] = $false

# Legacy compatibility settings
$settings["remote.SSH.useLocalServer"] = $false
$settings["remote.SSH.lockfilesInTmp"] = $true
$settings["remote.SSH.useCurlAndWgetConfigurationFiles"] = $false

# Node.js and extension compatibility
$settings["remote.extensionKind"] = @{
    "ms-vscode.vscode-typescript-next" = @("ui")
    "ms-vscode.js-debug" = @("workspace")
}

# Logging for troubleshooting
$settings["remote.SSH.showLoginTerminal"] = $true
$settings["remote.SSH.logLevel"] = "info"

# Convert back to JSON with proper formatting
$jsonContent = $settings | ConvertTo-Json -Depth 10
$jsonContent | Set-Content $settingsPath -Encoding UTF8

Write-Host "✓ VSCode settings updated successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "=== Configuration Summary ===" -ForegroundColor Cyan
Write-Host "SC8 Server Configuration:" -ForegroundColor Yellow
Write-Host "  - Server Path: $ServerPath/$CommitId" -ForegroundColor White
Write-Host "  - Node.js Version: v18.15.0 (GLIBC 2.22 compatible)" -ForegroundColor White
Write-Host "  - VSCode Version: 1.85.1" -ForegroundColor White
Write-Host "  - Platform: linux" -ForegroundColor White
Write-Host ""
Write-Host "Security & Compatibility:" -ForegroundColor Yellow
Write-Host "  - Local server download: DISABLED" -ForegroundColor White
Write-Host "  - Extension auto-update: DISABLED" -ForegroundColor White
Write-Host "  - Download extensions locally: ENABLED" -ForegroundColor White
Write-Host "  - Connection timeout: 60 seconds" -ForegroundColor White
Write-Host ""
Write-Host "🚀 Ready to connect to SC8 with legacy server!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Restart VSCode completely (close all windows)" -ForegroundColor White
Write-Host "2. Connect to SC8 - it should use the legacy server" -ForegroundColor White
Write-Host "3. Check VSCode's output panel if any issues occur" -ForegroundColor White
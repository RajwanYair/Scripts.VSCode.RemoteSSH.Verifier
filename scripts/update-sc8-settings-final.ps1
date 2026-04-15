#!/usr/bin/env pwsh
# Final VSCode Settings Update for SC8 Legacy Server
# This script updates VSCode settings to use the manually installed legacy server

$settingsPath = "$env:APPDATA\Code\User\settings.json"
$backupPath = "$env:APPDATA\Code\User\settings.json.backup"

Write-Host "=== VSCode Settings Update for SC8 Legacy Server ===" -ForegroundColor Cyan
Write-Host "Settings file: $settingsPath" -ForegroundColor Yellow

# Create backup
if (Test-Path $settingsPath) {
    Copy-Item $settingsPath $backupPath -Force
    Write-Host "✓ Backup created: $backupPath" -ForegroundColor Green
}

# Read existing settings or create new
$settings = @{}
if (Test-Path $settingsPath) {
    try {
        $content = Get-Content $settingsPath -Raw
        $settings = $content | ConvertFrom-Json -AsHashtable
    } catch {
        Write-Host "⚠ Could not parse existing settings, creating new ones" -ForegroundColor Yellow
        $settings = @{}
    }
}

# Ensure required settings exist
if (-not $settings.ContainsKey("remote.SSH.serverInstallPath")) {
    $settings["remote.SSH.serverInstallPath"] = @{}
}

# Update SC8 settings with legacy server path and disable downloads
$settings["remote.SSH.serverInstallPath"]["SC8"] = "/nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
$settings["remote.SSH.localServerDownload"] = "off"
$settings["remote.SSH.remotePlatform"] = @{
    "SC8" = "linux"
}

# Convert back to JSON and save
$jsonContent = $settings | ConvertTo-Json -Depth 10
$jsonContent | Set-Content $settingsPath -Encoding UTF8

Write-Host "✓ VSCode settings updated successfully!" -ForegroundColor Green
Write-Host ""
Write-Host "Updated settings:" -ForegroundColor Cyan
Write-Host "- SC8 server path: /nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2" -ForegroundColor White
Write-Host "- Local server download: DISABLED" -ForegroundColor White
Write-Host "- Remote platform: linux" -ForegroundColor White
Write-Host ""
Write-Host "🚀 Ready to test VSCode SSH connection to SC8!" -ForegroundColor Green
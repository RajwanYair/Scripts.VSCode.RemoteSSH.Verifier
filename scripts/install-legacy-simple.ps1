#!/usr/bin/env pwsh
# Simple Legacy VSCode Server Installer for SC8

$ErrorActionPreference = 'Stop'
$LegacyCommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
$DownloadUrl = "https://update.code.visualstudio.com/commit/$LegacyCommitId/server-linux-x64/stable"
$ServerPath = "/nfs/site/disks/ryair_wa/.vscode-server"
$TargetHost = "SC8"

Write-Host "=== Installing Legacy VSCode Server for SC8 ===" -ForegroundColor Cyan
Write-Host "Commit ID: $LegacyCommitId" -ForegroundColor Yellow
Write-Host ""

# 1. Test SSH
Write-Host "1. Testing SSH..." -ForegroundColor Green
$sshTest = ssh $TargetHost "echo 'OK'"
if ($sshTest -eq "OK") {
    Write-Host "   ✓ SSH connection successful" -ForegroundColor Green
} else {
    Write-Host "   ✗ SSH connection failed" -ForegroundColor Red
    exit 1
}

# 2. Create directory
Write-Host "2. Creating server directory..." -ForegroundColor Green
$serverDir = "$ServerPath/bin/$LegacyCommitId"
ssh $TargetHost "mkdir -p '$serverDir'"
Write-Host "   ✓ Created: $serverDir" -ForegroundColor Gray

# 3. Download on Windows
Write-Host "3. Downloading server..." -ForegroundColor Green
$tempFile = "$env:TEMP\vscode-server-$LegacyCommitId.tar.gz"

if (Test-Path $tempFile) {
    Write-Host "   Using existing download" -ForegroundColor Yellow
} else {
    Write-Host "   Downloading... (this may take a few minutes)" -ForegroundColor Yellow
    Invoke-WebRequest -Uri $DownloadUrl -OutFile $tempFile -UseBasicParsing
    $size = (Get-Item $tempFile).Length / 1MB
    Write-Host "   ✓ Downloaded: $([math]::Round($size, 1)) MB" -ForegroundColor Green
}

# 4. Transfer to SC8
Write-Host "4. Transferring to SC8..." -ForegroundColor Green
scp $tempFile "${TargetHost}:/tmp/vscode-server.tar.gz"
Write-Host "   ✓ Transfer complete" -ForegroundColor Gray

# 5. Extract on SC8
Write-Host "5. Installing on SC8..." -ForegroundColor Green
ssh $TargetHost "cd '$serverDir' && tar -xzf /tmp/vscode-server.tar.gz && rm /tmp/vscode-server.tar.gz && chmod +x node && echo '$LegacyCommitId' > .version"
Write-Host "   ✓ Extraction complete" -ForegroundColor Gray

# 6. Test installation
Write-Host "6. Testing installation..." -ForegroundColor Green
$testResult = ssh $TargetHost "cd '$serverDir' && ./node --version"
Write-Host "   Node version: $testResult" -ForegroundColor Gray

$scriptTest = ssh $TargetHost "cd '$serverDir' && test -f out/server-main.js && echo 'OK' || echo 'MISSING'"
Write-Host "   Server script: $scriptTest" -ForegroundColor Gray

# 7. Update VSCode settings
Write-Host "7. Updating VSCode settings..." -ForegroundColor Green
$settingsPath = "$env:APPDATA\Code\User\settings.json"
$settings = Get-Content $settingsPath | ConvertFrom-Json

if (-not $settings.'remote.SSH.serverInstallPath') {
    $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue @{} -Force
}

$settings.'remote.SSH.serverInstallPath'.$TargetHost = $serverDir
$settings.'remote.SSH.localServerDownload' = "off"
$settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8

Write-Host "   ✓ Settings updated" -ForegroundColor Gray
Write-Host "   ✓ Server path: $serverDir" -ForegroundColor Gray
Write-Host "   ✓ Download disabled" -ForegroundColor Gray

# Cleanup
Remove-Item $tempFile -Force -ErrorAction SilentlyContinue

Write-Host ""
Write-Host "=== Installation Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Kill VS Code servers: Ctrl+Shift+P → Remote-SSH: Kill VS Code Server on Host" -ForegroundColor Yellow
Write-Host "2. Connect to SC8 - should now work!" -ForegroundColor Yellow
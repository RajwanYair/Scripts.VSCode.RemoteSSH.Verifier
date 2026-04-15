#!/usr/bin/env pwsh
# Fix SC8 VSCode Settings - Correct InvalidCustomServerPath Issue
# The issue is that VSCode expects a full path, not just the commit ID

Write-Host "=== Fixing SC8 VSCode Server Path Issue ===" -ForegroundColor Cyan
Write-Host ""

# Backup current settings
$settingsPath = "$env:APPDATA\Code\User\settings.json"
$backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"

if (Test-Path $settingsPath) {
    Copy-Item $settingsPath $backupPath
    Write-Host "v Settings backup created: $backupPath" -ForegroundColor Green
} else {
    Write-Host "x VS Code settings.json not found at: $settingsPath" -ForegroundColor Red
    exit 1
}

# Load and fix settings
try {
    $settings = Get-Content $settingsPath | ConvertFrom-Json
    
    Write-Host ""
    Write-Host "Current SC8 configuration:" -ForegroundColor Yellow
    Write-Host "  Server Install Path: $($settings.'remote.SSH.serverInstallPath'.'SC8')" -ForegroundColor Gray
    Write-Host "  Remote Platform: $($settings.'remote.SSH.remotePlatform'.'SC8')" -ForegroundColor Gray
    
    # Fix the server install path - use full path instead of just commit ID
    if ($settings.'remote.SSH.serverInstallPath'.'SC8' -eq "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2") {
        Write-Host ""
        Write-Host "Fixing server install path..." -ForegroundColor Yellow
        $settings.'remote.SSH.serverInstallPath'.'SC8' = "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
        
        # Save updated settings
        $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
        
        Write-Host "v Fixed SC8 server install path" -ForegroundColor Green
        Write-Host "  Updated to: ~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2" -ForegroundColor Gray
    } else {
        Write-Host ""
        Write-Host "v Server install path already looks correct" -ForegroundColor Green
    }
    
    Write-Host ""
    Write-Host "=== Fix Complete ===" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Kill VS Code Server on SC8:" -ForegroundColor Yellow
    Write-Host "   Ctrl+Shift+P -> 'Remote-SSH: Kill VS Code Server on Host...' -> Select SC8" -ForegroundColor Gray
    Write-Host "2. Try connecting to SC8 again" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "The error 'InvalidCustomServerPath' should now be resolved." -ForegroundColor Green
    
} catch {
    Write-Host "x Error fixing settings: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "You can restore from backup: $backupPath" -ForegroundColor Yellow
    exit 1
}
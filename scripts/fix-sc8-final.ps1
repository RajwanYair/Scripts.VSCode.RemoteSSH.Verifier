#!/usr/bin/env pwsh
# Fix SC8 VSCode Settings - Final Correct Fix
# Based on analysis: VSCode expects just the commit ID for serverInstallPath

Write-Host "=== Final Fix for SC8 VSCode Server Path ===" -ForegroundColor Cyan
Write-Host ""

# Backup current settings
$settingsPath = "$env:APPDATA\Code\User\settings.json"
$backupPath = "$settingsPath.backup_final_$(Get-Date -Format 'yyyyMMdd_HHmmss')"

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
    Write-Host "Problem Analysis:" -ForegroundColor Yellow
    Write-Host "  Current setting: $($settings.'remote.SSH.serverInstallPath'.'SC8')" -ForegroundColor Gray
    Write-Host "  VSCode wants to use: 7d842fb85a0275a4a8e4d7e040d2625abbf7f084 (current)" -ForegroundColor Gray
    Write-Host "  But current version fails on SC8 (GLIBC 2.22)" -ForegroundColor Gray
    Write-Host "  Legacy version works: 0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2" -ForegroundColor Gray
    
    Write-Host ""
    Write-Host "Solution: Set serverInstallPath to just the legacy commit ID" -ForegroundColor Yellow
    
    # Set the correct format - just the commit ID (based on archive scripts)
    $settings.'remote.SSH.serverInstallPath'.'SC8' = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
    
    # Save updated settings
    $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
    
    Write-Host "v Fixed SC8 server install path" -ForegroundColor Green
    Write-Host "  Set to: 0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2 (just commit ID)" -ForegroundColor Gray
    
    Write-Host ""
    Write-Host "=== Fix Complete ===" -ForegroundColor Green
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Cyan
    Write-Host "1. Kill VS Code Server on SC8:" -ForegroundColor Yellow
    Write-Host "   Ctrl+Shift+P -> 'Remote-SSH: Kill VS Code Server on Host...' -> Select SC8" -ForegroundColor Gray
    Write-Host "2. Try connecting to SC8 again" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "This tells VSCode to use the legacy commit ID instead of the current one." -ForegroundColor Green
    
} catch {
    Write-Host "x Error fixing settings: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "You can restore from backup: $backupPath" -ForegroundColor Yellow
    exit 1
}
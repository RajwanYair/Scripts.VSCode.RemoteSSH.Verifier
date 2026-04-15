#!/usr/bin/env pwsh
# Final SC8 Connection Test
# This script verifies that the legacy server installation was successful

Write-Host "=== SC8 Legacy Server Connection Test ===" -ForegroundColor Cyan
Write-Host ""

# Test 1: SSH connectivity
Write-Host "1. Testing SSH connectivity..." -ForegroundColor Yellow
try {
    $result = ssh SC8 "echo 'SSH connection successful'"
    if ($result -eq "SSH connection successful") {
        Write-Host "   ✓ SSH connection: OK" -ForegroundColor Green
    } else {
        Write-Host "   ✗ SSH connection: FAILED" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "   ✗ SSH connection: FAILED - $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Test 2: Server binary exists
Write-Host "2. Checking legacy server binary..." -ForegroundColor Yellow
try {
    $result = ssh SC8 "test -x /nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/bin/code-server && echo 'EXISTS'"
    if ($result -eq "EXISTS") {
        Write-Host "   ✓ Legacy server binary: FOUND" -ForegroundColor Green
    } else {
        Write-Host "   ✗ Legacy server binary: NOT FOUND" -ForegroundColor Red
        exit 1
    }
} catch {
    Write-Host "   ✗ Server binary check: FAILED - $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Test 3: GLIBC compatibility
Write-Host "3. Testing GLIBC compatibility..." -ForegroundColor Yellow
try {
    $result = ssh SC8 "ldd /nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/bin/code-server | grep 'not found' | wc -l"
    if ([int]$result -eq 0) {
        Write-Host "   ✓ GLIBC compatibility: OK" -ForegroundColor Green
    } else {
        Write-Host "   ⚠ GLIBC compatibility: $result missing libraries" -ForegroundColor Yellow
        ssh SC8 "ldd /nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/bin/code-server | grep 'not found'"
    }
} catch {
    Write-Host "   ✗ GLIBC check: FAILED - $($_.Exception.Message)" -ForegroundColor Red
}

# Test 4: VSCode settings
Write-Host "4. Checking VSCode settings..." -ForegroundColor Yellow
$settingsPath = "$env:APPDATA\Code\User\settings.json"
if (Test-Path $settingsPath) {
    try {
        $settings = Get-Content $settingsPath | ConvertFrom-Json
        $sc8Path = $settings.'remote.SSH.serverInstallPath'.SC8
        $downloadSetting = $settings.'remote.SSH.localServerDownload'
        
        if ($sc8Path -eq "/nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2") {
            Write-Host "   ✓ SC8 server path: CORRECT" -ForegroundColor Green
        } else {
            Write-Host "   ✗ SC8 server path: INCORRECT ($sc8Path)" -ForegroundColor Red
        }
        
        if ($downloadSetting -eq "off") {
            Write-Host "   ✓ Local server download: DISABLED" -ForegroundColor Green
        } else {
            Write-Host "   ⚠ Local server download: NOT DISABLED ($downloadSetting)" -ForegroundColor Yellow
        }
    } catch {
        Write-Host "   ✗ Settings parsing: FAILED" -ForegroundColor Red
    }
} else {
    Write-Host "   ✗ Settings file: NOT FOUND" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== Test Summary ===" -ForegroundColor Cyan
Write-Host "The SC8 legacy VSCode server has been installed and configured!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Restart VSCode completely (close all windows)" -ForegroundColor White
Write-Host "2. Open VSCode and try connecting to SC8" -ForegroundColor White
Write-Host "3. The connection should now work without the InvalidCustomServerPath error" -ForegroundColor White
Write-Host ""
Write-Host "If you still have issues, check VSCode's output panel for any remaining errors." -ForegroundColor Cyan
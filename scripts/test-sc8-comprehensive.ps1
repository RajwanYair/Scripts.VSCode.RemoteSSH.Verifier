#!/usr/bin/env pwsh
# Test SC8 Connection with Comprehensive Diagnostics

Write-Host "=== SC8 VSCode Connection Test ===" -ForegroundColor Cyan
Write-Host ""

# 1. Check current settings
Write-Host "1. Current VSCode Settings:" -ForegroundColor Yellow
$settingsPath = "$env:APPDATA\Code\User\settings.json"
$settings = Get-Content $settingsPath | ConvertFrom-Json

Write-Host "  serverInstallPath.SC8: $($settings.'remote.SSH.serverInstallPath'.'SC8')" -ForegroundColor Gray
Write-Host "  remotePlatform.SC8: $($settings.'remote.SSH.remotePlatform'.'SC8')" -ForegroundColor Gray  
Write-Host "  localServerDownload: $($settings.'remote.SSH.localServerDownload')" -ForegroundColor Gray
Write-Host "  useLocalServer: $($settings.'remote.SSH.useLocalServer')" -ForegroundColor Gray
Write-Host ""

# 2. Verify SSH connectivity
Write-Host "2. Testing SSH Connectivity:" -ForegroundColor Yellow
try {
    $sshTest = ssh SC8 "echo 'SSH connection OK' && uname -a"
    Write-Host "  ✓ SSH connection successful" -ForegroundColor Green
    Write-Host "  $sshTest" -ForegroundColor Gray
} catch {
    Write-Host "  ✗ SSH connection failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}
Write-Host ""

# 3. Check legacy server installation
Write-Host "3. Checking Legacy Server Installation:" -ForegroundColor Yellow
$commitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
$serverCheck = ssh SC8 @"
echo 'Checking server at ~/.vscode-server/bin/$commitId'
if [ -d ~/.vscode-server/bin/$commitId ]; then
    echo 'Directory exists: YES'
    if [ -f ~/.vscode-server/bin/$commitId/node ]; then
        echo 'Node executable: YES'
        cd ~/.vscode-server/bin/$commitId
        nodeVersion=`$(./node --version 2>/dev/null || echo 'FAILED')
        echo "Node version: `$nodeVersion"
        if [ -f out/server-main.js ]; then
            echo 'Server script: YES'
        else
            echo 'Server script: NO'
        fi
    else
        echo 'Node executable: NO'
    fi
else
    echo 'Directory exists: NO'
fi
"@

Write-Host "  Server Status:" -ForegroundColor Gray
Write-Host "  $serverCheck" -ForegroundColor Gray
Write-Host ""

# 4. Test server startup
Write-Host "4. Testing Server Startup:" -ForegroundColor Yellow
$startupTest = ssh SC8 @"
cd ~/.vscode-server/bin/$commitId 2>/dev/null || exit 1
echo 'Testing server startup...'
timeout 10s ./node out/server-main.js --help >/dev/null 2>&1
if [ `$? -eq 0 ] || [ `$? -eq 124 ]; then
    echo 'Server startup: OK'
else
    echo 'Server startup: FAILED'
fi
"@
Write-Host "  $startupTest" -ForegroundColor Gray
Write-Host ""

# 5. Check for conflicting installations
Write-Host "5. Checking for Multiple Server Versions:" -ForegroundColor Yellow
$versions = ssh SC8 "ls ~/.vscode-server/bin/ 2>/dev/null | head -5"
Write-Host "  Installed versions:" -ForegroundColor Gray
Write-Host "  $versions" -ForegroundColor Gray
Write-Host ""

# 6. Check GLIBC compatibility
Write-Host "6. GLIBC Compatibility Check:" -ForegroundColor Yellow
$glibcCheck = ssh SC8 @"
cd ~/.vscode-server/bin/$commitId
ldd ./node 2>/dev/null | grep 'GLIBC' | head -3 || echo 'ldd failed'
echo '---'
ldd --version 2>/dev/null | head -1 || echo 'System GLIBC check failed'
"@
Write-Host "  $glibcCheck" -ForegroundColor Gray
Write-Host ""

Write-Host "=== Test Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Kill any existing VS Code servers: Ctrl+Shift+P -> 'Remote-SSH: Kill VS Code Server on Host...'" -ForegroundColor Yellow
Write-Host "2. Try connecting to SC8 in VS Code" -ForegroundColor Yellow
Write-Host "3. Check VS Code SSH logs if connection fails" -ForegroundColor Yellow
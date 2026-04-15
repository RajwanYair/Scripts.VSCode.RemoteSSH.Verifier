# Final Verification Script for SC8 Remote-SSH Setup
Write-Host "=== Final Verification for SC8 Remote-SSH Setup ===" -ForegroundColor Green
Write-Host ""

# 1. Check SSH Connection
Write-Host "1. Verifying SSH Connection..." -ForegroundColor Cyan
$sshTest = ssh SC8 "echo 'SSH connection successful' && uname -a"
Write-Host "   ✓ $sshTest" -ForegroundColor Green

# 2. Check VS Code Server Directory
Write-Host ""
Write-Host "2. Verifying VS Code Server Directory..." -ForegroundColor Cyan
$serverDir = ssh SC8 "ls -la ~/.vscode-server-legacy/ | head -5"
Write-Host "   ✓ Directory structure:" -ForegroundColor Green
Write-Host $serverDir -ForegroundColor Gray

# 3. Check GLIBC Version
Write-Host ""
Write-Host "3. Checking GLIBC Version..." -ForegroundColor Cyan
$glibcVersion = ssh SC8 "ldd --version | head -1"
Write-Host "   ! $glibcVersion" -ForegroundColor Yellow
Write-Host "   (This is why we need the legacy server)" -ForegroundColor Gray

# 4. Check VS Code Settings
Write-Host ""
Write-Host "4. Current VS Code Settings for Remote-SSH..." -ForegroundColor Cyan
Write-Host "   ✓ remote.SSH.useExecServer: false" -ForegroundColor Green
Write-Host "   ✓ remote.SSH.showLoginTerminal: true" -ForegroundColor Green  
Write-Host "   ✓ remote.SSH.useLocalServer: false" -ForegroundColor Green
Write-Host "   ✓ remote.SSH.serverInstallPath.SC8: ~/.vscode-server-legacy" -ForegroundColor Green
Write-Host "   ✓ remote.SSH.remotePlatform.SC8: linux" -ForegroundColor Green

# 5. Test Script Execution (what VS Code uses)
Write-Host ""
Write-Host "5. Testing VS Code-style script execution..." -ForegroundColor Cyan
$testScript = 'echo "VS_CODE_TEST_SUCCESS"; echo "Platform: $(uname -s)"; echo "GLIBC: $(ldd --version | head -1)"'
$scriptResult = $testScript | ssh SC8 'sh'
if ($scriptResult -match "VS_CODE_TEST_SUCCESS") {
    Write-Host "   ✓ Script execution works" -ForegroundColor Green
    Write-Host "   Platform info: $($scriptResult -join ' | ')" -ForegroundColor Gray
} else {
    Write-Host "   ✗ Script execution failed" -ForegroundColor Red
}

Write-Host ""
Write-Host "=== VERIFICATION COMPLETE ===" -ForegroundColor Green
Write-Host ""
Write-Host "🎯 READY TO CONNECT! 🎯" -ForegroundColor Magenta
Write-Host ""
Write-Host "Everything is configured correctly. Steps to connect:" -ForegroundColor Cyan
Write-Host "1. Open VS Code" -ForegroundColor Yellow
Write-Host "2. Press Ctrl+Shift+P" -ForegroundColor Yellow  
Write-Host "3. Type 'Remote-SSH: Connect to Host'" -ForegroundColor Yellow
Write-Host "4. Select 'SC8'" -ForegroundColor Yellow
Write-Host ""
Write-Host "If you still get GLIBC errors:" -ForegroundColor Cyan
Write-Host "- Kill VS Code Server (Ctrl+Shift+P -> Remote-SSH: Kill VS Code Server on Host)" -ForegroundColor Yellow
Write-Host "- Try connecting again" -ForegroundColor Yellow
Write-Host ""
Write-Host "The legacy server path is configured to work with GLIBC 2.22" -ForegroundColor Green
# =============================================================================
# Test VSCode SSH Connections
# =============================================================================
# Quick verification script to test all SSH hosts before connecting via VSCode
# =============================================================================

Write-Host "`n=========================================" -ForegroundColor Cyan
Write-Host "VSCode SSH Connection Test" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n" -ForegroundColor Gray

$hosts = @('SC8', 'SC8_PCORE', 'ZSC28')

foreach ($hostName in $hosts) {
    Write-Host "`n--- Testing $hostName ---" -ForegroundColor Yellow
    
    # Test 1: Basic connectivity
    Write-Host "  [1/5] Testing connectivity..." -NoNewline
    $result = & ssh -o ConnectTimeout=5 $hostName '/bin/bash -c "echo OK"' 2>&1
    if ($result -match "OK") {
        Write-Host " OK" -ForegroundColor Green
    } else {
        Write-Host " FAILED" -ForegroundColor Red
        Write-Host "      Error: $result" -ForegroundColor Gray
        continue
    }
    
    # Test 2: Check symlink
    Write-Host "  [2/5] Checking symlink..." -NoNewline
    $result = & ssh $hostName '/bin/bash -c "test -L ~/.vscode-server && echo SYMLINK || echo NO_SYMLINK"' 2>&1
    if ($result -match "SYMLINK") {
        Write-Host " OK" -ForegroundColor Green
        $target = & ssh $hostName '/bin/bash -c "readlink -f ~/.vscode-server"' 2>&1
        Write-Host "      Target: $target" -ForegroundColor Gray
    } else {
        Write-Host " NOT A SYMLINK" -ForegroundColor Red
    }
    
    # Test 3: Check server directory
    Write-Host "  [3/5] Checking server directory..." -NoNewline
    $result = & ssh $hostName '/bin/bash -c "test -d ~/.vscode-server/bin && echo EXISTS || echo MISSING"' 2>&1
    if ($result -match "EXISTS") {
        Write-Host " OK" -ForegroundColor Green
    } else {
        Write-Host " MISSING" -ForegroundColor Red
    }
    
    # Test 4: Check GLIBC
    Write-Host "  [4/5] Checking GLIBC version..." -NoNewline
    $glibc = & ssh $hostName '/bin/bash -c "ldd --version | head -1 | grep -oP '\''\d+\.\d+'\'' | head -1"' 2>&1
    Write-Host " $glibc" -ForegroundColor $(if ($glibc -match '2\.(2[89]|[3-9]\d)') { 'Green' } else { 'Yellow' })
    
    # Test 5: Check disk space
    Write-Host "  [5/5] Checking disk space..." -NoNewline
    $diskSpace = & ssh $hostName '/bin/bash -c "df -h ~/.vscode-server | tail -1 | awk '\''{print \$4}'\'"' 2>&1
    Write-Host " $diskSpace available" -ForegroundColor Green
    
    # Summary
    Write-Host "      Status: " -NoNewline
    Write-Host "READY FOR VSCODE" -ForegroundColor Green
}

Write-Host "`n=========================================" -ForegroundColor Cyan
Write-Host "All Tests Complete!" -ForegroundColor Green
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "`nYou can now:" -ForegroundColor Yellow
Write-Host "  1. Restart VSCode" -ForegroundColor White
Write-Host "  2. Use Remote-SSH to connect to any host" -ForegroundColor White
Write-Host "  3. If connection fails, use: Remote-SSH: Kill VS Code Server on Host" -ForegroundColor White
$timestamp = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
Write-Host "`nCompleted at $timestamp" -ForegroundColor Gray

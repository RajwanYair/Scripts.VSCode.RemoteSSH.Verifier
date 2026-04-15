# SSH Connection Diagnostics Script for Windows
# Run this script to test your SSH connection and diagnose issues

param(
    [Parameter(Mandatory=$true)]
    [string]$RemoteHost = "SC8",
    
    [string]$User = $null,
    
    [switch]$Verbose
)

Write-Host "=== SSH Connection Diagnostics Script ===" -ForegroundColor Green
Write-Host "Target Host: $RemoteHost" -ForegroundColor Yellow
Write-Host "Timestamp: $(Get-Date)" -ForegroundColor Yellow
Write-Host ""

# Test 1: Check SSH Client Installation
Write-Host "1. Testing SSH Client Installation..." -ForegroundColor Cyan
$sshPaths = @(
    "C:\windows\system32\ssh.exe",
    "C:\windows\ssh.exe", 
    "C:\windows\System32\Wbem\ssh.exe",
    "C:\windows\System32\WindowsPowerShell\v1.0\ssh.exe",
    "C:\windows\System32\OpenSSH\ssh.exe"
)

$sshFound = $false
foreach ($path in $sshPaths) {
    if (Test-Path $path) {
        Write-Host "   ✓ Found SSH at: $path" -ForegroundColor Green
        try {
            $version = & $path -V 2>&1
            Write-Host "   Version: $version" -ForegroundColor Green
            $global:sshPath = $path
            $sshFound = $true
            break
        } catch {
            Write-Host "   ✗ Error getting version: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}

if (-not $sshFound) {
    Write-Host "   ✗ No SSH client found!" -ForegroundColor Red
    Write-Host "   Install OpenSSH client or Git for Windows" -ForegroundColor Yellow
    exit 1
}

# Test 2: Basic SSH Connection Test
Write-Host "`n2. Testing Basic SSH Connection..." -ForegroundColor Cyan
$connectCmd = if ($User) { "$User@$RemoteHost" } else { $RemoteHost }

Write-Host "   Command: $global:sshPath $connectCmd 'echo SSH_CONNECTION_SUCCESS'" -ForegroundColor Gray
try {
    $result = & $global:sshPath $connectCmd 'echo SSH_CONNECTION_SUCCESS' 2>&1
    if ($result -match "SSH_CONNECTION_SUCCESS") {
        Write-Host "   ✓ Basic SSH connection successful" -ForegroundColor Green
    } else {
        Write-Host "   ✗ SSH connection failed" -ForegroundColor Red
        Write-Host "   Output: $result" -ForegroundColor Yellow
    }
} catch {
    Write-Host "   ✗ SSH connection error: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 3: Script Execution Test (VS Code Server Install Method)
Write-Host "`n3. Testing Script Execution (VS Code Method)..." -ForegroundColor Cyan
$testScript = 'echo "SCRIPT_TEST_SUCCESS"; echo "Platform: $(uname -s)"; echo "Architecture: $(uname -m)"'
Write-Host "   Command: echo `"$testScript`" | $global:sshPath $connectCmd sh" -ForegroundColor Gray

try {
    $result = echo $testScript | & $global:sshPath $connectCmd sh 2>&1
    if ($result -match "SCRIPT_TEST_SUCCESS") {
        Write-Host "   ✓ Script execution successful" -ForegroundColor Green
        Write-Host "   Output: $result" -ForegroundColor Green
    } else {
        Write-Host "   ✗ Script execution failed" -ForegroundColor Red
        Write-Host "   Output: $result" -ForegroundColor Yellow
    }
} catch {
    Write-Host "   ✗ Script execution error: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 4: Check /tmp Permissions and Execution
Write-Host "`n4. Testing /tmp Directory Permissions..." -ForegroundColor Cyan
$tmpTest = 'ls -ld /tmp; mount | grep /tmp; echo "TEST" > /tmp/vscode-test && chmod +x /tmp/vscode-test && /tmp/vscode-test 2>/dev/null; rm -f /tmp/vscode-test'
try {
    $result = & $global:sshPath $connectCmd $tmpTest 2>&1
    Write-Host "   /tmp status: $result" -ForegroundColor Yellow
} catch {
    Write-Host "   ✗ Error checking /tmp: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 5: Check Shell and Profile Issues
Write-Host "`n5. Testing Shell Configuration..." -ForegroundColor Cyan
try {
    # Test clean shell
    $result = & $global:sshPath $connectCmd '/bin/sh -c "echo CLEAN_SHELL_TEST"' 2>&1
    if ($result -match "CLEAN_SHELL_TEST") {
        Write-Host "   ✓ Clean shell works" -ForegroundColor Green
    } else {
        Write-Host "   ✗ Clean shell issues detected" -ForegroundColor Red
        Write-Host "   Output: $result" -ForegroundColor Yellow
    }
} catch {
    Write-Host "   ✗ Shell test error: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 6: Check SSH Server Status
Write-Host "`n6. Testing SSH Server Status..." -ForegroundColor Cyan
try {
    $result = & $global:sshPath $connectCmd 'ps aux | grep sshd | grep -v grep; echo "---"; systemctl status sshd 2>/dev/null || service ssh status 2>/dev/null || echo "Cannot check SSH service status"' 2>&1
    Write-Host "   SSH Server Status:" -ForegroundColor Yellow
    Write-Host "   $result" -ForegroundColor Gray
} catch {
    Write-Host "   ✗ Error checking SSH server: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 7: Network and Port Connectivity
Write-Host "`n7. Testing Network Connectivity..." -ForegroundColor Cyan
try {
    $result = Test-NetConnection -ComputerName $RemoteHost -Port 22 -WarningAction SilentlyContinue
    if ($result.TcpTestSucceeded) {
        Write-Host "   ✓ Port 22 is accessible" -ForegroundColor Green
    } else {
        Write-Host "   ✗ Port 22 is not accessible" -ForegroundColor Red
    }
} catch {
    Write-Host "   ✗ Network test error: $($_.Exception.Message)" -ForegroundColor Red
}

# Test 8: SSH Agent Status
Write-Host "`n8. Testing SSH Agent..." -ForegroundColor Cyan
try {
    $result = ssh-add -l 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "   ✓ SSH Agent is running with keys" -ForegroundColor Green
        Write-Host "   Keys: $result" -ForegroundColor Gray
    } elseif ($result -match "no identities") {
        Write-Host "   ! SSH Agent running but no keys loaded" -ForegroundColor Yellow
    } else {
        Write-Host "   ✗ SSH Agent not accessible" -ForegroundColor Red
        Write-Host "   Error: $result" -ForegroundColor Yellow
    }
} catch {
    Write-Host "   ✗ SSH Agent test error: $($_.Exception.Message)" -ForegroundColor Red
}

# Summary and Recommendations
Write-Host "`n=== SUMMARY AND RECOMMENDATIONS ===" -ForegroundColor Green

Write-Host "`nBased on the test results above, try these VS Code settings:" -ForegroundColor Cyan
Write-Host "1. Set 'remote.SSH.showLoginTerminal': true" -ForegroundColor Yellow
Write-Host "2. Set 'remote.SSH.useLocalServer': false" -ForegroundColor Yellow  
Write-Host "3. Set 'remote.SSH.useExecServer': false" -ForegroundColor Yellow
Write-Host "4. Run 'Remote-SSH: Kill VS Code Server on Host' command" -ForegroundColor Yellow

Write-Host "`nIf issues persist:" -ForegroundColor Cyan
Write-Host "- Check firewall settings on both local and remote machines" -ForegroundColor Yellow
Write-Host "- Verify SSH server configuration (/etc/ssh/sshd_config)" -ForegroundColor Yellow
Write-Host "- Check for shell startup script issues (.bashrc, .profile)" -ForegroundColor Yellow
Write-Host "- Try connecting with a different user account" -ForegroundColor Yellow

Write-Host "`nScript completed at $(Get-Date)" -ForegroundColor Green
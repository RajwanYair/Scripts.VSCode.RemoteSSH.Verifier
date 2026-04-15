# SSH Diagnostics Script - Comprehensive Version for Windows
param(
    [string]$RemoteHost = $null,
    [string]$User = $null,
    [switch]$TestAll = $false,
    [switch]$Verbose = $false
)

$ErrorActionPreference = "Continue"
$global:sshPath = $null
$global:sshConfigHosts = @()

# Helper functions
function Write-TestResult {
    param(
        [string]$TestName,
        [bool]$Success,
        [string]$Message = "",
        [string]$Details = ""
    )
    
    $symbol = if ($Success) { "[OK]" } else { "[FAIL]" }
    $color = if ($Success) { "Green" } else { "Red" }
    
    Write-Host "   $symbol $TestName" -ForegroundColor $color
    if ($Message) {
        Write-Host "     $Message" -ForegroundColor Gray
    }
    if ($Details -and ($Verbose -or -not $Success)) {
        Write-Host "     Details: $Details" -ForegroundColor Yellow
    }
}

function Get-SSHConfigHosts {
    $hosts = @()
    $configPaths = @(
        "$env:USERPROFILE\.ssh\config",
        "$env:PROGRAMDATA\ssh\ssh_config"
    )
    
    foreach ($configPath in $configPaths) {
        if (Test-Path $configPath) {
            Write-Host "Reading SSH config: $configPath" -ForegroundColor Gray
            $content = Get-Content $configPath
            foreach ($line in $content) {
                if ($line -match '^Host\s+(.+)$') {
                    $hostPattern = $Matches[1].Trim()
                    # Skip wildcards and special patterns
                    if ($hostPattern -notmatch '[*?]' -and $hostPattern -ne 'localhost') {
                        $hosts += $hostPattern
                    }
                }
            }
        }
    }
    
    return $hosts | Sort-Object -Unique
}

Write-Host "=== SSH Connection Diagnostics - Comprehensive Version ===" -ForegroundColor Green
Write-Host "Timestamp: $(Get-Date)" -ForegroundColor Yellow

# Find SSH client
Write-Host "`n1. Locating SSH Client..." -ForegroundColor Cyan
$sshPaths = @(
    "C:\windows\System32\OpenSSH\ssh.exe",
    "C:\Program Files\Git\usr\bin\ssh.exe",
    "C:\Program Files (x86)\Git\usr\bin\ssh.exe",
    "$env:PROGRAMFILES\Git\usr\bin\ssh.exe",
    "${env:PROGRAMFILES(X86)}\Git\usr\bin\ssh.exe"
)

foreach ($path in $sshPaths) {
    if (Test-Path $path) {
        try {
            $version = & $path -V 2>&1
            if ($version -match "OpenSSH") {
                Write-TestResult "SSH Client Found" $true "Path: $path" "Version: $version"
                $global:sshPath = $path
                break
            }
        } catch {
            # Continue searching
        }
    }
}

if (-not $global:sshPath) {
    Write-TestResult "SSH Client Search" $false "No SSH client found"
    Write-Host "Install: Add-WindowsCapability -Online -Name OpenSSH.Client~~~~0.0.1.0" -ForegroundColor Yellow
    exit 1
}

# Get SSH configured hosts
Write-Host "`n2. Reading SSH Configuration..." -ForegroundColor Cyan
$global:sshConfigHosts = Get-SSHConfigHosts

if ($global:sshConfigHosts.Count -gt 0) {
    Write-TestResult "SSH Config Found" $true "Found $($global:sshConfigHosts.Count) configured hosts"
    if ($Verbose) {
        Write-Host "     Configured hosts: $($global:sshConfigHosts -join ', ')" -ForegroundColor Gray
    }
} else {
    Write-TestResult "SSH Config" $false "No hosts found in SSH config files"
}

# Determine which hosts to test
$hostsToTest = @()
if ($TestAll -and $global:sshConfigHosts.Count -gt 0) {
    $hostsToTest = $global:sshConfigHosts
    Write-Host "Testing all configured SSH hosts..." -ForegroundColor Yellow
} elseif ($RemoteHost) {
    $hostsToTest = @($RemoteHost)
    Write-Host "Testing specified host: $RemoteHost" -ForegroundColor Yellow
} elseif ($global:sshConfigHosts.Count -gt 0) {
    # Default to first configured host if none specified
    $hostsToTest = @($global:sshConfigHosts[0])
    Write-Host "No host specified, testing first configured host: $($hostsToTest[0])" -ForegroundColor Yellow
} else {
    Write-Host "No hosts to test. Use -RemoteHost parameter or configure SSH hosts in ~/.ssh/config" -ForegroundColor Red
    exit 1
}

function Test-SSHHost {
    param(
        [string]$HostName,
        [string]$UserName = $null
    )
    
    $connectTarget = if ($UserName) { "$UserName@$HostName" } else { $HostName }
    
    Write-Host "`n=== Testing Host: $HostName ===" -ForegroundColor Magenta
    
    # Test 1: Basic Connection
    Write-Host "Basic Connection Test..." -ForegroundColor Cyan
    try {
        $result = & $global:sshPath -o ConnectTimeout=10 -o BatchMode=yes $connectTarget 'echo "CONNECTION_TEST_SUCCESS"' 2>&1
        if ($result -match "CONNECTION_TEST_SUCCESS") {
            Write-TestResult "Basic SSH Connection" $true "Connection successful"
        } else {
            Write-TestResult "Basic SSH Connection" $false "Connection failed" "$result"
            return $false
        }
    } catch {
        Write-TestResult "Basic SSH Connection" $false "Connection error" $_.Exception.Message
        return $false
    }
    
    # Test 2: Network Connectivity
    Write-Host "Network Connectivity Test..." -ForegroundColor Cyan
    try {
        if (Get-Command Test-NetConnection -ErrorAction SilentlyContinue) {
            $tcpTest = Test-NetConnection -ComputerName $HostName -Port 22 -WarningAction SilentlyContinue -ErrorAction SilentlyContinue
            Write-TestResult "Port 22 Connectivity" $tcpTest.TcpTestSucceeded "Network reachable"
        } else {
            # Fallback for older PowerShell versions
            $tcpClient = New-Object System.Net.Sockets.TcpClient
            try {
                $asyncResult = $tcpClient.BeginConnect($HostName, 22, $null, $null)
                $success = $asyncResult.AsyncWaitHandle.WaitOne(5000, $false)
                if ($success) {
                    $tcpClient.EndConnect($asyncResult)
                    Write-TestResult "Port 22 Connectivity" $tcpClient.Connected "Network reachable"
                } else {
                    Write-TestResult "Port 22 Connectivity" $false "Connection timeout"
                }
            } catch {
                Write-TestResult "Port 22 Connectivity" $false "Cannot connect" $_.Exception.Message
            } finally {
                $tcpClient.Close()
            }
        }
    } catch {
        Write-TestResult "Network Test" $false "Test failed" $_.Exception.Message
    }
    
    # Test 3: Script Execution (VS Code method)
    Write-Host "Script Execution Test..." -ForegroundColor Cyan
    try {
        $testScript = 'echo "SCRIPT_SUCCESS"; uname -s 2>/dev/null || echo "Windows"; uname -m 2>/dev/null || echo "Unknown"'
        $result = $testScript | & $global:sshPath -o ConnectTimeout=10 $connectTarget 'sh' 2>&1
        if ($result -match "SCRIPT_SUCCESS") {
            Write-TestResult "Script Execution" $true "VS Code install method works"
            if ($Verbose) {
                Write-Host "     Platform info: $($result -join ' | ')" -ForegroundColor Gray
            }
        } else {
            Write-TestResult "Script Execution" $false "Script failed" "$result"
        }
    } catch {
        Write-TestResult "Script Execution" $false "Script error" $_.Exception.Message
    }
    
    # Test 4: Remote Environment
    Write-Host "Remote Environment Test..." -ForegroundColor Cyan
    try {
        $envTest = 'ls -ld /tmp 2>/dev/null || echo "No /tmp directory"; echo "---"; echo "test" > /tmp/vscode-test$$ 2>/dev/null && chmod +x /tmp/vscode-test$$ 2>/dev/null && echo "EXEC_OK" && rm -f /tmp/vscode-test$$ 2>/dev/null'
        $result = & $global:sshPath -o ConnectTimeout=10 $connectTarget $envTest 2>&1
        if ($result -match "EXEC_OK") {
            Write-TestResult "Remote Environment" $true "Environment ready for VS Code"
        } else {
            Write-TestResult "Remote Environment" $false "Environment issues detected" "$result"
        }
    } catch {
        Write-TestResult "Remote Environment" $false "Environment test failed" $_.Exception.Message
    }
    
    # Test 5: Shell Compatibility
    Write-Host "Shell Compatibility Test..." -ForegroundColor Cyan
    $shellTests = @(
        @{ Name = "Default Shell"; Command = 'echo "DEFAULT_SHELL_OK"' },
        @{ Name = "Clean sh Shell"; Command = '/bin/sh -c "echo CLEAN_SHELL_OK"' },
        @{ Name = "Bash Shell"; Command = 'bash -c "echo BASH_OK" 2>/dev/null || echo "BASH_NOT_AVAILABLE"' }
    )
    
    foreach ($test in $shellTests) {
        try {
            $result = & $global:sshPath -o ConnectTimeout=10 $connectTarget $test.Command 2>&1
            $success = ($result -ne $null) -and ($result -match "_OK")
            Write-TestResult $test.Name $success "" $(if (-not $success) { "$result" })
        } catch {
            Write-TestResult $test.Name $false "Test failed" $_.Exception.Message
        }
    }
    
    return $true
}

# Run tests for all specified hosts
$successCount = 0
$totalCount = $hostsToTest.Count

foreach ($targetHost in $hostsToTest) {
    if (Test-SSHHost -HostName $targetHost -UserName $User) {
        $successCount++
    }
}

Write-Host "`n=== FINAL RESULTS SUMMARY ===" -ForegroundColor Green
Write-Host "Successfully tested: $successCount/$totalCount hosts" -ForegroundColor $(if ($successCount -eq $totalCount) { "Green" } else { "Yellow" })

if ($successCount -eq 0) {
    Write-Host "`nAll tests failed. Recommended actions:" -ForegroundColor Red
    Write-Host "1. Check network connectivity to your SSH hosts" -ForegroundColor Yellow
    Write-Host "2. Verify SSH server is running on remote hosts" -ForegroundColor Yellow
    Write-Host "3. Check SSH authentication (keys and passwords)" -ForegroundColor Yellow
    Write-Host "4. Verify firewall settings" -ForegroundColor Yellow
} elseif ($successCount -lt $totalCount) {
    Write-Host "`nSome tests failed. Check individual host results above." -ForegroundColor Yellow
} else {
    Write-Host "`nAll SSH connections working! For VS Code Remote-SSH:" -ForegroundColor Green
}

Write-Host "`nVS Code Remote-SSH Settings (add to settings.json):" -ForegroundColor Cyan
$settingsJson = @'
{
    "remote.SSH.useExecServer": false,
    "remote.SSH.showLoginTerminal": true,
    "remote.SSH.useLocalServer": false
}
'@
Write-Host $settingsJson -ForegroundColor White

Write-Host "`nIf you are still getting Bad file descriptor errors:" -ForegroundColor Cyan
Write-Host "1. Kill existing VS Code servers: Remote-SSH: Kill VS Code Server on Host..." -ForegroundColor Yellow
Write-Host "2. Try connecting with showLoginTerminal enabled" -ForegroundColor Yellow
Write-Host "3. Check remote host shell startup scripts (.bashrc, .profile)" -ForegroundColor Yellow
Write-Host "4. Verify remote host has sufficient disk space in /tmp" -ForegroundColor Yellow

Write-Host "`nScript completed at $(Get-Date)" -ForegroundColor Green

# Usage examples
Write-Host "`nUsage Examples:" -ForegroundColor Cyan
Write-Host "Test specific host: .\ssh-fix-test.ps1 -RemoteHost SC8" -ForegroundColor Gray
Write-Host "Test all SSH config hosts: .\ssh-fix-test.ps1 -TestAll" -ForegroundColor Gray
Write-Host "Verbose output: .\ssh-fix-test.ps1 -RemoteHost SC8 -Verbose" -ForegroundColor Gray
Write-Host "With specific user: .\ssh-fix-test.ps1 -RemoteHost SC8 -User myuser" -ForegroundColor Gray
#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Comprehensive VSCode Remote SSH Verification Script
    
.DESCRIPTION
    Tests all major features of vscode-ssh-manager on all configured hosts
    including local WSL. Runs through:
    - SSH connectivity tests
    - Platform detection
    - VSCode server verification
    - Host listing
    - SSH key management
    
.EXAMPLE
    .\run-full-verification.ps1
#>

[CmdletBinding()]
param(
    [switch]$SkipWSL,
    [switch]$DetailedOutput
)

$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"

# Ensure Python is in PATH
$env:PATH = "C:\Program Files\Python314;C:\Program Files\Python314\Scripts;$env:PATH"

# Colors
function Write-Section {
    param([string]$Message)
    Write-Host "`n================================================" -ForegroundColor Cyan
    Write-Host $Message -ForegroundColor Cyan
    Write-Host "================================================`n" -ForegroundColor Cyan
}

function Write-Test {
    param([string]$Message)
    Write-Host "  [TEST] $Message" -ForegroundColor Yellow
}

function Write-Pass {
    param([string]$Message)
    Write-Host "  [PASS] $Message" -ForegroundColor Green
}

function Write-Fail {
    param([string]$Message)
    Write-Host "  [FAIL] $Message" -ForegroundColor Red
}

# Results tracking
$script:TestResults = @{
    Passed  = 0
    Failed  = 0
    Skipped = 0
    Tests   = @()
}

function Test-Command {
    param(
        [string]$Name,
        [scriptblock]$Command,
        [switch]$AllowFailure
    )
    
    Write-Test $Name
    try {
        $result = & $Command
        $exitCode = $LASTEXITCODE
        
        if ($exitCode -eq 0 -or $null -eq $exitCode) {
            Write-Pass $Name
            $script:TestResults.Passed++
            $script:TestResults.Tests += @{Name = $Name; Status = "PASS"; Output = $result }
            return $true
        }
        else {
            if ($AllowFailure) {
                Write-Host "  [WARN] $Name (allowed to fail)" -ForegroundColor Yellow
                $script:TestResults.Skipped++
            }
            else {
                Write-Fail $Name
                $script:TestResults.Failed++
            }
            $script:TestResults.Tests += @{Name = $Name; Status = "FAIL"; Output = $result; ExitCode = $exitCode }
            return $false
        }
    }
    catch {
        if ($AllowFailure) {
            Write-Host "  [WARN] $Name - Error: $_" -ForegroundColor Yellow
            $script:TestResults.Skipped++
        }
        else {
            Write-Fail "$Name - Error: $_"
            $script:TestResults.Failed++
        }
        $script:TestResults.Tests += @{Name = $Name; Status = "ERROR"; Error = $_.Exception.Message }
        return $false
    }
}

# Start
Write-Host "`n╔════════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  VSCode Remote SSH Manager - Full Verification Suite      ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════════════╝`n" -ForegroundColor Cyan

# Test 1: List all configured hosts
Write-Section "1. SSH Configuration - List Hosts"
Test-Command "List all SSH hosts" {
    python vscode-ssh-manager --cli list-hosts
}

# Get host list for subsequent tests
$sshHosts = @("SC8_PCORE", "SC8", "ZSC28")
if (-not $SkipWSL) {
    $sshHosts += "wsl"
}

Write-Host "`nConfigured hosts to test: $($sshHosts -join ', ')" -ForegroundColor Cyan

# Test 2: SSH Key Management
Write-Section "2. SSH Key Management"
Test-Command "List SSH keys" {
    python vscode-ssh-manager --cli list-keys
}

# Test 3: Test connectivity to each host
Write-Section "3. SSH Connectivity Tests"
foreach ($hostname in $sshHosts) {
    Test-Command "Test SSH connection to $hostname" {
        python vscode-ssh-manager --cli test $hostname
    } -AllowFailure:($hostname -eq "wsl")
}

# Test 4: Platform detection for each host
Write-Section "4. Platform Detection"
foreach ($hostname in $sshHosts) {
    Test-Command "Detect platform for $hostname" {
        python vscode-ssh-manager --cli detect $hostname
    } -AllowFailure:($hostname -eq "wsl")
}

# Test 5: Verify VSCode servers (if already installed)
Write-Section "5. VSCode Server Verification"
foreach ($hostname in $sshHosts) {
    Test-Command "Verify VSCode server on $hostname" {
        python vscode-ssh-manager --cli verify $hostname
    } -AllowFailure
}

# Test 6: Check symlinks (if configured)
Write-Section "6. Symlink Status Check"
foreach ($hostname in $sshHosts) {
    Test-Command "Check symlinks on $hostname" {
        python vscode-ssh-manager --cli check-symlinks $hostname
    } -AllowFailure
}

# Test 7: Verify all hosts at once
Write-Section "7. Batch Verification (All Hosts)"
Test-Command "Verify all hosts simultaneously" {
    python vscode-ssh-manager --cli verify-all 2>&1 | Out-String
} -AllowFailure

# Summary
Write-Section "Test Summary"
$total = $script:TestResults.Passed + $script:TestResults.Failed + $script:TestResults.Skipped

Write-Host "Total Tests:    $total" -ForegroundColor White
Write-Host "Passed:         $($script:TestResults.Passed)" -ForegroundColor Green
Write-Host "Failed:         $($script:TestResults.Failed)" -ForegroundColor Red
Write-Host "Skipped/Warned: $($script:TestResults.Skipped)" -ForegroundColor Yellow

if ($script:TestResults.Failed -gt 0) {
    Write-Host "`n❌ Some tests failed. Review output above for details." -ForegroundColor Red
    exit 1
}
else {
    Write-Host "`n✅ All critical tests passed!" -ForegroundColor Green
    exit 0
}

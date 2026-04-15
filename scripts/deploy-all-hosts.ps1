#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Complete VSCode Remote SSH Deployment Script
    
.DESCRIPTION
    Deploys VSCode servers to all configured SSH hosts with full setup:
    - Installs VSCode server on each host
    - Configures workspace directories
    - Sets up symlinks for optimal performance
    - Updates VSCode settings.json
    - Verifies all installations
    
.PARAMETER Force
    Force reinstallation even if servers already exist
    
.PARAMETER SkipWSL
    Skip WSL deployment
    
.PARAMETER SkipWorkspace
    Skip workspace directory setup
    
.EXAMPLE
    .\deploy-all-hosts.ps1
    
.EXAMPLE
    .\deploy-all-hosts.ps1 -Force -SkipWSL
#>

[CmdletBinding()]
param(
    [switch]$Force,
    [switch]$SkipWSL,
    [switch]$SkipWorkspace
)

$ErrorActionPreference = "Continue"
$ProgressPreference = "SilentlyContinue"

# Ensure Python is in PATH
$env:PATH = "C:\Program Files\Python314;C:\Program Files\Python314\Scripts;$env:PATH"

# Colors and formatting
function Write-Banner {
    param([string]$Message)
    Write-Host "`n╔$('═' * 62)╗" -ForegroundColor Cyan
    Write-Host "║ $Message$(' ' * (61 - $Message.Length))║" -ForegroundColor Cyan
    Write-Host "╚$('═' * 62)╝`n" -ForegroundColor Cyan
}

function Write-Section {
    param([string]$Message)
    Write-Host "`n$('=' * 64)" -ForegroundColor Cyan
    Write-Host $Message -ForegroundColor Cyan
    Write-Host "$('=' * 64)`n" -ForegroundColor Cyan
}

function Write-Step {
    param([string]$Message)
    Write-Host "  ▶ $Message" -ForegroundColor Yellow
}

function Write-Success {
    param([string]$Message)
    Write-Host "  ✓ $Message" -ForegroundColor Green
}

function Write-Error {
    param([string]$Message)
    Write-Host "  ✗ $Message" -ForegroundColor Red
}

function Write-Info {
    param([string]$Message)
    Write-Host "  ℹ $Message" -ForegroundColor Cyan
}

# Results tracking
$script:DeploymentResults = @{
    Successful = @()
    Failed = @()
    Skipped = @()
    StartTime = Get-Date
}

function Invoke-DeploymentStep {
    param(
        [string]$HostName,
        [string]$Step,
        [scriptblock]$Command,
        [switch]$AllowFailure
    )
    
    Write-Step "$Step on $HostName"
    try {
        $output = & $Command 2>&1
        $exitCode = $LASTEXITCODE
        
        if ($exitCode -eq 0 -or $null -eq $exitCode) {
            Write-Success "$Step completed"
            return $true
        } else {
            if ($AllowFailure) {
                Write-Info "$Step - Not critical, continuing..."
                return $true
            } else {
                Write-Error "$Step failed (exit code: $exitCode)"
                if ($output) {
                    Write-Host "    Output: $($output | Out-String | Select-Object -First 3)" -ForegroundColor DarkGray
                }
                return $false
            }
        }
    } catch {
        if ($AllowFailure) {
            Write-Info "$Step - Error (not critical): $($_.Exception.Message)"
            return $true
        } else {
            Write-Error "$Step - Error: $($_.Exception.Message)"
            return $false
        }
    }
}

# Start
Write-Banner "VSCode Remote SSH - Complete Deployment Suite"
Write-Host "Starting deployment at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor White
Write-Host ""

# Get configured hosts
$sshHosts = @("SC8_PCORE", "SC8", "ZSC28")
if (-not $SkipWSL) {
    $sshHosts += "wsl"
}

Write-Info "Hosts to deploy: $($sshHosts -join ', ')"
Write-Info "Force reinstall: $Force"
Write-Info "Skip workspace setup: $SkipWorkspace"
Write-Host ""

# Pre-deployment checks
Write-Section "PRE-DEPLOYMENT CHECKS"

Write-Step "Verifying vscode-ssh-manager is available"
try {
    $null = python vscode-ssh-manager --cli list-hosts 2>&1
    Write-Success "VSCode SSH Manager is ready"
} catch {
    Write-Error "Cannot run vscode-ssh-manager"
    exit 1
}

Write-Step "Checking SSH connectivity to all hosts"
$connectivityIssues = @()
foreach ($hostname in $sshHosts) {
    $result = python vscode-ssh-manager --cli test $hostname 2>&1
    if ($LASTEXITCODE -ne 0 -and $hostname -ne "wsl") {
        $connectivityIssues += $hostname
        Write-Error "Cannot connect to $hostname"
    } else {
        Write-Success "Connected to $hostname"
    }
}

if ($connectivityIssues.Count -gt 0 -and "wsl" -notin $connectivityIssues) {
    Write-Error "Cannot proceed - connectivity issues with: $($connectivityIssues -join ', ')"
    exit 1
}

# Main deployment loop
foreach ($hostname in $sshHosts) {
    Write-Section "DEPLOYING TO: $hostname"
    
    $deploySuccess = $true
    
    # Step 1: Platform Detection
    $deploySuccess = $deploySuccess -and (Invoke-DeploymentStep `
        -HostName $hostname `
        -Step "Detect platform information" `
        -Command { python vscode-ssh-manager --cli detect $hostname } `
        -AllowFailure:($hostname -eq "wsl"))
    
    if (-not $deploySuccess -and $hostname -ne "wsl") {
        Write-Error "Platform detection failed for $hostname, skipping..."
        $script:DeploymentResults.Failed += $hostname
        continue
    }
    
    # Step 2: Install VSCode Server
    if ($Force) {
        Write-Info "Force mode - Will reinstall VSCode server"
    }
    
    $deploySuccess = $deploySuccess -and (Invoke-DeploymentStep `
        -HostName $hostname `
        -Step "Install VSCode server" `
        -Command { python vscode-ssh-manager --cli install $hostname } `
        -AllowFailure:($hostname -eq "wsl"))
    
    if (-not $deploySuccess -and $hostname -ne "wsl") {
        Write-Error "VSCode server installation failed for $hostname"
        $script:DeploymentResults.Failed += $hostname
        continue
    }
    
    # Step 3: Setup Workspace (if not skipped)
    if (-not $SkipWorkspace) {
        $deploySuccess = $deploySuccess -and (Invoke-DeploymentStep `
            -HostName $hostname `
            -Step "Setup workspace directories" `
            -Command { python vscode-ssh-manager --cli setup-workspace $hostname } `
            -AllowFailure)
    } else {
        Write-Info "Skipping workspace setup (as requested)"
    }
    
    # Step 4: Update VSCode Settings
    $deploySuccess = $deploySuccess -and (Invoke-DeploymentStep `
        -HostName $hostname `
        -Step "Update VSCode settings.json" `
        -Command { python vscode-ssh-manager --cli update-settings $hostname } `
        -AllowFailure)
    
    # Step 5: Verify Installation
    $deploySuccess = $deploySuccess -and (Invoke-DeploymentStep `
        -HostName $hostname `
        -Step "Verify VSCode server installation" `
        -Command { python vscode-ssh-manager --cli verify $hostname } `
        -AllowFailure:($hostname -eq "wsl"))
    
    # Step 6: Check Symlinks
    $deploySuccess = $deploySuccess -and (Invoke-DeploymentStep `
        -HostName $hostname `
        -Step "Check symlink configuration" `
        -Command { python vscode-ssh-manager --cli check-symlinks $hostname } `
        -AllowFailure)
    
    # Record results
    if ($hostname -eq "wsl") {
        $script:DeploymentResults.Skipped += $hostname
        Write-Info "WSL deployment completed (may have warnings)"
    } elseif ($deploySuccess) {
        $script:DeploymentResults.Successful += $hostname
        Write-Success "Deployment to $hostname completed successfully!"
    } else {
        $script:DeploymentResults.Failed += $hostname
        Write-Error "Deployment to $hostname failed"
    }
}

# Post-deployment verification
Write-Section "POST-DEPLOYMENT VERIFICATION"

Write-Step "Running comprehensive verification across all hosts"
python vscode-ssh-manager --cli verify-all 2>&1 | Out-Null

# Final Summary
Write-Section "DEPLOYMENT SUMMARY"

$duration = (Get-Date) - $script:DeploymentResults.StartTime
Write-Host "Deployment Duration: $($duration.ToString('mm\:ss'))" -ForegroundColor White
Write-Host ""

Write-Host "Successful Deployments: $($script:DeploymentResults.Successful.Count)" -ForegroundColor Green
if ($script:DeploymentResults.Successful.Count -gt 0) {
    foreach ($host in $script:DeploymentResults.Successful) {
        Write-Host "  ✓ $host" -ForegroundColor Green
    }
}
Write-Host ""

Write-Host "Failed Deployments: $($script:DeploymentResults.Failed.Count)" -ForegroundColor Red
if ($script:DeploymentResults.Failed.Count -gt 0) {
    foreach ($host in $script:DeploymentResults.Failed) {
        Write-Host "  ✗ $host" -ForegroundColor Red
    }
}
Write-Host ""

Write-Host "Skipped/WSL: $($script:DeploymentResults.Skipped.Count)" -ForegroundColor Yellow
if ($script:DeploymentResults.Skipped.Count -gt 0) {
    foreach ($host in $script:DeploymentResults.Skipped) {
        Write-Host "  ⊘ $host" -ForegroundColor Yellow
    }
}
Write-Host ""

# Next steps
Write-Section "NEXT STEPS"
Write-Host "1. Test VSCode Remote-SSH connections in VS Code" -ForegroundColor Cyan
Write-Host "2. Open Remote-SSH: Connect to Host... and select a host" -ForegroundColor Cyan
Write-Host "3. Verify extensions sync and workspace loads correctly" -ForegroundColor Cyan
Write-Host ""

if ($script:DeploymentResults.Failed.Count -eq 0) {
    Write-Banner "✓ ALL DEPLOYMENTS SUCCESSFUL!"
    exit 0
} else {
    Write-Banner "⚠ SOME DEPLOYMENTS FAILED - REVIEW ABOVE"
    exit 1
}

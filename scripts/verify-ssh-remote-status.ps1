#!/usr/bin/env pwsh
<#
.SYNOPSIS
    Verify SSH Remote connection status and configuration

.DESCRIPTION
    Comprehensive verification of SSH connectivity, VSCode servers, 
    and VSCode Insiders settings for Remote-SSH connections.

.EXAMPLE
    .\verify-ssh-remote-status.ps1
    
.NOTES
    Author: VSCode SSH Manager
    Date: November 26, 2025
#>

Write-Host "`n╔═══════════════════════════════════════════════════════════╗" -ForegroundColor Green
Write-Host "║     SSH Remote Verification - Status Check               ║" -ForegroundColor Green
Write-Host "╚═══════════════════════════════════════════════════════════╝" -ForegroundColor Green

# 1. Test SSH Connectivity
Write-Host "`n1️⃣ Testing SSH Connectivity..." -ForegroundColor Yellow

$hosts = @('SC8_PCORE', 'SC8', 'ZSC28')
$connectivityResults = @{}

foreach ($h in $hosts) {
    try {
        $result = ssh -o ConnectTimeout=5 $h 'hostname' 2>&1
        if ($LASTEXITCODE -eq 0) {
            $connectivityResults[$h] = "✅ Connected ($result)"
            Write-Host "   ✅ $h - Connected" -ForegroundColor Green
        }
        else {
            $connectivityResults[$h] = "❌ Failed"
            Write-Host "   ❌ $h - Failed" -ForegroundColor Red
        }
    }
    catch {
        $connectivityResults[$h] = "❌ Error"
        Write-Host "   ❌ $h - Error" -ForegroundColor Red
    }
}

# 2. Check VSCode Servers
Write-Host "`n2️⃣ Checking VSCode Servers..." -ForegroundColor Yellow

$serverResults = @{}

foreach ($h in $hosts) {
    $result = ssh $h "bash -c 'if ls ~/.vscode-server* >/dev/null 2>&1; then ls -d ~/.vscode-server* 2>/dev/null; else echo NO_SERVERS; fi'" 2>$null
    
    if ($result -match "NO_SERVERS") {
        $serverResults[$h] = "⚠️  No servers installed"
        Write-Host "   ⚠️  $h - No servers" -ForegroundColor Yellow
    }
    else {
        $serverCount = ($result | Where-Object { $_ -match "vscode-server" } | Measure-Object).Count
        $serverResults[$h] = "✅ $serverCount servers found"
        Write-Host "   ✅ $h - $serverCount servers" -ForegroundColor Green
    }
}

# 3. Verify VSCode Insiders Settings
Write-Host "`n3️⃣ Verifying VSCode Insiders Settings..." -ForegroundColor Yellow

$settingsPath = "$env:APPDATA\Code - Insiders\User\settings.json"
$settingsOk = $false

if (Test-Path $settingsPath) {
    try {
        $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
        
        # Check critical settings
        $checks = @{
            'Platform Config'  = $null -ne $settings.'remote.SSH.remotePlatform'
            'useExecServer'    = $settings.'remote.SSH.useExecServer' -eq $false
            'useCurlAndWget'   = $settings.'remote.SSH.useCurlAndWgetConfigurationFiles' -eq $false
            'SC8 Legacy Path'  = $null -ne $settings.'remote.SSH.serverInstallPath'.SC8
            'SC8 Download URL' = $null -ne $settings.'remote.SSH.serverDownloadUrlTemplate'.SC8
        }
        
        $allGood = $true
        foreach ($check in $checks.Keys) {
            if ($checks[$check]) {
                Write-Host "   ✅ $check" -ForegroundColor Green
            }
            else {
                Write-Host "   ❌ $check" -ForegroundColor Red
                $allGood = $false
            }
        }
        
        $settingsOk = $allGood
        
    }
    catch {
        Write-Host "   ❌ Error reading settings" -ForegroundColor Red
    }
}
else {
    Write-Host "   ❌ Settings file not found" -ForegroundColor Red
}

# 4. Check SSH Config
Write-Host "`n4️⃣ Checking SSH Configuration..." -ForegroundColor Yellow

$sshConfig = "$env:USERPROFILE\.ssh\config"
$sshConfigOk = $false

if (Test-Path $sshConfig) {
    $content = Get-Content $sshConfig -Raw
    $hostMatches = [regex]::Matches($content, '(?m)^Host\s+(\S+)')
    $hostCount = ($hostMatches | Where-Object { $_.Groups[1].Value -ne '*' }).Count
    
    Write-Host "   ✅ SSH config found ($hostCount hosts)" -ForegroundColor Green
    $sshConfigOk = $true
}
else {
    Write-Host "   ❌ SSH config not found" -ForegroundColor Red
}

# 5. Summary
Write-Host "`n╔═══════════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║                    VERIFICATION SUMMARY                   ║" -ForegroundColor Cyan
Write-Host "╚═══════════════════════════════════════════════════════════╝" -ForegroundColor Cyan

$allTestsPassed = $true

# Connectivity Summary
Write-Host "`nSSH Connectivity:" -ForegroundColor Yellow
foreach ($h in $hosts) {
    Write-Host "  $h : $($connectivityResults[$h])"
    if ($connectivityResults[$h] -notmatch "✅") { $allTestsPassed = $false }
}

# Servers Summary
Write-Host "`nVSCode Servers:" -ForegroundColor Yellow
foreach ($h in $hosts) {
    Write-Host "  $h : $($serverResults[$h])"
}

# Settings Summary
Write-Host "`nVSCode Insiders Settings:" -ForegroundColor Yellow
if ($settingsOk) {
    Write-Host "  ✅ All settings configured correctly" -ForegroundColor Green
}
else {
    Write-Host "  ❌ Settings need attention" -ForegroundColor Red
    $allTestsPassed = $false
}

# SSH Config Summary
Write-Host "`nSSH Configuration:" -ForegroundColor Yellow
if ($sshConfigOk) {
    Write-Host "  ✅ SSH config verified" -ForegroundColor Green
}
else {
    Write-Host "  ❌ SSH config missing" -ForegroundColor Red
    $allTestsPassed = $false
}

# Final Status
Write-Host "`n" + ("═" * 61) -ForegroundColor Cyan
if ($allTestsPassed) {
    Write-Host "✨ STATUS: ALL SYSTEMS OPERATIONAL ✨" -ForegroundColor Green
    Write-Host "`nReady to connect via VSCode Insiders Remote-SSH" -ForegroundColor Cyan
    exit 0
}
else {
    Write-Host "⚠️  STATUS: ATTENTION REQUIRED ⚠️" -ForegroundColor Yellow
    Write-Host "`nSome checks failed. Review the output above." -ForegroundColor Yellow
    exit 1
}

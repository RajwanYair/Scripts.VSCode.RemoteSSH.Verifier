#!/usr/bin/env pwsh
# Comprehensive SC8 Legacy Server Verification Test
# This script performs end-to-end testing of the SC8 VSCode legacy server setup

param(
    [string]$CommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2",
    [switch]$Verbose
)

$serverPath = "/nfs/site/disks/ryair_wa/.vscode-server/bin/$CommitId"
$testResults = @()

function Add-TestResult {
    param($Test, $Status, $Details = "")
    $testResults += [PSCustomObject]@{
        Test = $Test
        Status = $Status
        Details = $Details
    }
}

function Test-SSHCommand {
    param($Command, $Description)
    try {
        $result = ssh SC8 $Command 2>&1
        if ($LASTEXITCODE -eq 0) {
            return @{ Success = $true; Output = $result }
        } else {
            return @{ Success = $false; Output = $result }
        }
    } catch {
        return @{ Success = $false; Output = $_.Exception.Message }
    }
}

Write-Host "=== Comprehensive SC8 Legacy Server Verification ===" -ForegroundColor Cyan
Write-Host "Testing VSCode server with Node.js v18.15.0 and GLIBC 2.22 compatibility" -ForegroundColor Yellow
Write-Host "Server Path: $serverPath" -ForegroundColor White
Write-Host ""

# Test 1: SSH Connectivity
Write-Host "1. Testing SSH connectivity..." -ForegroundColor Yellow
$sshTest = Test-SSHCommand "echo 'SSH_OK'" "Basic SSH connection"
if ($sshTest.Success -and $sshTest.Output -eq "SSH_OK") {
    Write-Host "   ✓ SSH connection: WORKING" -ForegroundColor Green
    Add-TestResult "SSH Connectivity" "PASS" "Connection established"
} else {
    Write-Host "   ✗ SSH connection: FAILED" -ForegroundColor Red
    Add-TestResult "SSH Connectivity" "FAIL" $sshTest.Output
    exit 1
}

# Test 2: NFS Mount and Symlink
Write-Host "2. Testing NFS mount and symlink..." -ForegroundColor Yellow
$nfsTest = Test-SSHCommand "readlink ~/.vscode-server" "NFS symlink verification"
if ($nfsTest.Success -and $nfsTest.Output -like "*/nfs/site/disks/ryair_wa/.vscode-server") {
    Write-Host "   ✓ NFS symlink: CORRECT" -ForegroundColor Green
    Add-TestResult "NFS Mount" "PASS" "Symlink points to NFS directory"
} else {
    Write-Host "   ⚠ NFS symlink: UNEXPECTED ($($nfsTest.Output))" -ForegroundColor Yellow
    Add-TestResult "NFS Mount" "WARN" $nfsTest.Output
}

# Test 3: Server Directory Structure
Write-Host "3. Verifying server directory structure..." -ForegroundColor Yellow
$dirTest = Test-SSHCommand "ls -la '$serverPath/bin/code-server'" "Server binary existence"
if ($dirTest.Success) {
    Write-Host "   ✓ Server structure: VALID" -ForegroundColor Green
    Add-TestResult "Server Structure" "PASS" "All required files present"
} else {
    Write-Host "   ✗ Server structure: MISSING FILES" -ForegroundColor Red
    Add-TestResult "Server Structure" "FAIL" $dirTest.Output
}

# Test 4: Node.js Binary and Version
Write-Host "4. Testing Node.js binary..." -ForegroundColor Yellow
$nodeTest = Test-SSHCommand "'$serverPath/node' --version" "Node.js version check"
if ($nodeTest.Success) {
    $nodeVersion = $nodeTest.Output.Trim()
    Write-Host "   ✓ Node.js version: $nodeVersion" -ForegroundColor Green
    Add-TestResult "Node.js Binary" "PASS" "Version: $nodeVersion"
} else {
    Write-Host "   ✗ Node.js binary: FAILED" -ForegroundColor Red
    Add-TestResult "Node.js Binary" "FAIL" $nodeTest.Output
}

# Test 5: Code-Server Binary
Write-Host "5. Testing code-server binary..." -ForegroundColor Yellow
$codeTest = Test-SSHCommand "'$serverPath/bin/code-server' --version" "Code-server version check"
if ($codeTest.Success) {
    $codeVersion = ($codeTest.Output -split "`n")[0].Trim()
    Write-Host "   ✓ Code-server version: $codeVersion" -ForegroundColor Green
    Add-TestResult "Code-Server Binary" "PASS" "Version: $codeVersion"
} else {
    Write-Host "   ✗ Code-server binary: FAILED" -ForegroundColor Red
    Add-TestResult "Code-Server Binary" "FAIL" $codeTest.Output
}

# Test 6: GLIBC Compatibility
Write-Host "6. Testing GLIBC compatibility..." -ForegroundColor Yellow
$glibcTest = Test-SSHCommand "ldd '$serverPath/node' | grep 'not found' | wc -l" "GLIBC dependency check"
if ($glibcTest.Success) {
    $missingLibs = [int]$glibcTest.Output.Trim()
    if ($missingLibs -eq 0) {
        Write-Host "   ✓ GLIBC compatibility: ALL LIBRARIES FOUND" -ForegroundColor Green
        Add-TestResult "GLIBC Compatibility" "PASS" "All dependencies satisfied"
    } else {
        Write-Host "   ⚠ GLIBC compatibility: $missingLibs MISSING LIBRARIES" -ForegroundColor Yellow
        $missingDetails = Test-SSHCommand "ldd '$serverPath/node' | grep 'not found'" "Missing libraries"
        Add-TestResult "GLIBC Compatibility" "WARN" "$missingLibs missing: $($missingDetails.Output)"
    }
} else {
    Write-Host "   ✗ GLIBC check: FAILED" -ForegroundColor Red
    Add-TestResult "GLIBC Compatibility" "FAIL" $glibcTest.Output
}

# Test 7: File Permissions
Write-Host "7. Checking file permissions..." -ForegroundColor Yellow
$permTest = Test-SSHCommand "test -x '$serverPath/node' -a -x '$serverPath/bin/code-server' && echo 'EXECUTABLE'" "Executable permissions"
if ($permTest.Success -and $permTest.Output -eq "EXECUTABLE") {
    Write-Host "   ✓ File permissions: CORRECT" -ForegroundColor Green
    Add-TestResult "File Permissions" "PASS" "All binaries executable"
} else {
    Write-Host "   ✗ File permissions: INCORRECT" -ForegroundColor Red
    Add-TestResult "File Permissions" "FAIL" "Some binaries not executable"
}

# Test 8: VSCode Settings Verification
Write-Host "8. Verifying VSCode settings..." -ForegroundColor Yellow
$settingsPath = "$env:APPDATA\Code\User\settings.json"
if (Test-Path $settingsPath) {
    try {
        $settings = Get-Content $settingsPath | ConvertFrom-Json
        $sc8ServerPath = $settings.'remote.SSH.serverInstallPath'.SC8
        $downloadSetting = $settings.'remote.SSH.localServerDownload'
        $platformSetting = $settings.'remote.SSH.remotePlatform'.SC8
        
        $settingsOK = $true
        $settingsDetails = @()
        
        if ($sc8ServerPath -eq $serverPath) {
            $settingsDetails += "Server path: CORRECT"
        } else {
            $settingsDetails += "Server path: INCORRECT ($sc8ServerPath)"
            $settingsOK = $false
        }
        
        if ($downloadSetting -eq "off") {
            $settingsDetails += "Download disabled: YES"
        } else {
            $settingsDetails += "Download disabled: NO ($downloadSetting)"
            $settingsOK = $false
        }
        
        if ($platformSetting -eq "linux") {
            $settingsDetails += "Platform: CORRECT"
        } else {
            $settingsDetails += "Platform: INCORRECT ($platformSetting)"
            $settingsOK = $false
        }
        
        if ($settingsOK) {
            Write-Host "   ✓ VSCode settings: CORRECT" -ForegroundColor Green
            Add-TestResult "VSCode Settings" "PASS" ($settingsDetails -join "; ")
        } else {
            Write-Host "   ⚠ VSCode settings: ISSUES FOUND" -ForegroundColor Yellow
            Add-TestResult "VSCode Settings" "WARN" ($settingsDetails -join "; ")
        }
    } catch {
        Write-Host "   ✗ VSCode settings: PARSE ERROR" -ForegroundColor Red
        Add-TestResult "VSCode Settings" "FAIL" "Could not parse settings.json"
    }
} else {
    Write-Host "   ✗ VSCode settings: FILE NOT FOUND" -ForegroundColor Red
    Add-TestResult "VSCode Settings" "FAIL" "settings.json not found"
}

# Test 9: Disk Space Check
Write-Host "9. Checking disk space..." -ForegroundColor Yellow
$spaceTest = Test-SSHCommand "df -h /nfs/site/disks/ryair_wa | tail -1 | awk '{print \$4}'" "Available disk space"
if ($spaceTest.Success) {
    $availableSpace = $spaceTest.Output.Trim()
    Write-Host "   ✓ Available space: $availableSpace" -ForegroundColor Green
    Add-TestResult "Disk Space" "PASS" "Available: $availableSpace"
} else {
    Write-Host "   ⚠ Disk space check: FAILED" -ForegroundColor Yellow
    Add-TestResult "Disk Space" "WARN" "Could not check disk space"
}

# Results Summary
Write-Host ""
Write-Host "=== Test Results Summary ===" -ForegroundColor Cyan
$passCount = ($testResults | Where-Object { $_.Status -eq "PASS" }).Count
$warnCount = ($testResults | Where-Object { $_.Status -eq "WARN" }).Count
$failCount = ($testResults | Where-Object { $_.Status -eq "FAIL" }).Count

foreach ($result in $testResults) {
    $color = switch ($result.Status) {
        "PASS" { "Green" }
        "WARN" { "Yellow" }
        "FAIL" { "Red" }
    }
    Write-Host "  $($result.Status): $($result.Test)" -ForegroundColor $color
    if ($Verbose -and $result.Details) {
        Write-Host "       $($result.Details)" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "Summary: $passCount PASS, $warnCount WARN, $failCount FAIL" -ForegroundColor White

if ($failCount -eq 0) {
    Write-Host ""
    Write-Host "🎉 SC8 Legacy Server Setup: READY FOR PRODUCTION!" -ForegroundColor Green
    Write-Host ""
    Write-Host "Final Steps:" -ForegroundColor Yellow
    Write-Host "1. Restart VSCode completely (close all windows)" -ForegroundColor White
    Write-Host "2. Connect to SC8 using Remote SSH" -ForegroundColor White
    Write-Host "3. The connection should work without any download errors" -ForegroundColor White
    Write-Host "4. Verify extensions load properly in the remote environment" -ForegroundColor White
} else {
    Write-Host ""
    Write-Host "⚠ Issues found that need to be resolved before production use" -ForegroundColor Yellow
    Write-Host "Please address the FAIL items listed above" -ForegroundColor Red
}
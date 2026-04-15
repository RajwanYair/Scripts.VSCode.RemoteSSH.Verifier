#!/usr/bin/env pwsh
# Download and Install Legacy VSCode Server for SC8
# Addresses GLIBC 2.22 compatibility issues

param(
    [string]$TargetHost = "SC8",
    [string]$ServerPath = "/nfs/site/disks/ryair_wa/.vscode-server",
    [switch]$Force
)

$ErrorActionPreference = 'Stop'

# Legacy server commit ID compatible with GLIBC 2.22
$LegacyCommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"  # VSCode 1.85.x
$DownloadUrl = "https://update.code.visualstudio.com/commit/$LegacyCommitId/server-linux-x64/stable"

Write-Host "=== VSCode Legacy Server Installer for SC8 ===" -ForegroundColor Cyan
Write-Host ""
Write-Host "Target Host: $TargetHost" -ForegroundColor Yellow
Write-Host "Install Path: $ServerPath" -ForegroundColor Yellow
Write-Host "Commit ID: $LegacyCommitId" -ForegroundColor Yellow
Write-Host ""

# Test SSH connectivity
Write-Host "1. Testing SSH connectivity..." -ForegroundColor Green
try {
    $sshTest = ssh $TargetHost "echo 'SSH OK' && uname -a"
    Write-Host "   ✓ SSH connection successful" -ForegroundColor Green
    Write-Host "   $sshTest" -ForegroundColor Gray
} catch {
    Write-Host "   ✗ SSH connection failed" -ForegroundColor Red
    exit 1
}

# Check GLIBC version
Write-Host ""
Write-Host "2. Checking GLIBC compatibility..." -ForegroundColor Green
$glibcVersion = ssh $TargetHost "ldd --version 2>/dev/null | head -1"
Write-Host "   GLIBC: $glibcVersion" -ForegroundColor Gray

# Create server directory structure
Write-Host ""
Write-Host "3. Creating server directory structure..." -ForegroundColor Green
$serverDir = "$ServerPath/bin/$LegacyCommitId"
ssh $TargetHost "mkdir -p '$serverDir'"
Write-Host "   ✓ Created: $serverDir" -ForegroundColor Gray

# Download server on Windows
Write-Host ""
Write-Host "4. Downloading legacy server on Windows..." -ForegroundColor Green
$tempDir = "$env:TEMP\vscode-server-$LegacyCommitId"
$downloadPath = "$tempDir\vscode-server.tar.gz"

if (Test-Path $tempDir) {
    if ($Force) {
        Remove-Item $tempDir -Recurse -Force
    } else {
        Write-Host "   Using existing download in $tempDir" -ForegroundColor Yellow
    }
}

if (!(Test-Path $tempDir)) {
    New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
    
    Write-Host "   Downloading from: $DownloadUrl" -ForegroundColor Gray
    Write-Host "   This may take a few minutes..." -ForegroundColor Yellow
    
    try {
        # Use Invoke-WebRequest with progress
        $ProgressPreference = 'SilentlyContinue'
        Invoke-WebRequest -Uri $DownloadUrl -OutFile $downloadPath -UseBasicParsing
        $ProgressPreference = 'Continue'
        
        $downloadSize = (Get-Item $downloadPath).Length / 1MB
        Write-Host "   ✓ Downloaded: $([math]::Round($downloadSize, 1)) MB" -ForegroundColor Green
    } catch {
        Write-Host "   ✗ Download failed: $($_.Exception.Message)" -ForegroundColor Red
        exit 1
    }
}

# Extract server on Windows
Write-Host ""
Write-Host "5. Extracting server..." -ForegroundColor Green
$extractPath = "$tempDir\extracted"

if (Test-Path $extractPath) {
    Remove-Item $extractPath -Recurse -Force
}

try {
    # Use tar if available, otherwise 7-zip or expand-archive
    if (Get-Command tar -ErrorAction SilentlyContinue) {
        tar -xzf $downloadPath -C $tempDir
        $extractedDir = Get-ChildItem $tempDir -Directory | Where-Object { $_.Name -ne "extracted" } | Select-Object -First 1
        if ($extractedDir) {
            Move-Item $extractedDir.FullName $extractPath
        }
    } else {
        # Fallback to PowerShell expansion (slower)
        Add-Type -AssemblyName System.IO.Compression.FileSystem
        [System.IO.Compression.ZipFile]::ExtractToDirectory($downloadPath, $extractPath)
    }
    
    Write-Host "   ✓ Extracted server files" -ForegroundColor Green
} catch {
    Write-Host "   ✗ Extraction failed: $($_.Exception.Message)" -ForegroundColor Red
    exit 1
}

# Transfer server to SC8
Write-Host ""
Write-Host "6. Transferring server to $TargetHost..." -ForegroundColor Green

# Create a tar file for transfer
$transferFile = "$tempDir\server-transfer.tar.gz"
Push-Location $extractPath
tar -czf $transferFile .
Pop-Location

# Upload to SC8
Write-Host "   Uploading server files..." -ForegroundColor Gray
scp $transferFile "${TargetHost}:/tmp/"

# Extract on SC8
Write-Host "   Extracting on remote host..." -ForegroundColor Gray
ssh $TargetHost @"
cd '$serverDir'
tar -xzf /tmp/server-transfer.tar.gz
rm -f /tmp/server-transfer.tar.gz
chmod +x node
echo '$LegacyCommitId' > .version
"@

# Test server installation
Write-Host ""
Write-Host "7. Testing server installation..." -ForegroundColor Green
$testResult = ssh $TargetHost @"
cd '$serverDir'
if [ -f node ]; then
    echo 'Node executable: YES'
    nodeVersion=`$(./node --version 2>/dev/null || echo 'FAILED')
    echo "Node version: `$nodeVersion"
    if [ -f out/server-main.js ]; then
        echo 'Server script: YES'
        echo 'Installation: SUCCESS'
    else
        echo 'Server script: NO'
        echo 'Installation: INCOMPLETE'
    fi
else
    echo 'Node executable: NO'
    echo 'Installation: FAILED'
fi
"@

Write-Host "   Test Results:" -ForegroundColor Gray
Write-Host "   $testResult" -ForegroundColor Gray

# Update VSCode settings
Write-Host ""
Write-Host "8. Updating VSCode settings..." -ForegroundColor Green

$settingsPath = "$env:APPDATA\Code\User\settings.json"
$backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"

# Backup settings
Copy-Item $settingsPath $backupPath
Write-Host "   ✓ Settings backup: $backupPath" -ForegroundColor Gray

# Update settings
$settings = Get-Content $settingsPath | ConvertFrom-Json

# Ensure properties exist
if (-not $settings.'remote.SSH.serverInstallPath') {
    $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue @{} -Force
}

# Set server path
$settings.'remote.SSH.serverInstallPath'.$TargetHost = $serverDir
$settings.'remote.SSH.localServerDownload' = "off"

# Save settings
$settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8

Write-Host "   ✓ Updated serverInstallPath: $serverDir" -ForegroundColor Gray
Write-Host "   ✓ Disabled localServerDownload" -ForegroundColor Gray

# Cleanup
Write-Host ""
Write-Host "9. Cleaning up..." -ForegroundColor Green
Remove-Item $tempDir -Recurse -Force
Write-Host "   ✓ Removed temporary files" -ForegroundColor Gray

Write-Host ""
Write-Host "=== Installation Complete ===" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Kill existing VS Code servers:" -ForegroundColor Yellow
Write-Host "   Ctrl+Shift+P → 'Remote-SSH: Kill VS Code Server on Host...' → Select $TargetHost" -ForegroundColor Gray
Write-Host "2. Connect to $TargetHost in VS Code" -ForegroundColor Yellow
Write-Host "3. Server should now work with GLIBC 2.22" -ForegroundColor Yellow
Write-Host ""
Write-Host "If issues persist, check VS Code SSH logs for detailed error information." -ForegroundColor Gray
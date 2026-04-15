# VS Code Legacy Server Installer for GLIBC 2.22 compatibility
# This script downloads and installs the legacy VS Code server for SC8

Write-Host "=== VS Code Legacy Server Installer ===" -ForegroundColor Green
Write-Host "Installing compatible server for SC8 (GLIBC 2.22)" -ForegroundColor Yellow
Write-Host ""

# Legacy server version that works with GLIBC 2.22
$legacyCommitId = "74b1f979648cc44d385a2286793c226e611f59e7"  # VS Code 1.85.x
$currentCommitId = "7d842fb85a0275a4a8e4d7e040d2625abbf7f084"  # Current VS Code version

Write-Host "1. Preparing legacy server installation on SC8..." -ForegroundColor Cyan

$installScript = @"
#!/bin/bash
set -e

echo "Starting VS Code legacy server installation..."

# Create the legacy server directory
mkdir -p ~/.vscode-server-legacy/bin/$legacyCommitId

# Navigate to the directory
cd ~/.vscode-server-legacy/bin/$legacyCommitId

# Download the legacy server (CLI version that includes server)
echo "Downloading VS Code legacy server..."
if command -v wget >/dev/null 2>&1; then
    wget -q --show-progress "https://update.code.visualstudio.com/commit/$legacyCommitId/server-linux-x64/stable" -O vscode-server.tar.gz
elif command -v curl >/dev/null 2>&1; then
    curl -L "https://update.code.visualstudio.com/commit/$legacyCommitId/server-linux-x64/stable" -o vscode-server.tar.gz
else
    echo "Error: Neither wget nor curl found. Cannot download server."
    exit 1
fi

# Extract the server
echo "Extracting server..."
tar -xzf vscode-server.tar.gz --strip-components=1
rm vscode-server.tar.gz

# Make the server executable
chmod +x bin/code-server
chmod +x bin/code

# Create a version marker
echo "$legacyCommitId" > ~/.vscode-server-legacy/bin/$legacyCommitId/.version

# Test the server
echo "Testing server installation..."
if ./bin/code-server --version >/dev/null 2>&1; then
    echo "✓ VS Code legacy server installed successfully!"
    echo "Server version: \$(./bin/code-server --version | head -1)"
else
    echo "✗ Server installation may have issues, but continuing..."
fi

echo "Installation completed in: \$(pwd)"
echo "VS Code will use this legacy server for compatibility with GLIBC 2.22"
"@

# Write the install script to a temporary file
$tempScript = "/tmp/install-vscode-legacy-$([System.IO.Path]::GetRandomFileName()).sh"
$installScript | ssh SC8 "cat > $tempScript && chmod +x $tempScript"

Write-Host "2. Running installation script on SC8..." -ForegroundColor Cyan

try {
    $result = ssh SC8 "bash $tempScript 2>&1; rm -f $tempScript"
    Write-Host $result -ForegroundColor Gray
    
    Write-Host ""
    Write-Host "3. Verifying installation..." -ForegroundColor Cyan
    $verifyResult = ssh SC8 "ls -la ~/.vscode-server-legacy/bin/ 2>/dev/null || echo 'Directory not found'"
    Write-Host "Legacy server directory contents:" -ForegroundColor Gray
    Write-Host $verifyResult -ForegroundColor Gray
    
} catch {
    Write-Host "Installation failed: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host ""
    Write-Host "Manual installation steps:" -ForegroundColor Yellow
    Write-Host "1. SSH to SC8: ssh SC8" -ForegroundColor Gray
    Write-Host "2. Run: mkdir -p ~/.vscode-server-legacy/bin" -ForegroundColor Gray
    Write-Host "3. Download legacy server manually" -ForegroundColor Gray
}

Write-Host ""
Write-Host "4. Next Steps:" -ForegroundColor Magenta
Write-Host "a) Apply VS Code settings from vscode-legacy-server-fix.json" -ForegroundColor Yellow
Write-Host "b) Kill existing VS Code servers (Ctrl+Shift+P -> Remote-SSH: Kill VS Code Server on Host...)" -ForegroundColor Yellow
Write-Host "c) Try connecting to SC8 again" -ForegroundColor Yellow

Write-Host ""
Write-Host "=== Installation Complete ===" -ForegroundColor Green
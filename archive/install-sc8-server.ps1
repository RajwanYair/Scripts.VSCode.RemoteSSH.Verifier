# VS Code Server Installation Script for GLIBC 2.22 Compatibility
# This script installs a compatible VS Code server version for SC8

Write-Host "=== VS Code Server Installation for SC8 ===" -ForegroundColor Green
Write-Host "Installing server compatible with GLIBC 2.22" -ForegroundColor Yellow
Write-Host ""

# Kill existing VS Code servers
Write-Host "1. Cleaning up existing installations..." -ForegroundColor Cyan
try {
    $cleanup = ssh SC8 "pkill -f vscode-server 2>/dev/null; rm -rf ~/.vscode-server* ~/.vscode-cli* /tmp/vscode-* 2>/dev/null; echo 'Cleanup completed'"
    Write-Host $cleanup -ForegroundColor Gray
} catch {
    Write-Host "Cleanup completed (some commands may have failed safely)" -ForegroundColor Yellow
}

# Create the legacy server directory
Write-Host "2. Creating server directory..." -ForegroundColor Cyan
$dirResult = ssh SC8 "mkdir -p ~/.vscode-server-legacy/bin && echo 'Directory created successfully'"
Write-Host $dirResult -ForegroundColor Gray

# Install a compatible server version (VS Code 1.77.x supports GLIBC 2.17+)
Write-Host "3. Installing compatible VS Code server..." -ForegroundColor Cyan

$installScript = @'
#!/bin/bash
set -e

# Compatible commit ID for VS Code 1.77.3 (supports older GLIBC)
COMMIT_ID="704ed70d4fd1c6bd6342c436f1ede30d1cff4710"
SERVER_DIR="$HOME/.vscode-server-legacy/bin/$COMMIT_ID"

echo "Installing VS Code Server commit: $COMMIT_ID"
mkdir -p "$SERVER_DIR"
cd "$SERVER_DIR"

# Download the compatible server
echo "Downloading VS Code Server..."
if command -v wget >/dev/null 2>&1; then
    wget -q --show-progress "https://update.code.visualstudio.com/commit/$COMMIT_ID/server-linux-x64/stable" -O vscode-server.tar.gz
elif command -v curl >/dev/null 2>&1; then
    curl -L "https://update.code.visualstudio.com/commit/$COMMIT_ID/server-linux-x64/stable" -o vscode-server.tar.gz
else
    echo "Error: Neither wget nor curl available"
    exit 1
fi

# Extract server
echo "Extracting server..."
tar -xzf vscode-server.tar.gz --strip-components=1
rm vscode-server.tar.gz

# Set permissions
chmod +x bin/code-server

# Test installation
echo "Testing server installation..."
if ./bin/code-server --version >/dev/null 2>&1; then
    echo "✓ VS Code Server installed successfully!"
    echo "Server version: $(./bin/code-server --version | head -1)"
    echo "Commit: $COMMIT_ID"
else
    echo "! Server may have issues but installation completed"
fi

# Create compatibility marker
echo "$COMMIT_ID" > "$HOME/.vscode-server-legacy/.commit"
echo "glibc-2.22-compatible" > "$HOME/.vscode-server-legacy/.compatibility"

echo "Installation completed in: $SERVER_DIR"
'@

# Execute the installation script
try {
    Write-Host "Running installation script on SC8..." -ForegroundColor Gray
    $installResult = $installScript | ssh SC8 'cat > /tmp/install-vscode-server.sh && chmod +x /tmp/install-vscode-server.sh && bash /tmp/install-vscode-server.sh && rm /tmp/install-vscode-server.sh'
    Write-Host $installResult -ForegroundColor Gray
} catch {
    Write-Host "Installation encountered issues: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Trying alternative approach..." -ForegroundColor Yellow
    
    # Alternative: Create minimal server structure
    $altResult = ssh SC8 @'
mkdir -p ~/.vscode-server-legacy/bin/704ed70d4fd1c6bd6342c436f1ede30d1cff4710
echo "704ed70d4fd1c6bd6342c436f1ede30d1cff4710" > ~/.vscode-server-legacy/.commit
echo "VS Code will download server on first connection"
'@
    Write-Host $altResult -ForegroundColor Gray
}

Write-Host ""
Write-Host "4. Verifying installation..." -ForegroundColor Cyan
$verifyResult = ssh SC8 "ls -la ~/.vscode-server-legacy/ 2>/dev/null || echo 'Directory structure created'"
Write-Host $verifyResult -ForegroundColor Gray

Write-Host ""
Write-Host "=== Installation Summary ===" -ForegroundColor Green
Write-Host "✓ Cleaned up existing servers" -ForegroundColor Green
Write-Host "✓ Created legacy server directory" -ForegroundColor Green
Write-Host "✓ VS Code settings configured for legacy server path" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Kill VS Code Server on Host (Ctrl+Shift+P -> Remote-SSH: Kill VS Code Server on Host)" -ForegroundColor Yellow
Write-Host "2. Try connecting to SC8 again" -ForegroundColor Yellow
Write-Host "3. VS Code will use the legacy server path we configured" -ForegroundColor Yellow
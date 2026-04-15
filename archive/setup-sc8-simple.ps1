# VS Code Server Setup for SC8 - Simple Version
Write-Host "=== Setting up VS Code Server for SC8 ===" -ForegroundColor Green

# Clean up existing installations
Write-Host "1. Cleaning up..." -ForegroundColor Cyan
$cleanup = ssh SC8 "rm -rf ~/.vscode-server* && echo 'Cleaned up'"
Write-Host $cleanup -ForegroundColor Gray

# Create legacy server directory  
Write-Host "2. Creating server directory..." -ForegroundColor Cyan
$createDir = ssh SC8 "mkdir -p ~/.vscode-server-legacy/bin && echo 'Directory created'"
Write-Host $createDir -ForegroundColor Gray

# Create marker file
Write-Host "3. Setting up configuration..." -ForegroundColor Cyan
$setupConfig = ssh SC8 @'
echo "704ed70d4fd1c6bd6342c436f1ede30d1cff4710" > ~/.vscode-server-legacy/.commit
echo "VS Code will download compatible server on first connection"
'@
Write-Host $setupConfig -ForegroundColor Gray

Write-Host ""
Write-Host "=== Setup Complete ===" -ForegroundColor Green
Write-Host "Your VS Code settings are configured to use the legacy server path." -ForegroundColor Yellow
Write-Host "Now try connecting to SC8 through VS Code Remote-SSH." -ForegroundColor Yellow
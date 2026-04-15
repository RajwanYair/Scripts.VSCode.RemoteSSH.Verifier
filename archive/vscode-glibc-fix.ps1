# VS Code GLIBC Compatibility Fix Script
# This script fixes the "VS Code Server prerequisites" error for older Linux systems

param(
    [switch]$ApplySettings = $false,
    [switch]$CleanInstall = $false
)

Write-Host "=== VS Code GLIBC Compatibility Fix ===" -ForegroundColor Green
Write-Host "Target: SLES 12 SP5 with GLIBC 2.22" -ForegroundColor Yellow
Write-Host ""

# Settings to apply
$legacySettings = @{
    "remote.SSH.serverInstallPath" = @{
        "SC8" = "~/.vscode-server-legacy"
        "ZSC28" = "~/.vscode-server-legacy"
    }
    "remote.SSH.useExecServer" = $false
    "remote.SSH.showLoginTerminal" = $true
    "remote.SSH.useLocalServer" = $false
    "remote.SSH.remotePlatform" = @{
        "SC8" = "linux"
        "ZSC28" = "linux"
    }
    "remote.SSH.enableDynamicForwarding" = $false
    "remote.SSH.connectTimeout" = 30
}

# Function to clean existing VS Code server installations
function Clear-VSCodeServers {
    param([string]$HostName)
    
    Write-Host "Cleaning VS Code server installations on $HostName..." -ForegroundColor Cyan
    
    $cleanupCommands = @(
        "rm -rf ~/.vscode-server*",
        "rm -rf /tmp/vscode-*",
        "killall -9 node 2>/dev/null || true",
        "echo 'Cleanup completed on $HostName'"
    )
    
    foreach ($cmd in $cleanupCommands) {
        try {
            $result = ssh $HostName $cmd 2>&1
            Write-Host "   $cmd -> $result" -ForegroundColor Gray
        } catch {
            Write-Host "   Warning: $cmd failed: $($_.Exception.Message)" -ForegroundColor Yellow
        }
    }
}

# Function to test legacy server compatibility
function Test-LegacyServerCompatibility {
    param([string]$HostName)
    
    Write-Host "Testing system compatibility for $HostName..." -ForegroundColor Cyan
    
    $testCommands = @{
        "OS Version" = "cat /etc/os-release | head -3"
        "GLIBC Version" = "ldd --version | head -1"
        "Architecture" = "uname -m"
        "Disk Space" = "df -h ~ | tail -1"
        "Node.js Check" = "which node 2>/dev/null || echo 'Node.js not found (OK for legacy server)'"
    }
    
    foreach ($test in $testCommands.GetEnumerator()) {
        try {
            $result = ssh $HostName $test.Value 2>&1
            Write-Host "   $($test.Key): $result" -ForegroundColor Gray
        } catch {
            Write-Host "   $($test.Key): Failed - $($_.Exception.Message)" -ForegroundColor Yellow
        }
    }
}

if ($CleanInstall) {
    Write-Host "1. Cleaning existing VS Code server installations..." -ForegroundColor Magenta
    Clear-VSCodeServers "SC8"
    Clear-VSCodeServers "ZSC28"
    Write-Host ""
}

Write-Host "2. Testing system compatibility..." -ForegroundColor Magenta
Test-LegacyServerCompatibility "SC8"
Write-Host ""
Test-LegacyServerCompatibility "ZSC28"
Write-Host ""

Write-Host "3. Required VS Code Settings:" -ForegroundColor Magenta
Write-Host "Add these to your VS Code settings.json:" -ForegroundColor Cyan
Write-Host ""

$settingsJson = $legacySettings | ConvertTo-Json -Depth 3
Write-Host $settingsJson -ForegroundColor White

Write-Host ""
Write-Host "4. Steps to Apply the Fix:" -ForegroundColor Magenta
Write-Host "a) Open VS Code Settings (Ctrl+,)" -ForegroundColor Yellow
Write-Host "b) Click 'Open Settings (JSON)' in the top right" -ForegroundColor Yellow
Write-Host "c) Add the settings above to your settings.json" -ForegroundColor Yellow
Write-Host "d) Kill existing VS Code servers:" -ForegroundColor Yellow
Write-Host "   - Ctrl+Shift+P -> 'Remote-SSH: Kill VS Code Server on Host...'" -ForegroundColor Gray
Write-Host "   - Select SC8 and ZSC28" -ForegroundColor Gray
Write-Host "e) Try connecting again" -ForegroundColor Yellow

Write-Host ""
Write-Host "5. Alternative Manual Solution:" -ForegroundColor Magenta
Write-Host "If the automatic fix doesn't work, manually download the legacy server:" -ForegroundColor Yellow
Write-Host "ssh SC8 'mkdir -p ~/.vscode-server-legacy/bin'" -ForegroundColor Gray
Write-Host "# Then download the legacy server version to that directory" -ForegroundColor Gray

Write-Host ""
Write-Host "=== Fix Ready ===" -ForegroundColor Green
Write-Host "Your SSH connection works, now VS Code just needs the legacy server!" -ForegroundColor Green
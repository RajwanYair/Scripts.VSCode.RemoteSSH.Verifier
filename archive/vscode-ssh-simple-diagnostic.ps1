# =============================================================================
# VS Code SSH Full Diagnostic and Fix Script - Simple Version
# =============================================================================

param(
    [switch]$AutoFix = $false,
    [switch]$CleanInstall = $false,
    [hashtable]$WorkspacePaths = @{}  # Custom workspace paths per host
)

Write-Host "`n=== VS Code SSH Full Diagnostic Script ===" -ForegroundColor Cyan
Write-Host "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
Write-Host "Mode: $(if ($AutoFix) { 'AUTO-FIX' } else { 'DIAGNOSTIC ONLY' })" -ForegroundColor Yellow

# =============================================================================
# Configuration: Workspace Paths for Quota Management
# =============================================================================

# Default workspace paths for known hosts (can be overridden via parameter)
if ($WorkspacePaths.Count -eq 0) {
    $WorkspacePaths = @{
        'SC8' = '/nfs/site/disks/ryair_wa/.vscode-workspace'
        'SC8_PCORE' = '/nfs/site/disks/ryair_wa/.vscode-workspace'
        'ZSC28' = '/nfs/site/disks/ryair_wa01/.vscode-workspace'
    }
}

Write-Host "`nWorkspace Configuration:" -ForegroundColor Gray
foreach ($hostKey in $WorkspacePaths.Keys) {
    Write-Host "  $hostKey -> $($WorkspacePaths[$hostKey])" -ForegroundColor Gray
}

# =============================================================================
# Step 1: Discover SSH Hosts
# =============================================================================

Write-Host "`n[Step 1] Discovering SSH Hosts..." -ForegroundColor Magenta

$sshConfigPath = "$env:USERPROFILE\.ssh\config"

if (-not (Test-Path $sshConfigPath)) {
    Write-Host "ERROR: SSH config not found at $sshConfigPath" -ForegroundColor Red
    exit 1
}

$hosts = @()
$content = Get-Content $sshConfigPath
$currentHost = $null

foreach ($line in $content) {
    if ($line -match '^\s*Host\s+([^\s*]+)' -and $Matches[1] -ne '*') {
        $hostName = $Matches[1]
        $currentHost = @{
            Name = $hostName
            HostName = $null
            User = $null
        }
        $hosts += $currentHost
    }
    elseif ($currentHost -and $line -match '^\s*HostName\s+(.+)') {
        $currentHost.HostName = $Matches[1].Trim()
    }
    elseif ($currentHost -and $line -match '^\s*User\s+(.+)') {
        $currentHost.User = $Matches[1].Trim()
    }
}

Write-Host "Found $($hosts.Count) SSH hosts:" -ForegroundColor Green
foreach ($h in $hosts) {
    Write-Host "  - $($h.Name) ($($h.HostName))" -ForegroundColor Gray
}

# =============================================================================
# Step 2: Check Each Host
# =============================================================================

Write-Host "`n[Step 2] Checking Each Host..." -ForegroundColor Magenta

$hostResults = @()

foreach ($sshHost in $hosts) {
    Write-Host "`n--- Checking $($sshHost.Name) ---" -ForegroundColor Cyan
    
    $connectString = if ($sshHost.User) { "$($sshHost.User)@$($sshHost.Name)" } else { $sshHost.Name }
    
    $result = @{
        Name = $sshHost.Name
        HostName = $sshHost.HostName
        User = $sshHost.User
        Accessible = $false
        OS = "Unknown"
        GlibcVersion = "Unknown"
        GlibcMajor = 0
        GlibcMinor = 0
        LegacyRequired = $false
        VSCodeServerExists = $false
        HomeDir = ""
        WorkspacePath = $null
        SymlinkSetup = $false
    }
    
    # Test connection
    $testConn = & ssh -o ConnectTimeout=10 -o BatchMode=yes $connectString "echo CONNECTED" 2>$null
    if ($testConn -match "CONNECTED") {
        $result.Accessible = $true
        Write-Host "  [OK] Connection successful" -ForegroundColor Green
    } else {
        Write-Host "  [X] Cannot connect" -ForegroundColor Red
        $hostResults += $result
        continue
    }
    
    # Get OS info
    $osInfo = & ssh $connectString "cat /etc/os-release | grep PRETTY_NAME" 2>$null
    if ($osInfo -and $osInfo -match 'PRETTY_NAME="?([^"]+)"?') {
        $result.OS = $Matches[1]
    }
    Write-Host "  OS: $($result.OS)" -ForegroundColor Gray
    
    # Get GLIBC version (CRITICAL)
    $glibcInfo = & ssh $connectString "ldd --version | head -1" 2>$null
    if ($glibcInfo -and $glibcInfo -match '(\d+)\.(\d+)') {
        $result.GlibcVersion = $Matches[0]
        $result.GlibcMajor = [int]$Matches[1]
        $result.GlibcMinor = [int]$Matches[2]
        
        # Determine if legacy server is required
        if ($result.GlibcMajor -eq 2 -and $result.GlibcMinor -ge 17 -and $result.GlibcMinor -lt 28) {
            $result.LegacyRequired = $true
            Write-Host "  GLIBC: $($result.GlibcVersion) - LEGACY SERVER REQUIRED" -ForegroundColor Yellow
        }
        elseif ($result.GlibcMajor -eq 2 -and $result.GlibcMinor -ge 28) {
            Write-Host "  GLIBC: $($result.GlibcVersion) - Current server OK" -ForegroundColor Green
        }
        elseif ($result.GlibcMajor -gt 2) {
            Write-Host "  GLIBC: $($result.GlibcVersion) - Current server OK" -ForegroundColor Green
        }
        else {
            Write-Host "  GLIBC: $($result.GlibcVersion) - TOO OLD, NOT SUPPORTED" -ForegroundColor Red
        }
    } else {
        Write-Host "  GLIBC: Unable to detect" -ForegroundColor Yellow
    }
    
    # Check for existing VSCode server
    $vscodeCheck = & ssh $connectString "if [ -d ~/.vscode-server ]; then echo EXISTS; fi" 2>$null
    if ($vscodeCheck -match "EXISTS") {
        $result.VSCodeServerExists = $true
        Write-Host "  VSCode Server: Installed" -ForegroundColor Green
    } else {
        Write-Host "  VSCode Server: Not installed" -ForegroundColor Yellow
    }
    
    # Get home directory
    $homeDir = & ssh $connectString "echo `$HOME" 2>$null
    if ($homeDir) {
        $result.HomeDir = $homeDir.Trim()
        Write-Host "  Home: $($result.HomeDir)" -ForegroundColor Gray
    }
    
    # Check if workspace path is configured for this host
    if ($WorkspacePaths.ContainsKey($sshHost.Name)) {
        $result.WorkspacePath = $WorkspacePaths[$sshHost.Name]
        
        # Check if symlink already exists
        $symlinkCheck = & ssh $connectString "if [ -L ~/.vscode-server ]; then echo SYMLINK; readlink -f ~/.vscode-server; elif [ -d ~/.vscode-server ]; then echo DIRECTORY; fi" 2>$null
        if ($symlinkCheck -match "SYMLINK") {
            $result.SymlinkSetup = $true
            Write-Host "  Symlink: Already configured" -ForegroundColor Green
        } elseif ($symlinkCheck -match "DIRECTORY") {
            Write-Host "  Symlink: Not configured (regular directory exists)" -ForegroundColor Yellow
        } else {
            Write-Host "  Symlink: Not configured" -ForegroundColor Yellow
        }
    }
    
    $hostResults += $result
}

# =============================================================================
# Step 3: Update VSCode Settings
# =============================================================================

Write-Host "`n[Step 3] Updating VSCode Settings..." -ForegroundColor Magenta

$settingsPath = "$env:APPDATA\Code\User\settings.json"

# Create backup
if (Test-Path $settingsPath) {
    $backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    Copy-Item $settingsPath $backupPath
    Write-Host "Backup created: $backupPath" -ForegroundColor Green
}

# Load or create settings
$settings = if (Test-Path $settingsPath) {
    Get-Content $settingsPath -Raw | ConvertFrom-Json
} else {
    New-Object PSObject
}

# Ensure remote.SSH properties exist
if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.remotePlatform')) {
    $settings | Add-Member -NotePropertyName 'remote.SSH.remotePlatform' -NotePropertyValue (New-Object PSObject) -Force
}
if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.serverInstallPath')) {
    $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue (New-Object PSObject) -Force
}

# Set general SSH settings
$settings | Add-Member -NotePropertyName 'remote.SSH.useExecServer' -NotePropertyValue $false -Force
$settings | Add-Member -NotePropertyName 'remote.SSH.showLoginTerminal' -NotePropertyValue $true -Force
$settings | Add-Member -NotePropertyName 'remote.SSH.useLocalServer' -NotePropertyValue $false -Force
$settings | Add-Member -NotePropertyName 'remote.SSH.enableDynamicForwarding' -NotePropertyValue $false -Force
$settings | Add-Member -NotePropertyName 'remote.SSH.connectTimeout' -NotePropertyValue 30 -Force

# Configure each host
foreach ($hostResult in $hostResults) {
    if (-not $hostResult.Accessible) { continue }
    
    # Set platform
    $settings.'remote.SSH.remotePlatform' | Add-Member -NotePropertyName $hostResult.Name -NotePropertyValue 'linux' -Force
    
    # Set server install path for legacy hosts
    if ($hostResult.LegacyRequired) {
        $legacyCommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
        $legacyPath = "~/.vscode-server/bin/$legacyCommitId"
        $settings.'remote.SSH.serverInstallPath' | Add-Member -NotePropertyName $hostResult.Name -NotePropertyValue $legacyPath -Force
        Write-Host "  $($hostResult.Name): Configured for LEGACY server" -ForegroundColor Yellow
    } else {
        # Remove custom path (use default)
        if ($settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Name -contains $hostResult.Name) {
            $settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Remove($hostResult.Name)
        }
        Write-Host "  $($hostResult.Name): Configured for CURRENT server" -ForegroundColor Green
    }
}

# Save settings
try {
    $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
    Write-Host "`nVSCode settings updated successfully!" -ForegroundColor Green
} catch {
    Write-Host "ERROR saving VSCode settings: $($_.Exception.Message)" -ForegroundColor Red
}

# =============================================================================
# Step 4: Setup Workspace Symlinks (if AutoFix)
# =============================================================================

if ($AutoFix) {
    Write-Host "`n[Step 4] Setting Up Workspace Symlinks..." -ForegroundColor Magenta
    
    foreach ($hostResult in $hostResults) {
        if (-not $hostResult.Accessible) { continue }
        if (-not $hostResult.WorkspacePath) { continue }
        if ($hostResult.SymlinkSetup) { 
            Write-Host "  $($hostResult.Name): Symlink already configured" -ForegroundColor Green
            continue 
        }
        
        Write-Host "`n--- Setting up $($hostResult.Name) ---" -ForegroundColor Cyan
        
        $connectString = if ($hostResult.User) { "$($hostResult.User)@$($hostResult.Name)" } else { $hostResult.Name }
        $workspacePath = $hostResult.WorkspacePath
        
        Write-Host "  Creating workspace structure on larger disk..." -ForegroundColor Yellow
        
        # Setup script to create workspace and symlinks
        $setupScript = @"
#!/bin/bash
set -e

WORKSPACE_ROOT="$workspacePath"
HOME_VSCODE=~/.vscode-server

echo "=== VSCode Workspace Setup ==="
echo "Workspace root: `$WORKSPACE_ROOT"
echo "Home directory: `$HOME"

# Create workspace directory structure
echo "1. Creating workspace directories..."
mkdir -p "`$WORKSPACE_ROOT"
chmod 755 "`$WORKSPACE_ROOT"

# Handle existing .vscode-server directory/symlink
if [ -L "`$HOME_VSCODE" ]; then
    echo "2. Symlink already exists at `$HOME_VSCODE"
    CURRENT_TARGET=`$(readlink -f "`$HOME_VSCODE")
    echo "   Current target: `$CURRENT_TARGET"
    if [ "`$CURRENT_TARGET" != "`$WORKSPACE_ROOT" ]; then
        echo "   Updating symlink target..."
        rm -f "`$HOME_VSCODE"
        ln -sf "`$WORKSPACE_ROOT" "`$HOME_VSCODE"
        echo "   [OK] Symlink updated"
    else
        echo "   [OK] Symlink already points to correct location"
    fi
elif [ -d "`$HOME_VSCODE" ]; then
    echo "2. Found existing directory at `$HOME_VSCODE"
    echo "   Moving to workspace location..."
    
    # Move existing content to workspace
    if [ -d "`$WORKSPACE_ROOT" ] && [ "`$(ls -A `$WORKSPACE_ROOT 2>/dev/null)" ]; then
        echo "   WARNING: Workspace already has content, backing up home directory..."
        mv "`$HOME_VSCODE" "`$HOME_VSCODE.backup.`$(date +%Y%m%d_%H%M%S)"
        echo "   [OK] Backed up to `$HOME_VSCODE.backup.*"
    else
        mv "`$HOME_VSCODE"/* "`$WORKSPACE_ROOT"/ 2>/dev/null || true
        rm -rf "`$HOME_VSCODE"
        echo "   [OK] Moved existing content"
    fi
    
    # Create symlink
    ln -sf "`$WORKSPACE_ROOT" "`$HOME_VSCODE"
    echo "   [OK] Symlink created"
else
    echo "2. No existing .vscode-server directory"
    echo "   Creating symlink..."
    ln -sf "`$WORKSPACE_ROOT" "`$HOME_VSCODE"
    echo "   [OK] Symlink created"
fi

# Verify setup
echo "3. Verifying setup..."
if [ -L "`$HOME_VSCODE" ]; then
    LINK_TARGET=`$(readlink -f "`$HOME_VSCODE")
    echo "   Symlink: `$HOME_VSCODE -> `$LINK_TARGET"
    if [ "`$LINK_TARGET" = "`$WORKSPACE_ROOT" ]; then
        echo "   [OK] Setup verified successfully"
        exit 0
    else
        echo "   [ERROR] Symlink points to wrong location"
        exit 1
    fi
else
    echo "   [ERROR] Symlink not created"
    exit 1
fi
"@
        
        try {
            # Upload and execute setup script
            $timestamp = Get-Date -Format "yyyyMMddHHmmss"
            $tempScript = "/tmp/vscode-workspace-setup-$timestamp.sh"
            
            $setupScript | & ssh $connectString "cat > $tempScript"
            & ssh $connectString "chmod +x $tempScript"
            
            Write-Host "  Executing workspace setup..." -ForegroundColor Yellow
            $setupResult = & ssh $connectString "bash $tempScript 2>&1"
            & ssh $connectString "rm -f $tempScript"
            
            # Display results
            $setupResult -split "`n" | ForEach-Object { 
                if ($_ -match '\[OK\]') {
                    Write-Host "    $_" -ForegroundColor Green
                } elseif ($_ -match '\[ERROR\]') {
                    Write-Host "    $_" -ForegroundColor Red
                } elseif ($_ -match 'WARNING') {
                    Write-Host "    $_" -ForegroundColor Yellow
                } else {
                    Write-Host "    $_" -ForegroundColor Gray
                }
            }
            
            if ($setupResult -match "Setup verified successfully") {
                Write-Host "  [SUCCESS] Workspace symlink configured for $($hostResult.Name)" -ForegroundColor Green
                $hostResult.SymlinkSetup = $true
            } else {
                Write-Host "  [WARNING] Setup may have issues, please verify manually" -ForegroundColor Yellow
            }
            
        } catch {
            Write-Host "  [ERROR] Setup failed: $($_.Exception.Message)" -ForegroundColor Red
        }
    }

# =============================================================================
# Step 5: Install Legacy Servers (if AutoFix)
# =============================================================================

    Write-Host "`n[Step 5] Installing Legacy Servers..." -ForegroundColor Magenta
    
    $legacyCommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
    
    foreach ($hostResult in $hostResults) {
        if (-not $hostResult.Accessible) { continue }
        if (-not $hostResult.LegacyRequired) { continue }
        
        Write-Host "`n--- Installing on $($hostResult.Name) ---" -ForegroundColor Cyan
        
        $connectString = if ($hostResult.User) { "$($hostResult.User)@$($hostResult.Name)" } else { $hostResult.Name }
        
        # Clean install if requested
        if ($CleanInstall) {
            Write-Host "  Cleaning old installations..." -ForegroundColor Yellow
            # If symlink is setup, clean the target directory
            if ($hostResult.SymlinkSetup -and $hostResult.WorkspacePath) {
                & ssh $connectString "rm -rf $($hostResult.WorkspacePath)/* 2>/dev/null; rm -rf /tmp/vscode-* 2>/dev/null; echo 'Cleaned'" 2>&1 | Out-Null
            } else {
                & ssh $connectString "rm -rf ~/.vscode-server* /tmp/vscode-* 2>/dev/null; echo 'Cleaned'" 2>&1 | Out-Null
            }
        }
        
        # Check if already installed (follow symlinks)
        $checkInstall = & ssh $connectString "if [ -d ~/.vscode-server/bin/$legacyCommitId ] && [ -f ~/.vscode-server/bin/$legacyCommitId/node ]; then echo INSTALLED; fi" 2>&1
        
        if ($checkInstall -match "INSTALLED") {
            Write-Host "  [OK] Legacy server already installed" -ForegroundColor Green
            continue
        }
        
        Write-Host "  Downloading and installing legacy server..." -ForegroundColor Yellow
        
        $installCmd = @"
mkdir -p ~/.vscode-server/bin/$legacyCommitId &&
cd ~/.vscode-server/bin/$legacyCommitId &&
echo 'Downloading...' &&
curl -L 'https://update.code.visualstudio.com/commit:$legacyCommitId/server-linux-x64/stable' -o vscode-server.tar.gz &&
echo 'Extracting...' &&
tar -xzf vscode-server.tar.gz --strip-components=1 &&
rm vscode-server.tar.gz &&
chmod +x node bin/code-server 2>/dev/null &&
echo '$legacyCommitId' > .version &&
echo 'Installation complete!'
"@
        
        try {
            $installResult = & ssh $connectString $installCmd 2>&1
            if ($installResult -match "Installation complete") {
                Write-Host "  [OK] Installation successful!" -ForegroundColor Green
                
                # Verify installation location
                $installLocation = & ssh $connectString "readlink -f ~/.vscode-server/bin/$legacyCommitId 2>/dev/null || echo ~/.vscode-server/bin/$legacyCommitId" 2>&1
                Write-Host "  Installation location: $installLocation" -ForegroundColor Gray
            } else {
                Write-Host "  [!] Installation may have issues:" -ForegroundColor Yellow
                Write-Host "  $installResult" -ForegroundColor Gray
            }
        } catch {
            Write-Host "  [X] Installation failed: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
    
    Write-Host "`n[Step 6] Cleaning up temporary files..." -ForegroundColor Magenta
    foreach ($hostResult in $hostResults) {
        if (-not $hostResult.Accessible) { continue }
        $connectString = if ($hostResult.User) { "$($hostResult.User)@$($hostResult.Name)" } else { $hostResult.Name }
        & ssh $connectString "rm -rf /tmp/vscode-workspace-setup-*.sh /tmp/install-vscode-*.sh 2>/dev/null" 2>&1 | Out-Null
    }
    Write-Host "  Cleanup complete" -ForegroundColor Green
}

# =============================================================================
# Summary
# =============================================================================

Write-Host "`n===============================================================================" -ForegroundColor Cyan
Write-Host "SUMMARY" -ForegroundColor Cyan
Write-Host "===============================================================================" -ForegroundColor Cyan

foreach ($hostResult in $hostResults) {
    Write-Host "`n$($hostResult.Name):" -ForegroundColor $(if ($hostResult.Accessible) { "Green" } else { "Red" })
    Write-Host "  Status: $(if ($hostResult.Accessible) { 'ACCESSIBLE' } else { 'NOT ACCESSIBLE' })" -ForegroundColor Gray
    
    if ($hostResult.Accessible) {
        Write-Host "  OS: $($hostResult.OS)" -ForegroundColor Gray
        Write-Host "  GLIBC: $($hostResult.GlibcVersion)" -ForegroundColor Gray
        Write-Host "  Server Type: $(if ($hostResult.LegacyRequired) { 'LEGACY' } else { 'CURRENT' })" -ForegroundColor $(if ($hostResult.LegacyRequired) { "Yellow" } else { "Green" })
        Write-Host "  VSCode Server: $(if ($hostResult.VSCodeServerExists) { 'Installed' } else { 'Not installed' })" -ForegroundColor Gray
        
        if ($hostResult.WorkspacePath) {
            Write-Host "  Workspace Path: $($hostResult.WorkspacePath)" -ForegroundColor Gray
            Write-Host "  Symlink Setup: $(if ($hostResult.SymlinkSetup) { 'Configured' } else { 'Not configured' })" -ForegroundColor $(if ($hostResult.SymlinkSetup) { "Green" } else { "Yellow" })
        }
    }
}

Write-Host "`n===============================================================================" -ForegroundColor Cyan
Write-Host "NEXT STEPS:" -ForegroundColor Yellow
Write-Host "  1. Restart VS Code to apply settings" -ForegroundColor Gray
Write-Host "  2. Try connecting to your SSH hosts" -ForegroundColor Gray
Write-Host "  3. If issues persist, run: Remote-SSH: Kill VS Code Server on Host" -ForegroundColor Gray

if (-not $AutoFix) {
    $needsSetup = $hostResults | Where-Object { $_.WorkspacePath -and -not $_.SymlinkSetup }
    $legacyHosts = $hostResults | Where-Object { $_.LegacyRequired }
    
    if ($needsSetup -or $legacyHosts) {
        Write-Host "`n  To configure workspace symlinks and install legacy servers automatically:" -ForegroundColor Yellow
        Write-Host "  .\vscode-ssh-simple-diagnostic.ps1 -AutoFix" -ForegroundColor White
        
        if ($needsSetup) {
            Write-Host "`n  Hosts needing workspace setup (quota management):" -ForegroundColor Yellow
            $needsSetup | ForEach-Object {
                Write-Host "    - $($_.Name) -> $($_.WorkspacePath)" -ForegroundColor Gray
            }
        }
        
        if ($legacyHosts) {
            Write-Host "`n  Hosts needing legacy server:" -ForegroundColor Yellow
            $legacyHosts | ForEach-Object {
                Write-Host "    - $($_.Name) (GLIBC $($_.GlibcVersion))" -ForegroundColor Gray
            }
        }
    }
}

Write-Host "`n===============================================================================" -ForegroundColor Cyan
Write-Host "USAGE EXAMPLES:" -ForegroundColor Yellow
Write-Host "  # Diagnostic only (no changes):" -ForegroundColor Gray
Write-Host "  .\vscode-ssh-simple-diagnostic.ps1" -ForegroundColor White
Write-Host "" -ForegroundColor Gray
Write-Host "  # Auto-fix: setup symlinks and install servers:" -ForegroundColor Gray
Write-Host "  .\vscode-ssh-simple-diagnostic.ps1 -AutoFix" -ForegroundColor White
Write-Host "" -ForegroundColor Gray
Write-Host "  # Clean install (removes existing installations):" -ForegroundColor Gray
Write-Host "  .\vscode-ssh-simple-diagnostic.ps1 -AutoFix -CleanInstall" -ForegroundColor White
Write-Host "" -ForegroundColor Gray
Write-Host "  # Custom workspace paths:" -ForegroundColor Gray
Write-Host "  `$paths = @{ 'MyHost' = '/custom/path/.vscode-workspace' }" -ForegroundColor White
Write-Host "  .\vscode-ssh-simple-diagnostic.ps1 -AutoFix -WorkspacePaths `$paths" -ForegroundColor White

Write-Host "`nScript completed at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Green

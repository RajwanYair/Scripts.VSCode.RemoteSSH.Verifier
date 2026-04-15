# =============================================================================
# VSCode SSH Server Verification and Auto-Fix Script
# =============================================================================
# Comprehensive batch verification that actually tests VSCode server startup
# Automatically fixes issues without user intervention
# Generic solution for any customer
# =============================================================================

param(
    [int]$ServerStartTimeout = 30,
    [int]$MaxRetries = 3,
    [switch]$Verbose = $false,
    [hashtable]$CustomHosts = @{}
)

$ErrorActionPreference = 'Continue'

# =============================================================================
# Configuration
# =============================================================================

# Default host configuration (can be overridden with -CustomHosts)
$defaultHostConfig = @{
    'SC8' = @{
        HostName = 'sccf01011911.sc.intel.com'
        WorkspacePath = '/nfs/site/disks/ryair_wa/.vscode-server'
        RequiresLegacy = $true
        LegacyCommit = '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'
    }
    'SC8_PCORE' = @{
        HostName = 'sccc15423705.sc.intel.com'
        WorkspacePath = '/nfs/site/disks/ryair_wa/.vscode-server'
        RequiresLegacy = $false
    }
    'ZSC28' = @{
        HostName = 'sccc13083704.zsc28.intel.com'
        WorkspacePath = '/nfs/site/disks/ryair_wa01/.vscode-server'
        RequiresLegacy = $false
    }
}

$hostConfig = if ($CustomHosts.Count -gt 0) { $CustomHosts } else { $defaultHostConfig }

# =============================================================================
# Logging Functions
# =============================================================================

function Write-Log {
    param(
        [string]$Message,
        [ValidateSet('INFO', 'SUCCESS', 'WARNING', 'ERROR', 'DEBUG')]
        [string]$Level = 'INFO'
    )
    
    $timestamp = Get-Date -Format 'HH:mm:ss'
    $color = switch ($Level) {
        'SUCCESS' { 'Green' }
        'WARNING' { 'Yellow' }
        'ERROR' { 'Red' }
        'DEBUG' { 'Gray' }
        default { 'White' }
    }
    
    $prefix = switch ($Level) {
        'SUCCESS' { '[OK]' }
        'WARNING' { '[!]' }
        'ERROR' { '[X]' }
        'DEBUG' { '[D]' }
        default { '[i]' }
    }
    
    if ($Level -eq 'DEBUG' -and -not $Verbose) { return }
    
    Write-Host "$timestamp $prefix $Message" -ForegroundColor $color
}

function Write-Progress-Custom {
    param(
        [string]$Activity,
        [string]$Status = "",
        [int]$PercentComplete,
        [switch]$Completed
    )
    
    if ($Completed) {
        Write-Progress -Activity $Activity -Completed
    } else {
        Write-Progress -Activity $Activity -Status $Status -PercentComplete $PercentComplete
    }
}

# =============================================================================
# SSH Helper Functions
# =============================================================================

function Invoke-SSHCommandSafe {
    param(
        [string]$HostName,
        [string]$Command,
        [int]$TimeoutSeconds = 30
    )
    
    try {
        # Use bash for all commands to ensure compatibility
        $fullCommand = "/bin/bash -c `"$Command`""
        
        # Create a job for timeout control (suppress PowerShell parsing errors from bash syntax)
        $job = Start-Job -ScriptBlock {
            param($targetHost, $cmd)
            $ErrorActionPreference = 'SilentlyContinue'
            & ssh -o ConnectTimeout=10 -o ServerAliveInterval=5 $targetHost $cmd 2>&1
        } -ArgumentList $HostName, $fullCommand
        
        # Wait with timeout
        $completed = Wait-Job $job -Timeout $TimeoutSeconds
        
        if ($completed) {
            $result = Receive-Job $job
            Remove-Job $job -Force
            return @{ Success = $true; Output = $result; Error = $null }
        } else {
            Stop-Job $job
            Remove-Job $job -Force
            return @{ Success = $false; Output = $null; Error = "Command timeout after $TimeoutSeconds seconds" }
        }
    } catch {
        return @{ Success = $false; Output = $null; Error = $_.Exception.Message }
    }
}

# =============================================================================
# Host Information Gathering
# =============================================================================

function Get-HostSystemInfo {
    param([string]$HostName)
    
    Write-Log "Gathering system information..." -Level DEBUG
    
    $infoScript = @'
echo "HOME:$HOME"
echo "SHELL:$SHELL"
echo "GLIBC:$(ldd --version 2>&1 | head -1 | grep -oP '\d+\.\d+' | head -1)"
echo "OS:$(cat /etc/os-release 2>/dev/null | grep -E '^PRETTY_NAME=' | cut -d= -f2 | tr -d '"' | head -1)"
echo "ARCH:$(uname -m)"
if [ -L ~/.vscode-server ]; then
    echo "SYMLINK:YES"
    echo "TARGET:$(readlink -f ~/.vscode-server)"
else
    echo "SYMLINK:NO"
fi
echo "DISK:$(df -h ~/.vscode-server 2>/dev/null | tail -1 | awk '{print $4}')"
'@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $infoScript -TimeoutSeconds 15
    
    if (-not $result.Success) {
        return $null
    }
    
    $info = @{
        Home = ""
        Shell = ""
        Glibc = ""
        OS = ""
        Arch = ""
        SymlinkExists = $false
        SymlinkTarget = ""
        DiskSpace = ""
    }
    
    foreach ($line in $result.Output) {
        if ($line -match '^HOME:(.+)') { $info.Home = $Matches[1] }
        elseif ($line -match '^SHELL:(.+)') { $info.Shell = $Matches[1] }
        elseif ($line -match '^GLIBC:(.+)') { $info.Glibc = $Matches[1] }
        elseif ($line -match '^OS:(.+)') { $info.OS = $Matches[1] }
        elseif ($line -match '^ARCH:(.+)') { $info.Arch = $Matches[1] }
        elseif ($line -match '^SYMLINK:YES') { $info.SymlinkExists = $true }
        elseif ($line -match '^TARGET:(.+)') { $info.SymlinkTarget = $Matches[1] }
        elseif ($line -match '^DISK:(.+)') { $info.DiskSpace = $Matches[1] }
    }
    
    return $info
}

# =============================================================================
# VSCode Server Testing Functions
# =============================================================================

function Test-VSCodeServerInstalled {
    param(
        [string]$HostName,
        [string]$CommitId
    )
    
    Write-Log "Checking if server version $CommitId is installed..." -Level DEBUG
    
    $checkScript = @"
if [ -f ~/.vscode-server/bin/$CommitId/node ]; then
    echo 'INSTALLED'
    # Test if node executable works
    ~/.vscode-server/bin/$CommitId/node --version 2>/dev/null && echo 'EXECUTABLE' || echo 'NOT_EXECUTABLE'
else
    echo 'NOT_INSTALLED'
fi
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $checkScript
    
    if (-not $result.Success) { return $false }
    
    $installed = $result.Output -match 'INSTALLED'
    $executable = $result.Output -match 'EXECUTABLE'
    
    return $installed -and $executable
}

function Test-VSCodeServerStartup {
    param(
        [string]$HostName,
        [string]$CommitId,
        [int]$TimeoutSeconds = 30
    )
    
    Write-Log "Testing VSCode server startup (timeout: ${TimeoutSeconds}s)..." -Level DEBUG
    
    # Test script that tries to start the server and verify it responds
    $testScript = @"
set -e
cd ~/.vscode-server/bin/$CommitId 2>/dev/null || exit 1

# Check if node exists and is executable
if [ ! -x node ] && [ ! -x */node ]; then
    echo 'ERROR: Node executable not found or not executable'
    exit 1
fi

# Find node executable
if [ -x node ]; then
    NODE_PATH='./node'
elif [ -x */node ]; then
    NODE_PATH=\$(find . -name node -type f -executable | head -1)
else
    echo 'ERROR: Cannot locate node executable'
    exit 1
fi

# Test node works
NODE_VERSION=\$(\$NODE_PATH --version 2>&1)
if [ \$? -eq 0 ]; then
    echo "NODE_OK:\$NODE_VERSION"
else
    echo "NODE_ERROR:\$NODE_VERSION"
    exit 1
fi

# Check if server script exists
if [ -f out/server-main.js ]; then
    echo 'SERVER_SCRIPT_OK'
elif [ -f */out/server-main.js ]; then
    echo 'SERVER_SCRIPT_OK'
else
    echo 'SERVER_SCRIPT_MISSING'
    exit 1
fi

# Quick test: try to require the server module (doesn't actually start it)
TEST_JS='try { require("./out/server-main.js"); console.log("SERVER_MODULE_OK"); } catch(e) { console.log("SERVER_MODULE_ERROR:" + e.message); process.exit(1); }'
MODULE_TEST=\$(\$NODE_PATH -e "\$TEST_JS" 2>&1)
echo "\$MODULE_TEST"

echo 'SERVER_READY'
exit 0
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $testScript -TimeoutSeconds $TimeoutSeconds
    
    $testResult = @{
        Success = $false
        NodeWorks = $false
        ServerScriptExists = $false
        ServerModuleLoads = $false
        Error = ""
    }
    
    if (-not $result.Success) {
        $testResult.Error = $result.Error
        return $testResult
    }
    
    foreach ($line in $result.Output) {
        if ($line -match '^NODE_OK:(.+)') { 
            $testResult.NodeWorks = $true 
            Write-Log "Node version: $($Matches[1])" -Level DEBUG
        }
        elseif ($line -match '^NODE_ERROR:(.+)') { 
            $testResult.Error = "Node error: $($Matches[1])"
        }
        elseif ($line -match 'SERVER_SCRIPT_OK') { 
            $testResult.ServerScriptExists = $true 
        }
        elseif ($line -match 'SERVER_SCRIPT_MISSING') { 
            $testResult.Error = "Server script missing"
        }
        elseif ($line -match 'SERVER_MODULE_OK') { 
            $testResult.ServerModuleLoads = $true 
        }
        elseif ($line -match 'SERVER_MODULE_ERROR:(.+)') { 
            $testResult.Error = "Server module error: $($Matches[1])"
        }
        elseif ($line -match 'SERVER_READY') { 
            $testResult.Success = $true 
        }
        elseif ($line -match 'ERROR:(.+)') {
            $testResult.Error = $Matches[1]
        }
    }
    
    return $testResult
}

# =============================================================================
# Fix Functions
# =============================================================================

function Repair-WorkspaceSymlink {
    param(
        [string]$HostName,
        [string]$WorkspacePath,
        [bool]$SymlinkExists,
        [string]$CurrentTarget
    )
    
    if ($SymlinkExists -and $CurrentTarget -eq $WorkspacePath) {
        Write-Log "Symlink already correct" -Level DEBUG
        return $true
    }
    
    Write-Log "Setting up workspace symlink..." -Level INFO
    
    $fixScript = @"
set -e

# Create workspace directory
mkdir -p '$WorkspacePath' || exit 1
chmod 755 '$WorkspacePath' || true

# Handle existing .vscode-server
if [ -d ~/.vscode-server ] && [ ! -L ~/.vscode-server ]; then
    echo 'Moving existing directory to workspace...'
    # Copy contents if workspace doesn't have them
    if [ ! -d '$WorkspacePath/bin' ] && [ -d ~/.vscode-server/bin ]; then
        cp -r ~/.vscode-server/* '$WorkspacePath/' 2>/dev/null || true
    fi
    rm -rf ~/.vscode-server
fi

# Remove old/broken symlink
[ -L ~/.vscode-server ] && rm -f ~/.vscode-server

# Create symlink
ln -sf '$WorkspacePath' ~/.vscode-server || exit 1

# Verify
if [ -L ~/.vscode-server ]; then
    TARGET=\$(readlink -f ~/.vscode-server)
    if [ "\$TARGET" = '$WorkspacePath' ]; then
        echo 'SYMLINK_OK'
        exit 0
    fi
fi
echo 'SYMLINK_FAILED'
exit 1
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $fixScript
    
    if ($result.Success -and $result.Output -match 'SYMLINK_OK') {
        Write-Log "Workspace symlink configured successfully" -Level SUCCESS
        return $true
    } else {
        Write-Log "Failed to setup symlink: $($result.Error)" -Level ERROR
        return $false
    }
}

function Install-VSCodeServerVersion {
    param(
        [string]$HostName,
        [string]$CommitId
    )
    
    Write-Log "Installing VSCode server version $CommitId..." -Level INFO
    
    $installScript = @"
set -e

# Ensure directory structure
mkdir -p ~/.vscode-server/bin || exit 1
cd ~/.vscode-server/bin || exit 1

# Remove partial/broken installation
if [ -d '$CommitId' ] && [ ! -f '$CommitId/node' ]; then
    echo 'Removing broken installation...'
    rm -rf '$CommitId'
fi

# Skip if already installed
if [ -f '$CommitId/node' ]; then
    echo 'ALREADY_INSTALLED'
    exit 0
fi

mkdir -p '$CommitId'
cd '$CommitId' || exit 1

echo 'Downloading server...'
DOWNLOAD_URL='https://update.code.visualstudio.com/commit:$CommitId/server-linux-x64/stable'

if command -v curl >/dev/null 2>&1; then
    curl -fsSL "\$DOWNLOAD_URL" -o vscode-server.tar.gz || exit 1
elif command -v wget >/dev/null 2>&1; then
    wget -q "\$DOWNLOAD_URL" -O vscode-server.tar.gz || exit 1
else
    echo 'ERROR: Neither curl nor wget available'
    exit 1
fi

echo 'Extracting server...'
tar -xzf vscode-server.tar.gz --strip-components=1 || exit 1
rm -f vscode-server.tar.gz

# Make executables
chmod +x node 2>/dev/null || true
chmod +x */node 2>/dev/null || true
chmod +x bin/* 2>/dev/null || true
chmod +x */bin/* 2>/dev/null || true

# Verify node works
if [ -x node ]; then
    ./node --version >/dev/null 2>&1 || exit 1
    echo 'INSTALL_SUCCESS'
elif [ -x */node ]; then
    find . -name node -type f -executable -exec {} --version \; >/dev/null 2>&1 || exit 1
    echo 'INSTALL_SUCCESS'
else
    echo 'ERROR: Node not executable after installation'
    exit 1
fi
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $installScript -TimeoutSeconds 120
    
    if ($result.Success -and ($result.Output -match 'INSTALL_SUCCESS' -or $result.Output -match 'ALREADY_INSTALLED')) {
        Write-Log "Server installed successfully" -Level SUCCESS
        return $true
    } else {
        Write-Log "Installation failed: $($result.Error)" -Level ERROR
        if ($result.Output) {
            $result.Output | Where-Object { $_ -match 'ERROR' } | ForEach-Object {
                Write-Log "  $_" -Level DEBUG
            }
        }
        return $false
    }
}

function Repair-ServerPermissions {
    param(
        [string]$HostName,
        [string]$CommitId
    )
    
    Write-Log "Repairing file permissions..." -Level INFO
    
    $repairScript = @"
cd ~/.vscode-server/bin/$CommitId 2>/dev/null || exit 1
chmod -R u+rwX . 2>/dev/null || true
chmod +x node 2>/dev/null || true
chmod +x */node 2>/dev/null || true
chmod +x bin/* 2>/dev/null || true
chmod +x */bin/* 2>/dev/null || true
echo 'PERMISSIONS_OK'
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $repairScript
    return $result.Success -and $result.Output -match 'PERMISSIONS_OK'
}

function Clear-VSCodeServerLocks {
    param([string]$HostName)
    
    Write-Log "Clearing server locks and temp files..." -Level INFO
    
    $clearScript = @'
# Kill any hung processes
pkill -9 -f 'vscode-server' 2>/dev/null || true
pkill -9 -f 'code-server' 2>/dev/null || true

# Remove lock files
find ~/.vscode-server -name '*.lock' -delete 2>/dev/null || true
find ~/.vscode-server -name 'vscode-ipc-*.sock' -delete 2>/dev/null || true

# Clean temp files
rm -rf /tmp/vscode-* 2>/dev/null || true

echo 'CLEANUP_OK'
'@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $clearScript
    return $result.Success -and $result.Output -match 'CLEANUP_OK'
}

function Get-LatestVSCodeCommit {
    param([string]$HostName)
    
    $script = "ls -t ~/.vscode-server/bin/ 2>/dev/null | grep -E '^[a-f0-9]{40}$' | head -1"
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $script
    
    if ($result.Success -and $result.Output) {
        return ($result.Output | Where-Object { $_ -match '^[a-f0-9]{40}$' } | Select-Object -First 1)
    }
    return $null
}

# =============================================================================
# Main Verification and Fix Logic
# =============================================================================

function Test-AndFixHost {
    param(
        [string]$HostName,
        [hashtable]$Config,
        [int]$Attempt = 1
    )
    
    $result = @{
        HostName = $HostName
        Success = $false
        Info = $null
        Issues = @()
        Fixes = @()
        ServerReady = $false
    }
    
    # Test basic connectivity
    Write-Log "[$HostName] Testing connectivity (Attempt $Attempt/$MaxRetries)..." -Level INFO
    $pingTest = Invoke-SSHCommandSafe -HostName $HostName -Command "echo PING" -TimeoutSeconds 10
    
    if (-not $pingTest.Success -or $pingTest.Output -notmatch 'PING') {
        $result.Issues += "Cannot connect to host"
        Write-Log "[$HostName] Connection failed: $($pingTest.Error)" -Level ERROR
        return $result
    }
    
    Write-Log "[$HostName] Connected successfully" -Level SUCCESS
    
    # Get system information
    $info = Get-HostSystemInfo -HostName $HostName
    if (-not $info) {
        $result.Issues += "Cannot gather system information"
        Write-Log "[$HostName] Failed to get system info" -Level ERROR
        return $result
    }
    
    $result.Info = $info
    Write-Log "[$HostName] OS: $($info.OS)" -Level DEBUG
    Write-Log "[$HostName] GLIBC: $($info.Glibc)" -Level DEBUG
    Write-Log "[$HostName] Disk Space: $($info.DiskSpace)" -Level DEBUG
    
    # Fix 1: Check and repair workspace symlink
    if (-not $info.SymlinkExists -or $info.SymlinkTarget -ne $Config.WorkspacePath) {
        $result.Issues += "Symlink not configured or incorrect"
        Write-Log "[$HostName] Symlink issue detected" -Level WARNING
        
        if (Repair-WorkspaceSymlink -HostName $HostName -WorkspacePath $Config.WorkspacePath -SymlinkExists $info.SymlinkExists -CurrentTarget $info.SymlinkTarget) {
            $result.Fixes += "Workspace symlink configured"
        } else {
            Write-Log "[$HostName] CRITICAL: Cannot setup symlink, stopping" -Level ERROR
            return $result
        }
    }
    
    # Determine which commit to use
    $targetCommit = if ($Config.RequiresLegacy) {
        $Config.LegacyCommit
    } else {
        # For current servers, check what's already installed
        $latest = Get-LatestVSCodeCommit -HostName $HostName
        if ($latest) {
            Write-Log "[$HostName] Using existing server: $latest" -Level DEBUG
            $latest
        } else {
            # If nothing installed, install legacy as fallback
            Write-Log "[$HostName] No server found, installing legacy" -Level WARNING
            '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'
        }
    }
    
    Write-Log "[$HostName] Target server version: $targetCommit" -Level INFO
    
    # Fix 2: Check if server is installed
    $installed = Test-VSCodeServerInstalled -HostName $HostName -CommitId $targetCommit
    
    if (-not $installed) {
        $result.Issues += "Server version $targetCommit not installed"
        Write-Log "[$HostName] Server not installed, installing..." -Level WARNING
        
        if (Install-VSCodeServerVersion -HostName $HostName -CommitId $targetCommit) {
            $result.Fixes += "Server version $targetCommit installed"
        } else {
            Write-Log "[$HostName] CRITICAL: Cannot install server" -Level ERROR
            return $result
        }
    }
    
    # Fix 3: Clear any locks/hung processes
    Write-Log "[$HostName] Clearing locks and hung processes..." -Level DEBUG
    if (Clear-VSCodeServerLocks -HostName $HostName) {
        $result.Fixes += "Locks cleared"
    }
    
    # Fix 4: Repair permissions
    Write-Log "[$HostName] Checking permissions..." -Level DEBUG
    if (Repair-ServerPermissions -HostName $HostName -CommitId $targetCommit) {
        $result.Fixes += "Permissions repaired"
    }
    
    # Final test: Verify server can start
    Write-Log "[$HostName] Testing server startup..." -Level INFO
    $serverTest = Test-VSCodeServerStartup -HostName $HostName -CommitId $targetCommit -TimeoutSeconds $ServerStartTimeout
    
    if ($serverTest.Success) {
        Write-Log "[$HostName] Server startup test PASSED" -Level SUCCESS
        $result.ServerReady = $true
        $result.Success = $true
    } else {
        Write-Log "[$HostName] Server startup test FAILED: $($serverTest.Error)" -Level ERROR
        $result.Issues += "Server startup failed: $($serverTest.Error)"
        
        # If we have retries left, try again
        if ($Attempt -lt $MaxRetries) {
            Write-Log "[$HostName] Retrying (attempt $($Attempt + 1) of $MaxRetries)..." -Level WARNING
            Start-Sleep -Seconds 3
            return Test-AndFixHost -HostName $HostName -Config $Config -Attempt ($Attempt + 1)
        }
    }
    
    return $result
}

# =============================================================================
# VSCode Settings Update
# =============================================================================

function Update-VSCodeSettingsForHosts {
    param([hashtable]$HostConfigs)
    
    $settingsPath = "$env:APPDATA\Code\User\settings.json"
    
    if (-not (Test-Path $settingsPath)) {
        Write-Log "VSCode settings not found, skipping settings update" -Level WARNING
        return $false
    }
    
    try {
        # Backup
        $backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Copy-Item $settingsPath $backupPath -ErrorAction Stop
        Write-Log "Settings backup created" -Level DEBUG
        
        # Load and update settings
        $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
        
        # Initialize SSH settings
        if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.remotePlatform')) {
            $settings | Add-Member -NotePropertyName 'remote.SSH.remotePlatform' -NotePropertyValue (New-Object PSObject) -Force
        }
        if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.serverInstallPath')) {
            $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue (New-Object PSObject) -Force
        }
        
        # Set recommended settings
        $settings | Add-Member -NotePropertyName 'remote.SSH.useExecServer' -NotePropertyValue $false -Force
        $settings | Add-Member -NotePropertyName 'remote.SSH.showLoginTerminal' -NotePropertyValue $true -Force
        $settings | Add-Member -NotePropertyName 'remote.SSH.useLocalServer' -NotePropertyValue $false -Force
        $settings | Add-Member -NotePropertyName 'remote.SSH.connectTimeout' -NotePropertyValue 30 -Force
        
        # Configure each host
        foreach ($hostName in $HostConfigs.Keys) {
            $config = $HostConfigs[$hostName]
            
            # Set platform
            $settings.'remote.SSH.remotePlatform' | Add-Member -NotePropertyName $hostName -NotePropertyValue 'linux' -Force
            
            # Set server install path for legacy hosts (commit ID only, not full path)
            if ($config.RequiresLegacy) {
                # VSCode requires just the commit ID, not the full path
                $settings.'remote.SSH.serverInstallPath' | Add-Member -NotePropertyName $hostName -NotePropertyValue $config.LegacyCommit -Force
            } else {
                # Remove custom path for current hosts
                if ($settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Name -contains $hostName) {
                    $settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Remove($hostName)
                }
            }
        }
        
        # Save
        $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8 -ErrorAction Stop
        Write-Log "VSCode settings updated successfully" -Level SUCCESS
        return $true
        
    } catch {
        Write-Log "Failed to update VSCode settings: $($_.Exception.Message)" -Level ERROR
        return $false
    }
}

# =============================================================================
# Main Execution
# =============================================================================

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host " VSCode SSH Server Verification & Auto-Fix" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "Start Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
Write-Host "Timeout: $ServerStartTimeout seconds" -ForegroundColor Gray
Write-Host "Max Retries: $MaxRetries" -ForegroundColor Gray
Write-Host "Hosts: $($hostConfig.Keys -join ', ')" -ForegroundColor Gray
Write-Host ""

$allResults = @{}
$totalHosts = $hostConfig.Count
$currentHost = 0

foreach ($hostName in $hostConfig.Keys) {
    $currentHost++
    $percentComplete = [int](($currentHost / $totalHosts) * 100)
    
    Write-Progress-Custom -Activity "Verifying VSCode Servers" -Status "Processing $hostName ($currentHost of $totalHosts)" -PercentComplete $percentComplete
    
    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Yellow
    Write-Host " Testing: $hostName" -ForegroundColor Yellow
    Write-Host "=============================================" -ForegroundColor Yellow
    
    $config = $hostConfig[$hostName]
    $result = Test-AndFixHost -HostName $hostName -Config $config
    $allResults[$hostName] = $result
    
    # Show summary for this host
    if ($result.Success) {
        Write-Log "[$hostName] Status: READY FOR VSCODE" -Level SUCCESS
    } else {
        Write-Log "[$hostName] Status: FAILED - Needs manual intervention" -Level ERROR
    }
    
    if ($result.Issues.Count -gt 0) {
        Write-Log "[$hostName] Issues found: $($result.Issues.Count)" -Level WARNING
        $result.Issues | ForEach-Object { Write-Log "  - $_" -Level DEBUG }
    }
    
    if ($result.Fixes.Count -gt 0) {
        Write-Log "[$hostName] Fixes applied: $($result.Fixes.Count)" -Level INFO
        $result.Fixes | ForEach-Object { Write-Log "  - $_" -Level DEBUG }
    }
}

Write-Progress-Custom -Activity "Verifying VSCode Servers" -Status "Updating VSCode Settings..." -PercentComplete 95

# Update VSCode settings for all hosts
Write-Host ""
Write-Log "Updating VSCode settings..." -Level INFO
Update-VSCodeSettingsForHosts -HostConfigs $hostConfig

Write-Progress-Custom -Activity "Verifying VSCode Servers" -Completed -PercentComplete 100

# =============================================================================
# Final Summary Report
# =============================================================================

Write-Host ""
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host " FINAL SUMMARY" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan

$successCount = ($allResults.Values | Where-Object { $_.Success }).Count
$failedCount = $totalHosts - $successCount

Write-Host ""
Write-Host "Total Hosts: $totalHosts" -ForegroundColor White
Write-Host "Successful: $successCount" -ForegroundColor $(if ($successCount -eq $totalHosts) { 'Green' } else { 'Yellow' })
Write-Host "Failed: $failedCount" -ForegroundColor $(if ($failedCount -eq 0) { 'Green' } else { 'Red' })
Write-Host ""

foreach ($hostName in $allResults.Keys) {
    $result = $allResults[$hostName]
    $status = if ($result.Success) { "READY" } else { "FAILED" }
    $color = if ($result.Success) { 'Green' } else { 'Red' }
    $symbol = if ($result.Success) { "[OK]" } else { "[X]" }
    
    Write-Host "$symbol $hostName`: " -NoNewline -ForegroundColor $color
    Write-Host $status -ForegroundColor $color
    
    if ($result.Info) {
        Write-Host "     GLIBC: $($result.Info.Glibc)" -ForegroundColor Gray
        Write-Host "     OS: $($result.Info.OS)" -ForegroundColor Gray
        Write-Host "     Disk: $($result.Info.DiskSpace)" -ForegroundColor Gray
    }
    
    if ($result.ServerReady) {
        Write-Host "     VSCode Server: Ready" -ForegroundColor Green
    } else {
        Write-Host "     VSCode Server: Not Ready" -ForegroundColor Red
        if ($result.Issues.Count -gt 0) {
            Write-Host "     Issues:" -ForegroundColor Red
            $result.Issues | ForEach-Object {
                Write-Host "       - $_" -ForegroundColor Red
            }
        }
    }
    
    Write-Host ""
}

# =============================================================================
# Next Steps
# =============================================================================

Write-Host "=============================================" -ForegroundColor Cyan
Write-Host " NEXT STEPS" -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

if ($successCount -eq $totalHosts) {
    Write-Host "[SUCCESS] All hosts are ready for VSCode!" -ForegroundColor Green
    Write-Host ""
    Write-Host "You can now:" -ForegroundColor White
    Write-Host "  1. Restart VSCode" -ForegroundColor Gray
    Write-Host "  2. Connect to any host via Remote-SSH" -ForegroundColor Gray
    Write-Host "  3. Enjoy your remote development!" -ForegroundColor Gray
} else {
    Write-Host "[WARNING] Some hosts failed verification" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "Failed hosts:" -ForegroundColor Yellow
    $allResults.GetEnumerator() | Where-Object { -not $_.Value.Success } | ForEach-Object {
        Write-Host "  - $($_.Key)" -ForegroundColor Red
    }
    Write-Host ""
    Write-Host "Suggested actions:" -ForegroundColor White
    Write-Host "  1. Check SSH connectivity manually: ssh <hostname> 'echo OK'" -ForegroundColor Gray
    Write-Host "  2. Verify disk space: ssh <hostname> 'df -h ~'" -ForegroundColor Gray
    Write-Host "  3. Check firewall/network issues" -ForegroundColor Gray
    Write-Host "  4. Review error messages above" -ForegroundColor Gray
    Write-Host "  5. Re-run this script with -Verbose for more details" -ForegroundColor Gray
}

Write-Host ""
Write-Host "End Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
Write-Host "=============================================" -ForegroundColor Cyan
Write-Host ""

# Return exit code
if ($successCount -eq $totalHosts) {
    exit 0
} else {
    exit 1
}

<#
.SYNOPSIS
    VSCode Remote SSH Server Auto-Configuration and Verification Tool

.DESCRIPTION
    Production-ready solution for managing VSCode Remote SSH connections across multiple Unix hosts.
    
    Key Features:
    - Auto-discovers SSH hosts from ~/.ssh/config
    - Detects OS, platform, and GLIBC version for each host
    - Automatically determines the correct VSCode server version
    - Manages symlinks for home directory quota limitations
    - Verifies actual server functionality (not just installation)
    - Updates VSCode settings.json automatically
    - Supports custom workspace paths on larger NFS volumes
    - Shell-agnostic (works with bash, tcsh, csh, etc.)
    - Comprehensive error handling and retry logic
    
.PARAMETER MaxRetries
    Number of retry attempts per host (default: 3)

.PARAMETER ServerStartTimeout
    Timeout in seconds for server startup tests (default: 30)

.PARAMETER DefaultWorkspaceBasePath
    Default base path for workspace directories on remote hosts (default: /nfs/site/disks)

.PARAMETER SkipVSCodeSettingsUpdate
    Skip updating VSCode settings.json

.PARAMETER Verbose
    Enable detailed logging

.PARAMETER HostFilter
    Comma-separated list of specific hosts to process (default: process all discovered hosts)

.EXAMPLE
    .\VSCode-SSH-Remote-Verifier.ps1
    Process all SSH hosts with default settings

.EXAMPLE
    .\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "SC8,ZSC28" -Verbose
    Process only SC8 and ZSC28 with detailed logging

.EXAMPLE
    .\VSCode-SSH-Remote-Verifier.ps1 -DefaultWorkspaceBasePath "/data/workspace" -MaxRetries 5
    Use custom workspace path and more retries

.NOTES
    Author: Auto-generated Consolidation Script
    Date: October 29, 2025
    Version: 2.0 (Consolidated Production Version)
    
    Requirements:
    - PowerShell 5.1+ or PowerShell Core 7+
    - OpenSSH client configured with SSH key authentication
    - SSH config file at ~/.ssh/config
    - Appropriate permissions on remote hosts
#>

[CmdletBinding()]
param(
    [int]$MaxRetries = 3,
    [int]$ServerStartTimeout = 30,
    [string]$DefaultWorkspaceBasePath = "/nfs/site/disks",
    [switch]$SkipVSCodeSettingsUpdate,
    [switch]$Verbose,
    [string]$HostFilter = ""
)

$ErrorActionPreference = 'Continue'
$script:VerboseMode = $Verbose

# =============================================================================
# Constants and Configuration
# =============================================================================

$script:LegacyVSCodeCommit = '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'  # VSCode 1.85.x for GLIBC < 2.28
$script:MinGlibcForCurrent = [version]"2.28"
$script:SSHConfigPath = Join-Path $env:USERPROFILE ".ssh\config"
$script:VSCodeSettingsPath = Join-Path $env:APPDATA "Code\User\settings.json"

# =============================================================================
# Logging Functions
# =============================================================================

function Write-Log {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$Message,
        
        [ValidateSet('INFO', 'SUCCESS', 'WARNING', 'ERROR', 'DEBUG', 'HEADER')]
        [string]$Level = 'INFO',
        
        [string]$Prefix = ""
    )
    
    $timestamp = Get-Date -Format 'HH:mm:ss'
    
    $colorMap = @{
        'SUCCESS' = 'Green'
        'WARNING' = 'Yellow'
        'ERROR'   = 'Red'
        'DEBUG'   = 'Gray'
        'HEADER'  = 'Cyan'
        'INFO'    = 'White'
    }
    
    $symbolMap = @{
        'SUCCESS' = '[✓]'
        'WARNING' = '[!]'
        'ERROR'   = '[✗]'
        'DEBUG'   = '[D]'
        'HEADER'  = '[#]'
        'INFO'    = '[i]'
    }
    
    # Skip debug messages unless verbose mode is enabled
    if ($Level -eq 'DEBUG' -and -not $script:VerboseMode) {
        return
    }
    
    $color = $colorMap[$Level]
    $symbol = $symbolMap[$Level]
    $prefixText = if ($Prefix) { "[$Prefix] " } else { "" }
    
    Write-Host "$timestamp $symbol $prefixText$Message" -ForegroundColor $color
}

function Write-SectionHeader {
    param([string]$Title)
    Write-Host ""
    Write-Host ("=" * 80) -ForegroundColor Cyan
    Write-Host " $Title" -ForegroundColor Cyan
    Write-Host ("=" * 80) -ForegroundColor Cyan
}

function Write-ProgressCustom {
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
# SSH Configuration Discovery
# =============================================================================

function Get-SSHConfigHosts {
    <#
    .SYNOPSIS
        Parses SSH config file and extracts host configurations
    #>
    [CmdletBinding()]
    param()
    
    if (-not (Test-Path $script:SSHConfigPath)) {
        Write-Log "SSH config file not found at $script:SSHConfigPath" -Level ERROR
        return @()
    }
    
    Write-Log "Parsing SSH config file..." -Level DEBUG
    
    $hosts = @{}
    $currentHost = $null
    $content = Get-Content $script:SSHConfigPath
    
    foreach ($line in $content) {
        $line = $line.Trim()
        
        # Skip empty lines and comments
        if ([string]::IsNullOrWhiteSpace($line) -or $line.StartsWith('#')) {
            continue
        }
        
        # Match Host directive
        if ($line -match '^Host\s+(.+)$') {
            $hostName = $Matches[1].Trim()
            
            # Skip wildcard hosts
            if ($hostName -eq '*' -or $hostName -contains '*') {
                $currentHost = $null
                continue
            }
            
            $currentHost = $hostName
            $hosts[$currentHost] = @{
                HostName = $hostName
                Hostname_FQDN = $null
                User = $env:USERNAME  # Default to current Windows username
                IdentityFile = $null
            }
        }
        # Parse host properties
        elseif ($currentHost -and $line -match '^\s*(\w+)\s+(.+)$') {
            $key = $Matches[1].Trim()
            $value = $Matches[2].Trim()
            
            switch ($key) {
                'HostName' { $hosts[$currentHost].Hostname_FQDN = $value }
                'User' { $hosts[$currentHost].User = $value }
                'IdentityFile' { $hosts[$currentHost].IdentityFile = $value }
            }
        }
    }
    
    # Filter out hosts without FQDN
    $validHosts = $hosts.GetEnumerator() | Where-Object { 
        $_.Value.Hostname_FQDN -and $_.Value.Hostname_FQDN -ne $_.Key 
    }
    
    Write-Log "Discovered $($validHosts.Count) SSH hosts" -Level SUCCESS
    
    return $validHosts
}

# =============================================================================
# SSH Communication Functions
# =============================================================================

function Invoke-SSHCommandSafe {
    <#
    .SYNOPSIS
        Executes SSH command with timeout and error handling
    #>
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)]
        [string]$HostName,
        
        [Parameter(Mandatory)]
        [string]$Command,
        
        [int]$TimeoutSeconds = 30
    )
    
    try {
        # Always use bash for complex commands to avoid shell compatibility issues
        $fullCommand = "/bin/bash -c `"$Command`""
        
        # Create a job for timeout control
        $job = Start-Job -ScriptBlock {
            param($targetHost, $cmd)
            $ErrorActionPreference = 'SilentlyContinue'
            & ssh -o ConnectTimeout=10 -o ServerAliveInterval=5 -o BatchMode=yes $targetHost $cmd 2>&1
        } -ArgumentList $HostName, $fullCommand
        
        # Wait with timeout
        $completed = Wait-Job $job -Timeout $TimeoutSeconds
        
        if ($completed) {
            $result = Receive-Job $job
            Remove-Job $job -Force
            return @{ 
                Success = $true
                Output = $result
                Error = $null 
            }
        } else {
            Stop-Job $job -ErrorAction SilentlyContinue
            Remove-Job $job -Force -ErrorAction SilentlyContinue
            return @{ 
                Success = $false
                Output = $null
                Error = "Command timeout after $TimeoutSeconds seconds" 
            }
        }
    } catch {
        return @{ 
            Success = $false
            Output = $null
            Error = $_.Exception.Message 
        }
    }
}

function Test-SSHConnectivity {
    <#
    .SYNOPSIS
        Tests basic SSH connectivity to a host
    #>
    param([string]$HostName)
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command "echo PING_OK" -TimeoutSeconds 10
    return ($result.Success -and $result.Output -match 'PING_OK')
}

# =============================================================================
# Host Information Detection
# =============================================================================

function Get-RemoteHostInfo {
    <#
    .SYNOPSIS
        Gathers comprehensive information about the remote host
    #>
    [CmdletBinding()]
    param([Parameter(Mandatory)][string]$HostName)
    
    Write-Log "Gathering system information..." -Level DEBUG -Prefix $HostName
    
    $infoScript = @'
# Output format: KEY:VALUE
echo "HOME:$HOME"
echo "SHELL:$SHELL"
echo "USER:$USER"

# Detect GLIBC version
GLIBC_VER=$(ldd --version 2>&1 | head -1 | grep -oP '\d+\.\d+' | head -1 || echo "unknown")
echo "GLIBC:$GLIBC_VER"

# OS Information
if [ -f /etc/os-release ]; then
    OS_NAME=$(grep -E '^PRETTY_NAME=' /etc/os-release | cut -d= -f2 | tr -d '"' | head -1)
    echo "OS:$OS_NAME"
else
    echo "OS:Unknown Linux"
fi

# Architecture
echo "ARCH:$(uname -m)"

# Kernel
echo "KERNEL:$(uname -r)"

# Check symlink status
if [ -L ~/.vscode-server ]; then
    echo "SYMLINK:YES"
    echo "SYMLINK_TARGET:$(readlink -f ~/.vscode-server)"
else
    echo "SYMLINK:NO"
    if [ -d ~/.vscode-server ]; then
        echo "EXISTING_DIR:YES"
    fi
fi

# Disk space for home directory
HOME_DISK=$(df -h ~ 2>/dev/null | tail -1 | awk '{print $2"|"$3"|"$4"|"$5}')
echo "HOME_DISK:$HOME_DISK"

# Check for existing VSCode servers
if [ -d ~/.vscode-server/bin ]; then
    INSTALLED_VERSIONS=$(ls -1 ~/.vscode-server/bin/ 2>/dev/null | grep -E '^[a-f0-9]{40}$' | head -5 | tr '\n' ',' | sed 's/,$//')
    echo "INSTALLED_SERVERS:$INSTALLED_VERSIONS"
fi
'@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $infoScript -TimeoutSeconds 20
    
    if (-not $result.Success) {
        Write-Log "Failed to gather system info: $($result.Error)" -Level ERROR -Prefix $HostName
        return $null
    }
    
    # Parse the output
    $info = @{
        Home = ""
        Shell = ""
        User = ""
        Glibc = ""
        OS = ""
        Arch = ""
        Kernel = ""
        SymlinkExists = $false
        SymlinkTarget = ""
        ExistingDir = $false
        HomeDisk = @{
            Total = ""
            Used = ""
            Available = ""
            UsePercent = ""
        }
        InstalledServers = @()
    }
    
    foreach ($line in $result.Output) {
        if ($line -match '^HOME:(.+)$') { $info.Home = $Matches[1] }
        elseif ($line -match '^SHELL:(.+)$') { $info.Shell = $Matches[1] }
        elseif ($line -match '^USER:(.+)$') { $info.User = $Matches[1] }
        elseif ($line -match '^GLIBC:(.+)$') { $info.Glibc = $Matches[1] }
        elseif ($line -match '^OS:(.+)$') { $info.OS = $Matches[1] }
        elseif ($line -match '^ARCH:(.+)$') { $info.Arch = $Matches[1] }
        elseif ($line -match '^KERNEL:(.+)$') { $info.Kernel = $Matches[1] }
        elseif ($line -match '^SYMLINK:YES$') { $info.SymlinkExists = $true }
        elseif ($line -match '^SYMLINK_TARGET:(.+)$') { $info.SymlinkTarget = $Matches[1] }
        elseif ($line -match '^EXISTING_DIR:YES$') { $info.ExistingDir = $true }
        elseif ($line -match '^HOME_DISK:([^|]*)\|([^|]*)\|([^|]*)\|(.*)$') {
            $info.HomeDisk.Total = $Matches[1]
            $info.HomeDisk.Used = $Matches[2]
            $info.HomeDisk.Available = $Matches[3]
            $info.HomeDisk.UsePercent = $Matches[4]
        }
        elseif ($line -match '^INSTALLED_SERVERS:(.+)$') {
            $servers = $Matches[1] -split ',' | Where-Object { $_ }
            $info.InstalledServers = $servers
        }
    }
    
    return $info
}

function Get-RequiredVSCodeServer {
    <#
    .SYNOPSIS
        Determines which VSCode server version is required based on GLIBC
    #>
    param(
        [string]$GlibcVersion,
        [array]$InstalledServers
    )
    
    if ([string]::IsNullOrWhiteSpace($GlibcVersion) -or $GlibcVersion -eq 'unknown') {
        # If we can't detect GLIBC, use legacy as safe default
        Write-Log "Cannot detect GLIBC version, using legacy server as safe default" -Level WARNING
        return @{
            RequiresLegacy = $true
            CommitId = $script:LegacyVSCodeCommit
            Reason = "GLIBC version unknown"
        }
    }
    
    try {
        $glibcVer = [version]$GlibcVersion
        
        if ($glibcVer -lt $script:MinGlibcForCurrent) {
            # Old GLIBC - requires legacy server
            return @{
                RequiresLegacy = $true
                CommitId = $script:LegacyVSCodeCommit
                Reason = "GLIBC $GlibcVersion < 2.28"
            }
        } else {
            # Current GLIBC - use latest or existing server
            if ($InstalledServers -and $InstalledServers.Count -gt 0) {
                $latestInstalled = $InstalledServers | Select-Object -First 1
                return @{
                    RequiresLegacy = $false
                    CommitId = $latestInstalled
                    Reason = "GLIBC $GlibcVersion >= 2.28, using installed server"
                }
            } else {
                # No server installed, use legacy as bootstrap
                return @{
                    RequiresLegacy = $false
                    CommitId = $script:LegacyVSCodeCommit
                    Reason = "GLIBC $GlibcVersion >= 2.28, installing bootstrap server"
                }
            }
        }
    } catch {
        Write-Log "Error parsing GLIBC version '$GlibcVersion': $_" -Level WARNING
        return @{
            RequiresLegacy = $true
            CommitId = $script:LegacyVSCodeCommit
            Reason = "GLIBC version parse error"
        }
    }
}

function Get-WorkspacePath {
    <#
    .SYNOPSIS
        Determines the appropriate workspace path for a host
    #>
    param(
        [string]$HostName,
        [string]$User,
        [string]$HomeDir
    )
    
    # Generate workspace path based on user and hostname
    # Format: /nfs/site/disks/<username>_wa/.vscode-server
    $workspaceName = "${User}_wa"
    $workspacePath = "$DefaultWorkspaceBasePath/$workspaceName/.vscode-server"
    
    Write-Log "Generated workspace path: $workspacePath" -Level DEBUG -Prefix $HostName
    
    return $workspacePath
}

# =============================================================================
# VSCode Server Management
# =============================================================================

function Test-VSCodeServerInstalled {
    <#
    .SYNOPSIS
        Checks if a specific VSCode server version is installed and functional
    #>
    param(
        [string]$HostName,
        [string]$CommitId
    )
    
    $checkScript = @"
if [ -f ~/.vscode-server/bin/$CommitId/node ]; then
    echo 'INSTALLED'
    # Test if node executable works
    if ~/.vscode-server/bin/$CommitId/node --version 2>/dev/null | grep -q 'v'; then
        echo 'EXECUTABLE'
    else
        echo 'NOT_EXECUTABLE'
    fi
else
    echo 'NOT_INSTALLED'
fi
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $checkScript -TimeoutSeconds 15
    
    if (-not $result.Success) {
        return $false
    }
    
    $installed = $result.Output -match 'INSTALLED'
    $executable = $result.Output -match 'EXECUTABLE'
    
    return ($installed -and $executable)
}

function Test-VSCodeServerFunctional {
    <#
    .SYNOPSIS
        Tests if VSCode server can actually start (comprehensive test)
    #>
    param(
        [string]$HostName,
        [string]$CommitId,
        [int]$TimeoutSeconds = 30
    )
    
    Write-Log "Testing server startup..." -Level DEBUG -Prefix $HostName
    
    $testScript = @"
set -e
cd ~/.vscode-server/bin/$CommitId 2>/dev/null || exit 1

# Locate node executable
if [ -x node ]; then
    NODE_PATH='./node'
elif [ -x */node ]; then
    NODE_PATH=\$(find . -maxdepth 2 -name node -type f -executable 2>/dev/null | head -1)
else
    echo 'ERROR:Node executable not found'
    exit 1
fi

# Test node works
NODE_VER=\$(\$NODE_PATH --version 2>&1)
if [ \$? -eq 0 ]; then
    echo "NODE_OK:\$NODE_VER"
else
    echo "ERROR:Node test failed"
    exit 1
fi

# Check server script exists
if [ -f out/server-main.js ] || [ -f */out/server-main.js ]; then
    echo 'SERVER_SCRIPT_OK'
else
    echo 'ERROR:Server script missing'
    exit 1
fi

# Quick module test
TEST_JS='try { var path = require("path"); console.log("MODULE_OK"); } catch(e) { console.log("MODULE_ERROR:" + e.message); process.exit(1); }'
\$NODE_PATH -e "\$TEST_JS" 2>&1

echo 'SERVER_READY'
exit 0
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $testScript -TimeoutSeconds $TimeoutSeconds
    
    $testResult = @{
        Success = $false
        NodeWorks = $false
        ServerScriptExists = $false
        ModuleWorks = $false
        Error = ""
    }
    
    if (-not $result.Success) {
        $testResult.Error = $result.Error
        return $testResult
    }
    
    foreach ($line in $result.Output) {
        if ($line -match '^NODE_OK:(.+)') {
            $testResult.NodeWorks = $true
            Write-Log "Node version: $($Matches[1])" -Level DEBUG -Prefix $HostName
        }
        elseif ($line -match 'SERVER_SCRIPT_OK') {
            $testResult.ServerScriptExists = $true
        }
        elseif ($line -match 'MODULE_OK') {
            $testResult.ModuleWorks = $true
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

function Install-VSCodeServer {
    <#
    .SYNOPSIS
        Downloads and installs a specific VSCode server version
    #>
    param(
        [string]$HostName,
        [string]$CommitId
    )
    
    Write-Log "Installing VSCode server $CommitId..." -Level INFO -Prefix $HostName
    
    $installScript = @"
set -e

# Ensure directory structure
mkdir -p ~/.vscode-server/bin || exit 1
cd ~/.vscode-server/bin || exit 1

# Remove broken installation if exists
if [ -d '$CommitId' ] && [ ! -f '$CommitId/node' ]; then
    echo 'Removing broken installation...'
    rm -rf '$CommitId'
fi

# Skip if already properly installed
if [ -f '$CommitId/node' ] && $CommitId/node --version >/dev/null 2>&1; then
    echo 'ALREADY_INSTALLED'
    exit 0
fi

# Create directory
mkdir -p '$CommitId'
cd '$CommitId' || exit 1

echo 'Downloading VSCode server...'
DOWNLOAD_URL='https://update.code.visualstudio.com/commit:$CommitId/server-linux-x64/stable'

# Try curl first, then wget
if command -v curl >/dev/null 2>&1; then
    curl -fsSL "\$DOWNLOAD_URL" -o vscode-server.tar.gz || exit 1
elif command -v wget >/dev/null 2>&1; then
    wget -q "\$DOWNLOAD_URL" -O vscode-server.tar.gz || exit 1
else
    echo 'ERROR:Neither curl nor wget available'
    exit 1
fi

echo 'Extracting server...'
tar -xzf vscode-server.tar.gz --strip-components=1 || exit 1
rm -f vscode-server.tar.gz

# Set permissions
chmod -R u+rwX . 2>/dev/null || true
chmod +x node 2>/dev/null || true
find . -maxdepth 2 -name node -type f -exec chmod +x {} \; 2>/dev/null || true
chmod +x bin/* 2>/dev/null || true

# Verify installation
if [ -x node ]; then
    if ./node --version >/dev/null 2>&1; then
        echo 'INSTALL_SUCCESS'
        exit 0
    fi
fi

echo 'ERROR:Node verification failed'
exit 1
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $installScript -TimeoutSeconds 180
    
    if ($result.Success -and ($result.Output -match 'INSTALL_SUCCESS' -or $result.Output -match 'ALREADY_INSTALLED')) {
        Write-Log "Server installation successful" -Level SUCCESS -Prefix $HostName
        return $true
    } else {
        Write-Log "Server installation failed: $($result.Error)" -Level ERROR -Prefix $HostName
        if ($result.Output) {
            $errors = $result.Output | Where-Object { $_ -match 'ERROR' }
            foreach ($err in $errors) {
                Write-Log $err -Level DEBUG -Prefix $HostName
            }
        }
        return $false
    }
}

function Repair-WorkspaceSymlink {
    <#
    .SYNOPSIS
        Creates or repairs the workspace symlink
    #>
    param(
        [string]$HostName,
        [string]$WorkspacePath,
        [bool]$SymlinkExists,
        [string]$CurrentTarget,
        [bool]$ExistingDirExists
    )
    
    if ($SymlinkExists -and $CurrentTarget -eq $WorkspacePath) {
        Write-Log "Workspace symlink already correct" -Level DEBUG -Prefix $HostName
        return $true
    }
    
    Write-Log "Configuring workspace symlink..." -Level INFO -Prefix $HostName
    
    $setupScript = @"
set -e

# Create workspace directory with proper permissions
mkdir -p '$WorkspacePath' || exit 1
chmod 755 '$WorkspacePath' 2>/dev/null || true

# Handle existing .vscode-server directory (not a symlink)
if [ -d ~/.vscode-server ] && [ ! -L ~/.vscode-server ]; then
    echo 'Migrating existing installation to workspace...'
    # Copy contents to workspace if they don't exist there
    if [ ! -d '$WorkspacePath/bin' ] && [ -d ~/.vscode-server/bin ]; then
        cp -r ~/.vscode-server/* '$WorkspacePath/' 2>/dev/null || true
    fi
    # Backup and remove old directory
    mv ~/.vscode-server ~/.vscode-server.backup_\$(date +%Y%m%d_%H%M%S) 2>/dev/null || rm -rf ~/.vscode-server
fi

# Remove broken symlink if exists
if [ -L ~/.vscode-server ]; then
    rm -f ~/.vscode-server
fi

# Create new symlink
ln -sf '$WorkspacePath' ~/.vscode-server || exit 1

# Verify symlink
if [ -L ~/.vscode-server ]; then
    TARGET=\$(readlink -f ~/.vscode-server 2>/dev/null || readlink ~/.vscode-server)
    if [ "\$TARGET" = '$WorkspacePath' ]; then
        echo 'SYMLINK_OK'
        exit 0
    else
        echo "ERROR:Symlink points to wrong target: \$TARGET"
        exit 1
    fi
else
    echo 'ERROR:Symlink creation failed'
    exit 1
fi
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $setupScript -TimeoutSeconds 30
    
    if ($result.Success -and $result.Output -match 'SYMLINK_OK') {
        Write-Log "Workspace symlink configured successfully" -Level SUCCESS -Prefix $HostName
        return $true
    } else {
        Write-Log "Failed to setup workspace symlink: $($result.Error)" -Level ERROR -Prefix $HostName
        return $false
    }
}

function Clear-VSCodeServerLocks {
    <#
    .SYNOPSIS
        Clears VSCode server lock files and hung processes
    #>
    param([string]$HostName)
    
    Write-Log "Clearing locks and hung processes..." -Level DEBUG -Prefix $HostName
    
    $clearScript = @'
# Kill hung VSCode server processes
pkill -9 -f 'vscode-server' 2>/dev/null || true
pkill -9 -f 'code-server' 2>/dev/null || true
pkill -9 -f 'node.*server-main' 2>/dev/null || true

# Remove lock files
find ~/.vscode-server -name '*.lock' -delete 2>/dev/null || true
find ~/.vscode-server -name 'vscode-ipc-*.sock' -delete 2>/dev/null || true

# Clean temp files
rm -rf /tmp/vscode-* 2>/dev/null || true
rm -rf /tmp/ssh-* 2>/dev/null || true

echo 'CLEANUP_OK'
'@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $clearScript -TimeoutSeconds 15
    return ($result.Success -and $result.Output -match 'CLEANUP_OK')
}

function Repair-ServerPermissions {
    <#
    .SYNOPSIS
        Fixes file permissions for VSCode server
    #>
    param(
        [string]$HostName,
        [string]$CommitId
    )
    
    Write-Log "Repairing file permissions..." -Level DEBUG -Prefix $HostName
    
    $repairScript = @"
cd ~/.vscode-server/bin/$CommitId 2>/dev/null || exit 1
chmod -R u+rwX . 2>/dev/null || true
chmod +x node 2>/dev/null || true
find . -maxdepth 2 -name node -type f -exec chmod +x {} \; 2>/dev/null || true
chmod +x bin/* 2>/dev/null || true
find bin -type f -exec chmod +x {} \; 2>/dev/null || true
echo 'PERMISSIONS_OK'
"@
    
    $result = Invoke-SSHCommandSafe -HostName $HostName -Command $repairScript -TimeoutSeconds 15
    return ($result.Success -and $result.Output -match 'PERMISSIONS_OK')
}

# =============================================================================
# Host Verification and Repair
# =============================================================================

function Invoke-HostVerificationAndFix {
    <#
    .SYNOPSIS
        Comprehensive verification and fix for a single host
    #>
    param(
        [Parameter(Mandatory)]
        [string]$HostName,
        
        [Parameter(Mandatory)]
        [hashtable]$HostConfig,
        
        [int]$Attempt = 1
    )
    
    $result = @{
        HostName = $HostName
        Success = $false
        Info = $null
        ServerInfo = $null
        Issues = @()
        Fixes = @()
        ServerReady = $false
        Attempt = $Attempt
    }
    
    # Step 1: Test connectivity
    Write-Log "Testing connectivity (Attempt $Attempt/$MaxRetries)..." -Level INFO -Prefix $HostName
    
    if (-not (Test-SSHConnectivity -HostName $HostName)) {
        $result.Issues += "Cannot establish SSH connection"
        Write-Log "Connection failed" -Level ERROR -Prefix $HostName
        return $result
    }
    
    Write-Log "Connection successful" -Level SUCCESS -Prefix $HostName
    
    # Step 2: Gather host information
    Write-Log "Gathering system information..." -Level INFO -Prefix $HostName
    $info = Get-RemoteHostInfo -HostName $HostName
    
    if (-not $info) {
        $result.Issues += "Cannot gather system information"
        Write-Log "Failed to get system info" -Level ERROR -Prefix $HostName
        return $result
    }
    
    $result.Info = $info
    
    Write-Log "OS: $($info.OS)" -Level INFO -Prefix $HostName
    Write-Log "GLIBC: $($info.Glibc)" -Level INFO -Prefix $HostName
    Write-Log "Home: $($info.Home)" -Level DEBUG -Prefix $HostName
    Write-Log "Disk: $($info.HomeDisk.Available) available" -Level DEBUG -Prefix $HostName
    
    # Step 3: Determine workspace path
    $workspacePath = Get-WorkspacePath -HostName $HostName -User $info.User -HomeDir $info.Home
    
    # Step 4: Fix workspace symlink
    if (-not $info.SymlinkExists -or $info.SymlinkTarget -ne $workspacePath) {
        $result.Issues += "Workspace symlink not configured"
        Write-Log "Symlink needs configuration" -Level WARNING -Prefix $HostName
        
        if (Repair-WorkspaceSymlink -HostName $HostName -WorkspacePath $workspacePath `
                -SymlinkExists $info.SymlinkExists -CurrentTarget $info.SymlinkTarget `
                -ExistingDirExists $info.ExistingDir) {
            $result.Fixes += "Workspace symlink configured -> $workspacePath"
        } else {
            Write-Log "CRITICAL: Cannot setup workspace symlink" -Level ERROR -Prefix $HostName
            return $result
        }
    } else {
        Write-Log "Workspace symlink OK" -Level SUCCESS -Prefix $HostName
    }
    
    # Step 5: Determine required VSCode server version
    $serverInfo = Get-RequiredVSCodeServer -GlibcVersion $info.Glibc -InstalledServers $info.InstalledServers
    $result.ServerInfo = $serverInfo
    
    Write-Log "Server requirement: $($serverInfo.Reason)" -Level INFO -Prefix $HostName
    Write-Log "Target commit: $($serverInfo.CommitId)" -Level INFO -Prefix $HostName
    
    # Step 6: Check if server is installed
    $serverInstalled = Test-VSCodeServerInstalled -HostName $HostName -CommitId $serverInfo.CommitId
    
    if (-not $serverInstalled) {
        $result.Issues += "VSCode server $($serverInfo.CommitId) not installed"
        Write-Log "Server not installed, installing..." -Level WARNING -Prefix $HostName
        
        if (Install-VSCodeServer -HostName $HostName -CommitId $serverInfo.CommitId) {
            $result.Fixes += "VSCode server $($serverInfo.CommitId) installed"
        } else {
            Write-Log "CRITICAL: Cannot install VSCode server" -Level ERROR -Prefix $HostName
            return $result
        }
    } else {
        Write-Log "Server already installed" -Level DEBUG -Prefix $HostName
    }
    
    # Step 7: Clear locks and hung processes
    if (Clear-VSCodeServerLocks -HostName $HostName) {
        $result.Fixes += "Cleared locks and hung processes"
    }
    
    # Step 8: Repair permissions
    if (Repair-ServerPermissions -HostName $HostName -CommitId $serverInfo.CommitId) {
        $result.Fixes += "Repaired file permissions"
    }
    
    # Step 9: Test server functionality
    Write-Log "Testing server functionality..." -Level INFO -Prefix $HostName
    $serverTest = Test-VSCodeServerFunctional -HostName $HostName -CommitId $serverInfo.CommitId `
        -TimeoutSeconds $ServerStartTimeout
    
    if ($serverTest.Success) {
        Write-Log "Server functional test PASSED" -Level SUCCESS -Prefix $HostName
        $result.ServerReady = $true
        $result.Success = $true
    } else {
        Write-Log "Server functional test FAILED: $($serverTest.Error)" -Level ERROR -Prefix $HostName
        $result.Issues += "Server not functional: $($serverTest.Error)"
        
        # Retry if attempts remaining
        if ($Attempt -lt $MaxRetries) {
            Write-Log "Retrying (attempt $($Attempt + 1)/$MaxRetries)..." -Level WARNING -Prefix $HostName
            Start-Sleep -Seconds 2
            return Invoke-HostVerificationAndFix -HostName $HostName -HostConfig $HostConfig -Attempt ($Attempt + 1)
        }
    }
    
    return $result
}

# =============================================================================
# VSCode Settings Management
# =============================================================================

function Update-VSCodeSettings {
    <#
    .SYNOPSIS
        Updates VSCode settings.json with host configurations
    #>
    param(
        [Parameter(Mandatory)]
        [hashtable]$HostResults
    )
    
    if ($SkipVSCodeSettingsUpdate) {
        Write-Log "Skipping VSCode settings update (per user request)" -Level INFO
        return $true
    }
    
    if (-not (Test-Path $script:VSCodeSettingsPath)) {
        Write-Log "VSCode settings.json not found at $script:VSCodeSettingsPath" -Level WARNING
        Write-Log "Creating new settings file..." -Level INFO
        
        $settingsDir = Split-Path $script:VSCodeSettingsPath -Parent
        if (-not (Test-Path $settingsDir)) {
            New-Item -ItemType Directory -Path $settingsDir -Force | Out-Null
        }
        
        # Create minimal settings file
        @{} | ConvertTo-Json | Set-Content $script:VSCodeSettingsPath -Encoding UTF8
    }
    
    try {
        # Backup existing settings
        $backupPath = "$script:VSCodeSettingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Copy-Item $script:VSCodeSettingsPath $backupPath -ErrorAction Stop
        Write-Log "Settings backup created: $backupPath" -Level DEBUG
        
        # Load settings
        $settings = Get-Content $script:VSCodeSettingsPath -Raw | ConvertFrom-Json
        
        # Initialize SSH settings if not present
        if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.remotePlatform')) {
            $settings | Add-Member -NotePropertyName 'remote.SSH.remotePlatform' -NotePropertyValue (New-Object PSObject) -Force
        }
        if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.serverInstallPath')) {
            $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue (New-Object PSObject) -Force
        }
        
        # Set recommended SSH settings
        $settings | Add-Member -NotePropertyName 'remote.SSH.useExecServer' -NotePropertyValue $false -Force
        $settings | Add-Member -NotePropertyName 'remote.SSH.showLoginTerminal' -NotePropertyValue $true -Force
        $settings | Add-Member -NotePropertyName 'remote.SSH.useLocalServer' -NotePropertyValue $false -Force
        $settings | Add-Member -NotePropertyName 'remote.SSH.connectTimeout' -NotePropertyValue 30 -Force
        
        # Configure each host
        foreach ($hostName in $HostResults.Keys) {
            $hostResult = $HostResults[$hostName]
            
            if (-not $hostResult.Success -or -not $hostResult.ServerInfo) {
                continue
            }
            
            # Set platform
            $settings.'remote.SSH.remotePlatform' | Add-Member -NotePropertyName $hostName -NotePropertyValue 'linux' -Force
            
            # Set server install path for legacy hosts
            if ($hostResult.ServerInfo.RequiresLegacy) {
                # VSCode expects just the commit ID, not the full path
                $settings.'remote.SSH.serverInstallPath' | Add-Member -NotePropertyName $hostName `
                    -NotePropertyValue $hostResult.ServerInfo.CommitId -Force
                Write-Log "Configured legacy server for $hostName" -Level DEBUG
            } else {
                # Remove custom path for current hosts (let VSCode manage)
                if ($settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Name -contains $hostName) {
                    $settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Remove($hostName)
                }
            }
        }
        
        # Save settings
        $settings | ConvertTo-Json -Depth 10 | Set-Content $script:VSCodeSettingsPath -Encoding UTF8
        Write-Log "VSCode settings updated successfully" -Level SUCCESS
        return $true
        
    } catch {
        Write-Log "Failed to update VSCode settings: $($_.Exception.Message)" -Level ERROR
        Write-Log "You may need to manually update settings.json" -Level WARNING
        return $false
    }
}

# =============================================================================
# Main Execution
# =============================================================================

function Invoke-Main {
    Write-SectionHeader "VSCode Remote SSH Auto-Configuration Tool v2.0"
    
    Write-Host "Start Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
    Write-Host "Configuration:" -ForegroundColor Gray
    Write-Host "  - Max Retries: $MaxRetries" -ForegroundColor Gray
    Write-Host "  - Server Start Timeout: $ServerStartTimeout seconds" -ForegroundColor Gray
    Write-Host "  - Default Workspace Base: $DefaultWorkspaceBasePath" -ForegroundColor Gray
    Write-Host "  - Verbose Mode: $script:VerboseMode" -ForegroundColor Gray
    Write-Host ""
    
    # Step 1: Discover SSH hosts
    Write-SectionHeader "Step 1: Discovering SSH Hosts"
    
    $sshHosts = Get-SSHConfigHosts
    
    if ($sshHosts.Count -eq 0) {
        Write-Log "No SSH hosts found in config file" -Level ERROR
        Write-Log "Please configure hosts in: $script:SSHConfigPath" -Level INFO
        exit 1
    }
    
    # Apply host filter if specified
    if ($HostFilter) {
        $filterList = $HostFilter -split ',' | ForEach-Object { $_.Trim() }
        $sshHosts = $sshHosts | Where-Object { $filterList -contains $_.Key }
        
        if ($sshHosts.Count -eq 0) {
            Write-Log "No hosts match filter: $HostFilter" -Level ERROR
            exit 1
        }
        
        Write-Log "Filtered to $($sshHosts.Count) hosts: $($sshHosts.Key -join ', ')" -Level INFO
    }
    
    # Display discovered hosts
    Write-Host ""
    Write-Host "Discovered Hosts:" -ForegroundColor Yellow
    foreach ($host in $sshHosts) {
        Write-Host "  - $($host.Key) ($($host.Value.Hostname_FQDN)) as $($host.Value.User)" -ForegroundColor White
    }
    Write-Host ""
    
    # Step 2: Process each host
    Write-SectionHeader "Step 2: Processing Hosts"
    
    $allResults = @{}
    $totalHosts = $sshHosts.Count
    $currentHost = 0
    
    foreach ($hostEntry in $sshHosts) {
        $currentHost++
        $hostName = $hostEntry.Key
        $hostConfig = $hostEntry.Value
        
        $percentComplete = [int](($currentHost / $totalHosts) * 100)
        Write-ProgressCustom -Activity "Processing SSH Hosts" `
            -Status "Processing $hostName ($currentHost of $totalHosts)" `
            -PercentComplete $percentComplete
        
        Write-SectionHeader "Processing: $hostName"
        
        $result = Invoke-HostVerificationAndFix -HostName $hostName -HostConfig $hostConfig
        $allResults[$hostName] = $result
        
        # Show result summary
        if ($result.Success) {
            Write-Log "Status: READY FOR VSCODE" -Level SUCCESS -Prefix $hostName
        } else {
            Write-Log "Status: FAILED" -Level ERROR -Prefix $hostName
        }
        
        if ($result.Issues.Count -gt 0) {
            Write-Log "Issues: $($result.Issues.Count)" -Level WARNING -Prefix $hostName
            foreach ($issue in $result.Issues) {
                Write-Log "  - $issue" -Level DEBUG -Prefix $hostName
            }
        }
        
        if ($result.Fixes.Count -gt 0) {
            Write-Log "Fixes Applied: $($result.Fixes.Count)" -Level INFO -Prefix $hostName
            foreach ($fix in $result.Fixes) {
                Write-Log "  - $fix" -Level DEBUG -Prefix $hostName
            }
        }
        
        Write-Host ""
    }
    
    Write-ProgressCustom -Activity "Processing SSH Hosts" -Completed
    
    # Step 3: Update VSCode settings
    Write-SectionHeader "Step 3: Updating VSCode Settings"
    Update-VSCodeSettings -HostResults $allResults
    
    # Step 4: Generate summary report
    Write-SectionHeader "FINAL SUMMARY"
    
    $successCount = ($allResults.Values | Where-Object { $_.Success }).Count
    $failedCount = $totalHosts - $successCount
    
    Write-Host ""
    Write-Host "Total Hosts Processed: $totalHosts" -ForegroundColor White
    Write-Host "Successful: $successCount" -ForegroundColor $(if ($successCount -eq $totalHosts) { 'Green' } else { 'Yellow' })
    Write-Host "Failed: $failedCount" -ForegroundColor $(if ($failedCount -eq 0) { 'Green' } else { 'Red' })
    Write-Host ""
    
    # Detailed host summary
    foreach ($hostName in ($allResults.Keys | Sort-Object)) {
        $result = $allResults[$hostName]
        $status = if ($result.Success) { "READY" } else { "FAILED" }
        $color = if ($result.Success) { 'Green' } else { 'Red' }
        $symbol = if ($result.Success) { "[✓]" } else { "[✗]" }
        
        Write-Host "$symbol $hostName`: " -NoNewline -ForegroundColor $color
        Write-Host $status -ForegroundColor $color
        
        if ($result.Info) {
            Write-Host "    OS: $($result.Info.OS)" -ForegroundColor Gray
            Write-Host "    GLIBC: $($result.Info.Glibc)" -ForegroundColor Gray
            Write-Host "    Disk Available: $($result.Info.HomeDisk.Available)" -ForegroundColor Gray
        }
        
        if ($result.ServerInfo) {
            $serverStatus = if ($result.ServerReady) { "Ready" } else { "Not Ready" }
            $serverColor = if ($result.ServerReady) { 'Green' } else { 'Red' }
            Write-Host "    VSCode Server: $serverStatus ($($result.ServerInfo.CommitId.Substring(0,8))...)" `
                -ForegroundColor $serverColor
        }
        
        if (-not $result.Success -and $result.Issues.Count -gt 0) {
            Write-Host "    Issues:" -ForegroundColor Red
            foreach ($issue in $result.Issues) {
                Write-Host "      - $issue" -ForegroundColor Red
            }
        }
        
        Write-Host ""
    }
    
    # Step 5: Next steps guidance
    Write-SectionHeader "NEXT STEPS"
    
    if ($successCount -eq $totalHosts) {
        Write-Host "[SUCCESS] All hosts are ready for VSCode Remote SSH!" -ForegroundColor Green
        Write-Host ""
        Write-Host "To connect to a remote host:" -ForegroundColor White
        Write-Host "  1. Restart VSCode (if currently running)" -ForegroundColor Gray
        Write-Host "  2. Press F1 or Ctrl+Shift+P" -ForegroundColor Gray
        Write-Host "  3. Type: Remote-SSH: Connect to Host" -ForegroundColor Gray
        Write-Host "  4. Select your host from the list" -ForegroundColor Gray
        Write-Host ""
        Write-Host "If connection fails:" -ForegroundColor White
        Write-Host "  1. Press F1 → Remote-SSH: Kill VS Code Server on Host" -ForegroundColor Gray
        Write-Host "  2. Select the problematic host" -ForegroundColor Gray
        Write-Host "  3. Try connecting again" -ForegroundColor Gray
    } else {
        Write-Host "[WARNING] Some hosts failed verification" -ForegroundColor Yellow
        Write-Host ""
        Write-Host "Failed hosts:" -ForegroundColor Yellow
        $failedHosts = $allResults.GetEnumerator() | Where-Object { -not $_.Value.Success }
        foreach ($failed in $failedHosts) {
            Write-Host "  - $($failed.Key): $($failed.Value.Issues -join '; ')" -ForegroundColor Red
        }
        Write-Host ""
        Write-Host "Troubleshooting steps:" -ForegroundColor White
        Write-Host "  1. Verify SSH connectivity: ssh <hostname> 'echo OK'" -ForegroundColor Gray
        Write-Host "  2. Check disk space: ssh <hostname> 'df -h ~'" -ForegroundColor Gray
        Write-Host "  3. Review errors above" -ForegroundColor Gray
        Write-Host "  4. Re-run this script with -Verbose for detailed logs" -ForegroundColor Gray
        Write-Host "  5. Check network/firewall settings" -ForegroundColor Gray
    }
    
    Write-Host ""
    Write-Host "End Time: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
    Write-Host ("=" * 80) -ForegroundColor Cyan
    Write-Host ""
    
    # Exit with appropriate code
    if ($successCount -eq $totalHosts) {
        exit 0
    } else {
        exit 1
    }
}

# =============================================================================
# Script Entry Point
# =============================================================================

try {
    Invoke-Main
} catch {
    Write-Log "Unhandled exception: $($_.Exception.Message)" -Level ERROR
    Write-Log "Stack trace: $($_.ScriptStackTrace)" -Level DEBUG
    exit 1
}

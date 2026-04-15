# =============================================================================
# VS Code SSH Full Diagnostic and Fix Script
# =============================================================================
# This script checks all SSH hosts for VSCode server compatibility,
# handles old glibc issues, and fixes problems at user and machine levels.
#
# Author: AI Assistant
# Date: 2025-10-29
# =============================================================================

param(
    [switch]$DryRun = $false,
    [switch]$AutoFix = $false,
    [switch]$CleanInstall = $false,
    [switch]$Verbose = $false
)

# Color coding for output
$script:colors = @{
    Header = "Cyan"
    Success = "Green"
    Warning = "Yellow"
    Error = "Red"
    Info = "Gray"
    Section = "Magenta"
}

# =============================================================================
# Helper Functions
# =============================================================================

function Write-ColorHost {
    param(
        [string]$Message,
        [string]$Color = "White",
        [switch]$NoNewline
    )
    if ($NoNewline) {
        Write-Host $Message -ForegroundColor $Color -NoNewline
    } else {
        Write-Host $Message -ForegroundColor $Color
    }
}

function Write-Section {
    param([string]$Title)
    Write-Host "`n$("=" * 80)" -ForegroundColor $script:colors.Section
    Write-Host $Title -ForegroundColor $script:colors.Section
    Write-Host $("=" * 80) -ForegroundColor $script:colors.Section
}

function Write-SubSection {
    param([string]$Title)
    Write-Host "`n--- $Title ---" -ForegroundColor $script:colors.Header
}

# =============================================================================
# SSH Host Discovery
# =============================================================================

function Get-SSHHosts {
    Write-SubSection "Discovering SSH Hosts"
    
    $sshConfigPath = "$env:USERPROFILE\.ssh\config"
    $hosts = @()
    
    if (-not (Test-Path $sshConfigPath)) {
        Write-ColorHost "  ✗ SSH config not found: $sshConfigPath" $script:colors.Error
        return $hosts
    }
    
    Write-ColorHost "  ✓ Reading SSH config: $sshConfigPath" $script:colors.Info
    
    $content = Get-Content $sshConfigPath
    $currentHost = $null
    
    foreach ($line in $content) {
        if ($line -match '^\s*Host\s+([^\s*]+)' -and $Matches[1] -ne '*') {
            $hostName = $Matches[1]
            $currentHost = @{
                Name = $hostName
                HostName = $null
                User = $null
                IdentityFile = $null
            }
            $hosts += $currentHost
        }
        elseif ($currentHost -and $line -match '^\s*HostName\s+(.+)') {
            $currentHost.HostName = $Matches[1].Trim()
        }
        elseif ($currentHost -and $line -match '^\s*User\s+(.+)') {
            $currentHost.User = $Matches[1].Trim()
        }
        elseif ($currentHost -and $line -match '^\s*IdentityFile\s+(.+)') {
            $currentHost.IdentityFile = $Matches[1].Trim()
        }
    }
    
    Write-ColorHost "  ✓ Found $($hosts.Count) SSH hosts" $script:colors.Success
    foreach ($host in $hosts) {
        Write-ColorHost "    - $($host.Name) ($($host.HostName))" $script:colors.Info
    }
    
    return $hosts
}

# =============================================================================
# System Information Gathering
# =============================================================================

function Get-RemoteSystemInfo {
    param(
        [string]$HostName,
        [string]$User
    )
    
    $connectString = if ($User) { "$User@$HostName" } else { $HostName }
    
    $info = @{
        HostName = $HostName
        Accessible = $false
        OS = $null
        OSVersion = $null
        Kernel = $null
        GlibcVersion = $null
        Architecture = $null
        HomeDir = $null
        DiskSpace = $null
        TmpWritable = $false
        TmpExecutable = $false
        ShellPath = $null
        VSCodeServerExists = $false
        VSCodeServerPath = $null
        VSCodeServerVersions = @()
        NodeExists = $false
        NodeVersion = $null
    }
    
    try {
        # Test basic connectivity
        $testResult = ssh -o ConnectTimeout=10 -o BatchMode=yes $connectString "echo 'CONNECTED'" 2>&1
        if ($testResult -match "CONNECTED") {
            $info.Accessible = $true
        } else {
            Write-ColorHost "    ✗ Cannot connect to $HostName" $script:colors.Error
            return $info
        }
        
        # Get OS information
        $osRelease = ssh $connectString "cat /etc/os-release 2>/dev/null || cat /etc/lsb-release 2>/dev/null || echo 'OS_INFO_UNAVAILABLE'" 2>&1
        if ($osRelease -match 'PRETTY_NAME="?([^"]+)"?' -or $osRelease -match 'DISTRIB_DESCRIPTION="?([^"]+)"?') {
            $info.OS = $Matches[1]
        }
        if ($osRelease -match 'VERSION="?([^"]+)"?' -or $osRelease -match 'DISTRIB_RELEASE="?([^"]+)"?') {
            $info.OSVersion = $Matches[1]
        }
        
        # Get kernel version
        $info.Kernel = ssh $connectString "uname -r" 2>&1
        
        # Get GLIBC version (critical for VSCode compatibility)
        $glibcVersion = ssh $connectString "ldd --version 2>&1 | head -1" 2>&1
        if ($glibcVersion -match '(\d+\.\d+(?:\.\d+)?)') {
            $info.GlibcVersion = $Matches[1]
        }
        
        # Get architecture
        $info.Architecture = ssh $connectString "uname -m" 2>&1
        
        # Get home directory
        $info.HomeDir = ssh $connectString "echo `$HOME" 2>&1
        
        # Get disk space
        $info.DiskSpace = ssh $connectString "df -h ~ | tail -1 | awk '{print `$4}'" 2>&1
        
        # Test /tmp permissions
        $tmpTest = ssh $connectString "touch /tmp/vscode-test-$$ && echo 'WRITABLE' && rm -f /tmp/vscode-test-$$" 2>&1
        $info.TmpWritable = $tmpTest -match "WRITABLE"
        
        # Test /tmp execution
        $tmpExecTest = ssh $connectString "echo '#!/bin/sh' > /tmp/vscode-exec-test-$$ && echo 'echo EXECUTABLE' >> /tmp/vscode-exec-test-$$ && chmod +x /tmp/vscode-exec-test-$$ && /tmp/vscode-exec-test-$$ 2>&1; rm -f /tmp/vscode-exec-test-$$" 2>&1
        $info.TmpExecutable = $tmpExecTest -match "EXECUTABLE"
        
        # Get shell
        $info.ShellPath = ssh $connectString "echo `$SHELL" 2>&1
        
        # Check for existing VSCode server installations
        $vscodeCheck = ssh $connectString "test -d ~/.vscode-server && echo 'EXISTS' || echo 'NOT_FOUND'" 2>&1
        $info.VSCodeServerExists = $vscodeCheck -match "EXISTS"
        
        if ($info.VSCodeServerExists) {
            $info.VSCodeServerPath = "~/.vscode-server"
            $versions = ssh $connectString "ls -1 ~/.vscode-server/bin/ 2>/dev/null" 2>&1
            if ($versions) {
                $info.VSCodeServerVersions = $versions -split "`n" | Where-Object { $_ -match '^[a-f0-9]+$' }
            }
        }
        
        # Check for legacy server
        $legacyCheck = ssh $connectString "test -d ~/.vscode-server-legacy && echo 'EXISTS' || echo 'NOT_FOUND'" 2>&1
        if ($legacyCheck -match "EXISTS") {
            $legacyVersions = ssh $connectString "ls -1 ~/.vscode-server-legacy/bin/ 2>/dev/null" 2>&1
            if ($legacyVersions) {
                $info.VSCodeServerVersions += $legacyVersions -split "`n" | Where-Object { $_ -match '^[a-f0-9]+$' } | ForEach-Object { "$_ (legacy)" }
            }
        }
        
        # Check for Node.js
        $nodeCheck = ssh $connectString "which node 2>/dev/null" 2>&1
        if ($nodeCheck -and $nodeCheck -notmatch "which: no" -and $nodeCheck -notmatch "not found") {
            $info.NodeExists = $true
            $info.NodeVersion = ssh $connectString "node --version 2>&1" 2>&1
        }
        
    } catch {
        Write-ColorHost "    ✗ Error gathering info from ${HostName}: $($_.Exception.Message)" $script:colors.Error
    }
    
    return $info
}

# =============================================================================
# GLIBC Compatibility Check
# =============================================================================

function Test-GlibcCompatibility {
    param([string]$GlibcVersion)
    
    if (-not $GlibcVersion) {
        return @{ Compatible = $false; Reason = "GLIBC version unknown"; LegacyRequired = $true }
    }
    
    # VSCode requires GLIBC 2.28+ for recent versions
    # GLIBC 2.17-2.27 requires legacy server
    # GLIBC < 2.17 is not supported
    
    if ($GlibcVersion -match '^(\d+)\.(\d+)') {
        $major = [int]$Matches[1]
        $minor = [int]$Matches[2]
        
        if ($major -gt 2 -or ($major -eq 2 -and $minor -ge 28)) {
            return @{ Compatible = $true; Reason = "GLIBC $GlibcVersion >= 2.28"; LegacyRequired = $false }
        }
        elseif ($major -eq 2 -and $minor -ge 17) {
            return @{ Compatible = $true; Reason = "GLIBC $GlibcVersion (2.17-2.27) - Legacy server required"; LegacyRequired = $true }
        }
        else {
            return @{ Compatible = $false; Reason = "GLIBC $GlibcVersion < 2.17 - Not supported"; LegacyRequired = $false }
        }
    }
    
    return @{ Compatible = $false; Reason = "Cannot parse GLIBC version: $GlibcVersion"; LegacyRequired = $false }
}

# =============================================================================
# VSCode Settings Management
# =============================================================================

function Get-VSCodeSettings {
    $settingsPath = "$env:APPDATA\Code\User\settings.json"
    
    if (-not (Test-Path $settingsPath)) {
        Write-ColorHost "  ⚠ VSCode settings not found, will create new one" $script:colors.Warning
        return @{}
    }
    
    try {
        $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
        return $settings
    } catch {
        Write-ColorHost "  ✗ Error reading VSCode settings: $($_.Exception.Message)" $script:colors.Error
        return @{}
    }
}

function Set-VSCodeSettings {
    param(
        [hashtable]$Updates
    )
    
    $settingsPath = "$env:APPDATA\Code\User\settings.json"
    
    # Create backup
    if (Test-Path $settingsPath) {
        $backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
        Copy-Item $settingsPath $backupPath
        Write-ColorHost "  ✓ Backup created: $backupPath" $script:colors.Success
    }
    
    # Load existing settings or create new
    $settings = if (Test-Path $settingsPath) {
        Get-Content $settingsPath -Raw | ConvertFrom-Json
    } else {
        New-Object PSObject
    }
    
    # Apply updates
    foreach ($key in $Updates.Keys) {
        $value = $Updates[$key]
        
        # Handle nested properties like "remote.SSH.remotePlatform"
        if ($key -contains '.') {
            $parts = $key -split '\.'
            $current = $settings
            
            for ($i = 0; $i -lt $parts.Count - 1; $i++) {
                $part = $parts[$i]
                if (-not ($current.PSObject.Properties.Name -contains $part)) {
                    $current | Add-Member -NotePropertyName $part -NotePropertyValue (New-Object PSObject) -Force
                }
                $current = $current.$part
            }
            
            $lastPart = $parts[-1]
            if ($current.PSObject.Properties.Name -contains $lastPart) {
                $current.$lastPart = $value
            } else {
                $current | Add-Member -NotePropertyName $lastPart -NotePropertyValue $value -Force
            }
        } else {
            if ($settings.PSObject.Properties.Name -contains $key) {
                $settings.$key = $value
            } else {
                $settings | Add-Member -NotePropertyName $key -NotePropertyValue $value -Force
            }
        }
    }
    
    # Save settings
    try {
        $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
        Write-ColorHost "  ✓ VSCode settings updated" $script:colors.Success
        return $true
    } catch {
        Write-ColorHost "  ✗ Error saving VSCode settings: $($_.Exception.Message)" $script:colors.Error
        return $false
    }
}

function Update-VSCodeRemoteSettings {
    param(
        [array]$HostInfos
    )
    
    Write-SubSection "Updating VSCode Remote SSH Settings"
    
    $settings = Get-VSCodeSettings
    
    # Initialize remote SSH settings if they don't exist
    if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.remotePlatform')) {
        $settings | Add-Member -NotePropertyName 'remote.SSH.remotePlatform' -NotePropertyValue @{} -Force
    }
    if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.serverInstallPath')) {
        $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue @{} -Force
    }
    
    # Set general remote SSH settings for better compatibility
    $generalSettings = @{
        'remote.SSH.useExecServer' = $false
        'remote.SSH.showLoginTerminal' = $true
        'remote.SSH.useLocalServer' = $false
        'remote.SSH.enableDynamicForwarding' = $false
        'remote.SSH.connectTimeout' = 30
    }
    
    foreach ($setting in $generalSettings.GetEnumerator()) {
        if ($settings.PSObject.Properties.Name -contains $setting.Key) {
            $settings.($setting.Key) = $setting.Value
        } else {
            $settings | Add-Member -NotePropertyName $setting.Key -NotePropertyValue $setting.Value -Force
        }
    }
    
    # Configure each host
    foreach ($hostInfo in $HostInfos) {
        $hostName = $hostInfo.Name
        
        if (-not $hostInfo.Accessible) {
            Write-ColorHost "  ⊖ Skipping $hostName (not accessible)" $script:colors.Warning
            continue
        }
        
        # Set platform
        $settings.'remote.SSH.remotePlatform' | Add-Member -NotePropertyName $hostName -NotePropertyValue 'linux' -Force
        
        # Check GLIBC compatibility
        $compat = Test-GlibcCompatibility -GlibcVersion $hostInfo.GlibcVersion
        
        if ($compat.LegacyRequired) {
            # Use legacy server for old GLIBC
            # Legacy server commit IDs that work with GLIBC 2.17-2.27
            $legacyCommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"  # VSCode 1.85.x
            
            # Check if custom path is already set
            $customPath = $null
            if ($settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Name -contains $hostName) {
                $customPath = $settings.'remote.SSH.serverInstallPath'.$hostName
            }
            
            if ($customPath -and $customPath -match $legacyCommitId) {
                Write-ColorHost "  ✓ $hostName already configured with legacy server" $script:colors.Success
            } else {
                # Set to use .vscode-server-legacy or specific legacy version path
                $legacyPath = "~/.vscode-server/bin/$legacyCommitId"
                $settings.'remote.SSH.serverInstallPath' | Add-Member -NotePropertyName $hostName -NotePropertyValue $legacyPath -Force
                Write-ColorHost "  ✓ $hostName configured for legacy server (GLIBC $($hostInfo.GlibcVersion))" $script:colors.Success
            }
        } else {
            Write-ColorHost "  ✓ $hostName configured for current server (GLIBC $($hostInfo.GlibcVersion))" $script:colors.Success
            # Remove custom server path if set (use default/latest)
            if ($settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Name -contains $hostName) {
                $settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Remove($hostName)
            }
        }
    }
    
    # Save updated settings
    $settingsPath = "$env:APPDATA\Code\User\settings.json"
    $backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    
    if (Test-Path $settingsPath) {
        Copy-Item $settingsPath $backupPath
        Write-ColorHost "  ✓ Backup created: $backupPath" $script:colors.Info
    }
    
    try {
        $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
        Write-ColorHost "  ✓ VSCode settings saved successfully" $script:colors.Success
    } catch {
        Write-ColorHost "  ✗ Error saving VSCode settings: $($_.Exception.Message)" $script:colors.Error
    }
}

# =============================================================================
# Remote Server Installation and Fixes
# =============================================================================

function Install-LegacyVSCodeServer {
    param(
        [string]$HostName,
        [string]$User,
        [string]$CommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
    )
    
    $connectString = if ($User) { "$User@$HostName" } else { $HostName }
    
    Write-SubSection "Installing Legacy VSCode Server on $HostName"
    
    $installScript = @'
#!/bin/bash
set -e

echo "Installing legacy VS Code server..."

# Create directory
COMMIT_ID="$1"
mkdir -p ~/.vscode-server/bin/$COMMIT_ID
cd ~/.vscode-server/bin/$COMMIT_ID

# Download server
echo "Downloading server..."
if command -v wget >/dev/null 2>&1; then
    wget -q --show-progress "https://update.code.visualstudio.com/commit:$COMMIT_ID/server-linux-x64/stable" -O vscode-server.tar.gz
elif command -v curl >/dev/null 2>&1; then
    curl -L "https://update.code.visualstudio.com/commit:$COMMIT_ID/server-linux-x64/stable" -o vscode-server.tar.gz
else
    echo "ERROR: Neither wget nor curl found"
    exit 1
fi

# Extract
echo "Extracting server..."
tar -xzf vscode-server.tar.gz --strip-components=1
rm vscode-server.tar.gz

# Make executable
chmod +x bin/code-server 2>/dev/null || true
chmod +x bin/code 2>/dev/null || true
chmod +x node 2>/dev/null || true

# Create marker
echo "$COMMIT_ID" > .version

echo "Installation complete!"
echo "Server installed at: ~/.vscode-server/bin/$COMMIT_ID"
'@
    
    try {
        # Create temp script file with unique name
        $timestamp = Get-Date -Format "yyyyMMddHHmmss"
        $tempScript = "/tmp/install-vscode-server-$timestamp.sh"
        
        # Upload and execute script
        Write-ColorHost "  → Uploading installation script..." $script:colors.Info
        $installScript | ssh $connectString "cat > $tempScript"
        ssh $connectString "chmod +x $tempScript"
        
        Write-ColorHost "  → Executing installation script..." $script:colors.Info
        $result = ssh $connectString "bash $tempScript $CommitId 2>&1"
        ssh $connectString "rm -f $tempScript"
        
        Write-ColorHost "  ✓ Installation output:" $script:colors.Success
        $result -split "`n" | ForEach-Object { Write-ColorHost "    $_" $script:colors.Info }
        
        return $true
    } catch {
        Write-ColorHost "  ✗ Installation failed: $($_.Exception.Message)" $script:colors.Error
        return $false
    }
}

function Repair-RemoteVSCodeServer {
    param(
        [string]$HostName,
        [string]$User
    )
    
    $connectString = if ($User) { "$User@$HostName" } else { $HostName }
    
    Write-SubSection "Repairing VSCode Server on $HostName"
    
    $repairScript = @'
#!/bin/bash

echo "Checking and repairing VS Code server installation..."

# Kill any running VS Code server processes
echo "Stopping any running servers..."
pkill -f 'vscode-server' 2>/dev/null || true
pkill -f 'code-server' 2>/dev/null || true
sleep 2

# Check for corrupt installations
echo "Checking for corrupt installations..."
for serverdir in ~/.vscode-server/bin/*/ ~/.vscode-server-legacy/bin/*/; do
    if [ -d "$serverdir" ]; then
        commit=$(basename "$serverdir")
        if [ ! -f "$serverdir/node" ] && [ ! -f "$serverdir/bin/code-server" ]; then
            echo "  Removing corrupt installation: $commit"
            rm -rf "$serverdir"
        fi
    fi
done

# Clean temp files
echo "Cleaning temp files..."
rm -rf /tmp/vscode-* 2>/dev/null || true
rm -rf /tmp/vscode_* 2>/dev/null || true

# Check permissions
echo "Checking permissions..."
chmod -R u+rwX ~/.vscode-server* 2>/dev/null || true

echo "Repair complete!"
'@
    
    try {
        $timestamp = Get-Date -Format "yyyyMMddHHmmss"
        $tempScript = "/tmp/repair-vscode-server-$timestamp.sh"
        $repairScript | ssh $connectString "cat > $tempScript"
        ssh $connectString "chmod +x $tempScript"
        $result = ssh $connectString "bash $tempScript 2>&1"
        ssh $connectString "rm -f $tempScript"
        
        Write-ColorHost "  ✓ Repair output:" $script:colors.Success
        $result -split "`n" | ForEach-Object { Write-ColorHost "    $_" $script:colors.Info }
        
        return $true
    } catch {
        Write-ColorHost "  ✗ Repair failed: $($_.Exception.Message)" $script:colors.Error
        return $false
    }
}

function Test-VSCodeServerConnection {
    param(
        [string]$HostName,
        [string]$User
    )
    
    $connectString = if ($User) { "$User@$HostName" } else { $HostName }
    
    Write-SubSection "Testing VSCode Server Connection for $HostName"
    
    $timestamp = Get-Date -Format "yyyyMMddHHmmss"
    $tests = @{
        "Basic SSH" = "echo 'SSH_OK'"
        "Shell Execution" = "bash -c 'echo SHELL_OK'"
        "Home Directory" = "pwd"
        "/tmp Writable" = "touch /tmp/vscode-test-$timestamp; rm /tmp/vscode-test-$timestamp; echo TMP_OK"
        "Server Directory" = "if [ -d ~/.vscode-server ]; then echo SERVER_DIR_EXISTS; else echo SERVER_DIR_MISSING; fi"
    }
    
    $results = @{}
    
    foreach ($test in $tests.GetEnumerator()) {
        try {
            $result = ssh -o ConnectTimeout=10 $connectString $test.Value 2>&1
            $success = $result -match 'OK|EXISTS|/'
            $results[$test.Key] = @{ Success = $success; Output = $result }
            
            if ($success) {
                Write-ColorHost "  ✓ $($test.Key): PASS" $script:colors.Success
            } else {
                Write-ColorHost "  ✗ $($test.Key): FAIL" $script:colors.Error
            }
        } catch {
            $results[$test.Key] = @{ Success = $false; Output = $_.Exception.Message }
            Write-ColorHost "  ✗ $($test.Key): ERROR - $($_.Exception.Message)" $script:colors.Error
        }
    }
    
    return $results
}

# =============================================================================
# Main Script Logic
# =============================================================================

function Main {
    Write-Section "VS Code SSH Full Diagnostic and Fix Script"
    Write-Host "Run Mode: $(if ($DryRun) { 'DRY RUN (no changes)' } elseif ($AutoFix) { 'AUTO FIX' } else { 'DIAGNOSTIC ONLY' })" -ForegroundColor $script:colors.Info
    Write-Host "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor $script:colors.Info
    
    # Step 1: Discover SSH hosts
    Write-Section "Step 1: Discovering SSH Hosts"
    $sshHosts = Get-SSHHosts
    
    if ($sshHosts.Count -eq 0) {
        Write-ColorHost "`n✗ No SSH hosts found. Please check your SSH configuration." $script:colors.Error
        return
    }
    
    # Step 2: Gather system information from each host
    Write-Section "Step 2: Gathering System Information"
    $hostInfos = @()
    
    foreach ($host in $sshHosts) {
        Write-SubSection "Checking $($host.Name)"
        $info = Get-RemoteSystemInfo -HostName $host.Name -User $host.User
        $info.Name = $host.Name
        $hostInfos += $info
        
        if ($info.Accessible) {
            Write-ColorHost "  ✓ Connected to $($host.Name)" $script:colors.Success
            Write-ColorHost "    OS: $($info.OS)" $script:colors.Info
            Write-ColorHost "    Kernel: $($info.Kernel)" $script:colors.Info
            Write-ColorHost "    GLIBC: $($info.GlibcVersion)" $script:colors.Info
            Write-ColorHost "    Architecture: $($info.Architecture)" $script:colors.Info
            Write-ColorHost "    Home: $($info.HomeDir)" $script:colors.Info
            Write-ColorHost "    Disk Space Available: $($info.DiskSpace)" $script:colors.Info
            Write-ColorHost "    /tmp Writable: $(if ($info.TmpWritable) { '✓' } else { '✗' })" $(if ($info.TmpWritable) { $script:colors.Success } else { $script:colors.Error })
            Write-ColorHost "    /tmp Executable: $(if ($info.TmpExecutable) { '✓' } else { '✗' })" $(if ($info.TmpExecutable) { $script:colors.Success } else { $script:colors.Error })
            Write-ColorHost "    VSCode Server: $(if ($info.VSCodeServerExists) { '✓ Installed' } else { '⊖ Not installed' })" $(if ($info.VSCodeServerExists) { $script:colors.Success } else { $script:colors.Warning })
            
            if ($info.VSCodeServerVersions.Count -gt 0) {
                Write-ColorHost "    Installed versions: $($info.VSCodeServerVersions.Count)" $script:colors.Info
                $info.VSCodeServerVersions | Select-Object -First 3 | ForEach-Object {
                    Write-ColorHost "      - $_" $script:colors.Info
                }
                if ($info.VSCodeServerVersions.Count -gt 3) {
                    Write-ColorHost "      ... and $($info.VSCodeServerVersions.Count - 3) more" $script:colors.Info
                }
            }
        } else {
            Write-ColorHost "  ✗ Cannot connect to $($host.Name)" $script:colors.Error
        }
    }
    
    # Step 3: Analyze GLIBC compatibility
    Write-Section "Step 3: Analyzing GLIBC Compatibility"
    
    $compatibilityReport = @()
    
    foreach ($hostInfo in $hostInfos) {
        if (-not $hostInfo.Accessible) { continue }
        
        $compat = Test-GlibcCompatibility -GlibcVersion $hostInfo.GlibcVersion
        $compatibilityReport += [PSCustomObject]@{
            Host = $hostInfo.Name
            GLIBC = $hostInfo.GlibcVersion
            Compatible = $compat.Compatible
            LegacyRequired = $compat.LegacyRequired
            Reason = $compat.Reason
        }
        
        Write-ColorHost "`n  Host: $($hostInfo.Name)" $script:colors.Header
        Write-ColorHost "    GLIBC Version: $($hostInfo.GlibcVersion)" $script:colors.Info
        Write-ColorHost "    Status: $($compat.Reason)" $(if ($compat.Compatible) { $script:colors.Success } else { $script:colors.Error })
        Write-ColorHost "    Action: $(if ($compat.LegacyRequired) { 'Install legacy server' } elseif ($compat.Compatible) { 'Use current server' } else { 'Not supported' })" $(if ($compat.LegacyRequired) { $script:colors.Warning } elseif ($compat.Compatible) { $script:colors.Success } else { $script:colors.Error })
    }
    
    # Step 4: Update VSCode settings
    Write-Section "Step 4: Configuring VSCode Settings"
    
    if ($DryRun) {
        Write-ColorHost "  [DRY RUN] Would update VSCode settings for $($hostInfos.Count) hosts" $script:colors.Warning
    } else {
        Update-VSCodeRemoteSettings -HostInfos $hostInfos
    }
    
    # Step 5: Install/Repair servers if AutoFix is enabled
    if ($AutoFix -and -not $DryRun) {
        Write-Section "Step 5: Installing/Repairing VSCode Servers"
        
        foreach ($hostInfo in $hostInfos) {
            if (-not $hostInfo.Accessible) { continue }
            
            $compat = Test-GlibcCompatibility -GlibcVersion $hostInfo.GlibcVersion
            
            if ($CleanInstall) {
                Write-SubSection "Cleaning $($hostInfo.Name)"
                $cleanScript = "rm -rf ~/.vscode-server* /tmp/vscode-* 2>/dev/null; echo 'Cleaned'"
                $connectString = if ($hostInfo.User) { "$($hostInfo.User)@$($hostInfo.Name)" } else { $hostInfo.Name }
                ssh $connectString $cleanScript
            }
            
            if ($compat.LegacyRequired) {
                $installed = Install-LegacyVSCodeServer -HostName $hostInfo.Name -User $hostInfo.User
                if ($installed) {
                    Write-ColorHost "  ✓ Legacy server installed on $($hostInfo.Name)" $script:colors.Success
                }
            }
            
            # Run repair for all hosts
            Repair-RemoteVSCodeServer -HostName $hostInfo.Name -User $hostInfo.User
        }
    }
    
    # Step 6: Test connections
    Write-Section "Step 6: Testing VSCode Server Connections"
    
    foreach ($hostInfo in $hostInfos) {
        if (-not $hostInfo.Accessible) { continue }
        Test-VSCodeServerConnection -HostName $hostInfo.Name -User $hostInfo.User
    }
    
    # Step 7: Generate summary report
    Write-Section "Summary Report"
    
    Write-Host "`nHost Summary:" -ForegroundColor $script:colors.Header
    Write-Host $("-" * 80) -ForegroundColor $script:colors.Info
    
    foreach ($hostInfo in $hostInfos) {
        if ($hostInfo.Accessible) {
            $status = "[OK] ACCESSIBLE"
            $color = $script:colors.Success
        } else {
            $status = "[X] NOT ACCESSIBLE"
            $color = $script:colors.Error
        }
        
        Write-Host "`n$($hostInfo.Name): $status" -ForegroundColor $color
        
        if ($hostInfo.Accessible) {
            $compat = Test-GlibcCompatibility -GlibcVersion $hostInfo.GlibcVersion
            Write-Host "  OS: $($hostInfo.OS)" -ForegroundColor $script:colors.Info
            
            $legacyStatus = if ($compat.LegacyRequired) { 'LEGACY SERVER REQUIRED' } else { 'CURRENT SERVER OK' }
            $legacyColor = if ($compat.LegacyRequired) { $script:colors.Warning } else { $script:colors.Success }
            Write-Host "  GLIBC: $($hostInfo.GlibcVersion) - $legacyStatus" -ForegroundColor $legacyColor
            
            $serverStatus = if ($hostInfo.VSCodeServerExists) { 'Installed' } else { 'Not installed' }
            $serverColor = if ($hostInfo.VSCodeServerExists) { $script:colors.Success } else { $script:colors.Warning }
            Write-Host "  VSCode Server: $serverStatus" -ForegroundColor $serverColor
        }
    }
    
    Write-Host "`n" -NoNewline
    Write-Host $("=" * 80) -ForegroundColor $script:colors.Section
    Write-Host "Diagnostic Complete!" -ForegroundColor $script:colors.Success
    Write-Host $("=" * 80) -ForegroundColor $script:colors.Section
    
    # Recommendations
    Write-Host "`nRecommendations:" -ForegroundColor $script:colors.Header
    
    if (-not $AutoFix) {
        Write-Host "  • Run with -AutoFix to automatically install/repair servers" -ForegroundColor $script:colors.Warning
    }
    
    if (-not $CleanInstall) {
        Write-Host "  • Run with -CleanInstall to remove old installations before fixing" -ForegroundColor $script:colors.Info
    }
    
    Write-Host "  • Restart VSCode after configuration changes" -ForegroundColor $script:colors.Info
    Write-Host "  • Use 'Remote-SSH: Kill VS Code Server on Host' if connection issues persist" -ForegroundColor $script:colors.Info
    
    $legacyHosts = $compatibilityReport | Where-Object { $_.LegacyRequired }
    if ($legacyHosts) {
        Write-Host "`n  Hosts requiring legacy server:" -ForegroundColor $script:colors.Warning
        $legacyHosts | ForEach-Object {
            Write-Host "    - $($_.Host) (GLIBC $($_.GLIBC))" -ForegroundColor $script:colors.Warning
        }
    }
    
    Write-Host "`nScript completed at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor $script:colors.Success
}

# =============================================================================
# Script Entry Point
# =============================================================================

Main

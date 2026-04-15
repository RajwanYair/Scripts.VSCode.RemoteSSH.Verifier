# =============================================================================
# VSCode SSH Complete Fix Script - Universal Solution
# =============================================================================
# This script fixes all VSCode SSH issues across all hosts
# - Works with any default shell (tcsh, bash, etc.)
# - Handles GLIBC compatibility
# - Manages workspace symlinks
# - Configures correct server versions
# =============================================================================

param(
    [switch]$DryRun = $false,
    [switch]$Force = $false
)

Write-Host "`n=========================================" -ForegroundColor Cyan
Write-Host "VSCode SSH Complete Fix Script" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "Mode: $(if ($DryRun) { 'DRY RUN (no changes)' } else { 'LIVE FIX' })" -ForegroundColor Yellow
Write-Host "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')`n" -ForegroundColor Gray

# =============================================================================
# Configuration
# =============================================================================

$hostConfig = @{
    'SC8' = @{
        HostName = 'sccf01011911.sc.intel.com'
        WorkspacePath = '/nfs/site/disks/ryair_wa/.vscode-server'
        RequiresLegacy = $true
        LegacyCommit = '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'
        ExpectedGlibc = '2.22'
    }
    'SC8_PCORE' = @{
        HostName = 'sccc15423705.sc.intel.com'
        WorkspacePath = '/nfs/site/disks/ryair_wa/.vscode-server'
        RequiresLegacy = $false
        ExpectedGlibc = '2.31'
    }
    'ZSC28' = @{
        HostName = 'sccc13083704.zsc28.intel.com'
        WorkspacePath = '/nfs/site/disks/ryair_wa01/.vscode-server'
        RequiresLegacy = $false
        ExpectedGlibc = '2.31'
    }
}

# =============================================================================
# Helper Functions
# =============================================================================

function Invoke-SSHCommand {
    param(
        [string]$HostName,
        [string]$Command,
        [switch]$UseBash = $true
    )
    
    if ($UseBash) {
        # Always use bash for complex commands to avoid shell compatibility issues
        $fullCommand = "/bin/bash -c `"$Command`""
        return & ssh $HostName $fullCommand 2>&1
    } else {
        return & ssh $HostName $Command 2>&1
    }
}

function Test-HostConnectivity {
    param([string]$HostName)
    
    $result = Invoke-SSHCommand -HostName $HostName -Command "echo OK" -UseBash:$false
    return $result -match "OK"
}

function Get-HostInfo {
    param([string]$HostName)
    
    Write-Host "  Gathering host information..." -ForegroundColor Gray
    
    $info = @{
        Connected = $false
        Shell = "Unknown"
        OS = "Unknown"
        Glibc = "Unknown"
        HomeDir = "Unknown"
        SymlinkExists = $false
        SymlinkTarget = ""
        InstalledVersions = @()
    }
    
    # Test connectivity
    if (-not (Test-HostConnectivity -HostName $HostName)) {
        Write-Host "  [ERROR] Cannot connect to $HostName" -ForegroundColor Red
        return $info
    }
    
    $info.Connected = $true
    
    # Get comprehensive info in one command to reduce SSH overhead
    $infoScript = @'
echo "SHELL:$SHELL"
echo "HOME:$HOME"
echo "GLIBC:$(ldd --version 2>&1 | head -1 | grep -oP '\d+\.\d+' | head -1)"
echo "OS:$(cat /etc/os-release 2>/dev/null | grep PRETTY_NAME | cut -d= -f2 | tr -d '"')"
if [ -L ~/.vscode-server ]; then
    echo "SYMLINK:YES"
    echo "TARGET:$(readlink -f ~/.vscode-server)"
else
    echo "SYMLINK:NO"
    if [ -d ~/.vscode-server ]; then
        echo "TARGET:$(cd ~/.vscode-server && pwd)"
    fi
fi
if [ -d ~/.vscode-server/bin ]; then
    echo "VERSIONS:$(ls ~/.vscode-server/bin/ 2>/dev/null | tr '\n' ',')"
fi
'@
    
    $result = Invoke-SSHCommand -HostName $HostName -Command $infoScript
    
    foreach ($line in $result) {
        if ($line -match '^SHELL:(.+)') { $info.Shell = $Matches[1] }
        elseif ($line -match '^HOME:(.+)') { $info.HomeDir = $Matches[1] }
        elseif ($line -match '^GLIBC:(.+)') { $info.Glibc = $Matches[1] }
        elseif ($line -match '^OS:(.+)') { $info.OS = $Matches[1] }
        elseif ($line -match '^SYMLINK:YES') { $info.SymlinkExists = $true }
        elseif ($line -match '^TARGET:(.+)') { $info.SymlinkTarget = $Matches[1] }
        elseif ($line -match '^VERSIONS:(.+)') { 
            $versions = $Matches[1] -split ',' | Where-Object { $_ -match '^[a-f0-9]{40}$' }
            $info.InstalledVersions = $versions
        }
    }
    
    return $info
}

function Setup-WorkspaceSymlink {
    param(
        [string]$HostName,
        [string]$WorkspacePath,
        [bool]$SymlinkExists,
        [string]$CurrentTarget
    )
    
    if ($SymlinkExists -and $CurrentTarget -eq $WorkspacePath) {
        Write-Host "  [OK] Symlink already correctly configured" -ForegroundColor Green
        return $true
    }
    
    if ($DryRun) {
        Write-Host "  [DRY RUN] Would setup symlink: ~/.vscode-server -> $WorkspacePath" -ForegroundColor Yellow
        return $true
    }
    
    Write-Host "  Setting up workspace symlink..." -ForegroundColor Yellow
    
    $setupScript = @"
# Create workspace directory
mkdir -p '$WorkspacePath' || exit 1

# Backup and remove existing .vscode-server if it's a directory
if [ -d ~/.vscode-server ] && [ ! -L ~/.vscode-server ]; then
    echo 'Moving existing directory to workspace...'
    # Move contents if workspace is empty
    if [ ! -d '$WorkspacePath/bin' ] && [ -d ~/.vscode-server/bin ]; then
        cp -r ~/.vscode-server/* '$WorkspacePath/' 2>/dev/null || true
    fi
    rm -rf ~/.vscode-server
fi

# Remove broken symlink
if [ -L ~/.vscode-server ]; then
    rm -f ~/.vscode-server
fi

# Create new symlink
ln -sf '$WorkspacePath' ~/.vscode-server || exit 1

# Verify
if [ -L ~/.vscode-server ]; then
    TARGET=\$(readlink -f ~/.vscode-server)
    if [ "\$TARGET" = '$WorkspacePath' ]; then
        echo 'SUCCESS: Symlink created and verified'
        exit 0
    else
        echo "ERROR: Symlink points to wrong location: \$TARGET"
        exit 1
    fi
else
    echo 'ERROR: Symlink not created'
    exit 1
fi
"@
    
    $result = Invoke-SSHCommand -HostName $HostName -Command $setupScript
    
    if ($result -match "SUCCESS") {
        Write-Host "  [SUCCESS] Workspace symlink configured" -ForegroundColor Green
        return $true
    } else {
        Write-Host "  [ERROR] Failed to setup symlink" -ForegroundColor Red
        Write-Host "  Output: $result" -ForegroundColor Gray
        return $false
    }
}

function Install-VSCodeServer {
    param(
        [string]$HostName,
        [string]$CommitId,
        [bool]$IsLegacy
    )
    
    Write-Host "  Checking if version $CommitId is installed..." -ForegroundColor Gray
    
    # Check if already installed
    $checkScript = "test -f ~/.vscode-server/bin/$CommitId/node && echo INSTALLED || echo NOT_INSTALLED"
    $checkResult = Invoke-SSHCommand -HostName $HostName -Command $checkScript
    
    if ($checkResult -match "INSTALLED") {
        Write-Host "  [OK] Server version already installed" -ForegroundColor Green
        return $true
    }
    
    if ($DryRun) {
        Write-Host "  [DRY RUN] Would install VSCode server $CommitId" -ForegroundColor Yellow
        return $true
    }
    
    Write-Host "  Installing VSCode server version $CommitId..." -ForegroundColor Yellow
    
    $installScript = @"
set -e
cd ~/.vscode-server/bin || exit 1
mkdir -p '$CommitId' || exit 1
cd '$CommitId' || exit 1

echo 'Downloading server...'
if command -v curl >/dev/null 2>&1; then
    curl -fL 'https://update.code.visualstudio.com/commit:$CommitId/server-linux-x64/stable' -o vscode-server.tar.gz || exit 1
elif command -v wget >/dev/null 2>&1; then
    wget -q 'https://update.code.visualstudio.com/commit:$CommitId/server-linux-x64/stable' -O vscode-server.tar.gz || exit 1
else
    echo 'ERROR: Neither curl nor wget available'
    exit 1
fi

echo 'Extracting server...'
tar -xzf vscode-server.tar.gz --strip-components=1 || exit 1
rm -f vscode-server.tar.gz

# Make executable
chmod +x node 2>/dev/null || true
chmod +x */node 2>/dev/null || true
chmod +x bin/* 2>/dev/null || true

# Verify installation
if [ -f node ] || [ -f */node ]; then
    echo 'SUCCESS: Server installed'
    exit 0
else
    echo 'ERROR: Installation incomplete'
    exit 1
fi
"@
    
    $result = Invoke-SSHCommand -HostName $HostName -Command $installScript
    
    if ($result -match "SUCCESS") {
        Write-Host "  [SUCCESS] Server version $CommitId installed" -ForegroundColor Green
        return $true
    } else {
        Write-Host "  [ERROR] Installation failed" -ForegroundColor Red
        $result | ForEach-Object { Write-Host "    $_" -ForegroundColor Gray }
        return $false
    }
}

function Update-VSCodeSettings {
    param([hashtable]$HostConfigs)
    
    Write-Host "`n[Step] Updating VSCode Settings..." -ForegroundColor Magenta
    
    $settingsPath = "$env:APPDATA\Code\User\settings.json"
    
    if (-not (Test-Path $settingsPath)) {
        Write-Host "  [ERROR] VSCode settings not found" -ForegroundColor Red
        return $false
    }
    
    # Backup
    $backupPath = "$settingsPath.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
    
    if (-not $DryRun) {
        Copy-Item $settingsPath $backupPath
        Write-Host "  [OK] Backup created: $backupPath" -ForegroundColor Green
    } else {
        Write-Host "  [DRY RUN] Would create backup" -ForegroundColor Yellow
    }
    
    # Load settings
    $settings = Get-Content $settingsPath -Raw | ConvertFrom-Json
    
    # Initialize if needed
    if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.remotePlatform')) {
        $settings | Add-Member -NotePropertyName 'remote.SSH.remotePlatform' -NotePropertyValue (New-Object PSObject) -Force
    }
    if (-not ($settings.PSObject.Properties.Name -contains 'remote.SSH.serverInstallPath')) {
        $settings | Add-Member -NotePropertyName 'remote.SSH.serverInstallPath' -NotePropertyValue (New-Object PSObject) -Force
    }
    
    # Set general settings for better compatibility
    $settings | Add-Member -NotePropertyName 'remote.SSH.useExecServer' -NotePropertyValue $false -Force
    $settings | Add-Member -NotePropertyName 'remote.SSH.showLoginTerminal' -NotePropertyValue $true -Force
    $settings | Add-Member -NotePropertyName 'remote.SSH.useLocalServer' -NotePropertyValue $false -Force
    $settings | Add-Member -NotePropertyName 'remote.SSH.connectTimeout' -NotePropertyValue 30 -Force
    
    # Configure each host
    foreach ($hostName in $HostConfigs.Keys) {
        $config = $HostConfigs[$hostName]
        
        # Set platform
        $settings.'remote.SSH.remotePlatform' | Add-Member -NotePropertyName $hostName -NotePropertyValue 'linux' -Force
        
        # Set server install path
        if ($config.RequiresLegacy) {
            # For legacy hosts, use commit ID only (not full path - VSCode requirement)
            $settings.'remote.SSH.serverInstallPath' | Add-Member -NotePropertyName $hostName -NotePropertyValue $config.LegacyCommit -Force
            Write-Host "  $hostName -> Legacy server: $($config.LegacyCommit)" -ForegroundColor Yellow
        } else {
            # For current hosts, remove custom path (use latest)
            if ($settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Name -contains $hostName) {
                $settings.'remote.SSH.serverInstallPath'.PSObject.Properties.Remove($hostName)
            }
            Write-Host "  $hostName -> Current server (latest)" -ForegroundColor Green
        }
    }
    
    # Save settings
    if (-not $DryRun) {
        try {
            $settings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath -Encoding UTF8
            Write-Host "  [SUCCESS] VSCode settings updated" -ForegroundColor Green
            return $true
        } catch {
            Write-Host "  [ERROR] Failed to save settings: $($_.Exception.Message)" -ForegroundColor Red
            return $false
        }
    } else {
        Write-Host "  [DRY RUN] Would update settings" -ForegroundColor Yellow
        return $true
    }
}

function Clean-OldServers {
    param(
        [string]$HostName,
        [array]$KeepVersions
    )
    
    Write-Host "  Cleaning old server versions (keeping: $($KeepVersions -join ', '))..." -ForegroundColor Gray
    
    $cleanScript = @"
cd ~/.vscode-server/bin 2>/dev/null || exit 0
for dir in */; do
    commit=\${dir%/}
    case \$commit in
        $($KeepVersions -join '|'))
            echo "KEEP: \$commit"
            ;;
        *)
            echo "REMOVE: \$commit"
            rm -rf "\$commit" 2>/dev/null || true
            ;;
    esac
done
"@
    
    if ($DryRun) {
        Write-Host "  [DRY RUN] Would clean old versions" -ForegroundColor Yellow
        return
    }
    
    $result = Invoke-SSHCommand -HostName $HostName -Command $cleanScript
    $result | ForEach-Object { 
        if ($_ -match "REMOVE") {
            Write-Host "    $_" -ForegroundColor Yellow
        }
    }
}

# =============================================================================
# Main Execution
# =============================================================================

Write-Host "[Step 1] Checking All Hosts..." -ForegroundColor Magenta

$hostResults = @{}

foreach ($hostName in $hostConfig.Keys) {
    Write-Host "`n--- $hostName ---" -ForegroundColor Cyan
    
    $config = $hostConfig[$hostName]
    $info = Get-HostInfo -HostName $hostName
    
    $hostResults[$hostName] = @{
        Config = $config
        Info = $info
        Fixed = $false
    }
    
    if (-not $info.Connected) {
        Write-Host "  [SKIP] Host not accessible" -ForegroundColor Red
        continue
    }
    
    Write-Host "  Shell: $($info.Shell)" -ForegroundColor Gray
    Write-Host "  OS: $($info.OS)" -ForegroundColor Gray
    Write-Host "  GLIBC: $($info.Glibc) (Expected: $($config.ExpectedGlibc))" -ForegroundColor Gray
    Write-Host "  Home: $($info.HomeDir)" -ForegroundColor Gray
    Write-Host "  Symlink: $(if ($info.SymlinkExists) { 'YES' } else { 'NO' })" -ForegroundColor $(if ($info.SymlinkExists) { 'Green' } else { 'Yellow' })
    if ($info.SymlinkTarget) {
        Write-Host "  Target: $($info.SymlinkTarget)" -ForegroundColor Gray
        Write-Host "  Expected: $($config.WorkspacePath)" -ForegroundColor Gray
    }
    Write-Host "  Installed Versions: $($info.InstalledVersions.Count)" -ForegroundColor Gray
}

Write-Host "`n[Step 2] Fixing Issues..." -ForegroundColor Magenta

foreach ($hostName in $hostConfig.Keys) {
    $result = $hostResults[$hostName]
    
    if (-not $result.Info.Connected) { continue }
    
    Write-Host "`n--- Fixing $hostName ---" -ForegroundColor Cyan
    
    $config = $result.Config
    $info = $result.Info
    
    # Fix 1: Setup workspace symlink
    $symlinkOK = Setup-WorkspaceSymlink `
        -HostName $hostName `
        -WorkspacePath $config.WorkspacePath `
        -SymlinkExists $info.SymlinkExists `
        -CurrentTarget $info.SymlinkTarget
    
    if (-not $symlinkOK) {
        Write-Host "  [ERROR] Cannot proceed without working symlink" -ForegroundColor Red
        continue
    }
    
    # Fix 2: Install required server version
    if ($config.RequiresLegacy) {
        $installed = Install-VSCodeServer `
            -HostName $hostName `
            -CommitId $config.LegacyCommit `
            -IsLegacy $true
        
        if ($installed) {
            # Clean old versions
            if ($Force -and $info.InstalledVersions.Count -gt 1) {
                Clean-OldServers -HostName $hostName -KeepVersions @($config.LegacyCommit)
            }
        }
    } else {
        Write-Host "  [OK] Will use latest VSCode server" -ForegroundColor Green
        
        # Optionally clean very old versions
        if ($Force -and $info.InstalledVersions.Count -gt 2) {
            $latest = $info.InstalledVersions | Select-Object -Last 1
            Clean-OldServers -HostName $hostName -KeepVersions @($latest)
        }
    }
    
    $result.Fixed = $true
}

Write-Host "`n[Step 3] Updating VSCode Settings..." -ForegroundColor Magenta
Update-VSCodeSettings -HostConfigs $hostConfig

# =============================================================================
# Summary
# =============================================================================

Write-Host "`n=========================================" -ForegroundColor Cyan
Write-Host "SUMMARY" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan

foreach ($hostName in $hostConfig.Keys) {
    $result = $hostResults[$hostName]
    $config = $result.Config
    $info = $result.Info
    
    Write-Host "`n$hostName ($($config.HostName)):" -ForegroundColor $(if ($result.Fixed) { 'Green' } else { 'Yellow' })
    Write-Host "  Status: $(if ($result.Info.Connected) { 'Connected' } else { 'Not Connected' })" -ForegroundColor Gray
    
    if ($info.Connected) {
        Write-Host "  GLIBC: $($info.Glibc)" -ForegroundColor Gray
        Write-Host "  Server Type: $(if ($config.RequiresLegacy) { 'LEGACY' } else { 'CURRENT' })" -ForegroundColor $(if ($config.RequiresLegacy) { 'Yellow' } else { 'Green' })
        Write-Host "  Workspace: $($config.WorkspacePath)" -ForegroundColor Gray
        Write-Host "  Fixed: $(if ($result.Fixed) { 'YES' } else { 'NO' })" -ForegroundColor $(if ($result.Fixed) { 'Green' } else { 'Red' })
    }
}

Write-Host "`n=========================================" -ForegroundColor Cyan
Write-Host "NEXT STEPS" -ForegroundColor Yellow
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "1. RESTART VSCode completely" -ForegroundColor White
Write-Host "2. Kill any existing servers: Remote-SSH: Kill VS Code Server on Host" -ForegroundColor White
Write-Host "3. Try connecting to each host" -ForegroundColor White
Write-Host "4. If still issues, run with -Force to clean old versions:`n   .\fix-vscode-ssh-all-hosts.ps1 -Force" -ForegroundColor Gray

if ($DryRun) {
    Write-Host "`n[INFO] This was a DRY RUN. To apply changes, run without -DryRun" -ForegroundColor Yellow
}

Write-Host "`nCompleted at $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Green

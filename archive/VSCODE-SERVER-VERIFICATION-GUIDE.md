# VSCode SSH Server Verification & Auto-Fix Guide

## Overview

This comprehensive solution automatically verifies and fixes VSCode Remote SSH server installations across all configured hosts. The script is designed to be fully automated with minimal user interaction, making it suitable for distribution to customers.

## Features

✅ **Fully Automated** - No user prompts during execution  
✅ **Batch Processing** - Handles multiple hosts sequentially  
✅ **Auto-Retry Logic** - Attempts fixes up to 3 times per host  
✅ **Real Server Testing** - Actually tests if VSCode server can start  
✅ **Smart Detection** - Determines GLIBC version and installs appropriate server  
✅ **Auto-Fix Capabilities** - Repairs common issues automatically  
✅ **Progress Tracking** - Shows real-time progress and status  
✅ **Comprehensive Reporting** - Detailed summary of all operations  
✅ **Generic Design** - Works with any SSH host configuration  

## What It Checks and Fixes

### 1. **Connectivity**
- Tests SSH connection to each host
- Verifies basic shell command execution
- Handles connection timeouts gracefully

### 2. **Workspace Symlinks**
- Checks if `~/.vscode-server` is properly linked
- Creates symlinks to larger disk partitions (avoid quota issues)
- Migrates existing installations if needed

### 3. **Server Installation**
- Detects GLIBC version to determine compatibility
- Installs legacy server (v1.85.x) for GLIBC < 2.28
- Installs current server for GLIBC >= 2.28
- Verifies downloaded files are complete and executable

### 4. **Server Functionality**
- Tests if Node.js executable works
- Verifies server scripts are present
- Attempts to load server module
- Confirms server is ready to accept connections

### 5. **Common Issues**
- Clears hung processes and lock files
- Repairs file permissions
- Fixes broken installations
- Removes stale temporary files

### 6. **VSCode Settings**
- Updates `settings.json` with correct configuration
- Sets legacy server paths for old GLIBC hosts
- Configures optimal Remote SSH settings
- Creates backup before modifications

## Quick Start

### Basic Usage

```powershell
# Run with default settings (checks SC8, SC8_PCORE, ZSC28)
.\verify-and-fix-vscode-servers.ps1
```

### Advanced Options

```powershell
# Increase timeout for slow hosts
.\verify-and-fix-vscode-servers.ps1 -ServerStartTimeout 60

# More retry attempts for unreliable connections
.\verify-and-fix-vscode-servers.ps1 -MaxRetries 5

# Verbose output for debugging
.\verify-and-fix-vscode-servers.ps1 -Verbose

# All options combined
.\verify-and-fix-vscode-servers.ps1 -ServerStartTimeout 60 -MaxRetries 5 -Verbose
```

### Custom Host Configuration

```powershell
# Define your own hosts
$myHosts = @{
    'MyServer1' = @{
        HostName = 'server1.company.com'
        WorkspacePath = '/workspace/.vscode-server'
        RequiresLegacy = $false
    }
    'MyServer2' = @{
        HostName = 'server2.company.com'
        WorkspacePath = '/data/user/.vscode-server'
        RequiresLegacy = $true
        LegacyCommit = '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'
    }
}

.\verify-and-fix-vscode-servers.ps1 -CustomHosts $myHosts
```

## Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `ServerStartTimeout` | Int | 30 | Seconds to wait for server startup test |
| `MaxRetries` | Int | 3 | Number of retry attempts per host |
| `Verbose` | Switch | Off | Show detailed debug messages |
| `CustomHosts` | Hashtable | Built-in | Override default host configuration |

## Understanding the Output

### Progress Indicators

```
[OK]  - Success message (green)
[!]   - Warning message (yellow)
[X]   - Error message (red)
[i]   - Information message (white)
[D]   - Debug message (gray, only with -Verbose)
```

### Host Status

Each host will show:
- **READY** - Host is fully functional and ready for VSCode
- **FAILED** - Host has issues that could not be auto-fixed

### Summary Report

At the end, you'll see:
- Total hosts tested
- Number of successful/failed hosts
- Detailed status for each host including:
  - GLIBC version
  - Operating system
  - Available disk space
  - VSCode server readiness
  - List of issues (if any)

## Exit Codes

- **0** - All hosts verified successfully
- **1** - One or more hosts failed verification

## Typical Workflow

### First Run
```
1. Script connects to each host
2. Gathers system information
3. Detects issues
4. Applies fixes automatically
5. Tests server startup
6. Updates VSCode settings
7. Shows summary report
```

### What Gets Fixed Automatically

1. **Missing Symlinks** → Creates workspace symlinks
2. **Wrong Symlink Targets** → Updates symlinks to correct paths
3. **Missing Servers** → Downloads and installs appropriate version
4. **Broken Installations** → Re-downloads and reinstalls
5. **Permission Issues** → Repairs file permissions
6. **Hung Processes** → Kills stale processes and clears locks
7. **Old Lock Files** → Removes stale lock files and sockets
8. **VSCode Settings** → Updates configuration automatically

## Troubleshooting

### Host Shows "FAILED" Status

**Check SSH Access:**
```powershell
ssh <hostname> 'echo OK'
```

**Check Disk Space:**
```powershell
ssh <hostname> 'df -h ~'
```

**Manual Cleanup:**
```powershell
ssh <hostname> '/bin/bash -c "rm -rf ~/.vscode-server && mkdir -p ~/.vscode-server"'
```

**Re-run with Verbose:**
```powershell
.\verify-and-fix-vscode-servers.ps1 -Verbose
```

### Server Startup Test Fails

This usually means:
1. **GLIBC Too Old** - Host has GLIBC < 2.17 (unsupported)
2. **Architecture Mismatch** - Non-x64 architecture
3. **Disk Full** - No space to extract server
4. **Network Issues** - Cannot download server files

**Solutions:**
- Check GLIBC: `ssh <hostname> 'ldd --version'`
- Check arch: `ssh <hostname> 'uname -m'` (should be x86_64)
- Check space: `ssh <hostname> 'df -h ~/.vscode-server'`
- Try manual download: See manual installation section

### Timeout Errors

**Increase Timeout:**
```powershell
.\verify-and-fix-vscode-servers.ps1 -ServerStartTimeout 90
```

**Check Network Latency:**
```powershell
Test-Connection <hostname> -Count 5
```

### Settings Not Applied

**Verify Settings File:**
```powershell
code "$env:APPDATA\Code\User\settings.json"
```

**Restore from Backup:**
```powershell
# List backups
Get-ChildItem "$env:APPDATA\Code\User\settings.json.backup_*"

# Restore specific backup
Copy-Item "$env:APPDATA\Code\User\settings.json.backup_YYYYMMDD_HHMMSS" "$env:APPDATA\Code\User\settings.json"
```

## Manual Installation (If Script Fails)

### For GLIBC >= 2.28 (Current Server)

```bash
# SSH to host
ssh <hostname>

# Create directory
mkdir -p ~/.vscode-server/bin
cd ~/.vscode-server/bin

# Download (replace COMMIT with latest)
COMMIT=7d842fb85a0275a4a8e4d7e040d2625abbf7f084
curl -fsSL "https://update.code.visualstudio.com/commit:$COMMIT/server-linux-x64/stable" -o vscode-server.tar.gz

# Extract
mkdir -p $COMMIT
cd $COMMIT
tar -xzf ../vscode-server.tar.gz --strip-components=1
rm ../vscode-server.tar.gz

# Make executable
chmod +x node bin/*

# Test
./node --version
```

### For GLIBC 2.17-2.27 (Legacy Server)

```bash
# SSH to host
ssh <hostname>

# Use legacy commit
COMMIT=0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2

# Follow same steps as above with legacy commit
```

## Customization for Customers

### Detecting Hosts from SSH Config

Add this function to auto-discover hosts:

```powershell
function Get-SSHHostsFromConfig {
    $configPath = "$env:USERPROFILE\.ssh\config"
    if (-not (Test-Path $configPath)) { return @() }
    
    $hosts = @()
    $content = Get-Content $configPath
    
    foreach ($line in $content) {
        if ($line -match '^\s*Host\s+([^\s*]+)') {
            $hosts += $Matches[1]
        }
    }
    
    return $hosts | Where-Object { $_ -notmatch '\*' }
}

# Use in script
$discoveredHosts = Get-SSHHostsFromConfig
```

### Auto-Detect Workspace Paths

Add this to automatically find best workspace location:

```powershell
function Find-BestWorkspacePath {
    param([string]$HostName)
    
    $script = @'
# Find largest mounted filesystem
df -h | awk 'NR>1 {print $6, $4}' | while read mount size; do
    if [[ "$mount" == /nfs/* ]] || [[ "$mount" == /data/* ]]; then
        echo "$mount:$size"
    fi
done | sort -t: -k2 -hr | head -1 | cut -d: -f1
'@
    
    $result = ssh $HostName "/bin/bash -c '$script'" 2>&1
    if ($result) {
        return "$result/.vscode-server"
    }
    return $null
}
```

### Detect GLIBC Automatically

Already built-in! The script automatically:
1. Connects to each host
2. Checks `ldd --version`
3. Installs legacy server if GLIBC < 2.28
4. Installs current server if GLIBC >= 2.28

## Best Practices

### Before Running
✅ Ensure you can SSH to all hosts without password (use SSH keys)  
✅ Have VSCode installed locally  
✅ Close VSCode before running the script  
✅ Backup your existing `~/.ssh/config` if making changes  

### After Running
✅ Restart VSCode completely  
✅ Test connection to each host  
✅ If connection fails, use "Kill VS Code Server on Host" and retry  
✅ Save the output log for troubleshooting  

### Regular Maintenance
✅ Run this script after VSCode updates  
✅ Run after changing SSH host configurations  
✅ Run if experiencing connection issues  
✅ Keep a copy of your VSCode settings backup  

## Integration Examples

### Run on Schedule (Task Scheduler)

```powershell
# Create scheduled task that runs daily
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument '-File "C:\Path\To\verify-and-fix-vscode-servers.ps1"'

$trigger = New-ScheduledTaskTrigger -Daily -At 3am

Register-ScheduledTask -TaskName "VSCode Server Verification" `
    -Action $action -Trigger $trigger -Description "Daily VSCode server check"
```

### Run from CI/CD Pipeline

```yaml
# Azure DevOps example
- task: PowerShell@2
  inputs:
    filePath: 'verify-and-fix-vscode-servers.ps1'
    arguments: '-Verbose'
  displayName: 'Verify VSCode Servers'
```

### Email Report

Add to end of script:

```powershell
# Generate HTML report
$htmlReport = @"
<html><body>
<h1>VSCode Server Status Report</h1>
<p>Date: $(Get-Date)</p>
<h2>Results:</h2>
<ul>
$(foreach ($h in $allResults.Keys) {
    $r = $allResults[$h]
    $status = if ($r.Success) { "✅ READY" } else { "❌ FAILED" }
    "<li><b>$h</b>: $status</li>"
})
</ul>
</body></html>
"@

# Send email (requires configuration)
Send-MailMessage -To "admin@company.com" `
    -From "vscode-monitor@company.com" `
    -Subject "VSCode Server Status" `
    -Body $htmlReport -BodyAsHtml
```

## Support

For issues or questions:

1. Run with `-Verbose` flag for detailed logs
2. Check VSCode Remote SSH logs: `Ctrl+Shift+P` → "Remote-SSH: Show Log"
3. Verify SSH config: `~/.ssh/config`
4. Check VSCode settings: `%APPDATA%\Code\User\settings.json`
5. Test manual SSH: `ssh <hostname> 'echo OK'`

## Version History

- **v1.0** - Initial release with full auto-fix capabilities
  - Batch verification of multiple hosts
  - Auto-retry logic with configurable attempts
  - Real VSCode server startup testing
  - Automatic issue detection and repair
  - VSCode settings integration
  - Comprehensive reporting

## License

Free to use and modify for your organization's needs.

---

**Last Updated:** October 2025  
**Compatibility:** Windows 10/11, PowerShell 5.1+, VSCode with Remote-SSH extension

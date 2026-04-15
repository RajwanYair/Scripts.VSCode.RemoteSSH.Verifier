# Quick Start - VSCode SSH Server Verification

## TL;DR

```powershell
# Run the auto-fix script
.\verify-and-fix-vscode-servers.ps1

# Then restart VSCode and connect!
```

## What This Does

Automatically checks all your SSH hosts and:
- ✅ Verifies connectivity  
- ✅ Tests VSCode server startup (not just installation!)
- ✅ Fixes broken symlinks
- ✅ Installs missing servers
- ✅ Repairs permissions
- ✅ Clears hung processes
- ✅ Updates VSCode settings
- ✅ Retries up to 3 times per host

## Files Overview

| File | Purpose | When to Use |
|------|---------|-------------|
| `verify-and-fix-vscode-servers.ps1` | **Main script** - Batch verification & auto-fix | Run this first! |
| `VSCODE-SERVER-VERIFICATION-GUIDE.md` | Complete guide with troubleshooting | For customers/documentation |
| `fix-vscode-ssh-all-hosts.ps1` | Setup script (older) | Initial setup or force reinstall |
| `SOLUTION-SUMMARY.md` | Technical documentation | Understanding the solution |
| `QUICK-REFERENCE.md` | Command cheat sheet | Quick lookups |

## The Difference

### verify-and-fix-vscode-servers.ps1 (NEW! ⭐)
- **Tests actual VSCode server startup** - not just file presence
- Fully automated with retries
- No user prompts
- Real server functionality testing
- Better for customers (generic)

### fix-vscode-ssh-all-hosts.ps1 (Original)
- Focuses on installation and setup
- User intervention sometimes needed
- Good for initial setup
- Specific to your hosts

## Usage Examples

### Basic - Check Everything
```powershell
.\verify-and-fix-vscode-servers.ps1
```

### Slow Networks - Increase Timeout
```powershell
.\verify-and-fix-vscode-servers.ps1 -ServerStartTimeout 60
```

### Unreliable Connections - More Retries
```powershell
.\verify-and-fix-vscode-servers.ps1 -MaxRetries 5
```

### Debug Mode
```powershell
.\verify-and-fix-vscode-servers.ps1 -Verbose
```

### Custom Hosts
```powershell
$myHosts = @{
    'DevServer' = @{
        HostName = 'dev.company.com'
        WorkspacePath = '/workspace/.vscode-server'
        RequiresLegacy = $false
    }
}
.\verify-and-fix-vscode-servers.ps1 -CustomHosts $myHosts
```

## Understanding Output

```
[OK]  Success (green)
[!]   Warning (yellow)
[X]   Error (red)
[i]   Info (white)
[D]   Debug (gray - only with -Verbose)
```

## Success = All Green!

```
=============================================
 FINAL SUMMARY
=============================================

Total Hosts: 3
Successful: 3  ← All working!
Failed: 0      ← Nothing broken!

[OK] SC8: READY
     VSCode Server: Ready

[OK] SC8_PCORE: READY
     VSCode Server: Ready

[OK] ZSC28: READY
     VSCode Server: Ready
```

## What Gets Tested

The script performs **real server startup tests**:

1. **Node.js executable** - Can it run?
2. **Server scripts** - Are they present?
3. **Module loading** - Can Node require the server module?
4. **Startup readiness** - Is everything ready to accept connections?

This is much more thorough than just checking if files exist!

## Quick Troubleshooting

### Host Shows FAILED

1. Test SSH manually:
```powershell
ssh <hostname> 'echo OK'
```

2. Check disk space:
```powershell
ssh <hostname> 'df -h ~'
```

3. Run with verbose:
```powershell
.\verify-and-fix-vscode-servers.ps1 -Verbose
```

### After Script Runs Successfully

1. **Close VSCode completely** (important!)
2. **Restart VSCode**
3. **Connect to host** via Remote-SSH
4. If still issues: `Ctrl+Shift+P` → "Remote-SSH: Kill VS Code Server on Host"
5. Try connecting again

### Clean Slate (Nuclear Option)

```powershell
# Backup settings first!
Copy-Item "$env:APPDATA\Code\User\settings.json" "$env:APPDATA\Code\User\settings.json.backup"

# Clean remote
ssh <hostname> '/bin/bash -c "rm -rf ~/.vscode-server/*"'

# Run fix script
.\verify-and-fix-vscode-servers.ps1
```

## For Customers

This solution is **fully generic** and works with any SSH configuration:

- Auto-detects GLIBC version
- Works with any Unix shell (tcsh, bash, zsh, etc.)
- Handles quota limitations via symlinks
- No hardcoded paths or assumptions
- Comprehensive error handling
- Detailed reporting

Just customize the host configuration in the script or pass `-CustomHosts` parameter!

## Key Features for Production Use

✅ **Zero user prompts** - Runs completely unattended  
✅ **Auto-retry logic** - Handles transient failures  
✅ **Comprehensive testing** - Actually verifies server works  
✅ **Safe operations** - Creates backups before changes  
✅ **Exit codes** - Script returns 0 for success, 1 for failures  
✅ **Detailed logging** - Full audit trail of all operations  

## Integration

### CI/CD Pipeline
```powershell
.\verify-and-fix-vscode-servers.ps1
if ($LASTEXITCODE -eq 0) {
    Write-Host "All hosts ready!"
} else {
    Write-Error "Some hosts failed verification"
    exit 1
}
```

### Scheduled Task
```powershell
$action = New-ScheduledTaskAction -Execute 'powershell.exe' `
    -Argument '-File "C:\Scripts\verify-and-fix-vscode-servers.ps1"'
$trigger = New-ScheduledTaskTrigger -Daily -At 3am
Register-ScheduledTask -TaskName "VSCode Server Check" `
    -Action $action -Trigger $trigger
```

## Need Help?

1. Check `VSCODE-SERVER-VERIFICATION-GUIDE.md` for detailed documentation
2. Run with `-Verbose` for debug output
3. Check VSCode Remote SSH logs: `Ctrl+Shift+P` → "Remote-SSH: Show Log"
4. Verify SSH works: `ssh <hostname> 'echo OK'`

---

**Pro Tip:** Run this script after:
- VSCode updates
- Adding new SSH hosts
- Experiencing connection issues
- Server OS updates

**Remember:** Always restart VSCode after the script completes!

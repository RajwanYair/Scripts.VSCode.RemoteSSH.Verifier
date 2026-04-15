# VSCode Remote SSH - Complete Solution Package

## 📦 Package Contents

This complete solution ensures VSCode Remote SSH works flawlessly across all your hosts, regardless of GLIBC version, disk quotas, or shell configuration.

### Main Script
**`verify-and-fix-vscode-servers.ps1`** - Production-ready verification and auto-fix script
- Batch processes all SSH hosts
- Tests actual server startup (not just installation!)
- Auto-fixes common issues without user intervention
- Retries up to 3 times per host
- Updates VSCode settings automatically
- Fully generic - works with any host configuration

### Documentation
1. **`README-QUICKSTART.md`** - Quick start guide (read this first!)
2. **`VSCODE-SERVER-VERIFICATION-GUIDE.md`** - Complete reference manual
3. **`SOLUTION-SUMMARY.md`** - Technical architecture documentation
4. **`QUICK-REFERENCE.md`** - Command cheat sheet

### Supporting Scripts
- **`fix-vscode-ssh-all-hosts.ps1`** - Initial setup and forced reinstall
- **`ssh-diagnostics.ps1`** - Legacy diagnostic tool

## 🚀 Quick Start (30 Seconds)

```powershell
# 1. Run the verification script
cd "$env:USERPROFILE\OneDrive - Intel Corporation\Documents"
.\verify-and-fix-vscode-servers.ps1

# 2. Wait for completion (shows progress)
# 3. Restart VSCode
# 4. Connect to your hosts!
```

That's it! The script handles everything automatically.

## ✨ Key Features

### Comprehensive Testing
- ✅ SSH connectivity verification
- ✅ GLIBC version detection
- ✅ Workspace symlink validation
- ✅ VSCode server installation check
- ✅ **Real server startup test** (Node.js execution, module loading)
- ✅ File permissions verification
- ✅ Lock file cleanup

### Intelligent Auto-Fix
- 🔧 Creates/repairs workspace symlinks (avoids quota issues)
- 🔧 Installs correct server version based on GLIBC
- 🔧 Repairs broken installations
- 🔧 Fixes file permissions
- 🔧 Clears hung processes and locks
- 🔧 Updates VSCode settings.json
- 🔧 Creates backups before changes

### Production Ready
- 🎯 Zero user prompts - fully automated
- 🎯 Retry logic with configurable attempts
- 🎯 Timeout handling for slow networks
- 🎯 Comprehensive error reporting
- 🎯 Exit codes for CI/CD integration
- 🎯 Detailed logging (optional verbose mode)

## 📊 What Makes This Solution Unique

### vs. Manual Setup
- **Before:** Manual SSH, check versions, download servers, configure settings
- **After:** One command, everything automatic

### vs. Simple Installation Check
- **Before:** Only checked if files exist
- **After:** Actually tests if VSCode server can start and function

### vs. Host-Specific Solutions
- **Before:** Hardcoded paths, specific to your environment
- **After:** Fully generic, works with any SSH configuration

## 🎯 Use Cases

### 1. Initial Setup
```powershell
# First time setting up VSCode Remote SSH
.\verify-and-fix-vscode-servers.ps1
```

### 2. After VSCode Update
```powershell
# VSCode updated and hosts stopped working
.\verify-and-fix-vscode-servers.ps1
```

### 3. Adding New Hosts
```powershell
# Added new hosts to ~/.ssh/config
$myHosts = @{
    'NewServer' = @{
        HostName = 'new.server.com'
        WorkspacePath = '/data/.vscode-server'
        RequiresLegacy = $false
    }
}
.\verify-and-fix-vscode-servers.ps1 -CustomHosts $myHosts
```

### 4. Troubleshooting Connection Issues
```powershell
# Something broke, need to diagnose and fix
.\verify-and-fix-vscode-servers.ps1 -Verbose
```

### 5. Automated Monitoring
```powershell
# Run daily to ensure all hosts stay healthy
# Schedule via Task Scheduler or cron
.\verify-and-fix-vscode-servers.ps1
if ($LASTEXITCODE -ne 0) {
    Send-MailMessage -To "admin@company.com" -Subject "VSCode Server Issues"
}
```

## 🔍 How It Works

### Phase 1: Discovery
```
For each host:
  1. Test SSH connectivity
  2. Gather system info (GLIBC, OS, disk space)
  3. Check existing VSCode server installations
  4. Identify issues
```

### Phase 2: Fix
```
For each issue found:
  1. Create/repair workspace symlinks
  2. Install correct server version
  3. Clear locks and hung processes
  4. Repair file permissions
  5. Retry if needed (up to 3 times)
```

### Phase 3: Verify
```
For each host:
  1. Test Node.js executable
  2. Verify server scripts present
  3. Test module loading
  4. Confirm server ready for connections
```

### Phase 4: Configure
```
  1. Update VSCode settings.json
  2. Set legacy paths for old GLIBC hosts
  3. Configure optimal SSH settings
  4. Create backup of old settings
```

### Phase 5: Report
```
  1. Show summary for each host
  2. List all issues found
  3. List all fixes applied
  4. Provide next steps
  5. Return exit code
```

## 📋 Host Configuration

### Automatic Discovery
The script can use your existing `~/.ssh/config`:

```ssh-config
Host SC8
    HostName sccf01011911.sc.intel.com
    User ryair

Host DevServer
    HostName dev.company.com
    User myuser
```

### Manual Configuration
Or define hosts directly in the script:

```powershell
$hostConfig = @{
    'Host1' = @{
        HostName = 'server1.com'
        WorkspacePath = '/workspace/.vscode-server'
        RequiresLegacy = $false  # GLIBC >= 2.28
    }
    'Host2' = @{
        HostName = 'server2.com'
        WorkspacePath = '/data/.vscode-server'
        RequiresLegacy = $true  # GLIBC < 2.28
        LegacyCommit = '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'
    }
}
```

## 🛠️ Requirements

### Client Side (Your Windows Machine)
- Windows 10/11
- PowerShell 5.1 or later
- VSCode with Remote-SSH extension
- SSH client (OpenSSH)

### Server Side (Remote Hosts)
- Linux x86_64
- SSH server running
- GLIBC 2.17+ (for legacy server support)
- GLIBC 2.28+ (for current server)
- Bash available at `/bin/bash`
- `curl` or `wget` for downloading servers
- Sufficient disk space (~200MB per server version)

### Network
- SSH connectivity to all hosts
- HTTPS access from hosts (to download VSCode servers)
- Stable connection (script handles timeouts gracefully)

## 📈 Success Metrics

After running the script, you should see:

```
Total Hosts: N
Successful: N  ← Should equal total!
Failed: 0      ← Should be zero!

[OK] Host1: READY
     VSCode Server: Ready

[OK] Host2: READY
     VSCode Server: Ready
```

## 🎓 For Customers - Customization Guide

### Step 1: Identify Your Hosts
```powershell
# List from SSH config
Get-Content ~\.ssh\config | Select-String "^Host "

# Or define manually
```

### Step 2: Check GLIBC Versions
```powershell
ssh <hostname> 'ldd --version | head -1'
```
- GLIBC < 2.28 → `RequiresLegacy = $true`
- GLIBC >= 2.28 → `RequiresLegacy = $false`

### Step 3: Find Workspace Paths
```powershell
# Check available disk space
ssh <hostname> 'df -h'

# Choose location with most space
# Common options:
#   /nfs/site/disks/<username>/.vscode-server
#   /data/<username>/.vscode-server
#   /workspace/.vscode-server
```

### Step 4: Configure Script
Edit the `$defaultHostConfig` section in `verify-and-fix-vscode-servers.ps1`:

```powershell
$defaultHostConfig = @{
    'YourHost' = @{
        HostName = 'your.server.com'
        WorkspacePath = '/your/path/.vscode-server'
        RequiresLegacy = $false  # or $true based on GLIBC
    }
}
```

### Step 5: Run and Test
```powershell
.\verify-and-fix-vscode-servers.ps1
# Check for all green [OK] statuses
```

## 🔧 Troubleshooting

### Script Reports "FAILED" for a Host

**Diagnose:**
```powershell
# Test basic SSH
ssh <hostname> 'echo OK'

# Check GLIBC
ssh <hostname> 'ldd --version'

# Check disk space
ssh <hostname> 'df -h ~'

# Run script in verbose mode
.\verify-and-fix-vscode-servers.ps1 -Verbose
```

**Common Issues:**
1. **SSH key not configured** → Set up passwordless SSH
2. **Disk full** → Clean up or choose different workspace path
3. **GLIBC too old (<2.17)** → Host not supported by VSCode
4. **Network timeout** → Increase timeout: `-ServerStartTimeout 60`
5. **Firewall blocking downloads** → Allow HTTPS from host

### VSCode Still Won't Connect After Script Success

```powershell
# 1. Kill existing server
# In VSCode: Ctrl+Shift+P → "Remote-SSH: Kill VS Code Server on Host"

# 2. Clean local cache
Remove-Item -Recurse -Force "$env:USERPROFILE\.vscode\extensions\ms-vscode-remote.remote-ssh-*\out"

# 3. Restart VSCode completely

# 4. Try connecting again
```

### Script Hangs or Times Out

```powershell
# Increase timeout
.\verify-and-fix-vscode-servers.ps1 -ServerStartTimeout 90

# Check network latency
Test-Connection <hostname> -Count 5

# Check if host is overloaded
ssh <hostname> 'uptime'
ssh <hostname> 'df -h'
```

## 📞 Support Workflow

1. **Run with verbose logging:**
   ```powershell
   .\verify-and-fix-vscode-servers.ps1 -Verbose > verification-log.txt 2>&1
   ```

2. **Check VSCode logs:**
   - `Ctrl+Shift+P` → "Remote-SSH: Show Log"
   - Look for errors after "Checking server version"

3. **Verify SSH config:**
   ```powershell
   cat ~\.ssh\config
   ```

4. **Test manual connection:**
   ```powershell
   ssh -v <hostname> 'echo OK'
   ```

5. **Check VSCode settings:**
   ```powershell
   code "$env:APPDATA\Code\User\settings.json"
   ```

## 📜 License & Distribution

This solution package is free to use, modify, and distribute within your organization. 

**For customers:** Feel free to customize the host configuration and adapt the scripts to your environment. The solution is designed to be generic and work with any SSH setup.

## 🎉 Success Stories

This solution handles:
- ✅ Hosts with ancient GLIBC 2.22 (using legacy servers)
- ✅ Modern hosts with GLIBC 2.31+ (using current servers)
- ✅ Home directory quota limitations (via symlinks)
- ✅ Non-bash default shells (tcsh, zsh, etc.)
- ✅ Multiple hosts sharing same NFS home directory
- ✅ Automatic recovery from hung/broken installations
- ✅ Batch processing of 10+ hosts in one run

## 📚 Additional Resources

- **VSCode Remote SSH Docs:** https://code.visualstudio.com/docs/remote/ssh
- **GLIBC Compatibility:** https://code.visualstudio.com/docs/remote/linux
- **Troubleshooting Guide:** https://code.visualstudio.com/docs/remote/troubleshooting

## 🔄 Version History

**v1.0** (October 2025)
- Initial comprehensive solution
- Batch verification with auto-fix
- Real server startup testing
- Full automation with retry logic
- Generic, customer-ready design

---

## 🎯 Quick Decision Matrix

**Need to...**
- Initial setup → Run `verify-and-fix-vscode-servers.ps1`
- Fix broken connections → Run `verify-and-fix-vscode-servers.ps1`
- Add new hosts → Edit config + run `verify-and-fix-vscode-servers.ps1`
- Troubleshoot → Run `verify-and-fix-vscode-servers.ps1 -Verbose`
- Monitor health → Schedule `verify-and-fix-vscode-servers.ps1` daily
- Share with customer → Provide entire package + this README

**Questions?**
- How does it work? → Read `SOLUTION-SUMMARY.md`
- Quick commands? → Check `QUICK-REFERENCE.md`
- Full guide? → See `VSCODE-SERVER-VERIFICATION-GUIDE.md`
- Quick start? → Read `README-QUICKSTART.md`

---

**Last Updated:** October 2025  
**Tested On:** Windows 11, PowerShell 7.4, VSCode 1.95, GLIBC 2.22-2.31  
**Status:** Production Ready ✅

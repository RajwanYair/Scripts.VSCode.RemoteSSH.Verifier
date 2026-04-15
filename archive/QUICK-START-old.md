# VSCode Remote SSH Tool - Quick Reference

## 🚀 For End Users

### Basic Usage
```powershell
cd "C:\...\Scripts.VSCode.RemoteSSH.Verifier"
.\VSCode-SSH-Remote-Verifier.ps1
```

### Common Options
```powershell
# Specific hosts only
.\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "host1,host2"

# More retries for flaky connections
.\VSCode-SSH-Remote-Verifier.ps1 -MaxRetries 5

# Longer timeout for slow networks
.\VSCode-SSH-Remote-Verifier.ps1 -ServerStartTimeout 60

# Debug mode
.\VSCode-SSH-Remote-Verifier.ps1 -Verbose
```

### After Running
1. **Restart VSCode**
2. Press F1 → "Remote-SSH: Connect to Host"
3. Select your host
4. Start coding!

---

## 📂 File Guide

| File | Use This For |
|------|-------------|
| `VSCode-SSH-Remote-Verifier.ps1` | **Main script** - Run this! |
| `README.md` | Comprehensive documentation |
| `DEPLOYMENT-GUIDE.md` | Team rollout instructions |
| `PROJECT-SUMMARY.md` | Project overview & metrics |
| `archive/` | Old scripts (reference only) |
| `docs/` | Legacy documentation |

---

## 🔧 Troubleshooting Quick Fixes

### Connection Fails
```powershell
# In VSCode: F1 → "Remote-SSH: Kill VS Code Server on Host"
# Then try connecting again
```

### Script Fails
```powershell
# Run with verbose mode
.\VSCode-SSH-Remote-Verifier.ps1 -Verbose

# Test SSH manually
ssh your-host 'echo OK'
```

### Settings Issues
```powershell
# Skip settings update and do manually
.\VSCode-SSH-Remote-Verifier.ps1 -SkipVSCodeSettingsUpdate
```

---

## 📋 Prerequisites Checklist

- [ ] SSH keys set up
- [ ] SSH config file exists at `~/.ssh/config`
- [ ] Can connect via SSH: `ssh hostname 'echo OK'`
- [ ] VSCode installed
- [ ] PowerShell 5.1+ (built-in on Windows 10/11)

---

## 🆘 Get Help

1. **Documentation**: See `README.md`
2. **Troubleshooting**: See README.md → Troubleshooting section
3. **Team Support**: [Your team channel]
4. **Project Owner**: [Your contact]

---

## 📊 What The Script Does

```
1. Discovers SSH hosts from your SSH config
2. Tests connectivity to each host
3. Detects OS, platform, GLIBC version
4. Determines correct VSCode server version
5. Creates workspace symlinks (if needed)
6. Installs/verifies VSCode servers
7. Updates VSCode settings.json
8. Provides comprehensive report
```

---

## ✅ Success Indicators

Look for:
- ✅ Green `[✓]` symbols for each host
- ✅ Status: "READY FOR VSCODE"
- ✅ All hosts show "READY" in final summary
- ✅ Script exits with code 0

---

## 🎯 Common Commands

```powershell
# Standard run
.\VSCode-SSH-Remote-Verifier.ps1

# Custom workspace path
.\VSCode-SSH-Remote-Verifier.ps1 -DefaultWorkspaceBasePath "/custom/path"

# Process one host only
.\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "myhost"

# Max debugging info
.\VSCode-SSH-Remote-Verifier.ps1 -Verbose -MaxRetries 5
```

---

## 🗂️ SSH Config Template

```ssh-config
# ~/.ssh/config
Host myserver
    HostName server.company.com
    User myusername
    IdentityFile ~/.ssh/id_rsa
    IdentitiesOnly yes
```

---

## 📅 When To Run

- ✅ First time setup
- ✅ Adding new hosts
- ✅ After VSCode updates
- ✅ When connections start failing
- ✅ Monthly maintenance (optional)

---

**Quick Start**: `.\VSCode-SSH-Remote-Verifier.ps1`  
**Full Docs**: `README.md`  
**Version**: 2.0  
**Updated**: October 29, 2025

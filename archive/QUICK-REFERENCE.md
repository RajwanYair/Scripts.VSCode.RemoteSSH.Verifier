# VSCode SSH Quick Reference

## ✅ Current Status (All Working!)

| Host | GLIBC | Server Type | Workspace | Status |
|------|-------|-------------|-----------|--------|
| **SC8** | 2.22 | Legacy (1.85.x) | /nfs/site/disks/ryair_wa/.vscode-server | ✅ READY |
| **SC8_PCORE** | 2.31 | Current (latest) | /nfs/site/disks/ryair_wa/.vscode-server | ✅ READY |
| **ZSC28** | 2.31 | Current (latest) | /nfs/site/disks/ryair_wa01/.vscode-server | ✅ READY |

---

## 🚀 Quick Commands

### Connect to Host (in VSCode)
```
1. Press F1 or Ctrl+Shift+P
2. Type: Remote-SSH: Connect to Host
3. Select: SC8, SC8_PCORE, or ZSC28
```

### If Connection Fails
```
1. F1 → Remote-SSH: Kill VS Code Server on Host
2. Select the problematic host
3. Try connecting again
```

### Fix All Hosts (PowerShell)
```powershell
.\fix-vscode-ssh-all-hosts.ps1
```

### Check Host Status (PowerShell)
```powershell
ssh SC8 '/bin/bash -c "ldd --version; ls -la ~/.vscode-server"'
```

---

## 🔧 Files You Created

| File | Purpose |
|------|---------|
| `fix-vscode-ssh-all-hosts.ps1` | **Main fix script** - fixes all hosts |
| `vscode-ssh-simple-diagnostic.ps1` | Diagnostic and configuration tool |
| `SOLUTION-SUMMARY.md` | Complete documentation |
| `README-vscode-ssh-setup.md` | Detailed setup guide |

---

## 📍 Important Paths

### Windows (Local)
- VSCode Settings: `%APPDATA%\Code\User\settings.json`
- Backups: `%APPDATA%\Code\User\settings.json.backup_*`

### Linux (Remote)
- Symlink: `~/.vscode-server` → `/nfs/site/disks/ryair_wa/.vscode-server`
- Servers: `~/.vscode-server/bin/<commit-id>/`

---

## 🎯 Key Settings (Already Configured)

```json
{
  "remote.SSH.serverInstallPath": {
    "SC8": "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
  },
  "remote.SSH.remotePlatform": {
    "SC8": "linux",
    "SC8_PCORE": "linux", 
    "ZSC28": "linux"
  },
  "remote.SSH.useExecServer": false,
  "remote.SSH.showLoginTerminal": true
}
```

---

## 🆘 Troubleshooting

### "Could not establish connection"
→ `F1` → `Remote-SSH: Kill VS Code Server on Host` → Retry

### "Platform could not be detected"
→ Already fixed in settings.json

### "Downloading VS Code Server failed"
→ Check network connection
→ Re-run `fix-vscode-ssh-all-hosts.ps1`

### "No such file or directory: node"
→ Re-run `fix-vscode-ssh-all-hosts.ps1 -Force`

### "Disk quota exceeded"
→ Already fixed with symlinks to larger disks

---

## 💡 Pro Tips

1. **Restart VSCode** after any configuration changes
2. **Kill server** before major changes
3. **Check symlinks** if servers don't persist
4. **Use Force flag** to clean old versions: `-Force`

---

## 📞 Quick Checks

```powershell
# Test all hosts
foreach ($h in @('SC8','SC8_PCORE','ZSC28')) {
    echo "`n$h`:"; 
    ssh $h '/bin/bash -c "echo OK"'
}

# Check GLIBC versions
ssh SC8 '/bin/bash -c "ldd --version | head -1"'
ssh SC8_PCORE '/bin/bash -c "ldd --version | head -1"'
ssh ZSC28 '/bin/bash -c "ldd --version | head -1"'

# Check symlinks
ssh SC8 '/bin/bash -c "readlink -f ~/.vscode-server"'
```

---

**Last Updated**: October 29, 2025  
**Status**: ✅ ALL SYSTEMS OPERATIONAL

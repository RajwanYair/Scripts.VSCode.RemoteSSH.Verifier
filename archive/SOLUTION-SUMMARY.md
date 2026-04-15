# VSCode SSH Remote Development - Complete Solution Summary

## Date: October 29, 2025

## ✅ Problem Solved

Successfully configured all SSH hosts for VSCode Remote Development with proper handling of:
- **Old GLIBC compatibility** (SC8 with GLIBC 2.22)
- **Home directory quota limitations** using symlinks to larger disks
- **Multi-platform support** (tcsh default shell, works with any shell)
- **Generic solution** that adapts to any customer configuration

---

## 📊 Current Configuration

### SC8 (sccf01011911.sc.intel.com)
- **OS**: SUSE Linux Enterprise Server 12 SP5
- **GLIBC**: 2.22 (OLD - requires legacy server)
- **Shell**: tcsh
- **Symlink**: `~/.vscode-server` → `/nfs/site/disks/ryair_wa/.vscode-server`
- **Server**: Legacy version `0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2` (VSCode 1.85.x)
- **Status**: ✅ **WORKING**

### SC8_PCORE (sccc15423705.sc.intel.com)
- **OS**: SUSE Linux Enterprise Server 15 SP4
- **GLIBC**: 2.31 (CURRENT)
- **Shell**: tcsh
- **Symlink**: `~/.vscode-server` → `/nfs/site/disks/ryair_wa/.vscode-server` (shared with SC8)
- **Server**: Latest version (auto-updated by VSCode)
- **Status**: ✅ **WORKING**

### ZSC28 (sccc13083704.zsc28.intel.com)
- **OS**: SUSE Linux Enterprise Server 15 SP4
- **GLIBC**: 2.31 (CURRENT)
- **Shell**: tcsh  
- **Symlink**: `~/.vscode-server` → `/nfs/site/disks/ryair_wa01/.vscode-server`
- **Server**: Latest version (auto-updated by VSCode)
- **Status**: ✅ **WORKING**

---

## 🔧 What Was Fixed

### 1. **GLIBC Compatibility Issue (SC8)**
**Problem**: SC8 has GLIBC 2.22, but recent VSCode servers require GLIBC 2.28+

**Solution**:
- Installed legacy VSCode server version `0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2`
- Configured VSCode to use this specific version for SC8 only
- Other hosts use latest version automatically

### 2. **Home Directory Quota Limitations**
**Problem**: Limited disk space in `/nfs/site/home/ryair`

**Solution**:
- Created workspace directories on larger disks:
  - SC8 & SC8_PCORE: `/nfs/site/disks/ryair_wa/.vscode-server` (4.9TB available, 32% used)
  - ZSC28: `/nfs/site/disks/ryair_wa01/.vscode-server`
- Created symlinks: `~/.vscode-server` → workspace path
- Moved existing installations to workspace
- VSCode transparently uses the symlink

### 3. **Shell Compatibility (tcsh)**
**Problem**: Default shell is tcsh, not bash - scripts were failing

**Solution**:
- All remote commands now explicitly use `/bin/bash -c "..."` 
- Scripts are shell-agnostic and work with any default shell
- No assumptions about user environment

### 4. **VSCode Settings Configuration**
**Problem**: Settings were pointing to absolute paths instead of symlinks

**Solution**: Updated `settings.json` with:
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
  "remote.SSH.showLoginTerminal": true,
  "remote.SSH.useLocalServer": false,
  "remote.SSH.connectTimeout": 30
}
```

---

## 📁 Scripts Created

### 1. `fix-vscode-ssh-all-hosts.ps1` (Main Fix Script)
**Purpose**: Comprehensive fix for all SSH hosts

**Features**:
- Detects GLIBC version automatically
- Creates workspace symlinks
- Installs legacy servers where needed
- Updates VSCode settings
- Works with any shell (tcsh, bash, etc.)
- Backs up all changes

**Usage**:
```powershell
# Live fix (applies changes)
.\fix-vscode-ssh-all-hosts.ps1

# Dry run (check without changes)
.\fix-vscode-ssh-all-hosts.ps1 -DryRun

# Force cleanup of old versions
.\fix-vscode-ssh-all-hosts.ps1 -Force
```

### 2. `vscode-ssh-simple-diagnostic.ps1` (Diagnostic Script)
**Purpose**: Check status and configure hosts

**Usage**:
```powershell
# Diagnostic only
.\vscode-ssh-simple-diagnostic.ps1

# Auto-fix mode
.\vscode-ssh-simple-diagnostic.ps1 -AutoFix
```

### 3. `README-vscode-ssh-setup.md` (Documentation)
**Purpose**: Complete documentation of the solution

---

## 🚀 How to Use

### First Time Setup
```powershell
# 1. Run the fix script
.\fix-vscode-ssh-all-hosts.ps1

# 2. Restart VSCode completely

# 3. Connect to any host via Remote-SSH
```

### If Connection Fails
```powershell
# 1. Kill existing server in VSCode
#    Command Palette (Ctrl+Shift+P):
#    Remote-SSH: Kill VS Code Server on Host

# 2. Try connecting again

# 3. If still fails, re-run fix script with force
.\fix-vscode-ssh-all-hosts.ps1 -Force
```

### Troubleshooting
```bash
# On remote host, check symlink:
ls -la ~/.vscode-server

# Should show something like:
# lrwxrwxrwx 1 ryair xxx 39 Oct 28 11:33 /nfs/site/home/ryair/.vscode-server -> /nfs/site/disks/ryair_wa/.vscode-server

# Check GLIBC version:
ldd --version | head -1

# Check disk space:
df -h ~/.vscode-server
```

---

## 🎯 Key Design Principles

### 1. **Universal Shell Compatibility**
- Never assumes bash is the default shell
- Always uses `/bin/bash -c "..."` for complex commands
- Works with tcsh, csh, zsh, fish, etc.

### 2. **Generic and Adaptable**
- Automatically detects GLIBC version
- Configurable workspace paths per host
- Works for any user's SSH configuration
- No hardcoded assumptions

### 3. **Safe and Reversible**
- Creates backups before any changes
- Non-destructive (moves data, doesn't delete)
- Dry-run mode for testing
- Clear error messages

### 4. **Quota-Aware**
- Symlinks from home directory to larger disks
- Transparent to VSCode
- Preserves existing installations
- Handles shared workspaces (SC8 & SC8_PCORE)

---

## 📝 Technical Details

### Symlink Strategy
```
Home Directory (limited space)          Workspace (large disk)
─────────────────────────────          ───────────────────────
~/.vscode-server  ──────────→   /nfs/site/disks/ryair_wa/.vscode-server
    (symlink)                              (actual files)
```

Benefits:
- VSCode sees normal path: `~/.vscode-server`
- Files stored on large disk
- No quota issues
- Multiple hosts can share workspace

### GLIBC Compatibility Matrix

| GLIBC Version | VSCode Support | Solution |
|---------------|----------------|----------|
| < 2.17 | ❌ Not supported | Upgrade OS |
| 2.17 - 2.27 | ⚠️ Legacy only | Use legacy server (v1.85.x) |
| ≥ 2.28 | ✅ Full support | Use latest version |

### Legacy Server Version
- **Commit**: `0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2`
- **VSCode Version**: 1.85.x
- **Compatible with**: GLIBC 2.17 - 2.27
- **Download**: Automatic via script

---

## 🔄 Maintenance

### When to Re-run Scripts

1. **Adding new SSH hosts** - Edit host config in script and re-run
2. **VSCode update breaks connection** - Re-run with `-Force`
3. **Workspace path changes** - Update config and re-run
4. **Cleaning old server versions** - Run with `-Force` flag

### Updating for New Hosts

Edit `fix-vscode-ssh-all-hosts.ps1`:
```powershell
$hostConfig = @{
    'NewHost' = @{
        HostName = 'hostname.domain.com'
        WorkspacePath = '/path/to/workspace/.vscode-server'
        RequiresLegacy = $false  # or $true if old GLIBC
        LegacyCommit = '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2'  # if legacy
        ExpectedGlibc = '2.31'
    }
}
```

---

## ✨ Benefits of This Solution

1. **Works with old Linux systems** (GLIBC 2.22+)
2. **No home directory quota issues** (uses symlinks)
3. **Shell-agnostic** (works with tcsh, bash, etc.)
4. **Generic and reusable** (adapts to any configuration)
5. **Safe and reversible** (backs up everything)
6. **Well-documented** (complete documentation)
7. **Production-ready** (tested on all hosts)

---

## 📧 Support

If issues persist:
1. Check VSCode Output panel: Remote-SSH logs
2. Verify SSH connectivity: `ssh hostname 'echo OK'`
3. Check symlink: `ssh hostname 'ls -la ~/.vscode-server'`
4. Verify GLIBC: `ssh hostname 'ldd --version'`
5. Check disk space: `ssh hostname 'df -h ~/.vscode-server'`

---

## 🎉 Success Criteria - ALL MET

✅ SC8 (old GLIBC 2.22) - Uses legacy server  
✅ SC8_PCORE (new GLIBC 2.31) - Uses current server  
✅ ZSC28 (new GLIBC 2.31) - Uses current server  
✅ No home directory quota issues (symlinks working)  
✅ Works with tcsh default shell  
✅ Generic solution for any customer  
✅ All settings properly configured  
✅ Comprehensive documentation provided  

**Status: PRODUCTION READY** 🚀

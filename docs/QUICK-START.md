# Quick Start Guide

## 5-Minute Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Verify Prerequisites

- [ ] SSH configured: `~/.ssh/config` exists
- [ ] Can SSH to hosts: `ssh hostname 'echo OK'`
- [ ] VSCode installed

### 3. Configure (Optional)

Edit `config/default.yaml` if you need custom workspace paths:

```yaml
workspace:
  default_base_path: /nfs/site/disks  # Change if needed
  workspace_dir_pattern: "{user}_wa"  # Change pattern if needed
```

### 4. Run

```bash
python vscode-ssh-manager
```

### 5. Connect in VSCode

1. Restart VSCode
2. Press F1
3. Type "Remote-SSH: Connect to Host"
4. Select your host
5. Done!

---

## Common Options

```bash
# Desktop GUI (default)
python vscode-ssh-manager

# Web GUI
python vscode-ssh-manager --web --port 8080

# CLI mode
python vscode-ssh-manager --cli list-hosts
python vscode-ssh-manager --cli test hostname
python vscode-ssh-manager --cli verify hostname
python vscode-ssh-manager --cli verify-all

# Show help
python vscode-ssh-manager --help
```

---

## 🔧 Troubleshooting Quick Fixes

### Connection Fails

```bash
# In VSCode: F1 → "Remote-SSH: Kill VS Code Server on Host"
# Then try connecting again
```

### Script Fails

```bash
# Run with debug mode
python vscode-ssh-manager --debug --cli test hostname

# Test SSH manually
ssh your-host 'echo OK'
```

### Settings Issues

For manual settings configuration, see the full documentation in [README.md](../README.md)

---

## 📋 Prerequisites Checklist

- [ ] SSH keys set up
- [ ] SSH config file exists at `~/.ssh/config`
- [ ] Can connect via SSH: `ssh hostname 'echo OK'`
- [ ] VSCode installed
- [ ] Python 3.7+ installed

---

## 🆘 Get Help

1. **Documentation**: See `README.md`
2. **Cross-Platform Guide**: See `docs/CROSS-PLATFORM-GUIDE.md`
3. **Troubleshooting**: See README.md → Troubleshooting section

---

## 📊 What The Tool Does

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
- ✅ Green checkmarks for each host
- ✅ Status: "READY FOR VSCODE"
- ✅ All hosts show "READY" in final summary

---

## 🎯 Common CLI Commands

```bash
# Test connection
python vscode-ssh-manager --cli test myhost

# Detect platform information
python vscode-ssh-manager --cli detect myhost

# Install VSCode server
python vscode-ssh-manager --cli install myhost

# Verify VSCode server
python vscode-ssh-manager --cli verify myhost

# Verify all hosts
python vscode-ssh-manager --cli verify-all

# List all configured hosts
python vscode-ssh-manager --cli list-hosts

# Setup workspace directories
python vscode-ssh-manager --cli setup-workspace myhost

# Check symlink status
python vscode-ssh-manager --cli check-symlinks myhost

# Update VSCode settings
python vscode-ssh-manager --cli update-settings myhost

# SSH key management
python vscode-ssh-manager --cli list-keys
python vscode-ssh-manager --cli generate-key my-key
python vscode-ssh-manager --cli copy-key-to-host myhost

# Cross-platform operations (Windows/WSL)
python vscode-ssh-manager --cli copy-keys-to-wsl
python vscode-ssh-manager --cli copy-keys-from-wsl
python vscode-ssh-manager --cli sync-config-to-wsl
python vscode-ssh-manager --cli sync-config-from-wsl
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

**Quick Start**: `python vscode-ssh-manager`  
**Full Docs**: `../README.md`  
**Version**: 2.0.0  
**Updated**: November 2, 2025


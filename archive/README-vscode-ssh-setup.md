# VSCode SSH Remote Development Setup

## Overview

This comprehensive script (`vscode-ssh-simple-diagnostic.ps1`) checks all your SSH hosts for VSCode Remote Development compatibility and automatically fixes issues including:

- **GLIBC compatibility detection** - Identifies hosts with old GLIBC that need legacy VSCode servers
- **Workspace quota management** - Sets up symlinks to larger disks to avoid home directory quota issues
- **VSCode settings configuration** - Automatically configures VSCode Remote SSH settings
- **Legacy server installation** - Installs compatible VSCode server for older Linux systems

## Quick Start

### 1. Diagnostic Mode (No Changes)
```powershell
.\vscode-ssh-simple-diagnostic.ps1
```
This will:
- Discover all SSH hosts from your `~/.ssh/config`
- Check OS version and GLIBC compatibility
- Report which hosts need legacy servers
- Show workspace symlink status
- Update VSCode settings (creates backups)

### 2. Auto-Fix Mode (Recommended)
```powershell
.\vscode-ssh-simple-diagnostic.ps1 -AutoFix
```
This will:
- Everything from diagnostic mode, PLUS:
- Create workspace directories on larger disks
- Set up symlinks from `~/.vscode-server` to workspace locations
- Install legacy VSCode servers where needed
- Clean up temporary files

### 3. Clean Install
```powershell
.\vscode-ssh-simple-diagnostic.ps1 -AutoFix -CleanInstall
```
This will remove all existing VSCode server installations before setting up fresh ones.

## Workspace Configuration

The script automatically configures workspace paths to avoid home directory quota issues:

| Host | Workspace Path |
|------|----------------|
| SC8 | `/nfs/site/disks/ryair_wa/.vscode-workspace` |
| SC8_PCORE | `/nfs/site/disks/ryair_wa/.vscode-workspace` |
| ZSC28 | `/nfs/site/disks/ryair_wa01/.vscode-workspace` |

### Custom Workspace Paths

To use custom paths for your hosts:

```powershell
$customPaths = @{
    'MyHost1' = '/custom/path1/.vscode-workspace'
    'MyHost2' = '/custom/path2/.vscode-workspace'
}

.\vscode-ssh-simple-diagnostic.ps1 -AutoFix -WorkspacePaths $customPaths
```

## How It Works

### 1. Symlink Setup

The script creates a symlink from your home directory to a larger disk:

```
~/.vscode-server -> /nfs/site/disks/ryair_wa/.vscode-workspace
```

This means:
- VSCode thinks it's writing to `~/.vscode-server`
- But files are actually stored on the larger disk
- No home directory quota issues!

### 2. Legacy Server Installation (GLIBC < 2.28)

For hosts with old GLIBC (like SC8 with GLIBC 2.22), the script:
- Downloads VSCode server commit `0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2` (v1.85.x)
- Installs to `~/.vscode-server/bin/<commit-id>/`
- Configures VSCode to use this specific version

### 3. VSCode Settings

The script updates `%APPDATA%\Code\User\settings.json` with:

```json
{
  "remote.SSH.useExecServer": false,
  "remote.SSH.showLoginTerminal": true,
  "remote.SSH.useLocalServer": false,
  "remote.SSH.enableDynamicForwarding": false,
  "remote.SSH.connectTimeout": 30,
  "remote.SSH.remotePlatform": {
    "SC8": "linux",
    "SC8_PCORE": "linux",
    "ZSC28": "linux"
  },
  "remote.SSH.serverInstallPath": {
    "SC8": "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
  }
}
```

## Troubleshooting

### Connection Issues After Setup

1. **Restart VSCode** - Always restart after configuration changes
2. **Kill existing server** - Run command: `Remote-SSH: Kill VS Code Server on Host`
3. **Check symlink** - SSH to host and run: `ls -la ~/.vscode-server`
4. **Verify workspace** - Check that workspace directory exists and is writable

### Manual Symlink Setup

If the script fails to create symlinks, you can do it manually:

```bash
# SSH to the host
ssh SC8

# Backup existing directory (if any)
mv ~/.vscode-server ~/.vscode-server.backup

# Create workspace directory
mkdir -p /nfs/site/disks/ryair_wa/.vscode-workspace

# Create symlink
ln -sf /nfs/site/disks/ryair_wa/.vscode-workspace ~/.vscode-server

# Verify
ls -la ~/.vscode-server
readlink -f ~/.vscode-server
```

### GLIBC Version Check

To manually check GLIBC version on any host:

```bash
ssh hostname "ldd --version | head -1"
```

- **GLIBC >= 2.28**: Use current VSCode server
- **GLIBC 2.17-2.27**: Use legacy VSCode server
- **GLIBC < 2.17**: Not supported

## Files Created/Modified

### Local (Windows)
- `%APPDATA%\Code\User\settings.json` - VSCode settings
- `%APPDATA%\Code\User\settings.json.backup_*` - Backup files

### Remote (Linux Hosts)
- `~/.vscode-server` - Symlink to workspace
- `/nfs/site/disks/*/vscode-workspace/` - Actual installation directory
- `/tmp/vscode-workspace-setup-*.sh` - Temporary setup scripts (cleaned up)

## Requirements

### Local System
- Windows with PowerShell 5.1+
- VSCode installed
- SSH client (OpenSSH)

### Remote Hosts
- Linux with SSH server
- Bash shell
- `curl` or `wget` (for downloading servers)
- Write access to workspace directory

## Security Notes

- The script uses your existing SSH configuration and keys
- No passwords are stored or transmitted
- All backups are created before making changes
- Temporary scripts are cleaned up after execution

## Advanced Usage

### Skip Specific Hosts

Edit your SSH config to exclude hosts:

```
# Comment out or remove hosts you don't want checked
# Host problematic_host
#     HostName ...
```

### Different Legacy Server Version

To use a different legacy server version, edit the script and change:

```powershell
$legacyCommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
```

Find compatible versions at: https://code.visualstudio.com/updates

### Dry Run

The default mode (without `-AutoFix`) is essentially a dry run - it checks everything and updates VSCode settings, but doesn't modify remote hosts.

## Support

If you encounter issues:

1. Run in diagnostic mode to see the current state
2. Check the output for specific error messages
3. Verify SSH connectivity: `ssh hostname "echo OK"`
4. Check disk space: `ssh hostname "df -h ~"`
5. Review VSCode Remote-SSH logs in VSCode

## References

- [VSCode Remote SSH Documentation](https://code.visualstudio.com/docs/remote/ssh)
- [VSCode Server Compatibility](https://code.visualstudio.com/docs/remote/linux)
- [GLIBC Version Requirements](https://github.com/microsoft/vscode-remote-release/issues)

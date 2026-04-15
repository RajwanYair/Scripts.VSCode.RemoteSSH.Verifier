# VSCode Remote SSH Manager - GUI Usage Guide

## Overview

The VSCode Remote SSH Manager GUI provides a comprehensive graphical interface for managing SSH configurations, VSCode servers, and SSH keys across multiple remote hosts.

## Launching the GUI

```powershell
python vscode-ssh-gui.py
```

Or from any directory:
```powershell
python "c:\Users\ryair\OneDrive - Intel Corporation\Documents\MyScripts\Scripts.VSCode.RemoteSSH.Verifier\vscode-ssh-gui.py"
```

## Main Window Features

### 1. Host Tree View (Left Panel)

Displays all SSH hosts from your `~/.ssh/config` file with columns:
- **Host**: SSH host alias
- **Hostname**: Remote server address
- **User**: SSH username
- **Status**: Current connection status

### 2. Information Panel (Right Panel - Info Tab)

Shows detailed information about the selected host:
- Host alias name
- Remote hostname/IP address
- SSH username
- Port number
- Identity file path
- Additional SSH options

### 3. Actions Panel (Right Panel - Actions Tab)

Quick action buttons for common operations:

#### SSH Operations
- **Test Connection**: Verify SSH connectivity to selected host
- **Detect Platform**: Identify remote OS and GLIBC version

#### Server Management
- **Deploy Server**: Install VSCode server on remote host
- **Verify Server**: Check server status and functionality
- **Remove Server**: Uninstall VSCode server

#### Workspace Operations
- **Setup Workspace**: Create workspace directories and symlinks
- **Check Symlinks**: Verify workspace symlink status

#### Settings
- **Update VSCode Settings**: Sync settings.json with host configuration
- **Deploy All Servers**: Batch deployment to all configured hosts

### 4. Log Panel (Right Panel - Log Tab)

Real-time log output with timestamps showing:
- SSH operations and results
- Error messages and diagnostics
- Status updates and progress

## Menu Bar

### File Menu
- **Refresh Hosts**: Reload SSH config and refresh host list
- **Exit**: Close the application

### SSH Menu
- **Add New Host**: Create a new SSH host configuration
- **Edit Host**: Modify selected host settings
- **Remove Host**: Delete selected host from SSH config
- **Test Connection**: Quick SSH connectivity test
- **Manage SSH Keys**: Open SSH key management dialog

### VSCode Menu
- **Deploy Server**: Install VSCode server on selected host
- **Verify Server**: Check server functionality
- **Update Settings**: Synchronize VSCode settings
- **Deploy All**: Batch deploy to all hosts

### Help Menu
- **Help**: Show comprehensive help documentation
- **About**: Display version and project information

## SSH Host Configuration Dialog

### Adding/Editing Hosts

1. Click **SSH > Add New Host** or select a host and click **SSH > Edit Host**
2. Fill in the required fields:
   - **Host**: SSH alias (e.g., `SC8_PCORE`, `production-server`)
   - **HostName**: Remote server address (IP or domain)
   - **User**: SSH username
   - **Port**: SSH port (default: 22)
   - **IdentityFile**: Path to SSH private key (click Browse to select)
   - **Additional Options**: Extra SSH config options (one per line)

3. Click **Test Connection** to verify SSH connectivity
4. Click **Save** to add/update the host configuration

### Configuration Format

The tool updates your `~/.ssh/config` file in standard OpenSSH format:

```
Host SC8_PCORE
    HostName sc8-pcore.example.com
    User ryair
    Port 22
    IdentityFile ~/.ssh/id_rsa
    ServerAliveInterval 60
    ServerAliveCountMax 3
```

## SSH Key Management

### Opening Key Manager

Click **SSH > Manage SSH Keys** or the toolbar key icon.

### Features

#### View Existing Keys

The key list shows all SSH keys found in `~/.ssh/`:
- `id_rsa` / `id_rsa.pub` - RSA keys
- `id_ed25519` / `id_ed25519.pub` - ED25519 keys
- `id_ecdsa` / `id_ecdsa.pub` - ECDSA keys

Select a key and click **View Public Key** to see the public key content.

#### Generate New Keys

1. Enter a name for the new key (e.g., `id_rsa_work`, `id_ed25519_github`)
2. Select key type:
   - **RSA**: Traditional, widely supported (choose 2048, 4096, or 8192 bits)
   - **ED25519**: Modern, fast, secure (fixed 256-bit, recommended)
   - **ECDSA**: Elliptic curve (256-bit)

3. Enter an optional comment (usually your email)
4. Click **Generate Key**

The tool will create both private and public key files:
- Private: `~/.ssh/{name}` (keep secure, never share)
- Public: `~/.ssh/{name}.pub` (safe to share)

#### Copy Keys to Remote Host

1. Select a key from the list
2. Click **Copy to Remote**
3. Enter the SSH host (e.g., `SC8_PCORE`, `user@server.com`)
4. Enter the SSH password when prompted

The public key will be appended to `~/.ssh/authorized_keys` on the remote host, enabling passwordless SSH login.

**Note**: Prefer to use keys generated on the Unix/Linux side when possible. This tool provides key generation as a convenience for Windows users.

## Workflow Examples

### Initial Setup for New Remote Host

1. **Generate SSH Key** (if needed):
   - SSH > Manage SSH Keys
   - Generate new ED25519 key
   - Copy to remote host

2. **Add Host Configuration**:
   - SSH > Add New Host
   - Enter host details (alias, hostname, user)
   - Browse and select identity file
   - Test connection
   - Save

3. **Deploy VSCode Server**:
   - Select host in tree view
   - Actions > Deploy Server (or VSCode > Deploy Server)
   - Wait for deployment to complete
   - Verify with Actions > Verify Server

4. **Setup Workspace**:
   - Actions > Setup Workspace
   - Check symlinks with Actions > Check Symlinks

5. **Update VSCode Settings**:
   - Actions > Update VSCode Settings
   - This syncs your local VSCode settings.json

### Troubleshooting Connection Issues

1. **Test SSH Connectivity**:
   - Select host
   - SSH > Test Connection
   - Check log panel for errors

2. **Detect Platform**:
   - Actions > Detect Platform
   - Verify GLIBC version and OS detection

3. **Check Server Status**:
   - Actions > Verify Server
   - Review server health and functionality

4. **Check Workspace**:
   - Actions > Check Symlinks
   - Verify workspace directories and symlinks

### Batch Operations

**Deploy to All Hosts**:
1. VSCode > Deploy All
2. Monitors progress in log panel
3. Shows success/failure for each host

**Update All Settings**:
1. Modify settings.json locally
2. Select each host and click Actions > Update VSCode Settings
3. Or use Actions > Deploy All to update servers and settings together

## SSH Config File Location

The GUI reads and writes to your standard SSH config file:
- **Windows**: `C:\Users\{username}\.ssh\config`
- **Linux/Mac**: `~/.ssh/config`

**Backup**: The tool creates automatic backups before modifying config files.

## VSCode Settings Location

VSCode user settings are stored at:
- **Windows**: `%APPDATA%\Code\User\settings.json`
- **Linux**: `~/.config/Code/User/settings.json`
- **Mac**: `~/Library/Application Support/Code/User/settings.json`

The tool updates the `remote.SSH.configFile` and `remote.SSH.remotePlatform` settings.

## Technical Notes

### Threaded Operations

Long-running operations (SSH commands, server deployment) run in background threads to prevent GUI freezing. Monitor progress in the log panel.

### Error Handling

- SSH connection errors are logged with full error messages
- Failed operations can be retried from the log panel
- Check the log tab for detailed diagnostics

### Platform Detection

The tool automatically detects:
- Operating system (SUSE, Ubuntu, RHEL, etc.)
- GLIBC version (for server compatibility)
- Available workspace paths
- Existing VSCode server installations

### Server Version Selection

The tool automatically selects the appropriate VSCode server version based on GLIBC:
- **GLIBC >= 2.28**: Latest VSCode server
- **GLIBC < 2.28**: Legacy server (1.85.2, last compatible version)

## Keyboard Shortcuts

- **F5**: Refresh host list
- **Delete**: Remove selected host (with confirmation)
- **Ctrl+N**: Add new host
- **Ctrl+E**: Edit selected host
- **Ctrl+T**: Test connection to selected host

## Status Bar

Bottom status bar shows:
- Current operation in progress
- Last completed action
- Error indicators (red) or success indicators (green)

## Logging

All operations are logged to:
1. **GUI Log Panel**: Real-time display in the application
2. **Console Output**: Detailed output in terminal (if launched from terminal)

## Tips and Best Practices

1. **Always test connections** before deploying servers
2. **Use ED25519 keys** for new SSH key generation (fastest, most secure)
3. **Backup SSH config** before making major changes
4. **Verify platform** before server deployment (ensures correct version)
5. **Check symlinks** after workspace setup (prevents path issues)
6. **Use batch deployment** for multiple identical hosts
7. **Generate keys on Unix** when possible (preferred method)
8. **Keep identity files secure** - never share private keys

## Troubleshooting

### GUI Won't Launch
```powershell
# Check Python version
python --version  # Should be 3.8+

# Test imports
python -c "import tkinter; print('tkinter OK')"
```

### SSH Config Not Found
- Create `~/.ssh/config` manually if it doesn't exist
- Ensure proper permissions (600 on Linux/Mac)

### Connection Test Fails
- Verify hostname/IP is correct
- Check network connectivity
- Ensure SSH service is running on remote host
- Verify identity file exists and has correct permissions

### Key Generation Fails
- Ensure `ssh-keygen` is available in PATH
- Check `~/.ssh/` directory exists and is writable
- Verify sufficient disk space

### Server Deployment Fails
- Run platform detection first
- Check SSH connectivity
- Verify sufficient disk space on remote host
- Review log panel for detailed error messages

## Support

For issues or questions:
1. Check the log panel for detailed error messages
2. Review README.md for system requirements
3. Run CLI version with `-v` flag for verbose output
4. Check GitHub issues or contact support

## Version

VSCode Remote SSH Manager v2.0
- GUI Module: desktop_gui.py
- Last Updated: 2025

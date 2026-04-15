# Cross-Platform Guide - VSCode SSH Manager

Complete guide for using VSCode SSH Manager across Windows, Linux, macOS, and WSL environments.

## Table of Contents

- [Platform Support](#platform-support)
- [Installation](#installation)
- [Quick Start by Platform](#quick-start-by-platform)
- [Cross-Platform SSH Key Management](#cross-platform-ssh-key-management)
- [Interface Guides](#interface-guides)
  - [Desktop GUI (tkinter)](#desktop-gui-tkinter)
  - [Web GUI (browser)](#web-gui-browser)
  - [CLI (command-line)](#cli-command-line)
- [Common Workflows](#common-workflows)
- [Troubleshooting](#troubleshooting)

---

## Platform Support


### [OK] Fully Supported Platforms

| Platform | Desktop GUI | Web GUI | CLI | Notes |
|----------|-------------|---------|-----|-------|
| **Windows 10/11** | [OK] | [OK] | [OK] | Native Python |
| **Windows WSL** | [WARN] | [OK] | [OK] | GUI via X11/WSLg |
| **Linux (Ubuntu, Debian, CentOS)** | [OK] | [OK] | [OK] | Full support |
| **macOS (10.15+)** | [OK] | [OK] | [OK] | Full support |

### Platform-Specific Features


- **Windows <-> WSL Integration**
   - Copy SSH keys between Windows and WSL
   - Sync SSH config files
   - Manage both environments from one interface

- **Linux/macOS**
   - Native SSH config parsing
   - Full terminal integration
   - System theme detection

---

## Installation

### Prerequisites

```bash
# All platforms require Python 3.8+
python --version  # Should be 3.8 or higher

# Windows users: Ensure Python is in PATH
# Linux/macOS: Usually pre-installed
```

### Install Dependencies

```bash
# Clone or download the project
cd vscode-ssh-manager

# Install Python dependencies
pip install -r requirements.txt

# Or using pip3 on Linux/macOS
pip3 install -r requirements.txt
```

### Make Executable (Linux/macOS)

```bash
# Make the main script executable
chmod +x vscode-ssh-manager

# Now you can run it directly
./vscode-ssh-manager
```

### Add to PATH (Optional)

**Linux/macOS:**
```bash
# Add to ~/.bashrc or ~/.zshrc
export PATH="$PATH:/path/to/vscode-ssh-manager"

# Or create a symbolic link
sudo ln -s /path/to/vscode-ssh-manager /usr/local/bin/vscode-ssh-manager
```

**Windows:**
```powershell
# Add to PATH via System Environment Variables
# Or create a batch file wrapper in a directory already in PATH

# Create vscode-ssh-manager.bat in a PATH directory:
@echo off
python "%~dp0vscode-ssh-manager" %*
```

**Note**: Place the batch file in the same directory as `vscode-ssh-manager` or adjust the path accordingly.

---

## Quick Start by Platform

### Windows

```powershell
# Desktop GUI (default)
python vscode-ssh-manager

# Web GUI
python vscode-ssh-manager --web --port 8080

# CLI
python vscode-ssh-manager --cli list-hosts
```

### Windows WSL

```bash
# Inside WSL terminal

# Web GUI (recommended for WSL)
python3 vscode-ssh-manager --web --port 8080
# Then open browser: http://localhost:8080

# CLI
python3 vscode-ssh-manager --cli list-hosts

# Desktop GUI (requires X11 or WSLg)
python3 vscode-ssh-manager --gui
```

### Linux

```bash
# Desktop GUI (default)
./vscode-ssh-manager

# Or with python3
python3 vscode-ssh-manager

# Web GUI
./vscode-ssh-manager --web --port 8080

# CLI
./vscode-ssh-manager --cli test sc8-host
```

### macOS

```bash
# Desktop GUI (default)
python3 vscode-ssh-manager

# Web GUI
python3 vscode-ssh-manager --web --port 8080

# CLI
python3 vscode-ssh-manager --cli list-hosts
```

---

## Cross-Platform SSH Key Management

### Scenario: Develop on Windows, Connect from WSL

This is a common workflow where you:
1. Develop and manage SSH keys on Windows
2. Use WSL for SSH connections
3. Need keys available in both environments

### Using Desktop GUI (Windows)

1. **Launch GUI on Windows**
   ```powershell
   python vscode-ssh-manager --gui
   ```

2. **Generate or Import SSH Keys**
   - Click "SSH Keys" tab
   - Click "Generate New Key Pair"
   - Or import existing keys

3. **Copy Keys to WSL**
   - Click "Tools" menu
   - Select "Copy Keys to WSL"
   - Keys are automatically copied to WSL ~/.ssh/

4. **Verify in WSL**
   ```bash
   wsl
   ls -la ~/.ssh/
   # Should see your keys with correct permissions (600)
   ```

### Using Web GUI (Any Platform)

1. **Launch Web GUI**
   ```bash
   # Windows
   python vscode-ssh-manager --web --port 8080
   
   # WSL/Linux/macOS
   python3 vscode-ssh-manager --web --port 8080
   ```

2. **Open Browser**
   ```
   http://localhost:8080
   ```

3. **Manage Keys**
   - Click "SSH Keys" tab
   - Generate new keys
   - View existing keys

4. **Cross-Platform Copy** (Windows only)
   - Click "Tools" in navigation
   - Select "Copy Keys to WSL"
   - Confirm the operation

### Using CLI

**Windows → WSL:**
```powershell
# From Windows PowerShell
python vscode-ssh-manager --cli copy-keys-to-wsl
```

**WSL → Windows:**
```bash
# From WSL terminal
python3 vscode-ssh-manager --cli copy-keys-from-wsl
```

**Sync SSH Config:**
```powershell
# Windows to WSL
python vscode-ssh-manager --cli sync-config-to-wsl

# WSL to Windows (run from WSL)
python3 vscode-ssh-manager --cli sync-config-from-wsl
```

---

## Interface Guides

### Desktop GUI (tkinter)

**Best for:** Visual management, drag-and-drop, system integration

**Features:**
- ✅ Native OS theme detection (light/dark)
- ✅ Multi-select hosts (Ctrl+Click)
- ✅ Drag-and-drop file operations
- ✅ Real-time status updates
- ✅ Configuration editor with syntax highlighting
- ✅ SSH key generation wizard

**Launch:**
```bash
# Default mode
vscode-ssh-manager

# Or explicitly
vscode-ssh-manager --gui
```

**Main Operations:**

1. **Add SSH Host**
   - Click "Add Host" button
   - Fill in: Name, Hostname, User, Port, Identity File
   - Click "Save"

2. **Edit SSH Host**
   - Select host from list
   - Click "Edit Host" button
   - Modify details
   - Click "Save"

3. **Delete Host**
   - Select host(s) from list
   - Click "Delete Host" button
   - Confirm deletion

4. **Test Connection**
   - Select host(s)
   - Click "Test Connection"
   - View results in status panel

5. **Copy Keys to WSL** (Windows only)
   - Menu: Tools → Copy Keys to WSL
   - Or use the toolbar button

6. **Edit Project Config**
   - Menu: Config → Edit Config
   - Or click "Configuration" tab
   - Modify YAML settings
   - Click "Save Config"

### Web GUI (browser)

**Best for:** Remote access, cross-platform, headless servers

**Features:**
- ✅ Access from any device with a browser
- ✅ Real-time log streaming via WebSocket
- ✅ Responsive design (desktop/tablet/mobile)
- ✅ Light/dark theme toggle
- ✅ Multi-select with Ctrl+Click
- ✅ Edit/delete buttons per host

**Launch:**
```bash
vscode-ssh-manager --web --port 8080

# Custom host (for remote access)
vscode-ssh-manager --web --host 0.0.0.0 --port 8080
```

**Access:**
```
http://localhost:8080          # Local access
http://<server-ip>:8080        # Remote access
```

**Main Operations:**

1. **Add SSH Host**
   - Click "Add Host" button (top right)
   - Fill in modal form
   - Click "Add Host"

2. **Edit SSH Host**
   - Click [edit] button next to host in left panel
   - Modify details in modal
   - Click "Add Host" (updates existing)

3. **Delete Host**
   - Click [delete] button next to host
   - Confirm deletion in dialog

4. **Multi-Select Hosts**
   - Ctrl+Click to select multiple hosts
   - Or click "Select All" button
   - Status bar shows selection count

5. **Test Connections**
   - Select host(s)
   - Click "Test Connection" button
   - View real-time logs in bottom panel

6. **Copy Keys to WSL** (Windows only)
   - Click "Tools" in navigation
   - Select "Copy Keys to WSL"
   - View progress in log panel

### CLI (command-line)

**Best for:** Automation, scripting, CI/CD pipelines

**Features:**
- ✅ Full feature parity with GUIs
- ✅ Scriptable operations
- ✅ Exit codes for automation
- ✅ JSON output option (future)
- ✅ Batch operations

**Available Commands:**

```bash
# Host Management
vscode-ssh-manager --cli list-hosts
vscode-ssh-manager --cli test <host>
vscode-ssh-manager --cli detect <host>
vscode-ssh-manager --cli install <host>

# SSH Key Management
vscode-ssh-manager --cli list-keys
vscode-ssh-manager --cli generate-key <name>

# Cross-Platform Operations
vscode-ssh-manager --cli copy-keys-to-wsl
vscode-ssh-manager --cli copy-keys-from-wsl
vscode-ssh-manager --cli sync-config-to-wsl
vscode-ssh-manager --cli sync-config-from-wsl
```

**Examples:**

```bash
# Test connection to SC8 host
vscode-ssh-manager --cli test sc8-host

# Detect platform for remote server
vscode-ssh-manager --cli detect my-server

# Install VSCode server
vscode-ssh-manager --cli install my-server

# Generate new SSH key
vscode-ssh-manager --cli generate-key github-deploy

# Copy all keys from Windows to WSL
vscode-ssh-manager --cli copy-keys-to-wsl

# List all configured hosts
vscode-ssh-manager --cli list-hosts

# List all SSH keys
vscode-ssh-manager --cli list-keys
```

**Automation Example:**

```bash
#!/bin/bash
# Deploy to multiple hosts

HOSTS=("host1" "host2" "host3")

for host in "${HOSTS[@]}"; do
    echo "Deploying to $host..."
    
    # Test connection
    if vscode-ssh-manager --cli test "$host"; then
        # Install VSCode server
        vscode-ssh-manager --cli install "$host"
    else
        echo "Skipping $host - connection failed"
    fi
done
```

---

## Common Workflows

### Workflow 1: Windows Developer with WSL

**Scenario:** Develop on Windows, but SSH from WSL for better compatibility

**Steps:**

1. **Setup (Windows)**
   ```powershell
   # Launch GUI
   python vscode-ssh-manager --gui
   
   # Generate SSH key (GUI: SSH Keys tab -> Generate)
   # Or CLI:
   ssh-keygen -t ed25519 -f ~/.ssh/sc8-key -N ""
   ```

2. **Add Hosts (Windows GUI)**
   - Add Host: sc8-host
   - Hostname: sc8.example.com
   - User: your-username
   - Port: 22
   - Identity: C:\Users\YourName\.ssh\sc8-key

3. **Copy to WSL**
   ```powershell
   # GUI: Tools -> Copy Keys to WSL
   # Or CLI:
   python vscode-ssh-manager --cli copy-keys-to-wsl
   python vscode-ssh-manager --cli sync-config-to-wsl
   ```

4. **Test from WSL**
   ```bash
   wsl
   python3 vscode-ssh-manager --cli test sc8-host
   ```

### Workflow 2: Linux/macOS Direct Connection

**Scenario:** Manage and connect directly from Linux/macOS

**Steps:**

1. **Launch GUI**
   ```bash
   ./vscode-ssh-manager
   ```

2. **Add Hosts**
   - Use GUI to add multiple remote hosts
   - Configure keys for each host

3. **Test All Connections**
   - Select all hosts (Ctrl+A or Select All button)
   - Click "Test Connection"
   - Review results

4. **Deploy VSCode Servers**
   - Select hosts where server is needed
   - Click "Install Server"
   - Monitor installation progress

### Workflow 3: Remote Management via Web GUI

**Scenario:** Manage SSH config from a remote machine or headless server

**Steps:**

1. **Start Web Server**
   ```bash
   # On remote server
   vscode-ssh-manager --web --host 0.0.0.0 --port 8080
   ```

2. **Access from Browser**
   ```
   http://remote-server:8080
   ```

3. **Manage Everything**
   - Add/edit/delete hosts
   - Test connections
   - Generate SSH keys
   - View real-time logs
   - All from your browser!

### Workflow 4: Automation with CLI

**Scenario:** Automate server deployment in CI/CD pipeline

**Script:**

```bash
#!/bin/bash
# ci-deploy.sh

# List of deployment targets
TARGETS=(
    "prod-server1"
    "prod-server2"
    "prod-server3"
)

# Function to deploy to one host
deploy_to_host() {
    local host=$1
    
    echo "=== Deploying to $host ==="
    
    # Test connection
    if ! vscode-ssh-manager --cli test "$host"; then
   echo "[FAIL] Connection test failed for $host"
        return 1
    fi
    
    # Detect platform
    vscode-ssh-manager --cli detect "$host"
    
    # Install VSCode server
    if vscode-ssh-manager --cli install "$host"; then
   echo "[OK] Deployment successful for $host"
        return 0
    else
   echo "[FAIL] Deployment failed for $host"
        return 1
    fi
}

# Deploy to all hosts
failed=0
for host in "${TARGETS[@]}"; do
    if ! deploy_to_host "$host"; then
        ((failed++))
    fi
done

# Exit with failure if any deployments failed
if [ $failed -gt 0 ]; then
   echo "[FAIL] $failed deployments failed"
    exit 1
else
   echo "[OK] All deployments successful"
    exit 0
fi
```

---

## Troubleshooting

### Windows Issues

**Issue:** Python not found
```powershell
# Solution: Install Python from python.org or Microsoft Store
# Ensure "Add to PATH" is checked during installation
```

**Issue:** WSL not detected
```powershell
# Solution: Enable WSL
wsl --install

# Or install a distribution
wsl --install -d Ubuntu
```

**Issue:** Keys not copying to WSL
```powershell
# Solution: Ensure WSL is running
wsl --list --verbose

# Manually verify WSL home
wsl echo $HOME
```

### WSL Issues

**Issue:** GUI not displaying
```bash
# Solution 1: Use Web GUI instead
python3 vscode-ssh-manager --web --port 8080

# Solution 2: Install X11 server on Windows (VcXsrv, X410)

# Solution 3: Use WSLg (Windows 11 only)
```

**Issue:** Cannot access Windows files
```bash
# Solution: Windows drives are mounted at /mnt/
ls /mnt/c/Users/YourName/.ssh/

# Copy manually if needed
cp /mnt/c/Users/YourName/.ssh/id_ed25519 ~/.ssh/
chmod 600 ~/.ssh/id_ed25519
```

### Linux/macOS Issues

**Issue:** Permission denied
```bash
# Solution: Ensure correct permissions
chmod 700 ~/.ssh
chmod 600 ~/.ssh/id_*
chmod 644 ~/.ssh/id_*.pub
```

**Issue:** SSH config not found
```bash
# Solution: Create SSH directory
mkdir -p ~/.ssh
chmod 700 ~/.ssh
touch ~/.ssh/config
chmod 600 ~/.ssh/config
```

### General Issues

**Issue:** Connection test fails
```bash
# Debug SSH connection manually
ssh -vvv user@hostname

# Check SSH config syntax
ssh -G hostname

# Verify key permissions
ls -la ~/.ssh/
```

**Issue:** Module import errors
```bash
# Solution: Install dependencies
pip install -r requirements.txt

# Or individually
pip install fastapi uvicorn pyyaml
```

**Issue:** Port already in use (Web GUI)
```bash
# Solution: Use different port
vscode-ssh-manager --web --port 8081

# Or kill process using port 8080
# Windows:
netstat -ano | findstr :8080
taskkill /PID <pid> /F

# Linux/macOS:
lsof -i :8080
kill <pid>
```

---

## Platform-Specific Notes

### Windows

- **Path separators:** Use forward slashes (/) or double backslashes (\\\\) in SSH config
- **Line endings:** CRLF is automatically handled
- **Terminal:** PowerShell, CMD, or Windows Terminal all supported
- **WSL integration:** Seamless key and config synchronization

### Windows WSL

- **File system:** WSL has its own file system at /home/username
- **Windows access:** Windows files accessible via /mnt/c/
- **Networking:** Shares network with Windows (localhost is shared)
- **Display:** Use WSLg (Windows 11) or X11 server for GUI

### Linux

- **Permissions:** Strict SSH key permissions required (600 for private keys)
- **Package manager:** May need to install tkinter (python3-tk)
- **Display:** X11 display required for GUI
- **SSH agent:** systemd SSH agent integration available

### macOS

- **Permissions:** Strict like Linux
- **Keychain:** Can integrate with macOS Keychain for key management
- **Display:** Native Aqua display for GUI
- **Homebrew:** Can install via brew if packaged

---

## Next Steps

- See `docs/README.md` for complete documentation
- See `docs/GUI-USAGE.md` for detailed GUI instructions
- See `docs/QUICK-START.md` for basic setup guide
- See `config/default.yaml` for configuration options

---

**Questions or Issues?**

Check the troubleshooting section above or review the detailed documentation in the `docs/` directory.

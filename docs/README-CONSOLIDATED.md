# VSCode Remote SSH Manager - CLI Edition

**Single-file Python CLI tool for managing VSCode Remote SSH connections**

[![Python](https://img.shields.io/badge/Python-3.7%2B-blue)](https://www.python.org/)
[![Cross-Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS%20%7C%20WSL-green)](https://code.visualstudio.com/)
[![VSCode Remote](https://img.shields.io/badge/VSCode-Remote%20SSH-007ACC?logo=visual-studio-code)](https://code.visualstudio.com/docs/remote/ssh)
[![Single File](https://img.shields.io/badge/Single%20File-Portable-orange)](#installation)

A self-contained, single-file CLI tool for managing VSCode Remote SSH connections across **Windows, Linux, macOS, and WSL**. Specialized support for legacy systems with old GLIBC versions (e.g., SC8).

---

## ✨ Features

- **🎯 Single File**: Everything in one `vscode-ssh-cli` file (~1100 lines)
- **🌍 Cross-Platform**: Works on Windows, Linux, macOS, and WSL
- **🔧 Zero Installation**: Just download and run (Python 3.7+ required)
- **🏛️ Legacy Support**: Handles old GLIBC systems (e.g., GLIBC 2.22 on SC8)
- **🚀 Auto-Install**: One-command VSCode server installation
- **🔑 SSH Keys**: Generate, copy, and sync keys across systems
- **📁 Workspace**: Setup remote workspace directories with symlinks
- **🔍 Diagnostics**: Comprehensive connection and platform testing
- **⚙️ Settings**: Auto-update VSCode settings.json for remote hosts
- **📦 Minimal Deps**: Works with just Python stdlib (PyYAML optional)

---

## 🚀 Quick Start

### Installation

**Option 1: Single File (Simplest)**
```bash
# Download just the CLI tool
curl -O https://raw.githubusercontent.com/<your-repo>/vscode-ssh-cli
chmod +x vscode-ssh-cli  # Linux/macOS only

# Run it
python vscode-ssh-cli --help
```

**Option 2: Full Repository**
```bash
git clone <repository-url>
cd Scripts.VSCode.RemoteSSH.Verifier

# Optional: Install PyYAML for config file support
pip install pyyaml

# Run it
python vscode-ssh-cli --help
```

### Basic Usage

```bash
# Test SSH connection to a host
vscode-ssh-cli test myhost

# Detect platform information
vscode-ssh-cli detect myhost

# Install VSCode server
vscode-ssh-cli install myhost

# Verify VSCode server installation
vscode-ssh-cli verify myhost

# Verify all configured hosts
vscode-ssh-cli verify-all

# List configured SSH hosts
vscode-ssh-cli list-hosts

# List available SSH keys
vscode-ssh-cli list-keys
```

### Advanced Operations

```bash
# Setup workspace directories on remote host
vscode-ssh-cli setup-workspace myhost

# Check symlink status
vscode-ssh-cli check-symlinks myhost

# Update VSCode settings for a host
vscode-ssh-cli update-settings myhost

# Copy SSH key to remote host
vscode-ssh-cli copy-key-to-host myhost
vscode-ssh-cli copy-key-to-host myhost ~/.ssh/id_ed25519.pub

# Windows/WSL operations
vscode-ssh-cli copy-keys-to-wsl          # Copy Windows keys to WSL
vscode-ssh-cli sync-config-to-wsl        # Sync SSH config to WSL
```

---

## 📋 Configuration

Create a `config.yaml` file in the same directory as `vscode-ssh-cli`:

```yaml
# Workspace configuration for remote servers
workspace:
  default_base_path: /nfs/site/disks
  workspace_dir_pattern: "{user}_wa"

# VSCode settings paths
vscode:
  settings_path_windows: "%APPDATA%/Code/User/settings.json"
  settings_path_linux: "~/.config/Code/User/settings.json"
  settings_path_macos: "~/Library/Application Support/Code/User/settings.json"

# Legacy server for old GLIBC systems
legacy_servers:
  glibc_2_22:
    commit_id: "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
    version: "1.85.1"
    node_version: "v18.15.0"
```

**Note:** Configuration file is optional. The tool works with sensible defaults if no config is provided.

---

## 🔧 Common Workflows

### 1. First-Time Setup for New Host

```bash
# 1. Test connection
vscode-ssh-cli test sc8

# 2. Detect platform
vscode-ssh-cli detect sc8

# 3. Install VSCode server
vscode-ssh-cli install sc8

# 4. Setup workspace
vscode-ssh-cli setup-workspace sc8

# 5. Update VSCode settings
vscode-ssh-cli update-settings sc8

# 6. Verify everything
vscode-ssh-cli verify sc8
```

### 2. Legacy Server (SC8 with GLIBC 2.22)

```bash
# The tool automatically detects old GLIBC and uses legacy server
vscode-ssh-cli detect sc8          # Shows GLIBC 2.22
vscode-ssh-cli install sc8         # Auto-uses VSCode 1.85.1
vscode-ssh-cli update-settings sc8 # Configures legacy paths
```

### 3. SSH Key Management

```bash
# Generate new key (if needed)
ssh-keygen -t ed25519 -C "your@email.com"

# Copy key to remote host
vscode-ssh-cli copy-key-to-host myhost

# For WSL users (Windows)
vscode-ssh-cli copy-keys-to-wsl
vscode-ssh-cli sync-config-to-wsl
```

### 4. Verify All Hosts

```bash
# Check VSCode server status on all configured hosts
vscode-ssh-cli verify-all
```

---

## 🏛️ Legacy System Support (SC8)

The tool has special support for **legacy systems with old GLIBC** versions:

- **Auto-Detection**: Automatically detects GLIBC version
- **Legacy Server**: Uses VSCode 1.85.1 (last version supporting GLIBC 2.22)
- **Workspace Setup**: Creates symlinks to avoid disk quota issues
- **Settings Update**: Configures VSCode to use correct server path

**Supported Legacy Systems:**
- SC8 (GLIBC 2.22)
- Other systems with GLIBC < 2.28

See [`docs/SC8-LEGACY-SERVER-GUIDE.md`](docs/SC8-LEGACY-SERVER-GUIDE.md) for detailed SC8 setup instructions.

---

## 📖 Documentation

- **[Quick Start Guide](docs/QUICK-START.md)**: Step-by-step getting started
- **[SC8 Legacy Guide](docs/SC8-LEGACY-SERVER-GUIDE.md)**: Complete SC8 setup
- **[SC8 Quick Reference](docs/SC8-QUICK-REFERENCE.md)**: SC8 command cheatsheet
- **[Cross-Platform Guide](docs/CROSS-PLATFORM-GUIDE.md)**: Windows/Linux/macOS/WSL tips

---

## 🔍 How It Works

### Architecture

```
vscode-ssh-cli (single file ~1100 lines)
├── SSH Configuration Parser    # Parse ~/.ssh/config
├── SSH Manager                 # Run commands on remote hosts
├── Platform Detector           # Detect OS, GLIBC, architecture
├── VSCode Server Manager       # Install/verify VSCode server
├── Settings Updater            # Update VSCode settings.json
└── CLI Commands (18 commands)  # User-facing commands
```

### Command Flow Example

```
vscode-ssh-cli install myhost
    ↓
1. Parse SSH config → Find 'myhost'
2. Test connection → SSH to myhost
3. Detect platform → Run detection script
4. Check GLIBC → Determine server version
5. Download server → wget/curl from Microsoft
6. Extract & verify → Unpack and test
7. Update settings → Modify local VSCode config
    ↓
✓ Installation complete
```

---

## 🐛 Troubleshooting

### Connection Issues

```bash
# Test basic SSH connectivity
ssh myhost echo OK

# Check SSH config
cat ~/.ssh/config

# Test with vscode-ssh-cli
vscode-ssh-cli test myhost
```

### Installation Issues

```bash
# Check disk space on remote
vscode-ssh-cli detect myhost  # Shows available disk

# Verify platform compatibility
vscode-ssh-cli detect myhost  # Shows OS, GLIBC version

# Check existing installations
vscode-ssh-cli verify myhost
```

### Legacy Server Issues (SC8)

```bash
# Verify GLIBC version
vscode-ssh-cli detect sc8  # Should show GLIBC 2.22

# Check workspace symlinks
vscode-ssh-cli check-symlinks sc8

# Verify VSCode settings
# Check: ~/.config/Code/User/settings.json
# Should have: "remote.SSH.serverInstallPath" with sc8 entry
```

---

## 🤝 Contributing

Contributions welcome! This is a single-file tool for simplicity, but improvements are always appreciated:

- Bug fixes
- New command implementations
- Platform compatibility improvements
- Documentation updates

---

## 📄 License

MIT License - See [LICENSE](LICENSE) file

---

## 🙏 Credits

Created to solve VSCode Remote SSH issues with legacy systems and simplify multi-platform SSH management.

Special thanks to the VSCode Remote SSH team for their excellent extension.

---

## 📊 Project Stats

- **Single File**: 1,100 lines of Python
- **18 Commands**: Full-featured CLI interface
- **Zero Dependencies**: Works with Python stdlib (PyYAML optional)
- **Cross-Platform**: Windows, Linux, macOS, WSL
- **Legacy Support**: GLIBC 2.22+ systems

---

## 🗺️ Roadmap

- ✅ Single-file consolidation
- ✅ Remove GUI dependencies
- ✅ Simplified configuration
- ✅ Legacy server support
- 🔄 Add shell completion (bash/zsh/powershell)
- 🔄 Add automatic server updates
- 🔄 Add connection profiles
- 🔄 Add batch operation improvements

---

## 💡 Why Single File?

**Benefits:**
- **Easy Distribution**: Share one file, no installation needed
- **Simple Updates**: Replace one file to upgrade
- **No Dependencies**: Works everywhere Python runs
- **Clear Structure**: Everything in one place
- **Fast Startup**: No module imports overhead
- **Portable**: Copy anywhere and run

**Trade-offs:**
- Larger single file vs. modular structure
- No GUI (CLI only)
- Limited extensibility

For most SSH management tasks, these trade-offs are worth the simplicity!

---

**Need help?** Check the [docs/](docs/) directory or create an issue.

**Quick start in 3 commands:**
```bash
python vscode-ssh-cli list-hosts          # See configured hosts
python vscode-ssh-cli test <host>         # Test connection
python vscode-ssh-cli install <host>      # Install VSCode server
```

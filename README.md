# VSCode Remote SSH Manager

**Cross-platform tool for managing VSCode Remote SSH connections**

A comprehensive solution for managing VSCode Remote SSH connections across Windows, Linux, macOS, and WSL. Automatically handles platform detection, GLIBC compatibility, VSCode server installation, and SSH configuration.

![Version](https://img.shields.io/badge/version-2.1.0-blue)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS%20%7C%20WSL-green)
![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Portable](https://img.shields.io/badge/portable-100%25-brightgreen)

---

## ✨ Features

- 🖥️ **Three Interfaces:** Desktop GUI, Web GUI, and CLI
- 🌍 **Cross-Platform:** Windows, Linux, macOS, and WSL
- 🚀 **Fully Portable:** No hardcoded paths, run from anywhere
- 🔑 **SSH Key Management:** Generate, copy between Windows/WSL
- 🔍 **Auto-Detection:** Platform, GLIBC, architecture
- > 📦 **VSCode Server:** Automatic version detection and installation
- ⚙️ **Configuration:** Visual YAML editor for all settings
- 🎨 **Themes:** Auto-detect system theme (light/dark)
- 📊 **Multi-Select:** Batch operations on multiple hosts
- 🔄 **Real-Time:** WebSocket logging for web interface
- 🛠️ **Automation:** Full CLI for scripting and CI/CD

---

## 📁 Project Structure

```
vscode-ssh-manager/
├── vscode-ssh-manager      # Main executable (GUI/Web/CLI)
├── vscode-ssh-cli          # Direct CLI executable
├── README.md               # This file
├── LICENSE                 # MIT License
├── VERSION                 # Version file
├── requirements.txt        # Python dependencies
├── requirements-minimal.txt # Minimal dependencies
│
├── src/                    # Source code
│   ├── cli/               # CLI implementation
│   ├── gui/               # Desktop GUI (Tkinter)
│   ├── web/               # Web GUI (FastAPI)
│   ├── ssh/               # SSH management
│   ├── vscode/            # VSCode server management
│   └── utils/             # Utilities
│
├── config/                 # Configuration files
│   ├── default.yaml       # Default configuration
│   └── config.yaml        # User configuration
│
├── tests/                  # Test suite
│   └── *.py               # Unit tests
│
├── scripts/                # PowerShell/Bash scripts
│   ├── deploy-all-hosts.ps1
│   ├── run-full-verification.ps1
│   └── *.ps1              # Utility scripts
│
├── docs/                   # Documentation
│   ├── CROSS-PLATFORM-GUIDE.md
│   ├── VSCODE-INSIDERS-CONFIG.md
│   └── *.md               # Additional docs
│
└── docker/                 # Docker configuration
    ├── Dockerfile
    ├── docker-compose.yml
    └── apt-packages.txt
```

---

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/vscode-ssh-manager.git
cd vscode-ssh-manager

# Install dependencies
pip install -r requirements.txt

# Make executable (Linux/macOS)
chmod +x vscode-ssh-manager vscode-ssh-cli
```

### Usage

```bash
# Desktop GUI (default)
python vscode-ssh-manager

# Web GUI
python vscode-ssh-manager --web --port 8080

# CLI
python vscode-ssh-manager --cli list-hosts
python vscode-ssh-manager --cli test <hostname>
python vscode-ssh-manager --cli copy-keys-to-wsl

# Show help
python vscode-ssh-manager --help
```

**For detailed platform-specific instructions, see [docs/CROSS-PLATFORM-GUIDE.md](docs/CROSS-PLATFORM-GUIDE.md)**

---

## 📖 Documentation

| Document                                                            | Description                       |
| ------------------------------------------------------------------- | --------------------------------- |
| **[docs/CROSS-PLATFORM-GUIDE.md](docs/CROSS-PLATFORM-GUIDE.md)** | Complete guide for all platforms  |
| **[docs/QUICK-START.md](docs/QUICK-START.md)**                   | Get started in 5 minutes          |
| **[docs/GUI-USAGE.md](docs/GUI-USAGE.md)**                       | Desktop and Web GUI documentation |
| **[PORTABILITY-UPDATE.md](PORTABILITY-UPDATE.md)**               | Portability features and design   |
| **[GUI-CLI-FEATURE-PARITY.md](GUI-CLI-FEATURE-PARITY.md)**       | Complete CLI command reference    |
| **[docs/README.md](docs/README.md)**                             | Complete documentation index      |

---

## 🖥️ Interface Options

### 1. Desktop GUI (Tkinter)

Beautiful native interface with system theme detection.

**Launch:**

```bash
python vscode-ssh-manager
# or
python vscode-ssh-manager --gui
```

**Features:**

- ✅ Native look and feel
- ✅ Auto-detect light/dark theme
- ✅ Multi-select with Ctrl+Click
- ✅ YAML configuration editor
- ✅ SSH key generator
- ✅ Real-time status updates

### 2. Web GUI (FastAPI)

Modern web interface accessible from any browser.

**Launch:**

```bash
python vscode-ssh-manager --web --port 8080
```

**Access:** <http://localhost:8080>

**Features:**

- ✅ Remote access from any device
- ✅ Real-time WebSocket logging
- ✅ Responsive design
- ✅ Edit/delete hosts inline
- ✅ Theme toggle
- ✅ Multi-select support

### 3. CLI (Command-Line)

Full automation support for scripting and CI/CD.

**Commands:**

```bash
# Host management
vscode-ssh-manager --cli list-hosts
vscode-ssh-manager --cli test <host>
vscode-ssh-manager --cli detect <host>
vscode-ssh-manager --cli install <host>

# SSH key management
vscode-ssh-manager --cli list-keys
vscode-ssh-manager --cli generate-key <name>

# Windows ↔ WSL integration
vscode-ssh-manager --cli copy-keys-to-wsl
vscode-ssh-manager --cli copy-keys-from-wsl
vscode-ssh-manager --cli sync-config-to-wsl
```

**See [docs/CROSS-PLATFORM-GUIDE.md#cli](docs/CROSS-PLATFORM-GUIDE.md#cli-command-line) for complete CLI documentation.**

---

## 🌍 Cross-Platform Support

### Platform Matrix

| Platform                | Desktop GUI | Web GUI | CLI | SSH Key Copy  |
| ----------------------- | ----------- | ------- | --- | ------------- |
| **Windows 10/11** | ✅          | ✅      | ✅  | ✅ → WSL     |
| **Windows WSL**   | ⚠️*       | ✅      | ✅  | ✅ ← Windows |
| **Linux**         | ✅          | ✅      | ✅  | N/A           |
| **macOS**         | ✅          | ✅      | ✅  | N/A           |

*WSL GUI requires X11 server or WSLg (Windows 11)

### Common Workflows

**Windows Developer with WSL:**

```powershell
# On Windows: Generate keys and configure hosts
python vscode-ssh-manager --gui

# Copy keys to WSL for SSH connections
python vscode-ssh-manager --cli copy-keys-to-wsl

# In WSL: Test and connect
wsl
python3 vscode-ssh-manager --cli test sc8-host
```

**Remote Server Management:**

```bash
# Start web server (headless)
python vscode-ssh-manager --web --host 0.0.0.0 --port 8080

# Access from browser anywhere
# http://server-ip:8080
```

**CI/CD Automation:**

```bash
# Deploy to multiple hosts
for host in host1 host2 host3; do
    vscode-ssh-manager --cli test "$host" && \
    vscode-ssh-manager --cli install "$host"
done
```

**See [docs/CROSS-PLATFORM-GUIDE.md#common-workflows](docs/CROSS-PLATFORM-GUIDE.md#common-workflows) for more examples.**

---

## 🎯 What It Solves

### Before

- ❌ Manual configuration for each SSH host
- ❌ GLIBC compatibility issues with VSCode servers
- ❌ Home directory quota problems
- ❌ Trial and error to find working configurations
- ❌ Separate SSH key management for Windows and WSL
- ❌ No visibility into connection status

### After

- ✅ Automatic platform detection and configuration
- ✅ Correct VSCode server version selection
- ✅ Symlinks to NFS volumes for space
- ✅ One-click testing and installation
- ✅ Seamless Windows ↔ WSL key synchronization
- ✅ Real-time status and logging

---

## 📦 Requirements

### System Requirements

- **Python:** 3.8 or higher
- **SSH Client:** OpenSSH or compatible
- **Platform:** Windows 10+, Linux, macOS 10.15+, WSL 1/2

### Python Dependencies

```
fastapi>=0.104.0
uvicorn>=0.24.0
pyyaml>=6.0.1
```

Install with:

```bash
pip install -r requirements.txt
```

---

## 🗂️ Project Structure

```
vscode-ssh-manager/
├── vscode-ssh-manager          # Single entry point (unified launcher)
├── README.md                    # This file
├── requirements.txt             # Python dependencies
├── VERSION                      # Version file
│
├── config/
│   └── default.yaml            # Default configuration
│
├── docs/                        # 📚 All documentation
│   ├── README.md               # Documentation index
│   ├── CROSS-PLATFORM-GUIDE.md # Platform-specific guides
│   ├── QUICK-START.md          # Getting started
│   ├── GUI-USAGE.md            # GUI documentation
│   └── ...                     # More docs
│
├── src/                         # Source code
│   ├── core/                   # Core functionality
│   ├── gui/                    # GUI implementations
│   ├── cli/                    # CLI implementation
│   └── utils/                  # Utilities
│
├── scripts/                     # Utility scripts
│   └── ...                     # Legacy launchers
│
└── tests/                       # Test suite
```

---

## 🛠️ Configuration

Configuration is stored in `config/default.yaml` and can be edited:

**Via GUI:**

- Desktop: Config menu → Edit Config
- Web: Configuration tab

**Via CLI:**

```bash
# Edit directly
nano config/default.yaml

# Or use your editor
code config/default.yaml
```

**Sample configuration:**

```yaml
ssh:
  default_port: 22
  connection_timeout: 30
  
vscode:
  server_commit_id: 'stable'
  workspace_dir: '~/vscode-workspace'
  
cross_platform:
  wsl_enabled: true
  auto_sync_keys: false
```

**See [docs/CROSS-PLATFORM-GUIDE.md](docs/CROSS-PLATFORM-GUIDE.md) for complete configuration options.**

---

## 🤝 Contributing

Contributions are welcome! This project follows the [Universal Project Enhancement Specification](docs/PROJECT_SPEC_PROMPT.md).

### Guidelines

1. Follow existing code structure and naming conventions
2. Add tests for new features
3. Update documentation
4. Ensure cross-platform compatibility

### Development Setup

```bash
# Clone the repo
git clone https://github.com/yourusername/vscode-ssh-manager.git
cd vscode-ssh-manager

# Create virtual environment (optional)
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install dependencies
pip install -r requirements.txt

# Run tests
pytest tests/
```

---

## 📄 License

MIT License - See [LICENSE](LICENSE) file for details.

---

## 🆘 Support

### Documentation

- **Quick Help:** [docs/QUICK-START.md](docs/QUICK-START.md)
- **Platform Guide:** [docs/CROSS-PLATFORM-GUIDE.md](docs/CROSS-PLATFORM-GUIDE.md)
- **GUI Guide:** [docs/GUI-USAGE.md](docs/GUI-USAGE.md)
- **Full Docs:** [docs/README.md](docs/README.md)

### Troubleshooting

- **Connection Issues:** [docs/CROSS-PLATFORM-GUIDE.md#troubleshooting](docs/CROSS-PLATFORM-GUIDE.md#troubleshooting)
- **Platform Problems:** [docs/CROSS-PLATFORM-GUIDE.md#platform-specific-notes](docs/CROSS-PLATFORM-GUIDE.md#platform-specific-notes)
- **WSL Issues:** [docs/CROSS-PLATFORM-GUIDE.md#wsl-issues](docs/CROSS-PLATFORM-GUIDE.md#wsl-issues)

---

## 🔖 Version History

**2.1.0** (Current)

- ✨ Unified entry point (`vscode-ssh-manager`)
- ✨ Cross-platform SSH key copy (Windows ↔ WSL)
- ✨ CLI with full feature parity
- ✨ Host edit/delete in web GUI
- 🐛 Fixed JavaScript initialization bug
- 📚 Complete cross-platform documentation

**2.0.0**

- ✨ Desktop GUI with theme support
- ✨ Web GUI with FastAPI
- ✨ Multi-select host operations
- ✨ Project configuration editor
- 🔄 Migrated from PowerShell to Python

**1.x**

- Original PowerShell implementation

See [docs/GUI-ENHANCEMENTS.md](docs/GUI-ENHANCEMENTS.md) for detailed change log.

---

## 🌟 Features Roadmap

- [ ] SSH config validation and syntax checking
- [ ] Host templates for common setups
- [ ] Batch operations UI improvements
- [ ] Host grouping and filtering
- [ ] Export/import configurations
- [ ] Advanced logging and diagnostics
- [ ] Plugin system for extensibility

---

## 👏 Acknowledgments

Built with:

- **FastAPI** - Modern web framework
- **Tkinter** - Cross-platform GUI toolkit
- **Uvicorn** - ASGI server
- **PyYAML** - YAML parser

Inspired by the needs of developers working across multiple remote environments with varying platform constraints.

---

**Made with ❤️ for developers who manage complex SSH environments**

*For detailed documentation, see [docs/](docs/) directory*

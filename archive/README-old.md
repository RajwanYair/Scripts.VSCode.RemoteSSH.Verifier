# VSCode Remote SSH Auto-Configuration Tool

**Version 2.0.0 - Production Ready**  

A comprehensive, automated solution for managing VSCode Remote SSH connections across multiple Unix/Linux hosts with different platforms, GLIBC versions, and disk quota constraints. Now includes specialized support for SC8 hosts and legacy server management.

---

## 🎯 What This Solves

### The Problem

- **Old Platforms**: Hosts with GLIBC < 2.28 (like SC8 with GLIBC 2.22) require legacy VSCode server versions
- **Home Directory Quotas**: Limited space in `~` prevents VSCode server installation  
- **Multiple Hosts**: Manual configuration for each host is tedious and error-prone
- **Manual Setup**: Figuring out which VSCode server version works on which host requires trial and error
- **Shell Compatibility**: Different default shells (tcsh, bash, csh) cause script failures
- **VPN Latency**: Network delays require proper timeout and retry handling
- **Legacy Compatibility**: SC8 hosts need special handling for GLIBC 2.22 and wget compatibility

### The Solution

This tool automatically:

- ✅ Discovers all SSH hosts from your `~/.ssh/config`
- ✅ Detects OS, platform, and GLIBC version for each host
- ✅ Determines the correct VSCode server version to use (including legacy for SC8)
- ✅ Creates symlinks to larger NFS volumes (bypassing home directory quotas)
- ✅ Installs and verifies VSCode servers with functional testing
- ✅ Updates your VSCode `settings.json` with the correct configuration
- ✅ Tests actual server functionality (not just file existence)
- ✅ Provides comprehensive error reporting and automatic retries
- ✅ Handles VPN latency with configurable timeouts and retry logic
- ✅ **NEW**: SC8 legacy server support with GLIBC 2.22 compatibility

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.7+** with pip
- **OpenSSH client** configured with key authentication
- **SSH config** at `~/.ssh/config` with your hosts
- **VSCode** installed locally
- **Network access** to remote hosts (VPN if required)

### Installation

#### Python Version (Recommended)

```bash
# Clone the repository
git clone <repository-url>
cd Scripts.VSCode.RemoteSSH.Verifier

# Install dependencies
pip install -r requirements.txt

# Run the tool
python -m src.cli.cli_manager --help
```

#### PowerShell Version (Legacy)

```powershell
# For Windows with PowerShell 5.1+
.\vscode-ssh-manager\VSCode-SSH-Remote-Verifier.ps1 -TestAllHosts
```

### Quick Usage

```bash
# Test all configured SSH hosts
python -m src.cli.cli_manager --test-all

# Configure specific host (e.g., SC8)
python -m src.cli.cli_manager --host SC8 --configure

# GUI mode (desktop)
python -m src.gui.desktop_gui

# Web GUI mode
python -m src.gui.web_gui
```

---

## 🏗️ Features

- **Cross-platform support**: Windows, WSL, and Linux environments
- **SSH configuration validation**: Comprehensive testing of SSH connectivity
- **Automated host verification**: Batch processing for multiple hosts
- **VSCode integration**: Direct integration with Remote SSH extension
- **Legacy server support**: Specialized handling for SC8 hosts with GLIBC 2.22
- **GUI and CLI interfaces**: Flexible usage options (desktop + web)
- **Workspace management**: Intelligent project detection and organization
- **NFS directory management**: Support for custom server installation paths
- **Automatic retry logic**: Handles network issues and VPN latency
- **GLIBC compatibility detection**: Automatically selects appropriate server versions

---

## 📋 Special Configurations

### SC8 Legacy Server Support

This tool includes specialized support for SC8 hosts that require legacy VSCode servers due to GLIBC 2.22 constraints:

- **Automatic Detection**: Identifies SC8 hosts and their GLIBC version
- **Legacy Server Download**: Downloads compatible VSCode 1.85.1 with Node.js v18.15.0
- **NFS Configuration**: Automatically uses `/nfs/site/disks/ryair_wa/.vscode-server`
- **Download Prevention**: Disables VSCode auto-downloads to prevent compatibility issues
- **Verification Testing**: Comprehensive testing of Node.js and code-server functionality

For detailed SC8 setup instructions, see:
- `docs/SC8-LEGACY-SERVER-GUIDE.md` - Complete setup guide
- `docs/SC8-QUICK-REFERENCE.md` - Quick reference commands

### Supported Platforms

| Platform | GLIBC Version | VSCode Server | Node.js | Status |
|----------|---------------|---------------|---------|--------|
| Modern Linux | 2.28+ | Latest | Latest | ✅ Supported |
| SC8 | 2.22 | 1.85.1 | v18.15.0 | ✅ Legacy Support |
| RHEL/CentOS 7 | 2.17+ | Legacy | Compatible | ⚠️ Requires Testing |
| Ubuntu 18.04+ | 2.27+ | Current | Current | ✅ Supported |

---

## 🔧 Configuration Files

### Project Structure

```
Scripts.VSCode.RemoteSSH.Verifier/
├── src/                          # Python source code
│   ├── cli/                      # Command-line interface
│   ├── core/                     # Core functionality
│   ├── gui/                      # Desktop and web GUIs
│   └── utils/                    # Utility functions
├── docs/                         # Documentation
│   ├── SC8-LEGACY-SERVER-GUIDE.md
│   └── SC8-QUICK-REFERENCE.md
├── config/                       # Configuration files
├── tests/                        # Test suites
├── archive/                      # Legacy PowerShell scripts
└── vscode-ssh-manager           # Main executable
```

### Configuration Options

The tool supports various configuration methods:

1. **YAML Configuration**: `config/default.yaml`
2. **Command Line Arguments**: See `--help` for options
3. **Environment Variables**: For CI/CD integration
4. **VSCode Settings**: Automatic integration with settings.json

---

## 🧪 Testing

The project includes comprehensive test suites:

```bash
# Run all tests
python -m pytest tests/

# Run specific test categories
python -m pytest tests/test_ssh_manager.py
python -m pytest tests/test_platform_detector.py
python -m pytest tests/test_cross_platform.py

# Run with coverage
python -m pytest --cov=src tests/
```

### Test Categories

- **Unit Tests**: Core functionality testing
- **Integration Tests**: End-to-end workflow testing
- **Cross-Platform Tests**: Windows, WSL, Linux compatibility
- **GUI Tests**: Desktop and web interface testing
- **SSH Tests**: Live connection testing (requires SSH hosts)

---

## 📚 Documentation

### User Guides

- **[Quick Start Guide](docs/QUICK-START.md)**: Get up and running in 5 minutes
- **[Cross-Platform Guide](docs/CROSS-PLATFORM-GUIDE.md)**: Platform-specific instructions
- **[GUI Usage Guide](docs/GUI-USAGE.md)**: Desktop and web interface documentation
- **[SC8 Legacy Server Guide](docs/SC8-LEGACY-SERVER-GUIDE.md)**: Complete SC8 setup instructions

### Technical Documentation

- **[Project Specification](docs/PROJECT_SPEC_PROMPT.md)**: Technical requirements and architecture
- **[API Documentation](docs/API.md)**: Python API reference
- **[Configuration Reference](docs/CONFIG.md)**: All configuration options

---

## 🤝 Contributing

We welcome contributions! Please see our contributing guidelines:

1. **Fork the repository**
2. **Create a feature branch**: `git checkout -b feature/amazing-feature`
3. **Run tests**: `python -m pytest tests/`
4. **Commit changes**: `git commit -m 'Add amazing feature'`
5. **Push to branch**: `git push origin feature/amazing-feature`
6. **Open a Pull Request**

### Development Setup

```bash
# Install development dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Install pre-commit hooks
pre-commit install

# Run development server (for web GUI)
python -m src.gui.web_gui --dev
```

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🚀 Status and Roadmap

- **Current Version**: 2.0.0 (Production Ready)
- **Python Migration**: ✅ Complete
- **Cross-Platform Support**: ✅ Complete
- **GUI Implementation**: ✅ Complete (Desktop + Web)
- **SC8 Legacy Support**: ✅ Complete
- **Test Coverage**: 58.39% (expanding)
- **Documentation**: ✅ Complete

### Upcoming Features

- **Additional Legacy Platforms**: RHEL 6, CentOS 6 support
- **Docker Integration**: Container-based development environments
- **CI/CD Integration**: GitHub Actions, Jenkins pipelines
- **Monitoring Dashboard**: Real-time connection status monitoring

---

**Last Updated**: October 30, 2025  
**Maintainer**: Development Team  
**Support**: See documentation or open an issue
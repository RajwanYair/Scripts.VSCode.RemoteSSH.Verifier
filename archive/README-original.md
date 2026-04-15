# VSCode Remote SSH Auto-Configuration Tool

**Version 2.0 - Enterprise Enhancement In Progress**  
**🔄 Python Migration Active - PowerShell Version Still Available**

A comprehensive, automated solution for managing VSCode Remote SSH connections across multiple Unix/Linux hosts with different platforms, GLIBC versions, and disk quota constraints.

> **📢 Important Update**: This project is being enhanced to comply with the [Universal Project Enhancement Specification v11.0.0](PROJECT_SPEC_PROMPT.md). The PowerShell version remains fully functional while we migrate to Python for true cross-platform support and enterprise features including dual GUIs (desktop + web).
>
> **Current Status**: See [PYTHON-MIGRATION-STATUS.md](PYTHON-MIGRATION-STATUS.md) for detailed progress.

---

## 🎯 What This Solves

### The Problem
- **Old Platforms**: Some hosts have outdated GLIBC versions that don't support recent VSCode servers
- **Home Directory Quotas**: Limited disk space in home directories prevents VSCode server installation
- **Multiple Hosts**: Managing different configurations for each host is tedious and error-prone
- **Manual Setup**: Figuring out which VSCode server version works on which host requires trial and error
- **Shell Compatibility**: Different default shells (tcsh, bash, csh) cause script failures
- **VPN Latency**: Network delays require proper timeout and retry handling

### The Solution
This tool automatically:
- ✅ Discovers all SSH hosts from your `~/.ssh/config`
- ✅ Detects OS, platform, and GLIBC version for each host
- ✅ Determines the correct VSCode server version to use
- ✅ Creates symlinks to larger NFS volumes (bypassing home directory quotas)
- ✅ Installs and verifies VSCode servers
- ✅ Updates your VSCode `settings.json` with the correct configuration
- ✅ Tests actual server functionality (not just file existence)
- ✅ Provides comprehensive error reporting and automatic retries
- ✅ Handles VPN latency with configurable timeouts and retry logic

---

## 🚀 Quick Start

### Current Version (PowerShell) - STABLE

#### Prerequisites
1. **Windows** with PowerShell 5.1+ (or PowerShell Core 7+)
2. **OpenSSH client** installed and configured
3. **SSH key authentication** set up for your remote hosts
4. **SSH config file** at `~/.ssh/config` with your hosts defined

#### Basic Usage

```powershell
# Navigate to the script directory
cd "C:\Users\<YourUsername>\OneDrive - Intel Corporation\Documents\MyScripts\Scripts.VSCode.RemoteSSH.Verifier"

# Run the verification tool
.\VSCode-SSH-Remote-Verifier.ps1
```

That's it! The script will:
1. Discover your SSH hosts
2. Test connectivity to each host
3. Detect platform requirements
4. Install/configure VSCode servers
5. Update your VSCode settings
6. Provide a detailed summary

After completion, simply **restart VSCode** and connect to your hosts!

---

## 📋 Features

### Auto-Discovery
- Parses your `~/.ssh/config` to find all configured hosts
- Extracts hostname, user, and connection details
- No hardcoded host information required

### Platform Detection
- Detects Linux distribution and version
- Identifies GLIBC version (critical for VSCode compatibility)
- Determines system architecture and kernel version
- Checks available disk space

### Intelligent Server Management
- **GLIBC < 2.28**: Automatically installs legacy VSCode server (v1.85.x)
- **GLIBC >= 2.28**: Uses latest VSCode server or existing installation
- Downloads and extracts servers directly on remote hosts
- Verifies Node.js functionality and server scripts

### Workspace Management
- Creates workspace directories on larger NFS volumes
- Establishes symlinks: `~/.vscode-server` → `/nfs/site/disks/<user>_wa/.vscode-server`
- Migrates existing installations automatically
- Preserves existing server installations when possible

### Robust Testing
- Tests SSH connectivity before proceeding
- Verifies VSCode server can actually start (not just files exist)
- Tests Node.js execution and module loading
- Clears hung processes and lock files
- Repairs file permissions automatically

### Configuration Management
- Updates VSCode `settings.json` with optimal settings
- Configures legacy server paths for old GLIBC hosts
- Sets platform detection for each host
- Creates backups before making changes

### Error Handling
- Comprehensive error reporting with detailed messages
- Automatic retry logic (default: 3 attempts per host)
- Timeout protection for slow networks
- Graceful degradation on partial failures

---

## 🔧 Advanced Usage

### Custom Options

```powershell
# Process specific hosts only
.\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "SC8,ZSC28"

# Increase retries for unreliable connections
.\VSCode-SSH-Remote-Verifier.ps1 -MaxRetries 5

# Increase timeout for slow networks
.\VSCode-SSH-Remote-Verifier.ps1 -ServerStartTimeout 60

# Use custom workspace base path
.\VSCode-SSH-Remote-Verifier.ps1 -DefaultWorkspaceBasePath "/data/workspaces"

# Enable verbose logging for troubleshooting
.\VSCode-SSH-Remote-Verifier.ps1 -Verbose

# Skip VSCode settings update
.\VSCode-SSH-Remote-Verifier.ps1 -SkipVSCodeSettingsUpdate

# Combine options
.\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "SC8" -MaxRetries 5 -Verbose
```

### Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `MaxRetries` | int | 3 | Number of retry attempts per host |
| `ServerStartTimeout` | int | 30 | Timeout in seconds for server startup tests |
| `DefaultWorkspaceBasePath` | string | `/nfs/site/disks` | Base path for workspace directories on remote hosts |
| `SkipVSCodeSettingsUpdate` | switch | false | Skip updating VSCode settings.json |
| `Verbose` | switch | false | Enable detailed debug logging |
| `HostFilter` | string | "" | Comma-separated list of hosts to process |

---

## � Python Version (Coming Soon - In Development)

### Why Python?

Following the [Universal Project Enhancement Specification](PROJECT_SPEC_PROMPT.md), this project is being enhanced with a Python implementation that provides:

**Cross-Platform Support**:
- ✅ Windows (native)
- ✅ Linux (all distributions)
- ✅ macOS
- ✅ WSL (Windows Subsystem for Linux)

**Enterprise Features**:
- 🖥️ **Desktop GUI** (Tkinter) - Professional interface for local management
- 🌐 **Web GUI** (FastAPI) - Browser-based interface for remote management
- 📊 **Progress Indicators** - Real-time feedback with rich library
- ⚙️ **YAML Configuration** - External configuration management
- 🛡️ **Graceful Shutdown** - Proper signal handling (SIGTERM/SIGINT)
- 🔄 **Better Error Handling** - Retry logic with exponential backoff
- 🧪 **Testing Framework** - Comprehensive pytest test suite
- 📝 **Structured Logging** - Enhanced debugging capabilities

**VPN/Latency Optimizations**:
- Configurable timeouts and retry counts
- Connection pooling
- Optional parallel host processing
- Graceful degradation on failures

### Current Status

The Python version is under active development. Key components completed:

- ✅ Project structure (src/, config/, tests/, docs/)
- ✅ YAML configuration system with environment variable substitution
- ✅ Signal handler for graceful shutdown
- ✅ Configuration manager with platform-specific path handling
- 🔄 Core SSH operations migration (in progress)
- ⏳ Desktop GUI (Tkinter) - planned
- ⏳ Web GUI (FastAPI) - planned

**See [PYTHON-MIGRATION-STATUS.md](PYTHON-MIGRATION-STATUS.md) for detailed progress and timeline.**

### Configuration Example

```yaml
# config/default.yaml
ssh:
  connection:
    timeout: 30
    retry_count: 3
    
vscode:
  versions:
    legacy_commit: "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
  glibc:
    min_version_for_current: "2.28"
    
workspace:
  default_base_path: "/nfs/site/disks"
  symlinks:
    enabled: true
```

### Migration Timeline

- **Phase 1**: Core functionality migration (**In Progress**)
- **Phase 2**: CLI with progress indicators
- **Phase 3**: Desktop GUI (Tkinter)
- **Phase 4**: Web GUI (FastAPI)
- **Phase 5**: Testing and documentation

**The PowerShell version will remain available until Python version reaches full feature parity.**

---

## �📁 Project Structure

```
Scripts.VSCode.RemoteSSH.Verifier/
├── VSCode-SSH-Remote-Verifier.ps1    # Main PowerShell script (CURRENT - USE THIS!)
├── README.md                          # This file
├── PYTHON-MIGRATION-STATUS.md         # Python migration progress
├── PROJECT_SPEC_PROMPT.md             # Universal enhancement specification
├── VERSION                            # Version number (2.0.0)
├── requirements.txt                   # Python dependencies
│
├── src/                               # Python source code (in development)
│   ├── cli/                          # Command-line interface
│   ├── core/                         # Core business logic
│   ├── utils/                        # Utilities
│   └── integrations/                 # GUI and web interfaces
│
├── config/                            # YAML configuration files
│   └── default.yaml                  # Default configuration
│
├── tests/                             # Test framework
│
├── scripts/                           # Utility scripts
│
├── docs/                              # Additional documentation
│   ├── SOLUTION-SUMMARY.md
│   └── VSCODE-SERVER-VERIFICATION-GUIDE.md
│
└── archive/                           # Legacy scripts (for reference)
    └── ... (old PowerShell scripts)
```
├── README.md                          # This file - comprehensive documentation
├── DEPLOYMENT-GUIDE.md                # Quick start guide for team deployment
├── SOLUTION-ARCHITECTURE.md           # Technical details and design decisions
│
├── archive/                           # Old scripts (for reference only)
│   ├── verify-and-fix-vscode-servers.ps1
│   ├── fix-vscode-ssh-all-hosts.ps1
│   ├── test-vscode-ssh-connections.ps1
│   └── ... (other legacy scripts)
│
└── docs/                              # Additional documentation
    ├── SOLUTION-SUMMARY.md
    ├── VSCODE-SERVER-VERIFICATION-GUIDE.md
    └── ... (other reference docs)
```

---

## 🏗️ How It Works

### Workflow Overview

```
1. SSH Config Discovery
   └─> Parses ~/.ssh/config
   └─> Extracts host names, FQDNs, and users
   
2. Host Connectivity Test
   └─> Tests SSH connection
   └─> Verifies command execution
   
3. System Information Gathering
   └─> OS and kernel version
   └─> GLIBC version (critical!)
   └─> Disk space and existing installations
   
4. Workspace Configuration
   └─> Generates workspace path
   └─> Creates directory on NFS volume
   └─> Creates/repairs symlink
   
5. Server Version Determination
   └─> GLIBC < 2.28 → Legacy server
   └─> GLIBC >= 2.28 → Latest/existing server
   
6. Server Installation
   └─> Downloads from Microsoft CDN
   └─> Extracts and sets permissions
   └─> Verifies Node.js works
   
7. Maintenance Tasks
   └─> Clears lock files
   └─> Kills hung processes
   └─> Repairs permissions
   
8. Functionality Testing
   └─> Tests Node.js execution
   └─> Verifies server scripts exist
   └─> Tests module loading
   
9. VSCode Settings Update
   └─> Backs up existing settings
   └─> Adds/updates host configurations
   └─> Sets optimal SSH settings
   
10. Summary Report
    └─> Success/failure for each host
    └─> Detailed error information
    └─> Next steps guidance
```

### Technical Details

#### GLIBC Compatibility
- VSCode servers built after early 2024 require GLIBC 2.28 or newer
- Older hosts (e.g., SLES 12) have GLIBC 2.22
- Solution: Use VSCode server version 1.85.x (commit `0ee08df0cf...`) for old hosts
- This version is the last to support GLIBC 2.22-2.27

#### Home Directory Quota Management
- Many enterprise environments have small home directory quotas (e.g., 20GB)
- VSCode servers can use 1-2GB per version
- Solution: Create workspace on larger NFS volume (e.g., `/nfs/site/disks/`)
- Use symlink: `~/.vscode-server` → `/nfs/site/disks/<user>_wa/.vscode-server`
- Transparent to VSCode - it follows the symlink

#### Shell Agnostic Design
- Remote hosts may have different default shells (tcsh, csh, bash)
- All remote commands explicitly use `/bin/bash -c "..."`
- Ensures consistent behavior regardless of user's default shell

#### Timeout and Retry Logic
- Network issues or slow hosts can cause timeouts
- Each SSH command has configurable timeout (default: 30s)
- Failed operations retry up to MaxRetries times (default: 3)
- Exponential backoff between retries

---

## 🎯 Common Use Cases

### Initial Setup
First time configuring VSCode Remote SSH for your team:
```powershell
.\VSCode-SSH-Remote-Verifier.ps1
```

### After Adding New Hosts
Added new hosts to your `~/.ssh/config`:
```powershell
.\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "NewHost1,NewHost2"
```

### After VSCode Update
VSCode updated and remote connections stopped working:
```powershell
.\VSCode-SSH-Remote-Verifier.ps1
```

### Troubleshooting Connection Issues
Connection failing for a specific host:
```powershell
.\VSCode-SSH-Remote-Verifier.ps1 -HostFilter "ProblematicHost" -Verbose
```

### Periodic Maintenance
Run monthly to ensure all hosts stay healthy:
```powershell
# Schedule in Task Scheduler
.\VSCode-SSH-Remote-Verifier.ps1
if ($LASTEXITCODE -ne 0) {
    # Send alert
    Send-MailMessage -To "admin@company.com" -Subject "VSCode Server Issues"
}
```

---

## 🆘 Troubleshooting

### Connection Timeout
**Error**: "Command timeout after X seconds"

**Solutions**:
```powershell
# Increase timeout
.\VSCode-SSH-Remote-Verifier.ps1 -ServerStartTimeout 60

# Check SSH connectivity manually
ssh your-host 'echo OK'

# Verify network/VPN connection
```

### "Cannot gather system information"
**Error**: Failed to get system info

**Causes**:
- SSH connection drops after initial connect
- Remote commands failing
- Shell configuration issues

**Solutions**:
```powershell
# Test SSH command execution
ssh your-host '/bin/bash -c "echo TEST"'

# Check remote shell configuration
ssh your-host 'echo $SHELL'

# Verify user has proper permissions
```

### "Cannot install VSCode server"
**Error**: Server installation failed

**Causes**:
- Network issues downloading from Microsoft CDN
- Insufficient disk space
- Permission problems

**Solutions**:
```powershell
# Check disk space on remote host
ssh your-host 'df -h ~'

# Verify internet connectivity from remote host
ssh your-host 'curl -I https://update.code.visualstudio.com'

# Check workspace permissions
ssh your-host 'ls -la ~/.vscode-server'
```

### "Server not functional"
**Error**: Server functional test FAILED

**Causes**:
- Node.js executable not working
- Missing server files
- Incorrect permissions

**Solutions**:
```powershell
# Check Node.js on remote host
ssh your-host '~/.vscode-server/bin/*/node --version'

# Verify server files exist
ssh your-host 'ls -la ~/.vscode-server/bin/*/out/server-main.js'

# Re-run with force (clears and reinstalls)
.\VSCode-SSH-Remote-Verifier.ps1 -MaxRetries 5
```

### VSCode Still Won't Connect
**After script succeeds but VSCode fails**

**Solutions**:
1. **Restart VSCode** (important!)
2. Kill existing server:
   - Press F1 in VSCode
   - Type: "Remote-SSH: Kill VS Code Server on Host"
   - Select the problematic host
3. Try connecting again
4. Check VSCode Remote SSH logs:
   - View → Output → Select "Remote - SSH" from dropdown

---

## 🎓 Team Deployment Guide

See [DEPLOYMENT-GUIDE.md](DEPLOYMENT-GUIDE.md) for step-by-step instructions on rolling out this solution to your team.

### Quick Summary for Team Members

1. **Clone/Copy** this directory to your machine
2. **Ensure SSH** is configured with key authentication
3. **Run** the script: `.\VSCode-SSH-Remote-Verifier.ps1`
4. **Restart** VSCode
5. **Connect** to your remote hosts!

---

## 📊 Exit Codes

| Code | Meaning |
|------|---------|
| 0 | Success - all hosts configured |
| 1 | Failure - one or more hosts failed |

Use exit codes for automation:
```powershell
.\VSCode-SSH-Remote-Verifier.ps1
if ($LASTEXITCODE -eq 0) {
    Write-Host "All hosts ready!"
} else {
    Write-Host "Some hosts failed - check logs"
}
```

---

## 🔒 Security Considerations

### SSH Key Authentication
- Script requires SSH key-based authentication
- No password prompts during execution
- Uses `BatchMode=yes` to prevent interactive prompts

### File Permissions
- Script creates directories with 755 permissions
- Sets executable permissions only where needed
- Respects existing file ownership

### Settings Backup
- Always creates backup before modifying `settings.json`
- Backup format: `settings.json.backup_YYYYMMDD_HHMMSS`
- Never destructive - can always roll back

---

## 📝 Changelog

### Version 2.0 (2025-10-29)
- **Consolidated** multiple scripts into single solution
- **Auto-discovery** of SSH hosts from config file
- **Platform detection** for automatic server version selection
- **Improved error handling** with detailed reporting
- **Retry logic** for unreliable connections
- **Comprehensive testing** of server functionality
- **Better logging** with debug/verbose modes
- **Production-ready** with exit codes and automation support

### Version 1.x (Historical)
- Multiple separate scripts for different tasks
- Manual host configuration required
- Limited error handling
- Basic verification only

---

## 🙋 FAQ

### Q: Do I need to configure anything before running?
**A**: Just ensure your SSH hosts are in `~/.ssh/config` with key authentication set up.

### Q: What if I have hosts with different GLIBC versions?
**A**: The script automatically detects GLIBC and uses the appropriate VSCode server version for each host.

### Q: Will this work with tcsh or csh as my default shell?
**A**: Yes! All commands explicitly use bash, so it works with any default shell.

### Q: What if my home directory has limited space?
**A**: The script automatically creates a symlink to a workspace on a larger NFS volume.

### Q: Can I customize the workspace location?
**A**: Yes, use the `-DefaultWorkspaceBasePath` parameter to specify a custom base path.

### Q: How often should I run this script?
**A**: Run it initially, after adding new hosts, after VSCode updates, or if connections fail.

### Q: Is it safe to run multiple times?
**A**: Yes, the script is idempotent - running it multiple times is safe and won't break existing setups.

### Q: What if the script fails on some hosts?
**A**: It will continue processing remaining hosts and provide a detailed error report at the end.

---

## 📧 Support

For issues or questions:
1. Review the troubleshooting section above
2. Run with `-Verbose` for detailed logs
3. Check VSCode Remote SSH logs (View → Output → Remote - SSH)
4. Contact your team admin or infrastructure team

---

## 📜 License

Internal use only - Intel Corporation

---

## 🙏 Acknowledgments

This solution consolidates and enhances work from multiple iterations:
- Original host-specific fix scripts
- Verification and diagnostic tools
- Community best practices for VSCode Remote SSH

---

**Last Updated**: October 29, 2025  
**Version**: 2.0  
**Status**: Production Ready ✅

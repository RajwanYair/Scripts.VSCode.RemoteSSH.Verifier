# VSCode SSH Manager - Command Quick Reference

## Multi-Level "All" Options Commands

### The New `check-all` Command 🌟
**Purpose**: Run comprehensive health check on hosts

```bash
# All hosts, all checks (DEFAULT)
python vscode-ssh-cli check-all

# Specific host, all checks
python vscode-ssh-cli check-all SC8
python vscode-ssh-cli check-all SC8_PCORE
python vscode-ssh-cli check-all ZSC28
```

**What it checks** (per host):
1. ✅ SSH Connection
2. 🔍 Platform Detection (OS, GLIBC, arch, kernel, disk, servers)
3. 📦 VSCode Server Installation
4. 🔗 Symlink Configuration

**Output**: Detailed progress + summary statistics

---

### Settings Management with "All"
**Purpose**: Configure VSCode Remote SSH settings

```bash
# Update ALL hosts
python vscode-ssh-cli update-settings all

# Show current settings
python vscode-ssh-cli update-settings show

# Update specific host
python vscode-ssh-cli update-settings SC8
```

**Features**:
- Auto-detects legacy (GLIBC < 2.28) vs modern hosts
- Sets serverInstallPath only for legacy hosts
- Sets remotePlatform for all hosts
- Removes stale configurations

---

### Verify All Hosts
**Purpose**: Quick VSCode server verification only

```bash
python vscode-ssh-cli verify-all
```

**Output**: Lists found servers per host + summary

---

## Individual Host Commands

### Connection & Detection
```bash
# Test SSH connection
python vscode-ssh-cli test <host>

# Detect platform info
python vscode-ssh-cli detect <host>
```

### Server Management
```bash
# Install VSCode server
python vscode-ssh-cli install <host>

# Verify VSCode server
python vscode-ssh-cli verify <host>
```

### Configuration
```bash
# Setup workspace directories
python vscode-ssh-cli setup-workspace <host>

# Check symlink status
python vscode-ssh-cli check-symlinks <host>
```

### SSH Keys
```bash
# Copy SSH key to host
python vscode-ssh-cli copy-key-to-host <host> [key]

# Copy keys to WSL
python vscode-ssh-cli copy-keys-to-wsl

# Sync SSH config to WSL
python vscode-ssh-cli sync-config-to-wsl
```

### Information
```bash
# List configured hosts
python vscode-ssh-cli list-hosts

# List available SSH keys
python vscode-ssh-cli list-keys

# Show help
python vscode-ssh-cli --help

# Show version
python vscode-ssh-cli --version
```

---

## Command Comparison Matrix

| Command | Scope | Checks Performed | Use Case |
|---------|-------|-----------------|----------|
| `check-all` | All hosts (default) | All 4 checks | **Full system health check** |
| `check-all <host>` | Single host | All 4 checks | **Single host diagnostics** |
| `verify-all` | All hosts | Server verification only | Quick server check |
| `update-settings all` | All hosts | Settings update | Batch configuration |
| `test <host>` | Single host | Connection only | Quick connectivity test |
| `detect <host>` | Single host | Platform detection only | Host info gathering |
| `verify <host>` | Single host | Server verification only | Check single host server |
| `check-symlinks <host>` | Single host | Symlink check only | Workspace validation |

---

## Workflow Examples

### Daily Operations

**Morning Check** - Verify all systems healthy:
```bash
python vscode-ssh-cli check-all
```

**Quick Status** - Just see what's running:
```bash
python vscode-ssh-cli verify-all
```

**Check Settings** - View current configuration:
```bash
python vscode-ssh-cli update-settings show
```

### New Host Setup

**1. Add host to ~/.ssh/config**

**2. Test connectivity**:
```bash
python vscode-ssh-cli test newhost
```

**3. Detect platform**:
```bash
python vscode-ssh-cli detect newhost
```

**4. Setup workspace**:
```bash
python vscode-ssh-cli setup-workspace newhost
```

**5. Install VSCode server**:
```bash
python vscode-ssh-cli install newhost
```

**6. Update VSCode settings**:
```bash
python vscode-ssh-cli update-settings all
```

**7. Run comprehensive check**:
```bash
python vscode-ssh-cli check-all newhost
```

### Troubleshooting

**Host not connecting**:
```bash
python vscode-ssh-cli test SC8
python vscode-ssh-cli detect SC8
```

**VSCode server issues**:
```bash
python vscode-ssh-cli check-all SC8
```

**Workspace problems**:
```bash
python vscode-ssh-cli check-symlinks SC8
python vscode-ssh-cli setup-workspace SC8
```

**Settings not working**:
```bash
python vscode-ssh-cli update-settings show
python vscode-ssh-cli update-settings all
```

### Infrastructure Changes

**Added/Removed hosts in SSH config**:
```bash
# Update settings for all current hosts
python vscode-ssh-cli update-settings all

# Verify all hosts work
python vscode-ssh-cli check-all
```

**After server maintenance**:
```bash
# Check all systems back online
python vscode-ssh-cli check-all

# Verify settings still correct
python vscode-ssh-cli update-settings show
```

---

## Output Legend

### Status Indicators
- ✓ **Green checkmark** - Success
- ✗ **Red X** - Error/Failure
- ⚠ **Yellow warning** - Warning/Incomplete
- ℹ **Cyan info** - Information

### Progress Indicators
- `[1/3]` - Host number (1 of 3 hosts)
- `[2/4]` - Check number (2 of 4 checks)

### Symlink Status
- `[SYMLINK]` - Path is a symbolic link (shows target)
- `[DIRECTORY]` - Path is a regular directory
- `[NOT FOUND]` - Path does not exist

---

## Tips & Best Practices

### 1. Use `check-all` as Primary Tool
- Comprehensive diagnostics in one command
- Better than running individual checks manually
- Clear summary statistics

### 2. Regular Health Checks
```bash
# Weekly verification
python vscode-ssh-cli check-all

# Daily quick check
python vscode-ssh-cli verify-all
```

### 3. After Changes
Always run after infrastructure changes:
```bash
python vscode-ssh-cli check-all
python vscode-ssh-cli update-settings all
```

### 4. Automation Friendly
All commands have clear exit codes:
- `0` = Success
- `1` = Failure/Error
- `130` = Interrupted

Example in script:
```bash
if python vscode-ssh-cli check-all; then
    echo "All checks passed"
else
    echo "Some checks failed"
fi
```

### 5. Save Output for Records
```bash
# Save comprehensive check results
python vscode-ssh-cli check-all > health-check-$(date +%Y%m%d).txt

# Save settings snapshot
python vscode-ssh-cli update-settings show > settings-snapshot.txt
```

---

## Performance Notes

### Typical Execution Times
- `check-all` (all 3 hosts): ~45 seconds
- `check-all <host>` (single): ~15 seconds
- `verify-all`: ~10 seconds
- `update-settings all`: ~20 seconds
- Individual commands: 2-5 seconds

### Optimization
- Connection failures skip remaining checks (early exit)
- Base64 encoding minimizes SSH round-trips
- Efficient detection scripts

---

## Summary

**Most Used Commands** (80% of use cases):
1. `check-all` - Full health check
2. `update-settings all` - Configure all hosts
3. `update-settings show` - View settings
4. `check-all <host>` - Single host diagnostics

**Quick Reference** (from anywhere):
```bash
python vscode-ssh-cli --help
```

**Version Check**:
```bash
python vscode-ssh-cli --version
```

---

*Last Updated: 2025-11-02*
*Version: 3.0.0*

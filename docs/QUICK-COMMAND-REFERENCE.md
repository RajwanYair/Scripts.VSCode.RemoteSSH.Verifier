# Quick Command Reference - Consolidated CLI

## Basic Commands

| Task | Command |
|------|---------|
| Show version | `python vscode-ssh-cli --version` |
| Show help | `python vscode-ssh-cli --help` |
| Test connection | `python vscode-ssh-cli test <host>` |
| Detect platform | `python vscode-ssh-cli detect <host>` |
| Install server | `python vscode-ssh-cli install <host>` |
| Verify server | `python vscode-ssh-cli verify <host>` |
| Verify all | `python vscode-ssh-cli verify-all` |

## Host Management

| Task | Command |
|------|---------|
| List hosts | `python vscode-ssh-cli list-hosts` |
| Test host | `python vscode-ssh-cli test sc8` |
| Detect host | `python vscode-ssh-cli detect sc8` |

## Installation & Setup

| Task | Command |
|------|---------|
| Install VSCode server | `python vscode-ssh-cli install sc8` |
| Setup workspace | `python vscode-ssh-cli setup-workspace sc8` |
| Check symlinks | `python vscode-ssh-cli check-symlinks sc8` |
| Update settings | `python vscode-ssh-cli update-settings sc8` |

## SSH Key Management

| Task | Command |
|------|---------|
| List SSH keys | `python vscode-ssh-cli list-keys` |
| Copy key to host | `python vscode-ssh-cli copy-key-to-host sc8` |
| Copy specific key | `python vscode-ssh-cli copy-key-to-host sc8 ~/.ssh/id_ed25519.pub` |

## Windows/WSL Integration

| Task | Command |
|------|---------|
| Copy keys to WSL | `python vscode-ssh-cli copy-keys-to-wsl` |
| Sync config to WSL | `python vscode-ssh-cli sync-config-to-wsl` |

## Options

| Option | Description |
|--------|-------------|
| `--config <file>` | Use specific config file |
| `--no-color` | Disable colored output |
| `--help` | Show help for command |

## Complete Workflow Example

### First-Time Setup
```bash
# 1. List configured hosts
python vscode-ssh-cli list-hosts

# 2. Test connection
python vscode-ssh-cli test sc8

# 3. Detect platform
python vscode-ssh-cli detect sc8

# 4. Install VSCode server
python vscode-ssh-cli install sc8

# 5. Setup workspace
python vscode-ssh-cli setup-workspace sc8

# 6. Update VSCode settings
python vscode-ssh-cli update-settings sc8

# 7. Verify everything
python vscode-ssh-cli verify sc8
```

### Verify All Hosts
```bash
python vscode-ssh-cli verify-all
```

### SSH Key Setup
```bash
# Generate key (if needed)
ssh-keygen -t ed25519 -C "your@email.com"

# List available keys
python vscode-ssh-cli list-keys

# Copy key to host
python vscode-ssh-cli copy-key-to-host sc8
```

## Old vs New Command Syntax

| Old (Multi-Module) | New (Single-File) |
|--------------------|-------------------|
| `python vscode-ssh-manager --cli test sc8` | `python vscode-ssh-cli test sc8` |
| `python vscode-ssh-manager --cli install sc8` | `python vscode-ssh-cli install sc8` |
| `python vscode-ssh-manager --cli list-hosts` | `python vscode-ssh-cli list-hosts` |
| `python vscode-ssh-manager --cli verify-all` | `python vscode-ssh-cli verify-all` |

## Make It Executable (Linux/macOS)

```bash
chmod +x vscode-ssh-cli
./vscode-ssh-cli --help
./vscode-ssh-cli test sc8
```

## Configuration File

Create `config.yaml` in the same directory:

```yaml
workspace:
  default_base_path: /nfs/site/disks
  workspace_dir_pattern: "{user}_wa"

vscode:
  settings_path_windows: "%APPDATA%/Code/User/settings.json"
  settings_path_linux: "~/.config/Code/User/settings.json"

legacy_servers:
  glibc_2_22:
    commit_id: "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
    version: "1.85.1"
```

## Tips

- **No config needed**: Tool works with defaults if no `config.yaml` exists
- **Custom config**: Use `--config /path/to/config.yaml` for alternate config
- **No color**: Use `--no-color` for piping to files or non-TTY output
- **Help**: Add `--help` to any command for specific help

# Multi-Level "All" Options Feature

## Overview
Enhanced the VSCode SSH Manager CLI with comprehensive "all" options that work at multiple levels:
- **ALL hosts**: Run operations on all configured SSH hosts
- **ALL checks per host**: Run all verification checks on each host

## New Features

### 1. `check-all` Command (NEW)
Comprehensive command that runs all checks on all hosts (or a specific host) in a logical sequence.

**Usage:**
```bash
# Run all checks on ALL hosts
python vscode-ssh-cli check-all

# Run all checks on specific host
python vscode-ssh-cli check-all SC8
```

**Check Sequence** (per host):
1. **Test SSH Connection** - Verify SSH connectivity
2. **Detect Platform** - Get OS, GLIBC, architecture, kernel, disk space, existing servers
3. **Verify VSCode Server** - Find and list installed VSCode servers
4. **Check Symlinks** - Verify workspace symlink configurations

**Output:**
- Progress indicator: `[1/3]`, `[2/3]`, `[3/3]` for hosts
- Step indicator: `[1/4]`, `[2/4]`, `[3/4]`, `[4/4]` for checks
- Comprehensive summary at end with statistics
- Color-coded results (✓ success, ✗ error, ⚠ warning)

### 2. Enhanced `update-settings` Command
Already supports multiple modes:

```bash
# Update ALL hosts
python vscode-ssh-cli update-settings all

# Show current settings
python vscode-ssh-cli update-settings show

# Update specific host
python vscode-ssh-cli update-settings SC8
```

**Features:**
- Automatically detects legacy (GLIBC < 2.28) vs modern hosts
- Configures legacy server paths only where needed
- Removes stale configurations
- Generic and future-proof for host additions/removals

### 3. Existing `verify-all` Command
Verifies VSCode servers on all hosts (focused on server verification only).

```bash
python vscode-ssh-cli verify-all
```

## Benefits

### For System Administrators
1. **Single Command Verification**: `check-all` provides complete system health check
2. **Batch Operations**: Update all hosts with one command
3. **Automated Reporting**: Clear summary statistics for monitoring

### For Development Workflow
1. **Quick Status Check**: Run `check-all` after infrastructure changes
2. **Host Onboarding**: Verify new hosts are properly configured
3. **Troubleshooting**: Get comprehensive diagnostics per host

### Organization by Host Enablement
The `check-all` command processes hosts in order of:
1. **Connection Test** - Must pass before proceeding
2. **Platform Detection** - Gathers host capabilities
3. **Server Verification** - Confirms VSCode installation
4. **Configuration Check** - Validates workspace setup

This ordering ensures:
- Failed connections skip remaining checks (no unnecessary timeouts)
- Platform info gathered before verification
- Logical progression from connectivity → capability → configuration

## Example Output

### All Hosts Check
```
Running comprehensive checks on all 3 host(s)...

======================================================================
[1/3] SC8_PCORE
======================================================================
Connection: ryair@sccc15423705.sc.intel.com:22

[1/4] Testing SSH Connection...
✓ Connection successful

[2/4] Detecting Platform...
✓ Platform detected:
  OS: SLES 15-SP4
  GLIBC: 2.31
  Architecture: x86_64
  Kernel: 5.14.21-150400.24.158-default
  Home: /nfs/site/home/ryair
  Shell: /usr/intel/bin/tcsh
  Disk Available: 432G
  VSCode Servers: 2

[3/4] Verifying VSCode Server...
✓ Found 2 VSCode server(s)
  /nfs/site/home/ryair/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/node
  /nfs/site/home/ryair/.vscode-server/bin/7d842fb85a0275a4a8e4d7e040d2625abbf7f084/node

[4/4] Checking Symlinks...
[SYMLINK] /nfs/site/home/ryair/.vscode-server -> /nfs/site/disks/ryair_wa/.vscode-server
[NOT FOUND] /nfs/site/home/ryair/.vscode-server-insiders
[SYMLINK] /nfs/site/home/ryair/.cache -> /nfs/site/disks/ryair_wa/cache

======================================================================
[2/3] SC8
======================================================================
[... similar output ...]

======================================================================
[3/3] ZSC28
======================================================================
[... similar output ...]

======================================================================
COMPREHENSIVE CHECK SUMMARY
======================================================================
Total Hosts: 3
  Connection Tests Passed: 3/3
  Platform Detections: 3/3
  VSCode Servers Verified: 3/3
  Symlink Checks: 3/3

✓ All checks passed!
```

### Specific Host Check
```
Running comprehensive checks on SC8...

======================================================================
[1/1] SC8
======================================================================
Connection: ryair@sccf01011911.sc.intel.com:22

[1/4] Testing SSH Connection...
✓ Connection successful

[2/4] Detecting Platform...
✓ Platform detected:
  OS: SLES 12-SP5
  GLIBC: 2.22
  ...

[3/4] Verifying VSCode Server...
✓ Found 2 VSCode server(s)

[4/4] Checking Symlinks...
[SYMLINK] /nfs/site/home/ryair/.vscode-server -> /nfs/site/disks/ryair_wa/.vscode-server

======================================================================
COMPREHENSIVE CHECK SUMMARY
======================================================================
Total Hosts: 1
  Connection Tests Passed: 1/1
  Platform Detections: 1/1
  VSCode Servers Verified: 1/1
  Symlink Checks: 1/1

✓ All checks passed!
```

## Command Reference

### Multi-Level "All" Commands

| Command | Level 1 (All Hosts) | Level 2 (All Checks) | Description |
|---------|-------------------|-------------------|-------------|
| `check-all` | ✓ Default | ✓ Always | Comprehensive check: all hosts, all checks |
| `check-all <host>` | Single host | ✓ Always | Comprehensive check: one host, all checks |
| `update-settings all` | ✓ | Settings only | Update VSCode settings for all hosts |
| `verify-all` | ✓ | Server check only | Verify VSCode servers on all hosts |

### Individual Commands (Single Host, Single Check)

| Command | Description |
|---------|-------------|
| `test <host>` | Test SSH connection |
| `detect <host>` | Detect platform information |
| `verify <host>` | Verify VSCode server |
| `check-symlinks <host>` | Check symlink status |
| `update-settings <host>` | Update VSCode settings for specific host |
| `update-settings show` | Show current VSCode settings |

## Implementation Details

### Check Ordering Logic
1. **Connection First**: Must succeed before proceeding
   - Avoids unnecessary timeouts on unreachable hosts
   - Early exit on connection failure

2. **Platform Detection Second**: Required for later checks
   - Determines GLIBC version (legacy vs modern)
   - Provides host capabilities

3. **Server Verification Third**: Confirms installation
   - Lists installed VSCode servers
   - Validates server binaries

4. **Symlink Check Last**: Configuration validation
   - Verifies workspace setup
   - Checks cache directories

### Error Handling
- Connection failures skip remaining checks for that host
- Individual check failures don't stop the sequence
- Summary shows exact pass/fail counts per check type
- Exit code: 0 if all checks pass, 1 if any fail

### Performance
- Checks run sequentially per host
- Hosts processed in SSH config order
- Typical run time: ~10-15 seconds per host (3 hosts = ~45 seconds)
- Parallel host checking could be added in future

## Testing Results

### Live Testing on 3 Hosts
- **SC8_PCORE**: SLES 15-SP4, GLIBC 2.31, 2 servers - ✓ All checks passed
- **SC8**: SLES 12-SP5, GLIBC 2.22, 2 servers - ✓ All checks passed
- **ZSC28**: SLES 15-SP4, GLIBC 2.31, 1 server - ✓ All checks passed

### Commands Tested
1. ✅ `check-all` - All 3 hosts, all checks
2. ✅ `check-all SC8` - Single host, all checks
3. ✅ `update-settings all` - All hosts, settings update
4. ✅ `update-settings show` - Display current config
5. ✅ Help text updated with new examples

## Future Enhancements

### Potential Additions
1. **Parallel Host Checking**: Process multiple hosts simultaneously
2. **JSON Output**: Machine-readable results for automation
3. **Detailed Reports**: Save check results to file
4. **Custom Check Sets**: Select which checks to run
5. **Incremental Checks**: Skip checks that recently passed

### Command Ideas
```bash
# Parallel execution (future)
python vscode-ssh-cli check-all --parallel

# JSON output (future)
python vscode-ssh-cli check-all --json > results.json

# Custom checks (future)
python vscode-ssh-cli check-all --checks=connection,platform

# Save report (future)
python vscode-ssh-cli check-all --report=report.txt
```

## Conclusion

The multi-level "all" options provide:
- ✅ Comprehensive verification in single command
- ✅ Both host-level and check-level "all" support
- ✅ Logical ordering by host enablement phases
- ✅ Clear progress indication and summary statistics
- ✅ Generic, future-proof design
- ✅ Production-ready and tested on live systems

The `check-all` command is now the recommended way to verify your VSCode Remote SSH infrastructure.

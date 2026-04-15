# SC8 Legacy VSCode Server Setup Guide

## Overview

This guide provides a complete solution for setting up VSCode Remote SSH connections to SC8 hosts with legacy GLIBC 2.22 compatibility. The solution involves manually installing a legacy VSCode server that is compatible with older systems and configuring Windows VSCode settings to prevent automatic downloads.

## Problem Summary

SC8 hosts have GLIBC 2.22, which is incompatible with current VSCode server versions. Additionally, the old `wget` command on SC8 doesn't support modern options used by VSCode's automatic download process, resulting in "InvalidCustomServerPath" errors.

## Solution Components

### 1. Legacy Server Installation

**Target Server Version**: VSCode 1.85.1 (commit: `0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2`)
- **Node.js Version**: v18.15.0
- **GLIBC Compatibility**: 2.22 and higher
- **Installation Path**: `/nfs/site/disks/<username>_wa/.vscode-server`

### 2. Key Configuration

- **NFS Directory**: `~/.vscode-server` → `/nfs/site/disks/<username>_wa/.vscode-server`
- **Automatic Downloads**: Disabled (`localServerDownload: "off"`)
- **Platform Detection**: Forced to `linux`
- **Extension Management**: Download locally, disable auto-updates

## Installation Steps

### Step 1: Download Legacy Server (Windows)

```powershell
# Set variables
$CommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
$DownloadUrl = "https://update.code.visualstudio.com/commit:$CommitId/server-linux-x64/stable"
$tempFile = "$env:TEMP\vscode-server-legacy.tar.gz"

# Download
Invoke-WebRequest -Uri $DownloadUrl -OutFile $tempFile -UseBasicParsing
```

### Step 2: Transfer to SC8

```powershell
# Create target directory
ssh SC8 "mkdir -p '/nfs/site/disks/ryair_wa/.vscode-server/bin/$CommitId'"

# Transfer file
scp $tempFile SC8:/tmp/vscode-server-legacy.tar.gz
```

### Step 3: Extract on SC8

```bash
# Extract server
cd /nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2
tar -xzf /tmp/vscode-server-legacy.tar.gz --strip-components=1

# Set executable permissions
chmod +x node bin/code-server bin/remote-cli/code

# Clean up
rm /tmp/vscode-server-legacy.tar.gz
```

### Step 4: Configure VSCode Settings

Create or update `%APPDATA%\Code\User\settings.json`:

```json
{
  "remote.SSH.serverInstallPath": {
    "SC8": "/nfs/site/disks/ryair_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
  },
  "remote.SSH.localServerDownload": "off",
  "remote.SSH.remotePlatform": {
    "SC8": "linux"
  },
  "remote.SSH.downloadExtensionsLocally": true,
  "extensions.autoUpdate": false,
  "extensions.autoCheckUpdates": false,
  "remote.SSH.connectTimeout": 60,
  "remote.SSH.lockfilesInTmp": true
}
```

## Verification Steps

### 1. Test Server Binaries

```bash
# Test Node.js
ssh SC8 "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/node --version"
# Expected: v18.15.0

# Test code-server
ssh SC8 "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/bin/code-server --version"
# Expected: 1.85.1
```

### 2. Test GLIBC Compatibility

```bash
# Check for missing libraries
ssh SC8 "ldd ~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/node | grep 'not found' | wc -l"
# Expected: 0
```

### 3. Verify NFS Mount

```bash
# Check symlink
ssh SC8 "ls -la ~/.vscode-server"
# Expected: Link to /nfs/site/disks/ryair_wa/.vscode-server

# Check disk space
ssh SC8 "df -h ~/.vscode-server"
# Expected: NFS mount with adequate space
```

## Troubleshooting

### Common Issues

1. **Permission Errors**: Ensure all binaries have execute permissions
2. **GLIBC Errors**: Verify the legacy server version is compatible
3. **Path Issues**: Check that the NFS symlink is correctly configured
4. **Settings Not Applied**: Restart VSCode completely after settings changes

### Debug Commands

```bash
# Check server installation
ssh SC8 "find ~/.vscode-server/bin -name 'node' -type f"

# Test basic functionality
ssh SC8 "~/.vscode-server/bin/*/node -e 'console.log(\"Node.js working\")'"

# Check VSCode logs
# Open VSCode → Help → Toggle Developer Tools → Console
```

## Security Considerations

- **Automatic Updates Disabled**: Monitor for security updates manually
- **Extension Management**: Only install trusted extensions
- **NFS Permissions**: Ensure proper file permissions on NFS mount
- **Legacy Software**: Consider upgrade path for future compatibility

## Maintenance

### Regular Tasks

1. **Monitor VSCode Updates**: Check compatibility with legacy server
2. **Extension Updates**: Manually update extensions as needed
3. **Disk Space**: Monitor NFS directory usage
4. **Security Patches**: Apply system-level updates to SC8 when possible

### Upgrade Considerations

- **GLIBC Updates**: If SC8 is upgraded, newer VSCode servers may be compatible
- **Node.js Compatibility**: Monitor Node.js version requirements
- **Extension Compatibility**: Some extensions may require newer VSCode versions

## Alternative Solutions

### If This Approach Fails

1. **Container-based Development**: Use Docker containers on SC8
2. **Local Development**: Use SSH for file transfer only
3. **Hybrid Approach**: Use VSCode locally with remote file mounting
4. **System Upgrade**: Work with IT to upgrade SC8 GLIBC version

## Automated Scripts

The following PowerShell scripts are available for automation:

- `configure-sc8-legacy-final.ps1`: Complete settings configuration
- `verify-sc8-complete.ps1`: Comprehensive verification tests
- `update-sc8-settings-final.ps1`: Settings-only update

## Support and Documentation

### Related Files

- **Configuration Scripts**: Located in project `archive/` directory
- **Test Scripts**: Available for verification and troubleshooting
- **Backup Settings**: Automatic backups created during configuration

### Contact Information

For additional support or questions about this setup:
- Review VSCode Remote SSH documentation
- Check project issue tracker
- Consult with system administrators for SC8-specific questions

---

**Last Updated**: October 30, 2025  
**VSCode Version Tested**: 1.85.1  
**SC8 GLIBC Version**: 2.22  
**Status**: Production Ready
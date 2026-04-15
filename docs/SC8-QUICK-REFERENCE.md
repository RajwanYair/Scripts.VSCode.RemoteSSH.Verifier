# SC8 VSCode Remote SSH Configuration - Quick Reference

## Problem
SC8 hosts fail with "InvalidCustomServerPath" error due to GLIBC 2.22 incompatibility and wget issues.

## Solution Summary
1. **Manual Legacy Server Installation**: VSCode 1.85.1 with Node.js v18.15.0
2. **NFS Directory Usage**: `/nfs/site/disks/<username>_wa/.vscode-server`
3. **Disabled Auto-Downloads**: Prevent VSCode from downloading incompatible servers
4. **GLIBC 2.22 Compatibility**: Verified working configuration

## Quick Setup Commands

### Windows (Download & Transfer)
```powershell
$CommitId = "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
$DownloadUrl = "https://update.code.visualstudio.com/commit:$CommitId/server-linux-x64/stable"
$tempFile = "$env:TEMP\vscode-server-legacy.tar.gz"
Invoke-WebRequest -Uri $DownloadUrl -OutFile $tempFile -UseBasicParsing
ssh SC8 "mkdir -p '/nfs/site/disks/<username>_wa/.vscode-server/bin/$CommitId'"
scp $tempFile SC8:/tmp/vscode-server-legacy.tar.gz
```

### SC8 (Install & Configure)
```bash
cd /nfs/site/disks/<username>_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2
tar -xzf /tmp/vscode-server-legacy.tar.gz --strip-components=1
chmod +x node bin/code-server bin/remote-cli/code
rm /tmp/vscode-server-legacy.tar.gz
```

### VSCode Settings (Windows)
Add to `%APPDATA%\Code\User\settings.json`:
```json
{
  "remote.SSH.serverInstallPath": {
    "SC8": "/nfs/site/disks/<username>_wa/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
  },
  "remote.SSH.localServerDownload": "off",
  "remote.SSH.remotePlatform": {
    "SC8": "linux"
  },
  "extensions.autoUpdate": false
}
```

## Verification
```bash
ssh SC8 "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/node --version"
# Expected: v18.15.0
```

## Final Steps
1. Restart VSCode completely
2. Connect to SC8 via Remote SSH
3. Connection should work without download errors

---
**Status**: ✅ Production Ready  
**Compatible**: VSCode 1.85.1, Node.js v18.15.0, GLIBC 2.22+
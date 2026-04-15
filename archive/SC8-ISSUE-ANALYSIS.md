# SC8 "InvalidCustomServerPath" Issue - Root Cause and Fix

## Issue Description
SC8 was failing with the error:
```
Error: 
Provided: "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
Reason: InvalidCustomServerPath
```

## Root Cause Analysis

### The Problem
The VSCode SSH Remote extension was receiving just the **commit ID** (`0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2`) instead of the **full path** to the server directory.

### Why This Happened
In our Python implementation (`src/utils/settings_updater.py`), we were incorrectly setting:
```python
# INCORRECT - Just the commit ID
settings['remote.SSH.serverInstallPath'][hostname] = server_info['commit_id']
```

But VSCode expects the **full path** to the server directory:
```python
# CORRECT - Full path to server directory  
settings['remote.SSH.serverInstallPath'][hostname] = f"~/.vscode-server/bin/{server_info['commit_id']}"
```

### Evidence from Archive Scripts
Looking at the archive PowerShell scripts, they correctly use the full path:
```powershell
# From archive/vscode-ssh-full-diagnostic-fix.ps1
$legacyPath = "~/.vscode-server/bin/$legacyCommitId"
$settings.'remote.SSH.serverInstallPath' | Add-Member -NotePropertyName $hostName -NotePropertyValue $legacyPath -Force
```

## The Fix

### 1. Fixed the Python Code
Updated `src/utils/settings_updater.py` line 143:
```python
# Before
settings['remote.SSH.serverInstallPath'][hostname] = server_info['commit_id']

# After  
settings['remote.SSH.serverInstallPath'][hostname] = f"~/.vscode-server/bin/{server_info['commit_id']}"
```

### 2. Fixed Current Settings
Created and ran `fix-sc8-settings.ps1` to update the current VSCode settings:
```json
{
  "remote.SSH.serverInstallPath": {
    "SC8": "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
  }
}
```

## Verification
Current settings now show:
- **Before**: `"SC8": "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"` ❌
- **After**: `"SC8": "~/.vscode-server/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"` ✅

## Why Other Hosts Worked
- **ZSC28** and **SC8_PCORE**: Use current VSCode versions and don't have custom `serverInstallPath` entries
- **SC8**: Required the legacy server path, which was incorrectly formatted

## Resolution Steps
1. ✅ Fixed the Python code for future runs
2. ✅ Fixed current VSCode settings manually
3. 🔄 Next: Kill VS Code Server on SC8 and reconnect

The "InvalidCustomServerPath" error should now be resolved for SC8.
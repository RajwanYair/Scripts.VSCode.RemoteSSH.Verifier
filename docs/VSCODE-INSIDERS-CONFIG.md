# VSCode Insiders - SSH Remote Configuration

## Configuration Summary

### Configured Hosts

| Host | OS | GLIBC | Server Type |
|------|----|---------| |
| **SC8_PCORE** | SLES 15 SP4 | 2.31 | Current (VSCode-managed) |
| **SC8** | SLES 12 SP5 | 2.22 | Legacy v1.85.x (0ee08df0) |
| **ZSC28** | SLES 15 SP4 | 2.31 | Current (VSCode-managed) |
| **WSL** | Ubuntu-Preview | 2.x | Requires SSH setup |

## Settings Location

**VSCode Insiders:** `C:\Users\ryair\AppData\Roaming\Code - Insiders\User\settings.json`

## Applied Configuration

### Platform Settings
```json
"remote.SSH.remotePlatform": {
  "SC8_PCORE": "linux",
  "SC8": "linux",
  "ZSC28": "linux"
}
```

### SC8 Legacy Server (GLIBC 2.22 Compatibility)
```json
"remote.SSH.serverInstallPath": {
  "SC8": "~/.vscode-server-insiders/bin/0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
},
"remote.SSH.serverDownloadUrlTemplate": {
  "SC8": "https://update.code.visualstudio.com/commit:0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2/server-linux-x64/insider"
}
```

### Compatibility Fixes
```json
"remote.SSH.useExecServer": false,
"remote.SSH.useCurlAndWgetConfigurationFiles": false,
"remote.SSH.showLoginTerminal": true,
"remote.SSH.connectTimeout": 30
```

## Issues Fixed

### 1. GLIBC 2.22 Compatibility (SC8)
- **Problem:** Modern VSCode requires GLIBC >= 2.28
- **Solution:** Force legacy server v1.85.x (commit 0ee08df0)
- **Implementation:** `serverInstallPath` + `serverDownloadUrlTemplate`

### 2. wget 1.14 Compatibility (SC8)
- **Problem:** Old wget doesn't support `--no-config` flag
- **Solution:** Disable wget/curl config files
- **Setting:** `useCurlAndWgetConfigurationFiles: false`

### 3. Exec Server Errors
- **Problem:** Exec server crashes on legacy systems
- **Solution:** Disable exec server
- **Setting:** `useExecServer: false`

## Testing Instructions

### 1. Close ALL VSCode Insiders Windows
Press `Ctrl+K`, then `F` to close all windows

### 2. Reopen VSCode Insiders

### 3. Test Each Host
1. Press `F1`
2. Select **"Remote-SSH: Connect to Host..."**
3. Choose host: `SC8_PCORE`, `SC8`, or `ZSC28`

### Expected Results
- ✅ **SC8_PCORE:** Connects with current insider server
- ✅ **SC8:** Downloads legacy server, connects successfully (no GLIBC error)
- ✅ **ZSC28:** Connects with current insider server

## WSL Setup (Manual)

### Install SSH Server in WSL
```bash
sudo apt update
sudo apt install openssh-server -y
sudo service ssh start
sudo service ssh status
```

### Add to SSH Config (~/.ssh/config)
```
Host wsl
  HostName localhost
  User <your-wsl-username>
  Port 22
```

### Update VSCode Settings for WSL
Run from PowerShell:
```powershell
python vscode-ssh-manager --cli update-settings wsl
```

## Maintenance

### Update Settings for New Host
```powershell
C:\Users\ryair\AppData\Local\Python\bin\python.exe vscode-ssh-manager --cli update-settings HOSTNAME
```

### Check Current Settings
```powershell
Get-Content "C:\Users\ryair\AppData\Roaming\Code - Insiders\User\settings.json" -Raw | ConvertFrom-Json | Select-Object -Property remote.* | ConvertTo-Json
```

### Backup Settings
```powershell
Copy-Item "C:\Users\ryair\AppData\Roaming\Code - Insiders\User\settings.json" "settings.json.backup_$(Get-Date -Format 'yyyyMMdd_HHmmss')"
```

## Troubleshooting

### Connection Fails with GLIBC Error
1. Verify `serverInstallPath` is set correctly for the host
2. Verify `serverDownloadUrlTemplate` uses `/insider` (not `/stable`)
3. Clean old servers: `ssh HOSTNAME 'rm -rf ~/.vscode-server-insiders'`

### wget --no-config Error
1. Verify `useCurlAndWgetConfigurationFiles` is `false`
2. Check wget version on host: `ssh HOSTNAME 'wget --version'`
3. Ensure curl is available: `ssh HOSTNAME 'curl --version'`

### Exec Server Errors
1. Verify `useExecServer` is `false`
2. Restart VSCode Insiders
3. Reconnect to host

## Files Updated

- `src/utils/settings_updater.py` - Auto-applies wget/curl config fix
- `config/default.yaml` - Default config includes all compatibility settings
- VSCode Insiders `settings.json` - All hosts configured

## Legacy Server Details

- **Commit:** `0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2`
- **Version:** VSCode 1.85.x
- **GLIBC Required:** >= 2.17 (supports SC8 with GLIBC 2.22)
- **Download:** Forced via `serverDownloadUrlTemplate`
- **Path:** `~/.vscode-server-insiders/bin/0ee08df0...`

## Configuration Date

**Last Updated:** November 26, 2025

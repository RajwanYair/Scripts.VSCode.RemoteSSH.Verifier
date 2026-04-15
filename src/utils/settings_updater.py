#!/usr/bin/env python3
"""
VSCode Settings Updater - Update VSCode settings.json with host configurations
"""

import json
import os
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime

# Add project root to path for imports
project_root = Path(__file__).parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from src.utils.output import Console

console = Console()


class VSCodeSettingsUpdater:
    """
    Updates VSCode settings.json with SSH remote configurations.

    Features:
    - Automatic backup creation
    - Platform-specific configuration
    - Legacy server path configuration
    - Settings merging
    """

    def __init__(
        self,
        config: Optional[Dict[str, Any]] = None,
        settings_path: Optional[Path] = None,
    ):
        """
        Initialize settings updater.

        Args:
            config: Configuration dictionary (optional)
            settings_path: Path to settings.json file (optional, overrides config)
        """
        self.config = config or {}

        # Use provided settings_path or determine from config
        if settings_path:
            self.settings_path = Path(settings_path)
        else:
            # Determine settings.json path from config or platform default
            path_from_config = self.config.get("vscode", {}).get("settings_path", "")

            if not path_from_config or "${" in path_from_config:
                # Use default path based on platform
                if os.name == "nt":  # Windows
                    appdata = os.getenv("APPDATA", "")
                    path_from_config = os.path.join(
                        appdata, "Code", "User", "settings.json"
                    )
                else:  # Linux/Mac
                    home = str(Path.home())
                    path_from_config = os.path.join(
                        home, ".config", "Code", "User", "settings.json"
                    )

            self.settings_path = Path(path_from_config)

    def load_settings(self) -> Dict[str, Any]:
        """
        Load existing VSCode settings.

        Returns:
            Settings dictionary
        """
        if not self.settings_path.exists():
            console.print(
                f"[yellow]Settings file not found, will create: {self.settings_path}[/yellow]"
            )
            # Ensure directory exists
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            return {}

        try:
            with open(self.settings_path, "r", encoding="utf-8") as f:
                settings = json.load(f)
            # Handle null/None in JSON file
            if settings is None:
                console.print(
                    "[yellow]Settings file contains null, " "starting fresh[/yellow]"
                )
                return {}
            return settings
        except json.JSONDecodeError:
            console.print(
                "[yellow]Invalid JSON in settings file, starting fresh[/yellow]"
            )
            return {}
        except Exception as e:
            console.print(f"[red]Error loading settings: {e}[/red]")
            return {}

    def backup_settings(self) -> Optional[Path]:
        """
        Create backup of existing settings.

        Returns:
            Path to backup file or None
        """
        if not self.settings_path.exists():
            return None

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = self.settings_path.parent / f"settings.json.backup_{timestamp}"

        try:
            import shutil

            shutil.copy2(self.settings_path, backup_path)
            console.print(f"[green]Settings backup created: {backup_path.name}[/green]")
            return backup_path
        except Exception as e:
            console.print(f"[yellow]Warning: Could not create backup: {e}[/yellow]")
            return None

    def update_host_settings(self, host_results: Dict[str, Any]) -> bool:
        """
        Update VSCode settings with host configurations.

        Args:
            host_results: Dictionary mapping hostname to result data or HostInfo dict

        Returns:
            True if successful
        """
        console.print(f"[cyan]Updating VSCode settings: {self.settings_path}[/cyan]")

        # Load existing settings
        settings = self.load_settings()

        # Backup existing settings
        self.backup_settings()

        # Initialize SSH settings if not present
        if "remote.SSH.remotePlatform" not in settings:
            settings["remote.SSH.remotePlatform"] = {}

        if "remote.SSH.serverInstallPath" not in settings:
            settings["remote.SSH.serverInstallPath"] = {}

        if "remote.SSH.serverDownloadUrlTemplate" not in settings:
            settings["remote.SSH.serverDownloadUrlTemplate"] = {}

        # Set recommended SSH settings from config
        remote_ssh_settings = self.config.get("vscode", {}).get(
            "remote_ssh_settings", {}
        )
        settings["remote.SSH.useExecServer"] = remote_ssh_settings.get(
            "useExecServer", False
        )
        settings["remote.SSH.showLoginTerminal"] = remote_ssh_settings.get(
            "showLoginTerminal", True
        )
        settings["remote.SSH.useLocalServer"] = remote_ssh_settings.get(
            "useLocalServer", False
        )
        settings["remote.SSH.connectTimeout"] = remote_ssh_settings.get(
            "connectTimeout", 30
        )
        # Disable wget/curl config files for compatibility with old systems
        # (prevents --no-config flag which old wget doesn't support)
        settings["remote.SSH.useCurlAndWgetConfigurationFiles"] = (
            remote_ssh_settings.get("useCurlAndWgetConfigurationFiles", False)
        )

        # Configure each host
        updated_count = 0

        for hostname, result in host_results.items():
            # Handle both HostInfo dict and server result dict
            if isinstance(result, dict):
                # Get OS info - handle both dict formats
                os_info = result.get("os", "") or ""
                os_info = os_info.lower()

                # Determine platform
                if "windows" in os_info:
                    platform = "windows"
                elif "darwin" in os_info or "macos" in os_info:
                    platform = "macOS"
                else:
                    # Default to Linux for SUSE, Ubuntu, etc.
                    platform = "linux"

                # Set remote platform
                settings["remote.SSH.remotePlatform"][hostname] = platform
                console.print(
                    f"  [green]Set platform for {hostname}: {platform}[/green]"
                )

                # Check if legacy server is needed based on GLIBC
                glibc_version = result.get("glibc", "")
                requires_legacy = False

                if glibc_version and platform == "linux":
                    # Get minimum GLIBC from config
                    min_glibc = (
                        self.config.get("vscode", {})
                        .get("glibc", {})
                        .get("min_version_for_current", "2.28")
                    )
                    requires_legacy = not self._compare_glibc(glibc_version, min_glibc)

                # Handle server info if present or determine from GLIBC
                if result.get("server_info"):
                    server_info = result["server_info"]
                    requires_legacy = server_info.get("requires_legacy", False)

                # Set server install path for legacy hosts
                if requires_legacy:
                    # Get legacy commit from config or server_info
                    if result.get("server_info"):
                        commit_id = result["server_info"].get("commit_id")
                    else:
                        commit_id = (
                            self.config.get("vscode", {})
                            .get("versions", {})
                            .get("legacy_commit")
                        )

                    if commit_id:
                        # Set the install path
                        settings["remote.SSH.serverInstallPath"][
                            hostname
                        ] = f"~/.vscode-server/bin/{commit_id}"

                        # Force VSCode to download the specific commit
                        # by setting the download URL template
                        if "remote.SSH.serverDownloadUrlTemplate" not in settings:
                            settings["remote.SSH.serverDownloadUrlTemplate"] = {}
                        settings["remote.SSH.serverDownloadUrlTemplate"][
                            hostname
                        ] = f"https://update.code.visualstudio.com/commit:{commit_id}/server-linux-x64/stable"

                        console.print(
                            f"  [yellow]Configured legacy server (GLIBC {glibc_version}): "
                            f"{commit_id[:8]}...[/yellow]"
                        )
                else:
                    # Remove custom path for current hosts
                    # (let VSCode manage)
                    server_paths = settings.get("remote.SSH.serverInstallPath")
                    if server_paths and hostname in server_paths:
                        del settings["remote.SSH.serverInstallPath"][hostname]

                    # Remove custom download URL if set
                    download_urls = settings.get("remote.SSH.serverDownloadUrlTemplate")
                    if download_urls and hostname in download_urls:
                        del settings["remote.SSH.serverDownloadUrlTemplate"][hostname]

                    if glibc_version:
                        console.print(
                            f"  [green]Using current server "
                            f"(GLIBC {glibc_version})[/green]"
                        )

            updated_count += 1

        # Save settings
        try:
            with open(self.settings_path, "w", encoding="utf-8") as f:
                json.dump(settings, f, indent=2)

            console.print(
                f"[green]VSCode settings updated successfully "
                f"({updated_count} hosts)[/green]"
            )
            return True

        except Exception as e:
            console.print(f"[red]Failed to save settings: {e}[/red]")
            msg = "[yellow]You may need to manually update "
            msg += "settings.json[/yellow]"
            console.print(msg)
            return False

    def _compare_glibc(self, glibc_version: str, min_version: str) -> bool:
        """
        Compare GLIBC versions.

        Args:
            glibc_version: Detected GLIBC version
            min_version: Minimum required version

        Returns:
            True if glibc_version >= min_version
        """
        if not glibc_version or glibc_version == "unknown":
            return False

        try:
            # Parse version numbers
            current = [int(x) for x in glibc_version.split(".")]
            minimum = [int(x) for x in min_version.split(".")]

            # Pad to same length
            while len(current) < len(minimum):
                current.append(0)
            while len(minimum) < len(current):
                minimum.append(0)

            return current >= minimum

        except ValueError:
            return False

    def update_single_host(
        self,
        hostname: str,
        os_info: str = "linux",
        glibc_version: str = None,
        legacy_commit: str = None,
    ) -> bool:
        """
        Update settings for a single host.

        Args:
            hostname: SSH hostname
            os_info: OS information (e.g., 'SUSE', 'Ubuntu')
            glibc_version: GLIBC version if applicable
            legacy_commit: Commit ID if using legacy server

        Returns:
            True if successful
        """
        host_data = {"os": os_info, "glibc": glibc_version or "2.31"}

        if legacy_commit:
            host_data["server_info"] = {
                "requires_legacy": True,
                "commit_id": legacy_commit,
            }

        return self.update_host_settings({hostname: host_data})

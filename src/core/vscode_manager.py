#!/usr/bin/env python3
"""
VSCode Server Manager - Install and manage VSCode servers on remote hosts

Handles server installation, version selection, and functionality testing.
"""

from typing import Dict, Any, Optional
from src.utils.output import Console, SimpleProgress

from .ssh_manager import SSHManager
from .platform_detector import PlatformDetector, HostInfo

console = Console()


class ServerInfo:
    """VSCode server information"""

    def __init__(self, commit_id: str, requires_legacy: bool, reason: str):
        self.commit_id = commit_id
        self.requires_legacy = requires_legacy
        self.reason = reason

    def __repr__(self):
        return (
            f"ServerInfo(commit={self.commit_id[:8]}..., legacy={self.requires_legacy})"
        )


class VSCodeServerManager:
    """
    Manages VSCode server installation and configuration.

    Features:
    - Automatic version selection based on GLIBC
    - Server installation and verification
    - Functionality testing
    - Lock file cleanup
    """

    def __init__(
        self,
        ssh_manager: SSHManager,
        detector: PlatformDetector,
        config: Dict[str, Any],
    ):
        """
        Initialize VSCode server manager.

        Args:
            ssh_manager: SSH manager instance
            detector: Platform detector instance
            config: Configuration dictionary
        """
        self.ssh = ssh_manager
        self.detector = detector
        self.config = config

        # Get configuration
        vscode_config = config.get("vscode", {})

        # Try to get legacy commit from legacy_servers section first (preferred)
        legacy_servers = config.get("legacy_servers", {})
        glibc_2_22 = legacy_servers.get("glibc_2_22", {})
        legacy_commit_from_section = glibc_2_22.get("commit_id")

        if legacy_commit_from_section:
            self.legacy_commit = legacy_commit_from_section
        else:
            # Fallback to vscode.versions or default
            self.legacy_commit = vscode_config.get("versions", {}).get(
                "legacy_commit", "0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2"
            )
        self.min_glibc = vscode_config.get("glibc", {}).get(
            "min_version_for_current", "2.28"
        )
        self.startup_timeout = vscode_config.get("startup", {}).get("timeout", 30)

    def determine_server_version(self, host_info: HostInfo) -> ServerInfo:
        """
        Determine which VSCode server version to use.

        Args:
            host_info: Host information

        Returns:
            ServerInfo with version details
        """
        glibc = host_info.glibc

        # Check if GLIBC is unknown or too old
        if not glibc or glibc == "unknown":
            return ServerInfo(
                commit_id=self.legacy_commit,
                requires_legacy=True,
                reason="GLIBC version unknown - using legacy server",
            )

        # Compare GLIBC version
        if not self.detector.compare_glibc(glibc, self.min_glibc):
            return ServerInfo(
                commit_id=self.legacy_commit,
                requires_legacy=True,
                reason=f"GLIBC {glibc} < {self.min_glibc} - requires legacy server",
            )

        # GLIBC is recent enough - use installed server or legacy as bootstrap
        if host_info.installed_servers:
            latest = host_info.installed_servers[0]
            return ServerInfo(
                commit_id=latest,
                requires_legacy=False,
                reason=f"GLIBC {glibc} >= {self.min_glibc} - using installed server",
            )
        else:
            return ServerInfo(
                commit_id=self.legacy_commit,
                requires_legacy=False,
                reason=f"GLIBC {glibc} >= {self.min_glibc} - installing bootstrap server",
            )

    def is_server_installed(self, hostname: str, commit_id: str) -> bool:
        """
        Check if VSCode server is installed and functional.

        Args:
            hostname: SSH hostname
            commit_id: Server commit ID

        Returns:
            True if server is properly installed
        """
        check_script = f"""
if [ -f "$HOME/.vscode-server/bin/{commit_id}/node" ]; then
    echo 'INSTALLED'
    if "$HOME/.vscode-server/bin/{commit_id}/node" --version 2>/dev/null | grep -q 'v'; then
        echo 'EXECUTABLE'
    else
        echo 'NOT_EXECUTABLE'
    fi
else
    echo 'NOT_INSTALLED'
fi
"""

        result = self.ssh.execute_command(hostname, check_script, timeout=15)

        if not result.success:
            return False

        return "INSTALLED" in result.output and "EXECUTABLE" in result.output

    def test_server_functionality(
        self, hostname: str, commit_id: str
    ) -> Dict[str, Any]:
        """
        Comprehensive test of VSCode server functionality.

        Args:
            hostname: SSH hostname
            commit_id: Server commit ID

        Returns:
            Dictionary with test results
        """
        console.print("Testing server functionality...")

        test_script = f"""
set -e
cd "$HOME/.vscode-server/bin/{commit_id}" 2>/dev/null || exit 1

# Locate node executable
if [ -x node ]; then
    NODE_PATH='./node'
elif [ -x */node ]; then
    NODE_PATH=`find . -maxdepth 2 -name node -type f -perm -u+x 2>/dev/null | head -1`
    if [ -z "$NODE_PATH" ]; then
        echo 'ERROR:Node executable not found'
        exit 1
    fi
else
    echo 'ERROR:Node executable not found'
    exit 1
fi

# Test node works
NODE_VER=`"$NODE_PATH" --version 2>&1`
if [ $? -eq 0 ]; then
    echo "NODE_OK:$NODE_VER"
else
    echo "ERROR:Node test failed"
    exit 1
fi

# Check server script exists
if [ -f out/server-main.js ] || [ -f */out/server-main.js ]; then
    echo 'SERVER_SCRIPT_OK'
else
    echo 'ERROR:Server script missing'
    exit 1
fi

# Quick module test
TEST_JS='try {{ var path = require("path"); console.log("MODULE_OK"); }} catch(e) {{ console.log("MODULE_ERROR:" + e.message); process.exit(1); }}'
"$NODE_PATH" -e "$TEST_JS" 2>&1

echo 'SERVER_READY'
exit 0
"""

        result = self.ssh.execute_command(
            hostname, test_script, timeout=self.startup_timeout
        )

        test_result = {
            "success": False,
            "node_works": False,
            "server_script_exists": False,
            "module_works": False,
            "error": "",
        }

        if not result.success:
            test_result["error"] = result.error
            return test_result

        for line in result.output.split("\n"):
            if line.startswith("NODE_OK:"):
                test_result["node_works"] = True
                node_ver = line.split(":", 1)[1]
                console.print(f"  Node version: [green]{node_ver}[/green]")
            elif line == "SERVER_SCRIPT_OK":
                test_result["server_script_exists"] = True
            elif line == "MODULE_OK":
                test_result["module_works"] = True
            elif line == "SERVER_READY":
                test_result["success"] = True
            elif line.startswith("ERROR:"):
                test_result["error"] = line.split(":", 1)[1]

        return test_result

    def install_server(self, hostname: str, commit_id: str) -> bool:
        """
        Download and install VSCode server.

        Args:
            hostname: SSH hostname
            commit_id: Server commit ID to install

        Returns:
            True if installation successful
        """
        console.print(f"Installing VSCode server {commit_id[:8]}...")

        install_script = f"""
set -e

# Ensure directory structure
mkdir -p "$HOME/.vscode-server/bin" || exit 1
cd "$HOME/.vscode-server/bin" || exit 1

# Remove broken installation if exists
if [ -d '{commit_id}' ] && [ ! -f '{commit_id}/node' ]; then
    echo 'Removing broken installation...'
    rm -rf '{commit_id}'
fi

# Skip if already properly installed
if [ -f '{commit_id}/node' ] && {commit_id}/node --version >/dev/null 2>&1; then
    echo 'ALREADY_INSTALLED'
    exit 0
fi

# Create directory
mkdir -p '{commit_id}'
cd '{commit_id}' || exit 1

echo 'Downloading VSCode server...'
DOWNLOAD_URL='https://update.code.visualstudio.com/commit:{commit_id}/server-linux-x64/stable'

# Try curl first, then wget
if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$DOWNLOAD_URL" -o vscode-server.tar.gz || exit 1
elif command -v wget >/dev/null 2>&1; then
    wget -q "$DOWNLOAD_URL" -O vscode-server.tar.gz || exit 1
else
    echo 'ERROR:Neither curl nor wget available'
    exit 1
fi

echo 'Extracting server...'
tar -xzf vscode-server.tar.gz --strip-components=1 || exit 1
rm -f vscode-server.tar.gz

# Set permissions
chmod -R u+rwX . 2>/dev/null || true
chmod +x node 2>/dev/null || true
find . -maxdepth 2 -name node -type f -exec chmod +x {{}} \\; 2>/dev/null || true
chmod +x bin/* 2>/dev/null || true

# Verify installation
if [ -x node ]; then
    if ./node --version >/dev/null 2>&1; then
        echo 'INSTALL_SUCCESS'
        exit 0
    fi
fi

echo 'ERROR:Node verification failed'
exit 1
"""

        progress = SimpleProgress(total=1, description="Downloading and installing: ")
        result = self.ssh.execute_command(hostname, install_script, timeout=180)
        progress.update(1)
        progress.finish()
        if result.success and (
            "INSTALL_SUCCESS" in result.output or "ALREADY_INSTALLED" in result.output
        ):
            console.print("Server installation successful")
            return True
        else:
            console.print(f"Server installation failed: {result.error}")
            return False

    def clear_locks(self, hostname: str) -> bool:
        """
        Clear VSCode server lock files and hung processes.

        Args:
            hostname: SSH hostname

        Returns:
            True if cleanup successful
        """
        console.print("Clearing locks and hung processes...")

        clear_script = """
# Kill hung VSCode server processes
pkill -9 -f 'vscode-server' 2>/dev/null || true
pkill -9 -f 'code-server' 2>/dev/null || true
pkill -9 -f 'node.*server-main' 2>/dev/null || true

# Remove lock files
find "$HOME/.vscode-server" -name '*.lock' -delete 2>/dev/null || true
find "$HOME/.vscode-server" -name 'vscode-ipc-*.sock' -delete 2>/dev/null || true

# Clean temp files
rm -rf /tmp/vscode-* 2>/dev/null || true
rm -rf /tmp/ssh-* 2>/dev/null || true

echo 'CLEANUP_OK'
"""

        result = self.ssh.execute_command(hostname, clear_script, timeout=15)
        return result.success

    def verify_server(self, hostname: str) -> Dict[str, Any]:
        """
        Verify VSCode server installation on host.

        Args:
            hostname: SSH hostname

        Returns:
            Dictionary with verification results
        """
        console.print(f"Verifying VSCode server on {hostname}...")

        # Detect platform first
        host_info = self.detector.detect_host_info(hostname)
        if not host_info:
            return {
                "success": False,
                "error": "Failed to detect platform",
                "servers": [],
            }

        # Check for installed servers
        if not host_info.installed_servers:
            return {
                "success": False,
                "error": "No VSCode servers installed",
                "servers": [],
            }

        console.print(
            f"[green]Found {len(host_info.installed_servers)} server(s)[/green]"
        )

        # Test functionality of each server
        working_servers = []
        for commit_id in host_info.installed_servers:
            test_result = self.test_server_functionality(hostname, commit_id)
            if test_result.get("success"):
                working_servers.append(commit_id)
                console.print(f"  [OK] {commit_id[:8]}: Functional")
            else:
                console.print(
                    f"  [FAIL] {commit_id[:8]}: {test_result.get('error', 'Not functional')}"
                )

        return {
            "success": len(working_servers) > 0,
            "servers": host_info.installed_servers,
            "working_servers": working_servers,
            "total": len(host_info.installed_servers),
            "working": len(working_servers),
        }

    def remove_server(
        self, hostname: str, commit_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Remove VSCode server from host.

        Args:
            hostname: SSH hostname
            commit_id: Specific commit ID to remove (None = remove all)

        Returns:
            Dictionary with removal results
        """
        if commit_id:
            console.print(f"Removing VSCode server {commit_id[:8]} from {hostname}...")
            remove_script = f"""
if [ -d "$HOME/.vscode-server/bin/{commit_id}" ]; then
    rm -rf "$HOME/.vscode-server/bin/{commit_id}"
    echo "REMOVED:{commit_id}"
else
    echo "NOTFOUND:{commit_id}"
fi
"""
        else:
            console.print(f"Removing ALL VSCode servers from {hostname}...")
            remove_script = """
if [ -d "$HOME/.vscode-server" ]; then
    rm -rf "$HOME/.vscode-server"
    echo "REMOVED:ALL"
else
    echo "NOTFOUND:ALL"
fi
"""

        result = self.ssh.execute_command(hostname, remove_script, timeout=30)

        if not result.success:
            return {"success": False, "error": result.error}

        if "REMOVED" in result.output:
            console.print("[green]Server removed successfully[/green]")
            return {"success": True}
        elif "NOTFOUND" in result.output:
            return {"success": False, "error": "Server not found"}
        else:
            return {"success": False, "error": "Unknown removal result"}

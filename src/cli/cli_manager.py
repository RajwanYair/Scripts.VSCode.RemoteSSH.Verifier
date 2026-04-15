"""
CLI Manager - Command-line interface for VSCode SSH Manager

Provides command-line access to all features:
- SSH connection testing
- Platform detection
- VSCode server installation
- SSH key management
- Cross-platform key copying (Windows <-> WSL)
"""

import sys
from pathlib import Path
from typing import List, Optional, Dict, Any

from ..core.ssh_manager import SSHManager
from ..core.platform_detector import PlatformDetector
from ..core.vscode_manager import VSCodeServerManager
from ..utils.config_manager import get_config


def run_cli(command: Optional[str], args: List[str]) -> int:
    """
    Run CLI command.

    Args:
        command: Command to run
        args: Command arguments

    Returns:
        Exit code (0 for success, non-zero for failure)
    """
    if not command:
        print("Error: No command specified", file=sys.stderr)
        print("\nAvailable commands:", file=sys.stderr)
        print("  test <host>              - Test SSH connection to host")
        print("  detect <host>            - Detect platform information")
        print("  install <host>           - Install VSCode server on host")
        print("  verify <host>            - Verify VSCode server installation")
        print("  remove-server <host>     - Remove VSCode server from host")
        print("  setup-workspace <host>   - Setup workspace directory structure")
        print("  check-symlinks <host>    - Check symlink status on host")
        print("  update-settings <host>   - Update VSCode settings.json")
        print("  verify-all               - Verify all configured hosts")
        print("  list-hosts               - List all configured SSH hosts")
        print("  list-keys                - List available SSH keys")
        print("  generate-key <name>      - Generate new SSH key pair")
        print("  copy-key-to-host <host>  - Copy SSH public key to remote host")
        print("  copy-keys-to-wsl         - Copy SSH keys from Windows to WSL")
        print("  copy-keys-from-wsl       - Copy SSH keys from WSL to Windows")
        print("  sync-config-to-wsl       - Sync SSH config to WSL")
        print("  sync-config-from-wsl     - Sync SSH config from WSL")
        return 1

    # Initialize managers
    config = get_config()
    ssh_manager = SSHManager(config)
    platform_detector = PlatformDetector(ssh_manager)
    vscode_manager = VSCodeServerManager(ssh_manager, platform_detector, config)

    try:
        if command == "test":
            return cmd_test(ssh_manager, args)
        elif command == "detect":
            return cmd_detect(platform_detector, args)
        elif command == "install":
            return cmd_install(vscode_manager, args)
        elif command == "verify":
            return cmd_verify(vscode_manager, args)
        elif command == "verify-all":
            return cmd_verify_all(vscode_manager, ssh_manager)
        elif command == "remove-server":
            return cmd_remove_server(vscode_manager, args)
        elif command == "setup-workspace":
            return cmd_setup_workspace(ssh_manager, args, config)
        elif command == "check-symlinks":
            return cmd_check_symlinks(ssh_manager, args)
        elif command == "update-settings":
            return cmd_update_settings(ssh_manager, platform_detector, args, config)
        elif command == "list-hosts":
            return cmd_list_hosts(ssh_manager)
        elif command == "list-keys":
            return cmd_list_keys()
        elif command == "generate-key":
            return cmd_generate_key(args)
        elif command == "copy-key-to-host":
            return cmd_copy_key_to_host(ssh_manager, args)
        elif command == "copy-keys-to-wsl":
            return cmd_copy_keys_to_wsl()
        elif command == "copy-keys-from-wsl":
            return cmd_copy_keys_from_wsl()
        elif command == "sync-config-to-wsl":
            return cmd_sync_config_to_wsl()
        elif command == "sync-config-from-wsl":
            return cmd_sync_config_from_wsl()
        else:
            print(f"Error: Unknown command '{command}'", file=sys.stderr)
            return 1
    except Exception as e:
        print(f"Error executing command: {e}", file=sys.stderr)
        return 1


def cmd_test(ssh_manager: SSHManager, args: List[str]) -> int:
    """Test SSH connection to host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli test <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Testing connection to {host}...")

    result = ssh_manager.test_connection(host)
    if result["success"]:
        print(f"[OK] Connection successful to {host}")
        return 0
    else:
        print(
            f"[FAIL] Connection failed: {result.get('error', 'Unknown error')}",
            file=sys.stderr,
        )
        return 1


def cmd_detect(platform_detector: PlatformDetector, args: List[str]) -> int:
    """Detect platform information for host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli detect <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Detecting platform for {host}...")

    try:
        host_info = platform_detector.detect_host_info(host)
        if host_info:
            print(f"\n[OK] Platform detected:")
            print(f"  OS: {host_info.os}")
            print(f"  GLIBC: {host_info.glibc}")
            print(f"  Architecture: {host_info.arch}")
            print(f"  Kernel: {host_info.kernel}")
            print(f"  Home: {host_info.home}")
            print(f"  Shell: {host_info.shell}")
            print(f"  Disk Available: {host_info.home_disk['available']}")
            if host_info.installed_servers:
                print(f"  Installed VSCode Servers: {len(host_info.installed_servers)}")
            return 0
        else:
            print(f"[FAIL] Detection failed", file=sys.stderr)
            return 1
    except Exception as e:
        print(f"[FAIL] Detection failed: {e}", file=sys.stderr)
        return 1


def cmd_install(vscode_manager: VSCodeServerManager, args: List[str]) -> int:
    """Install VSCode server on host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli install <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Installing VSCode server on {host}...")

    try:
        # Detect platform to determine which server version to install
        host_info = vscode_manager.detector.detect_host_info(host)
        if not host_info:
            print(f"[FAIL] Could not detect platform for {host}", file=sys.stderr)
            return 1

        # Determine server info based on platform
        server_info = vscode_manager.determine_server_version(host_info)

        # Install server
        result = vscode_manager.install_server(host, server_info.commit_id)
        if result:
            print("[OK] VSCode server installed successfully")
            print(f"  Commit: {server_info.commit_id}")
            print(f"  Legacy: {server_info.requires_legacy}")
            return 0
        else:
            print("[FAIL] Installation failed", file=sys.stderr)
            return 1
    except Exception as e:
        print(f"[FAIL] Installation failed: {e}", file=sys.stderr)
        return 1


def cmd_list_hosts(ssh_manager: SSHManager) -> int:
    """List all configured SSH hosts."""
    hosts = ssh_manager.get_hosts()

    if not hosts:
        print("No SSH hosts configured")
        return 0

    print(f"\nConfigured SSH hosts ({len(hosts)}):")
    for host in hosts:
        print(f"  * {host['name']}")
        print(f"    {host['user']}@{host['hostname']}:{host.get('port', 22)}")
        if host.get("identity_file"):
            print(f"    Key: {host['identity_file']}")
        print()

    return 0


def cmd_list_keys() -> int:
    """List available SSH keys."""
    ssh_dir = Path.home() / ".ssh"
    if not ssh_dir.exists():
        print("No SSH directory found")
        return 1

    keys = list(ssh_dir.glob("*.pub"))

    if not keys:
        print("No SSH public keys found")
        return 0

    print(f"\nAvailable SSH keys ({len(keys)}):")
    for key_file in keys:
        private_key = key_file.with_suffix("")
        exists = "[OK]" if private_key.exists() else "[FAIL]"
        print(f"  {exists} {key_file.stem}")
        print(f"    Public:  {key_file}")
        if private_key.exists():
            print(f"    Private: {private_key}")
        print()

    return 0


def cmd_generate_key(args: List[str]) -> int:
    """Generate new SSH key pair."""
    if not args:
        print("Error: No key name specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli generate-key <name>", file=sys.stderr)
        return 1

    key_name = args[0]
    ssh_dir = Path.home() / ".ssh"
    ssh_dir.mkdir(mode=0o700, exist_ok=True)

    key_path = ssh_dir / key_name

    if key_path.exists():
        print(f"Error: Key already exists: {key_path}", file=sys.stderr)
        return 1

    print(f"Generating SSH key pair: {key_name}")

    import subprocess

    try:
        subprocess.run(
            ["ssh-keygen", "-t", "ed25519", "-f", str(key_path), "-N", ""], check=True
        )
        print(f"[OK] SSH key pair generated successfully")
        print(f"  Private: {key_path}")
        print(f"  Public:  {key_path}.pub")
        return 0
    except subprocess.CalledProcessError as e:
        print(f"[FAIL] Key generation failed: {e}", file=sys.stderr)
        return 1


def cmd_copy_keys_to_wsl() -> int:
    """Copy SSH keys from Windows to WSL."""
    import platform
    import subprocess
    import shutil

    if platform.system() != "Windows":
        print("Error: This command only works on Windows", file=sys.stderr)
        print("Use 'copy-keys-from-wsl' on WSL to copy from Windows", file=sys.stderr)
        return 1

    # Windows SSH directory
    windows_ssh = Path.home() / ".ssh"
    if not windows_ssh.exists():
        print("Error: No SSH directory found in Windows", file=sys.stderr)
        return 1

    # Check if WSL is available
    try:
        result = subprocess.run(
            ["wsl", "--list", "--quiet"], capture_output=True, text=True, check=True
        )
        distros = [line.strip() for line in result.stdout.split("\n") if line.strip()]

        if not distros:
            print("Error: No WSL distributions found", file=sys.stderr)
            return 1

        # Use first distro
        distro = distros[0].replace("\x00", "")  # Remove null bytes
        print(f"Using WSL distribution: {distro}")

    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Error: WSL is not installed or not available", file=sys.stderr)
        return 1

    # Get WSL home directory
    try:
        result = subprocess.run(
            ["wsl", "-d", distro, "echo", "$HOME"],
            capture_output=True,
            text=True,
            check=True,
        )
        wsl_home = result.stdout.strip()
        print(f"WSL home directory: {wsl_home}")
    except subprocess.CalledProcessError as e:
        print(f"Error: Could not determine WSL home directory: {e}", file=sys.stderr)
        return 1

    # Copy keys
    print(f"\nCopying SSH keys from Windows to WSL...")

    keys_copied = 0
    for key_file in windows_ssh.glob("*"):
        if key_file.name in ["known_hosts", "config", "authorized_keys"]:
            continue

        # Copy using WSL
        wsl_dest = f"{wsl_home}/.ssh/{key_file.name}"
        try:
            # Ensure .ssh directory exists in WSL
            subprocess.run(
                ["wsl", "-d", distro, "mkdir", "-p", f"{wsl_home}/.ssh"],
                check=True,
                capture_output=True,
            )

            # Copy file
            with open(key_file, "rb") as f:
                subprocess.run(
                    ["wsl", "-d", distro, "tee", wsl_dest],
                    stdin=f,
                    stdout=subprocess.DEVNULL,
                    check=True,
                )

            # Set permissions
            subprocess.run(
                ["wsl", "-d", distro, "chmod", "600", wsl_dest],
                check=True,
                capture_output=True,
            )

            print(f"  [OK] {key_file.name}")
            keys_copied += 1
        except subprocess.CalledProcessError as e:
            print(f"  [FAIL] {key_file.name}: {e}", file=sys.stderr)

    print(f"\n[OK] Copied {keys_copied} files to WSL")
    return 0


def cmd_copy_keys_from_wsl() -> int:
    """Copy SSH keys from WSL to Windows."""
    import platform

    if platform.system() == "Windows":
        print("Error: This command should be run from within WSL", file=sys.stderr)
        print("Use 'copy-keys-to-wsl' on Windows to copy to WSL", file=sys.stderr)
        return 1

    # WSL SSH directory
    wsl_ssh = Path.home() / ".ssh"
    if not wsl_ssh.exists():
        print("Error: No SSH directory found in WSL", file=sys.stderr)
        return 1

    # Windows home is typically mounted at /mnt/c/Users/<username>
    import subprocess

    try:
        # Try to get Windows username
        result = subprocess.run(
            ["cmd.exe", "/c", "echo", "%USERNAME%"],
            capture_output=True,
            text=True,
            check=True,
        )
        win_user = result.stdout.strip()
        windows_home = Path(f"/mnt/c/Users/{win_user}")

        if not windows_home.exists():
            print(
                f"Error: Cannot find Windows home directory: {windows_home}",
                file=sys.stderr,
            )
            return 1

        windows_ssh = windows_home / ".ssh"
        windows_ssh.mkdir(mode=0o700, exist_ok=True)

        print(f"Windows SSH directory: {windows_ssh}")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    # Copy keys
    print(f"\nCopying SSH keys from WSL to Windows...")

    keys_copied = 0
    for key_file in wsl_ssh.glob("*"):
        if key_file.name in ["known_hosts", "config", "authorized_keys"]:
            continue

        dest = windows_ssh / key_file.name
        try:
            import shutil

            shutil.copy2(key_file, dest)
            print(f"  [OK] {key_file.name}")
            keys_copied += 1
        except Exception as e:
            print(f"  [FAIL] {key_file.name}: {e}", file=sys.stderr)

    print(f"\n[OK] Copied {keys_copied} files to Windows")
    return 0


def cmd_sync_config_to_wsl() -> int:
    """Sync SSH config from Windows to WSL."""
    import platform
    import subprocess

    if platform.system() != "Windows":
        print("Error: This command only works on Windows", file=sys.stderr)
        return 1

    config_file = Path.home() / ".ssh" / "config"
    if not config_file.exists():
        print("Error: No SSH config file found in Windows", file=sys.stderr)
        return 1

    # Get WSL distribution
    try:
        result = subprocess.run(
            ["wsl", "--list", "--quiet"], capture_output=True, text=True, check=True
        )
        distros = [line.strip() for line in result.stdout.split("\n") if line.strip()]
        distro = distros[0].replace("\x00", "")
    except Exception as e:
        print(f"Error: WSL not available: {e}", file=sys.stderr)
        return 1

    # Get WSL home
    result = subprocess.run(
        ["wsl", "-d", distro, "echo", "$HOME"],
        capture_output=True,
        text=True,
        check=True,
    )
    wsl_home = result.stdout.strip()

    # Copy config
    wsl_config = f"{wsl_home}/.ssh/config"
    try:
        with open(config_file, "rb") as f:
            subprocess.run(
                ["wsl", "-d", distro, "tee", wsl_config],
                stdin=f,
                stdout=subprocess.DEVNULL,
                check=True,
            )

        subprocess.run(
            ["wsl", "-d", distro, "chmod", "600", wsl_config],
            check=True,
            capture_output=True,
        )

        print(f"[OK] SSH config synced to WSL")
        return 0
    except Exception as e:
        print(f"[FAIL] Sync failed: {e}", file=sys.stderr)
        return 1


def cmd_sync_config_from_wsl() -> int:
    """Sync SSH config from WSL to Windows."""
    import platform

    if platform.system() == "Windows":
        print("Error: This command should be run from within WSL", file=sys.stderr)
        return 1

    config_file = Path.home() / ".ssh" / "config"
    if not config_file.exists():
        print("Error: No SSH config file found in WSL", file=sys.stderr)
        return 1

    # Get Windows username
    import subprocess

    result = subprocess.run(
        ["cmd.exe", "/c", "echo", "%USERNAME%"],
        capture_output=True,
        text=True,
        check=True,
    )
    win_user = result.stdout.strip()

    windows_config = Path(f"/mnt/c/Users/{win_user}/.ssh/config")
    windows_config.parent.mkdir(mode=0o700, exist_ok=True)

    try:
        import shutil

        shutil.copy2(config_file, windows_config)
        print(f"[OK] SSH config synced to Windows")
        return 0
    except Exception as e:
        print(f"[FAIL] Sync failed: {e}", file=sys.stderr)
        return 1


def cmd_verify(vscode_manager: VSCodeServerManager, args: List[str]) -> int:
    """Verify VSCode server installation on host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli verify <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Verifying VSCode server on {host}...")

    try:
        result = vscode_manager.verify_server(host)
        if result["success"]:
            print(f"[OK] VSCode server verification successful")
            if result.get("servers"):
                print(f"  Found {len(result['servers'])} installed server(s)")
                for server in result["servers"]:
                    print(f"    - {server}")
            return 0
        else:
            print(
                f"[FAIL] Verification failed: {result.get('error', 'Unknown error')}",
                file=sys.stderr,
            )
            return 1
    except Exception as e:
        print(f"[FAIL] Verification failed: {e}", file=sys.stderr)
        return 1


def cmd_verify_all(vscode_manager: VSCodeServerManager, ssh_manager: SSHManager) -> int:
    """Verify VSCode server on all configured hosts."""
    hosts = ssh_manager.get_hosts()

    if not hosts:
        print("No hosts configured")
        return 0

    print(f"\nVerifying {len(hosts)} hosts...")
    print("=" * 60)

    success_count = 0
    fail_count = 0

    for host_info in hosts:
        host = host_info["name"]
        print(f"\n[{host}]")

        try:
            result = vscode_manager.verify_server(host)
            if result["success"]:
                print(f"  [OK] Server installed")
                if result.get("servers"):
                    print(f"  Servers: {len(result['servers'])}")
                success_count += 1
            else:
                print(f"  [FAIL] {result.get('error', 'Verification failed')}")
                fail_count += 1
        except Exception as e:
            print(f"  [FAIL] {str(e)}")
            fail_count += 1

    print("\n" + "=" * 60)
    print(f"Summary: {success_count} successful, {fail_count} failed")

    return 0 if fail_count == 0 else 1


def cmd_remove_server(vscode_manager: VSCodeServerManager, args: List[str]) -> int:
    """Remove VSCode server from host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli remove-server <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Removing VSCode server from {host}...")

    # Confirmation
    print("WARNING: This will remove all VSCode server installations!")
    response = input("Continue? (yes/no): ")
    if response.lower() not in ["yes", "y"]:
        print("Aborted")
        return 1

    try:
        result = vscode_manager.remove_server(host)
        if result["success"]:
            print(f"[OK] VSCode server removed successfully")
            return 0
        else:
            print(
                f"[FAIL] Removal failed: {result.get('error', 'Unknown error')}",
                file=sys.stderr,
            )
            return 1
    except Exception as e:
        print(f"[FAIL] Removal failed: {e}", file=sys.stderr)
        return 1


def cmd_setup_workspace(
    ssh_manager: SSHManager, args: List[str], config: Dict[str, Any]
) -> int:
    """Setup workspace directory structure on host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli setup-workspace <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Setting up workspace on {host}...")

    try:
        from ..core.workspace_manager import WorkspaceManager

        workspace_manager = WorkspaceManager(ssh_manager, config)

        result = workspace_manager.setup_workspace(host)
        if result["success"]:
            print(f"[OK] Workspace setup successful")
            if result.get("workspace_path"):
                print(f"  Path: {result['workspace_path']}")
            return 0
        else:
            print(
                f"[FAIL] Setup failed: {result.get('error', 'Unknown error')}",
                file=sys.stderr,
            )
            return 1
    except Exception as e:
        print(f"[FAIL] Setup failed: {e}", file=sys.stderr)
        return 1


def cmd_check_symlinks(ssh_manager: SSHManager, args: List[str]) -> int:
    """Check symlink status on host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli check-symlinks <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Checking symlinks on {host}...")

    check_script = """
# Check common VSCode symlinks
check_symlink() {
    local path="$1"
    if [ -L "$path" ]; then
        target=$(readlink -f "$path" 2>/dev/null || readlink "$path")
        echo "SYMLINK:$path:$target"
    elif [ -d "$path" ]; then
        echo "DIRECTORY:$path"
    elif [ -e "$path" ]; then
        echo "FILE:$path"
    else
        echo "NOTFOUND:$path"
    fi
}

check_symlink "$HOME/.vscode-server"
check_symlink "$HOME/.vscode-server-insiders"
check_symlink "$HOME/.cache"
"""

    result = ssh_manager.execute_command(host, check_script)
    if not result.success:
        print(f"[FAIL] Check failed: {result.error}", file=sys.stderr)
        return 1

    # Parse output
    found_symlinks = False
    for line in result.output.split("\n"):
        if ":" not in line:
            continue

        parts = line.split(":", 2)
        if len(parts) < 2:
            continue

        status, path = parts[0], parts[1]

        if status == "SYMLINK":
            target = parts[2] if len(parts) > 2 else "unknown"
            print(f"  [SYMLINK] {path} -> {target}")
            found_symlinks = True
        elif status == "DIRECTORY":
            print(f"  [DIR] {path} (not a symlink)")
        elif status == "FILE":
            print(f"  [FILE] {path}")
        elif status == "NOTFOUND":
            print(f"  [NOT FOUND] {path}")

    if not found_symlinks:
        print("  No symlinks found")

    return 0


def cmd_update_settings(
    ssh_manager: SSHManager,
    platform_detector: PlatformDetector,
    args: List[str],
    config: Dict[str, Any],
) -> int:
    """Update VSCode settings.json with host configuration."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print("Usage: vscode-ssh-manager --cli update-settings <host>", file=sys.stderr)
        return 1

    host = args[0]
    print(f"Updating VSCode settings for {host}...")

    try:
        from ..utils.settings_updater import VSCodeSettingsUpdater

        # Detect platform
        host_info = platform_detector.detect_host_info(host)
        if not host_info:
            print(f"[FAIL] Could not detect platform for {host}", file=sys.stderr)
            return 1

        # Update settings
        updater = VSCodeSettingsUpdater(config)
        host_results = {host: host_info.to_dict()}

        if updater.update_host_settings(host_results):
            print(f"[OK] VSCode settings updated successfully")
            print(f"  Settings file: {updater.settings_path}")
            return 0
        else:
            print(f"[FAIL] Failed to update settings", file=sys.stderr)
            return 1
    except Exception as e:
        print(f"[FAIL] Update failed: {e}", file=sys.stderr)
        return 1


def cmd_copy_key_to_host(ssh_manager: SSHManager, args: List[str]) -> int:
    """Copy SSH public key to remote host."""
    if not args:
        print("Error: No host specified", file=sys.stderr)
        print(
            "Usage: vscode-ssh-manager --cli copy-key-to-host <host> [key-file]",
            file=sys.stderr,
        )
        return 1

    host = args[0]

    # Determine key file
    if len(args) > 1:
        key_file = Path(args[1])
    else:
        # Use default id_rsa.pub
        key_file = Path.home() / ".ssh" / "id_rsa.pub"

    if not key_file.exists():
        print(f"Error: Key file not found: {key_file}", file=sys.stderr)
        return 1

    print(f"Copying {key_file.name} to {host}...")

    try:
        # Read public key
        with open(key_file, "r") as f:
            public_key = f.read().strip()

        # Add to authorized_keys on remote
        add_key_script = f"""
mkdir -p ~/.ssh
chmod 700 ~/.ssh
touch ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys

# Check if key already exists
if grep -q "{public_key}" ~/.ssh/authorized_keys 2>/dev/null; then
    echo "KEY_EXISTS"
else
    echo "{public_key}" >> ~/.ssh/authorized_keys
    echo "KEY_ADDED"
fi
"""

        result = ssh_manager.execute_command(host, add_key_script)
        if not result.success:
            print(f"[FAIL] Failed to copy key: {result.error}", file=sys.stderr)
            return 1

        if "KEY_EXISTS" in result.output:
            print(f"[OK] Key already exists on {host}")
        elif "KEY_ADDED" in result.output:
            print(f"[OK] Key added to {host}")
        else:
            print(f"[OK] Key copied to {host}")

        return 0

    except Exception as e:
        print(f"[FAIL] Failed to copy key: {e}", file=sys.stderr)
        return 1

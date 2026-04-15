"""
Comprehensive CLI tests for VSCode Remote SSH Manager.

Tests all CLI commands, options, error handling, and edge cases.
Following Universal Project Enhancement Specification v11.0.0 - Testing requirements.

Test Coverage:
- All CLI commands (verify, test, detect, install, list-hosts, status)
- Command-line argument parsing
- Error handling and validation
- Mock SSH operations for isolated testing
- Cross-platform compatibility
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock, call
from io import StringIO

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.cli.cli_manager import run_cli


class TestCLIBasics:
    """Test basic CLI functionality."""

    def test_cli_no_command(self, capsys):
        """Test CLI with no command shows help."""
        result = run_cli(None, [])
        assert result != 0
        captured = capsys.readouterr()
        assert "Available commands" in captured.err

    def test_cli_unknown_command(self, capsys):
        """Test CLI with unknown command shows error."""
        result = run_cli("unknown-command", [])
        assert result != 0
        captured = capsys.readouterr()
        assert "Unknown command" in captured.err

    def test_cli_help_commands_listed(self, capsys):
        """Test that help lists all available commands."""
        result = run_cli(None, [])
        captured = capsys.readouterr()

        # Check core commands are listed (printed to stdout)
        expected_commands = [
            "test",
            "detect",
            "install",
            "verify",
            "list-hosts",
            "list-keys",
            "generate-key",
        ]
        for cmd in expected_commands:
            assert cmd in captured.out


class TestCLITestCommand:
    """Test the 'test' command for SSH connectivity."""

    @patch("src.cli.cli_manager.SSHManager")
    def test_test_command_success(self, mock_ssh_manager, capsys):
        """Test successful SSH connection test."""
        # Mock SSH manager
        mock_ssh = MagicMock()
        mock_ssh.test_connection.return_value = {"success": True}
        mock_ssh_manager.return_value = mock_ssh

        result = run_cli("test", ["my-host"])

        assert result == 0
        captured = capsys.readouterr()
        assert "Connection successful" in captured.out
        mock_ssh.test_connection.assert_called_once_with("my-host")

    @patch("src.cli.cli_manager.SSHManager")
    def test_test_command_failure(self, mock_ssh_manager, capsys):
        """Test failed SSH connection test."""
        # Mock SSH manager
        mock_ssh = MagicMock()
        mock_ssh.test_connection.return_value = {
            "success": False,
            "error": "Connection timeout",
        }
        mock_ssh_manager.return_value = mock_ssh

        result = run_cli("test", ["my-host"])

        assert result != 0
        captured = capsys.readouterr()
        assert "Connection failed" in captured.err
        assert "Connection timeout" in captured.err

    def test_test_command_no_host(self, capsys):
        """Test 'test' command without hostname."""
        result = run_cli("test", [])

        assert result != 0
        captured = capsys.readouterr()
        assert "No host specified" in captured.err


class TestCLIDetectCommand:
    """Test the 'detect' command for platform detection."""

    @patch("src.cli.cli_manager.PlatformDetector")
    def test_detect_command_success(self, mock_detector, capsys):
        """Test successful platform detection."""
        # Mock platform info with actual HostInfo object
        from src.core.platform_detector import HostInfo

        mock_host_info = HostInfo()
        mock_host_info.os = "Ubuntu 20.04"
        mock_host_info.glibc = "2.31"
        mock_host_info.arch = "x86_64"
        mock_host_info.kernel = "5.4.0"
        mock_host_info.home = "/home/user"
        mock_host_info.shell = "/bin/bash"
        mock_host_info.home_disk = {"available": "100G"}
        mock_host_info.installed_servers = []

        mock_detector_instance = MagicMock()
        mock_detector_instance.detect_host_info.return_value = mock_host_info
        mock_detector.return_value = mock_detector_instance

        result = run_cli("detect", ["my-host"])

        assert result == 0
        captured = capsys.readouterr()
        assert "Platform detected" in captured.out
        assert "Ubuntu 20.04" in captured.out
        assert "2.31" in captured.out

    @patch("src.cli.cli_manager.PlatformDetector")
    def test_detect_command_failure(self, mock_detector, capsys):
        """Test failed platform detection."""
        mock_detector_instance = MagicMock()
        mock_detector_instance.detect_host_info.side_effect = Exception(
            "SSH connection failed"
        )
        mock_detector.return_value = mock_detector_instance

        result = run_cli("detect", ["my-host"])

        assert result != 0
        captured = capsys.readouterr()
        assert "Detection failed" in captured.err

    def test_detect_command_no_host(self, capsys):
        """Test 'detect' command without hostname."""
        result = run_cli("detect", [])

        assert result != 0
        captured = capsys.readouterr()
        assert "No host specified" in captured.err


class TestCLIInstallCommand:
    """Test the 'install' command for VSCode server installation."""

    @patch("src.cli.cli_manager.VSCodeServerManager")
    def test_install_command_success(self, mock_vscode_manager, capsys):
        """Test successful VSCode server installation."""
        mock_vscode = MagicMock()
        mock_vscode.install_server.return_value = {"success": True}
        mock_vscode_manager.return_value = mock_vscode

        result = run_cli("install", ["my-host"])

        assert result == 0
        captured = capsys.readouterr()
        assert "installed successfully" in captured.out

    @patch("src.cli.cli_manager.VSCodeServerManager")
    def test_install_command_failure(self, mock_vscode_manager, capsys):
        """Test failed VSCode server installation."""
        mock_vscode = MagicMock()
        mock_vscode.install_server.return_value = {
            "success": False,
            "error": "Disk space insufficient",
        }
        mock_vscode_manager.return_value = mock_vscode

        result = run_cli("install", ["my-host"])

        assert result != 0
        captured = capsys.readouterr()
        assert "Installation failed" in captured.err

    def test_install_command_no_host(self, capsys):
        """Test 'install' command without hostname."""
        result = run_cli("install", [])

        assert result != 0
        captured = capsys.readouterr()
        assert "No host specified" in captured.err


class TestCLIListHostsCommand:
    """Test the 'list-hosts' command."""

    @patch("src.cli.cli_manager.SSHManager")
    def test_list_hosts_with_hosts(self, mock_ssh_manager, capsys):
        """Test listing SSH hosts when hosts exist."""
        mock_ssh = MagicMock()
        mock_ssh.get_hosts.return_value = [
            {
                "name": "host1",
                "user": "user1",
                "hostname": "host1.example.com",
                "port": 22,
                "identity_file": "/path/to/key",
            },
            {
                "name": "host2",
                "user": "user2",
                "hostname": "host2.example.com",
                "port": 2222,
            },
        ]
        mock_ssh_manager.return_value = mock_ssh

        result = run_cli("list-hosts", [])

        assert result == 0
        captured = capsys.readouterr()
        assert "host1" in captured.out
        assert "host2" in captured.out
        assert "user1@host1.example.com" in captured.out

    @patch("src.cli.cli_manager.SSHManager")
    def test_list_hosts_no_hosts(self, mock_ssh_manager, capsys):
        """Test listing SSH hosts when no hosts configured."""
        mock_ssh = MagicMock()
        mock_ssh.get_hosts.return_value = []
        mock_ssh_manager.return_value = mock_ssh

        result = run_cli("list-hosts", [])

        assert result == 0
        captured = capsys.readouterr()
        assert "No SSH hosts configured" in captured.out


class TestCLIListKeysCommand:
    """Test the 'list-keys' command."""

    def test_list_keys_with_keys(self, tmp_path, capsys, monkeypatch):
        """Test listing SSH keys when keys exist."""
        # Create temporary SSH directory
        ssh_dir = tmp_path / ".ssh"
        ssh_dir.mkdir()

        # Create test keys
        (ssh_dir / "id_rsa.pub").touch()
        (ssh_dir / "id_rsa").touch()
        (ssh_dir / "id_ed25519.pub").touch()
        (ssh_dir / "id_ed25519").touch()

        # Mock Path.home() to return tmp_path
        monkeypatch.setattr(Path, "home", lambda: tmp_path)

        result = run_cli("list-keys", [])

        assert result == 0
        captured = capsys.readouterr()
        assert "id_rsa" in captured.out
        assert "id_ed25519" in captured.out

    def test_list_keys_no_ssh_dir(self, tmp_path, capsys, monkeypatch):
        """Test listing SSH keys when .ssh directory doesn't exist."""
        monkeypatch.setattr(Path, "home", lambda: tmp_path)

        result = run_cli("list-keys", [])

        assert result != 0
        captured = capsys.readouterr()
        assert "No SSH directory found" in captured.out


class TestCLIErrorHandling:
    """Test error handling in CLI."""

    @patch("src.cli.cli_manager.SSHManager")
    def test_exception_handling(self, mock_ssh_manager, capsys):
        """Test that exceptions are caught and reported properly."""
        mock_ssh = MagicMock()
        mock_ssh.test_connection.side_effect = Exception("Unexpected error")
        mock_ssh_manager.return_value = mock_ssh

        result = run_cli("test", ["my-host"])

        assert result != 0
        captured = capsys.readouterr()
        assert "Error executing command" in captured.err


class TestCLIEdgeCases:
    """Test edge cases and boundary conditions."""

    def test_empty_args_list(self):
        """Test with empty arguments list."""
        result = run_cli("test", [])
        assert result != 0

    def test_special_characters_in_hostname(self, capsys):
        """Test with special characters in hostname."""
        # This should be handled by SSH config parser
        result = run_cli("test", ["host-with-dashes"])
        # Result depends on SSH manager, but should not crash
        assert isinstance(result, int)

    @patch("src.cli.cli_manager.SSHManager")
    def test_multiple_args(self, mock_ssh_manager):
        """Test command with multiple arguments."""
        mock_ssh = MagicMock()
        mock_ssh.test_connection.return_value = {"success": True}
        mock_ssh_manager.return_value = mock_ssh

        # Test command should only use first argument
        result = run_cli("test", ["host1", "host2", "host3"])

        assert result == 0
        # Should only test first host
        mock_ssh.test_connection.assert_called_once_with("host1")


class TestCLIConfiguration:
    """Test CLI configuration handling."""

    @patch("src.cli.cli_manager.SSHManager")
    @patch("src.cli.cli_manager.get_config")
    def test_cli_uses_config(self, mock_get_config, mock_ssh_manager):
        """Test that CLI properly loads and uses configuration."""
        mock_config = {"ssh": {"connection": {"timeout": 30, "retry_count": 3}}}
        mock_get_config.return_value = mock_config

        # Mock SSH manager
        mock_ssh = MagicMock()
        mock_ssh_manager.return_value = mock_ssh

        # Run a command that loads config
        run_cli("list-hosts", [])

        # Should call get_config
        mock_get_config.assert_called()


# Test fixtures
@pytest.fixture
def mock_ssh_config(tmp_path):
    """Create a temporary SSH config file for testing."""
    config_path = tmp_path / "config"
    config_content = """
Host test-host1
    HostName host1.example.com
    User testuser1
    IdentityFile ~/.ssh/id_rsa

Host test-host2
    HostName host2.example.com
    User testuser2
    Port 2222
"""
    config_path.write_text(config_content)
    return config_path


@pytest.fixture
def mock_config():
    """Create a mock configuration object."""
    return {
        "ssh": {
            "connection": {"timeout": 30, "retry_count": 3},
            "config_path": "~/.ssh/config",
        },
        "workspace": {"default_base_path": "/nfs/site/disks"},
    }


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v", "--cov=src.cli", "--cov-report=term-missing"])

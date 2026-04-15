"""
Unit tests for SSH Manager module.

Tests SSH command execution, retry logic, and error handling.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess

from src.core.ssh_manager import SSHManager, SSHResult


class TestSSHManager:
    """Test suite for SSHManager class."""

    def test_init(self, mock_config):
        """Test SSHManager initialization."""
        ssh = SSHManager(mock_config)

        assert ssh.timeout == 30
        assert ssh.connect_timeout == 10
        assert ssh.retry_count == 3
        assert ssh.retry_delay == 5

    def test_test_connectivity_success(self, mock_config, mock_subprocess_success):
        """Test successful connectivity check."""
        ssh = SSHManager(mock_config)

        with patch("subprocess.run", return_value=mock_subprocess_success):
            result = ssh.test_connectivity("testhost")

            assert result is True

    def test_test_connectivity_failure(self, mock_config, mock_subprocess_failure):
        """Test failed connectivity check."""
        ssh = SSHManager(mock_config)

        with patch("subprocess.run", return_value=mock_subprocess_failure):
            result = ssh.test_connectivity("testhost")

            assert result is False

    def test_execute_command_success(self, mock_config, mock_subprocess_success):
        """Test successful command execution."""
        ssh = SSHManager(mock_config)

        with patch("subprocess.run", return_value=mock_subprocess_success):
            result = ssh.execute_command("testhost", "echo test")

            assert result.success is True
            assert result.exit_code == 0
            assert "PING_OK" in result.output

    def test_execute_command_failure(self, mock_config, mock_subprocess_failure):
        """Test failed command execution."""
        ssh = SSHManager(mock_config)

        with patch("subprocess.run", return_value=mock_subprocess_failure):
            result = ssh.execute_command("testhost", "false", retry=False)

            assert result.success is False
            assert result.exit_code == 1

    def test_execute_command_retry_logic(self, mock_config):
        """Test retry logic on command failure."""
        ssh = SSHManager(mock_config)

        # Simulate connection failures (exceptions), then success
        mock_results = [
            Exception("Connection refused"),
            Exception("Network error"),
            Mock(returncode=0, stdout=b"success", stderr=b""),
        ]

        call_count = 0

        def side_effect_func(*args, **kwargs):
            nonlocal call_count
            result = mock_results[call_count]
            call_count += 1
            if isinstance(result, Exception):
                raise result
            return result

        with patch("subprocess.run", side_effect=side_effect_func):
            with patch("time.sleep"):  # Skip actual delays in tests
                result = ssh.execute_command("testhost", "echo test", retry=True)

                assert result.success is True
                assert call_count == 3  # Should have tried 3 times

    def test_execute_command_timeout(self, mock_config):
        """Test command timeout handling."""
        ssh = SSHManager(mock_config)

        timeout_error = subprocess.TimeoutExpired("ssh", 30)
        with patch("subprocess.run", side_effect=timeout_error):
            result = ssh.execute_command("testhost", "sleep 100", retry=False)

            assert result.success is False
            assert "timeout" in result.error.lower()

    def test_execute_command_line_ending_conversion(self, mock_config):
        """Test that Windows line endings are converted to Unix."""
        ssh = SSHManager(mock_config)

        # Command with Windows line endings
        command_with_crlf = "line1\r\nline2\r\nline3"

        mock_result = Mock(returncode=0, stdout=b"success", stderr=b"")

        with patch("subprocess.run", return_value=mock_result) as mock_run:
            ssh.execute_command("testhost", command_with_crlf)

            # Check that the input was converted to Unix line endings
            call_args = mock_run.call_args
            input_text = call_args.kwargs["input"]

            assert "\r\n" not in input_text.decode("utf-8")
            assert "\r" not in input_text.decode("utf-8")
            assert "line1\nline2\nline3" in input_text.decode("utf-8")

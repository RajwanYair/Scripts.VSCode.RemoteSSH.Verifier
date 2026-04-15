"""
Unit tests for Platform Detector module.

Tests OS detection, GLIBC version parsing, and host information gathering.
"""

from unittest.mock import Mock

from src.core.platform_detector import PlatformDetector


class TestPlatformDetector:
    """Test suite for PlatformDetector class."""

    def test_init(self, mock_config):
        """Test PlatformDetector initialization."""
        ssh = Mock()
        detector = PlatformDetector(ssh, mock_config)

        assert detector.ssh == ssh
        assert detector.config == mock_config

    def test_detect_host_info_success(self, mock_config):
        """Test successful host information detection."""
        ssh = Mock()
        ssh.execute_command.return_value = Mock(
            success=True,
            output="""HOME:/nfs/site/home/testuser
SHELL:/bin/bash
USER:testuser
GLIBC:2.31
OS:Linux
ARCH:x86_64
KERNEL:5.4.0-150-generic
SYMLINK:NO
EXISTING_DIR:YES
HOME_DISK:500G|300G|200G|60%
INSTALLED_SERVERS:abc123,def456""",
        )

        detector = PlatformDetector(ssh, mock_config)
        info = detector.detect_host_info("testhost")

        assert info is not None
        assert info.os == "Linux"
        assert info.glibc == "2.31"
        assert info.user == "testuser"
        assert len(info.installed_servers) == 2

    def test_detect_host_info_failure(self, mock_config):
        """Test failed host information detection."""
        ssh = Mock()
        ssh.execute_command.return_value = Mock(
            success=False, error="Connection failed"
        )

        detector = PlatformDetector(ssh, mock_config)
        info = detector.detect_host_info("testhost")

        assert info is None

    def test_compare_glibc_versions(self, mock_config):
        """Test GLIBC version comparison."""
        ssh = Mock()
        detector = PlatformDetector(ssh, mock_config)

        # Test various comparisons (method returns bool: >= min_version)
        assert detector.compare_glibc("2.31", "2.28") is True
        assert detector.compare_glibc("2.17", "2.28") is False
        assert detector.compare_glibc("2.28", "2.28") is True
        # 2.27.99 < 2.28
        assert detector.compare_glibc("2.27.99", "2.28") is False

    def test_compare_glibc_invalid_version(self, mock_config):
        """Test GLIBC comparison with invalid version."""
        ssh = Mock()
        detector = PlatformDetector(ssh, mock_config)

        # Should handle 'unknown' gracefully
        result = detector.compare_glibc("unknown", "2.28")
        assert result is False  # Treat unknown as not meeting requirement

    def test_host_info_to_dict(self, mock_host_info):
        """Test HostInfo serialization to dictionary."""
        data = mock_host_info.to_dict()

        assert isinstance(data, dict)
        assert data["os"] == "Linux"
        assert data["glibc"] == "2.31"
        assert data["user"] == "testuser"

    def test_detect_symlink_status(self, mock_config):
        """Test symlink detection in host info."""
        ssh = Mock()
        ssh.execute_command.return_value = Mock(
            success=True,
            output="""HOME:/nfs/site/home/testuser
SHELL:/bin/bash
USER:testuser
GLIBC:2.31
OS:Linux
ARCH:x86_64
KERNEL:5.4.0
SYMLINK:YES
SYMLINK_TARGET:/nfs/site/disks/testuser_wa/.vscode-server
HOME_DISK:500G|300G|200G|60%""",
        )

        detector = PlatformDetector(ssh, mock_config)
        info = detector.detect_host_info("testhost")

        assert info.symlink_exists is True
        target = "/nfs/site/disks/testuser_wa/.vscode-server"
        assert info.symlink_target == target

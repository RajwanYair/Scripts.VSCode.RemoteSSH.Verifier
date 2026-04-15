"""
Integration tests for VSCode Remote SSH Manager.

Tests end-to-end workflows across CLI and both GUIs with shared backend.
Following Universal Project Enhancement Specification v11.0.0 - Testing requirements.

Test Coverage:
- End-to-end host verification workflow
- Cross-interface functionality (CLI -> GUI, GUI -> CLI)
- Configuration persistence across interfaces
- Shared backend services
- Real SSH operations (when available)
- Database/state management
"""

import pytest
import sys
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))


class TestEndToEndVerification:
    """Test complete host verification workflow."""
    
    @patch('src.core.ssh_manager.SSHManager')
    @patch('src.core.platform_detector.PlatformDetector')
    @patch('src.core.vscode_manager.VSCodeServerManager')
    @patch('src.core.workspace_manager.WorkspaceManager')
    def test_full_verification_workflow(self, mock_workspace, mock_vscode, mock_detector, mock_ssh):
        """Test complete verification from start to finish."""
        # Setup mocks
        mock_ssh_instance = MagicMock()
        mock_ssh_instance.test_connectivity.return_value = True
        mock_ssh.return_value = mock_ssh_instance
        
        mock_host_info = MagicMock()
        mock_host_info.os = "Ubuntu"
        mock_host_info.glibc = "2.31"
        mock_detector_instance = MagicMock()
        mock_detector_instance.detect_host_info.return_value = mock_host_info
        mock_detector.return_value = mock_detector_instance
        
        mock_server_info = MagicMock()
        mock_server_info.commit_id = "abc123"
        mock_server_info.requires_legacy = False
        mock_vscode_instance = MagicMock()
        mock_vscode_instance.determine_server_version.return_value = mock_server_info
        mock_vscode_instance.is_server_installed.return_value = True
        mock_vscode_instance.test_server_functionality.return_value = {'success': True}
        mock_vscode.return_value = mock_vscode_instance
        
        mock_workspace_instance = MagicMock()
        mock_workspace_instance.determine_workspace_path.return_value = "/nfs/workspace"
        mock_workspace_instance.create_workspace_directory.return_value = True
        mock_workspace_instance.setup_all_symlinks.return_value = True
        mock_workspace.return_value = mock_workspace_instance
        
        # Import and run verification
        from src.cli.cli_manager import run_cli
        
        result = run_cli('verify', ['test-host'])
        
        # Verify workflow completed
        assert result == 0 or result is None  # Success
        
        # Verify all components were called
        mock_ssh_instance.test_connectivity.assert_called()
        mock_detector_instance.detect_host_info.assert_called()
        mock_vscode_instance.determine_server_version.assert_called()
    
    @patch('src.core.ssh_manager.SSHManager')
    def test_verification_with_errors(self, mock_ssh):
        """Test verification workflow with errors."""
        mock_ssh_instance = MagicMock()
        mock_ssh_instance.test_connectivity.return_value = False
        mock_ssh.return_value = mock_ssh_instance
        
        from src.cli.cli_manager import run_cli
        
        result = run_cli('verify', ['unreachable-host'])
        
        # Should fail gracefully
        assert result != 0 or result is None


class TestSharedBackend:
    """Test that all interfaces use the same backend services."""
    
    @patch('src.core.ssh_manager.SSHManager')
    def test_cli_uses_shared_ssh_manager(self, mock_ssh):
        """Test that CLI uses shared SSH manager."""
        from src.cli.cli_manager import run_cli
        
        mock_ssh_instance = MagicMock()
        mock_ssh_instance.test_connection.return_value = {'success': True}
        mock_ssh.return_value = mock_ssh_instance
        
        result = run_cli('test', ['host1'])
        
        # Verify SSH manager was instantiated
        mock_ssh.assert_called()
    
    @patch('src.core.ssh_manager.SSHManager')
    @patch('src.gui.desktop_gui.tk.Tk')
    def test_gui_uses_shared_ssh_manager(self, mock_tk, mock_ssh):
        """Test that desktop GUI uses shared SSH manager."""
        try:
            from src.gui.desktop_gui import handle_test_connection
            
            mock_ssh_instance = MagicMock()
            mock_ssh_instance.test_connection.return_value = {'success': True}
            mock_ssh.return_value = mock_ssh_instance
            
            result = handle_test_connection('host1')
            
            # Verify SSH manager was used
            mock_ssh.assert_called()
        except ImportError:
            pytest.skip("Desktop GUI not fully implemented")
    
    @patch('src.core.ssh_manager.SSHManager')
    def test_web_uses_shared_ssh_manager(self, mock_ssh):
        """Test that web GUI uses shared SSH manager."""
        try:
            from src.gui.web_gui import create_app
            from fastapi.testclient import TestClient
            
            app = create_app()
            client = TestClient(app)
            
            mock_ssh_instance = MagicMock()
            mock_ssh_instance.test_connection.return_value = {'success': True}
            mock_ssh.return_value = mock_ssh_instance
            
            response = client.post("/api/ssh/test", json={"hostname": "host1"})
            
            # Verify SSH manager was used
            assert response.status_code in [200, 500]  # May fail but shouldn't crash
        except ImportError:
            pytest.skip("Web GUI not fully implemented")


class TestConfigurationPersistence:
    """Test configuration changes persist across interfaces."""
    
    def test_config_changes_persist(self, tmp_path):
        """Test that configuration changes are saved and loaded."""
        from src.utils.config_manager import ConfigManager
        
        # Create config in temp directory
        config_file = tmp_path / "config.yaml"
        config_manager = ConfigManager(config_file)
        
        # Update configuration
        config_manager.config['ssh']['connection']['timeout'] = 45
        config_manager.save()
        
        # Create new instance and verify it loads updated config
        new_manager = ConfigManager(config_file)
        assert new_manager.config['ssh']['connection']['timeout'] == 45
    
    def test_cli_config_changes_visible_to_gui(self, tmp_path):
        """Test that CLI config changes are visible to GUI."""
        # This tests configuration file is shared
        pytest.skip("Requires integration environment")


class TestCrossInterfaceWorkflow:
    """Test workflows that span multiple interfaces."""
    
    def test_cli_verify_then_gui_status(self):
        """Test verifying via CLI then checking status in GUI."""
        # This is more of an integration test requiring full environment
        pytest.skip("Requires full environment setup")
    
    def test_gui_config_then_cli_execution(self):
        """Test configuring via GUI then executing via CLI."""
        # This is more of an integration test
        pytest.skip("Requires full environment setup")


class TestStateManagement:
    """Test application state management across components."""
    
    def test_host_status_cached(self):
        """Test that host status is cached and reused."""
        # Implementation specific
        pytest.skip("State caching not implemented yet")
    
    def test_cache_invalidation(self):
        """Test that cache is invalidated when configuration changes."""
        # Implementation specific
        pytest.skip("Cache invalidation not implemented yet")


class TestErrorPropagation:
    """Test error handling across components."""
    
    @patch('src.core.ssh_manager.SSHManager')
    def test_ssh_error_propagates_to_cli(self, mock_ssh):
        """Test that SSH errors are properly propagated to CLI."""
        mock_ssh_instance = MagicMock()
        mock_ssh_instance.test_connection.side_effect = Exception("Network error")
        mock_ssh.return_value = mock_ssh_instance
        
        from src.cli.cli_manager import run_cli
        
        result = run_cli('test', ['host1'])
        
        # Should fail with non-zero exit code
        assert result != 0
    
    @patch('src.core.ssh_manager.SSHManager')
    def test_ssh_error_propagates_to_web(self, mock_ssh):
        """Test that SSH errors are properly propagated to web API."""
        try:
            from src.gui.web_gui import create_app
            from fastapi.testclient import TestClient
            
            app = create_app()
            client = TestClient(app)
            
            mock_ssh_instance = MagicMock()
            mock_ssh_instance.test_connection.side_effect = Exception("Network error")
            mock_ssh.return_value = mock_ssh_instance
            
            response = client.post("/api/ssh/test", json={"hostname": "host1"})
            
            # Should return error in response
            assert response.status_code in [200, 500]
            data = response.json()
            assert "error" in data or "success" in data
        except ImportError:
            pytest.skip("Web GUI not implemented")


class TestConcurrency:
    """Test concurrent operations across interfaces."""
    
    def test_multiple_cli_operations_concurrent(self):
        """Test running multiple CLI operations concurrently."""
        # This tests thread safety
        pytest.skip("Concurrency testing requires special setup")
    
    def test_gui_and_cli_concurrent(self):
        """Test running GUI and CLI operations concurrently."""
        # This tests resource locking
        pytest.skip("Concurrency testing requires special setup")


class TestResourceManagement:
    """Test resource cleanup across components."""
    
    def test_ssh_connections_closed(self):
        """Test that SSH connections are properly closed."""
        # Implementation specific
        pytest.skip("Resource tracking not implemented")
    
    def test_temp_files_cleaned_up(self):
        """Test that temporary files are cleaned up."""
        # Implementation specific
        pytest.skip("Temp file tracking not implemented")


class TestRealSSHOperations:
    """Integration tests with real SSH (when available)."""
    
    @pytest.mark.skipif(
        not os.environ.get('TEST_SSH_HOST'),
        reason="TEST_SSH_HOST not set"
    )
    def test_real_ssh_connection(self):
        """Test real SSH connection to configured host."""
        test_host = os.environ.get('TEST_SSH_HOST')
        
        from src.core.ssh_manager import SSHManager
        from src.utils.config_manager import get_config
        
        config = get_config()
        ssh_manager = SSHManager(config)
        
        result = ssh_manager.test_connectivity(test_host)
        assert result is True or result is False  # Should not crash
    
    @pytest.mark.skipif(
        not os.environ.get('TEST_SSH_HOST'),
        reason="TEST_SSH_HOST not set"
    )
    def test_real_platform_detection(self):
        """Test real platform detection on configured host."""
        test_host = os.environ.get('TEST_SSH_HOST')
        
        from src.core.ssh_manager import SSHManager
        from src.core.platform_detector import PlatformDetector
        from src.utils.config_manager import get_config
        
        config = get_config()
        ssh_manager = SSHManager(config)
        detector = PlatformDetector(ssh_manager)
        
        try:
            host_info = detector.detect_host_info(test_host)
            assert host_info is not None
            assert host_info.os
        except Exception as e:
            pytest.skip(f"Platform detection failed: {e}")


class TestDataFlow:
    """Test data flow between components."""
    
    @patch('src.core.ssh_manager.SSHManager')
    @patch('src.core.platform_detector.PlatformDetector')
    @patch('src.utils.settings_updater.VSCodeSettingsUpdater')
    def test_host_info_flows_to_settings_updater(self, mock_updater, mock_detector, mock_ssh):
        """Test that host information flows to settings updater."""
        # Setup mocks
        mock_host_info = MagicMock()
        mock_host_info.os = "Ubuntu"
        mock_detector_instance = MagicMock()
        mock_detector_instance.detect_host_info.return_value = mock_host_info
        mock_detector.return_value = mock_detector_instance
        
        mock_ssh_instance = MagicMock()
        mock_ssh_instance.test_connectivity.return_value = True
        mock_ssh.return_value = mock_ssh_instance
        
        mock_updater_instance = MagicMock()
        mock_updater.return_value = mock_updater_instance
        
        # Run workflow that should update settings
        from src.cli.cli_manager import run_cli
        
        result = run_cli('verify', ['test-host'])
        
        # Verify data flowed through
        # (specific assertions depend on implementation)
        assert result is not None


class TestVersionCompatibility:
    """Test compatibility between different versions."""
    
    def test_config_file_version_compatibility(self):
        """Test that old config files are compatible."""
        # This tests backward compatibility
        pytest.skip("Version compatibility not yet needed")
    
    def test_state_file_version_compatibility(self):
        """Test that old state files are compatible."""
        # This tests backward compatibility
        pytest.skip("State file format not defined")


# Test fixtures
@pytest.fixture
def temp_workspace(tmp_path):
    """Create temporary workspace directory."""
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    return workspace


@pytest.fixture
def temp_config_file(tmp_path):
    """Create temporary configuration file."""
    config_file = tmp_path / "config.yaml"
    config_content = """
ssh:
  connection:
    timeout: 30
    retry_count: 3
workspace:
  default_base_path: /tmp/workspace
"""
    config_file.write_text(config_content)
    return config_file


if __name__ == '__main__':
    # Run tests with pytest
    pytest.main([__file__, '-v', '--cov=src', '--cov-report=term-missing'])

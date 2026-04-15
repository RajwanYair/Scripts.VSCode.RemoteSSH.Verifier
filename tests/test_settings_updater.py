"""
Unit tests for VSCode Settings Updater module.

Tests settings.json reading, updating, backup, and GUI-related configuration.
"""

import pytest
import json
import tempfile
from pathlib import Path
from unittest.mock import Mock, patch, mock_open

from src.utils.settings_updater import VSCodeSettingsUpdater


class TestVSCodeSettingsUpdater:
    """Test suite for VSCodeSettingsUpdater class."""
    
    def test_init_with_default_path(self):
        """Test initialization with default settings path."""
        updater = VSCodeSettingsUpdater()
        
        assert updater.settings_path is not None
        assert 'settings.json' in str(updater.settings_path)
    
    def test_init_with_custom_path(self, temp_vscode_settings):
        """Test initialization with custom settings path."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        assert updater.settings_path == temp_vscode_settings
    
    def test_load_existing_settings(self, temp_vscode_settings):
        """Test loading existing settings file."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        settings = updater.load_settings()
        
        assert settings is not None
        assert 'window.zoomLevel' in settings
        assert settings['window.zoomLevel'] == 1
    
    def test_load_nonexistent_settings(self):
        """Test loading when settings file doesn't exist."""
        fake_path = Path('/nonexistent/settings.json')
        updater = VSCodeSettingsUpdater(settings_path=fake_path)
        
        settings = updater.load_settings()
        
        assert settings == {}
    
    def test_backup_settings(self, temp_vscode_settings):
        """Test creating settings backup."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        backup_path = updater.backup_settings()
        
        assert backup_path is not None
        assert backup_path.exists()
        assert 'backup' in str(backup_path)
        
        # Cleanup
        backup_path.unlink()
    
    def test_update_settings_adds_new_host(self, temp_vscode_settings):
        """Test adding a new host to remote.SSH.remotePlatform."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        host_results = {
            'newhost': Mock(
                success=True,
                info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})
            )
        }
        
        success = updater.update_settings(host_results)
        
        assert success is True
        
        # Verify the update
        with open(temp_vscode_settings, 'r') as f:
            settings = json.load(f)
        
        assert 'remote.SSH.remotePlatform' in settings
        assert 'newhost' in settings['remote.SSH.remotePlatform']
        assert settings['remote.SSH.remotePlatform']['newhost'] == 'linux'
    
    def test_update_settings_preserves_existing(self, temp_vscode_settings):
        """Test that existing settings are preserved."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        # Get original zoom level
        original_settings = updater.load_settings()
        original_zoom = original_settings.get('window.zoomLevel')
        
        host_results = {
            'newhost': Mock(
                success=True,
                info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})
            )
        }
        
        updater.update_settings(host_results)
        
        # Verify original settings preserved
        with open(temp_vscode_settings, 'r') as f:
            settings = json.load(f)
        
        assert settings.get('window.zoomLevel') == original_zoom
        assert settings.get('editor.fontSize') == 14
    
    def test_update_settings_adds_gui_configurations(self, temp_vscode_settings):
        """Test that GUI-related settings are added."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        host_results = {
            'testhost': Mock(
                success=True,
                info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})
            )
        }
        
        updater.update_settings(host_results)
        
        # Check for GUI-related settings
        with open(temp_vscode_settings, 'r') as f:
            settings = json.load(f)
        
        # Verify remote platform is set (required for GUI)
        assert 'remote.SSH.remotePlatform' in settings
        assert 'testhost' in settings['remote.SSH.remotePlatform']
    
    def test_update_settings_handles_multiple_hosts(self, temp_vscode_settings):
        """Test updating settings with multiple hosts."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        host_results = {
            'host1': Mock(success=True, info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})),
            'host2': Mock(success=True, info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})),
            'host3': Mock(success=True, info=Mock(os_name='SunOS', to_dict=lambda: {'os_name': 'SunOS'}))
        }
        
        updater.update_settings(host_results)
        
        with open(temp_vscode_settings, 'r') as f:
            settings = json.load(f)
        
        remote_platform = settings.get('remote.SSH.remotePlatform', {})
        
        assert len(remote_platform) >= 3  # May include oldhost from fixture
        assert remote_platform.get('host1') == 'linux'
        assert remote_platform.get('host2') == 'linux'
        assert remote_platform.get('host3') == 'sunos'
    
    def test_update_settings_skips_failed_hosts(self, temp_vscode_settings):
        """Test that failed hosts are not added to settings."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        host_results = {
            'goodhost': Mock(success=True, info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})),
            'badhost': Mock(success=False, info=None)
        }
        
        updater.update_settings(host_results)
        
        with open(temp_vscode_settings, 'r') as f:
            settings = json.load(f)
        
        remote_platform = settings.get('remote.SSH.remotePlatform', {})
        
        assert 'goodhost' in remote_platform
        assert 'badhost' not in remote_platform
    
    def test_json_formatting_preserved(self, temp_vscode_settings):
        """Test that JSON formatting is preserved (indentation, etc.)."""
        updater = VSCodeSettingsUpdater(settings_path=temp_vscode_settings)
        
        host_results = {
            'testhost': Mock(
                success=True,
                info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})
            )
        }
        
        updater.update_settings(host_results)
        
        # Read the file and check formatting
        with open(temp_vscode_settings, 'r') as f:
            content = f.read()
        
        # Should have proper indentation
        assert '  ' in content or '\t' in content
        # Should be valid JSON
        json.loads(content)
    
    def test_handles_corrupted_settings_file(self):
        """Test handling of corrupted settings.json."""
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
            f.write("{ invalid json content }")
            temp_path = Path(f.name)
        
        try:
            updater = VSCodeSettingsUpdater(settings_path=temp_path)
            settings = updater.load_settings()
            
            # Should return empty dict on JSON parse error
            assert settings == {}
        finally:
            temp_path.unlink()
    
    def test_settings_path_creation(self):
        """Test that settings directory is created if it doesn't exist."""
        with tempfile.TemporaryDirectory() as tmpdir:
            settings_path = Path(tmpdir) / 'new_dir' / 'settings.json'
            updater = VSCodeSettingsUpdater(settings_path=settings_path)
            
            host_results = {
                'testhost': Mock(
                    success=True,
                    info=Mock(os_name='Linux', to_dict=lambda: {'os_name': 'Linux'})
                )
            }
            
            success = updater.update_settings(host_results)
            
            assert success is True
            assert settings_path.exists()
            assert settings_path.parent.exists()

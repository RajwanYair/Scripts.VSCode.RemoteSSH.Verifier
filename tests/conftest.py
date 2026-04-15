"""
Pytest configuration and fixtures for VSCode SSH Verifier tests.

Provides common fixtures for mocking SSH operations, file operations,
and configuration management.
"""

import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, Any


@pytest.fixture
def mock_config() -> Dict[str, Any]:
    """Provide a mock configuration dictionary."""
    return {
        'ssh': {
            'connection': {
                'timeout': 30,
                'connect_timeout': 10,
                'retry_count': 3,
                'retry_delay': 5
            }
        },
        'workspace': {
            'default_base_path': '/nfs/site/disks',
            'workspace_dir_pattern': '{user}_wa',
            'host_overrides': {},
            'auto_detect': True,
            'auto_detect_suffixes': ['_wa', '_wa01', '_wa02'],
            'subdirs': ['.vscode-server', 'workspace', 'projects', 'cache'],
            'symlinks': {
                'enabled': True,
                'mappings': [
                    {
                        'source': '{HOME}/.vscode-server',
                        'target': '{WORKSPACE_PATH}/.vscode-server'
                    },
                    {
                        'source': '{HOME}/.cache',
                        'target': '{WORKSPACE_PATH}/cache'
                    }
                ],
                'backup_existing': True
            }
        },
        'vscode': {
            'servers': {
                'legacy': {
                    'commit_id': '0ee08df0cf4527e40edc9aa28f4b5bd38bbff2b2',
                    'glibc_max': '2.28',
                    'name': 'Legacy Server (GLIBC 2.17-2.27)',
                    'description': 'For older Linux distributions'
                },
                'current': {
                    'commit_id': 'default',
                    'name': 'Current Server',
                    'description': 'For modern Linux distributions (GLIBC 2.28+)'
                }
            }
        }
    }


@pytest.fixture
def mock_ssh_result_success():
    """Mock successful SSH result."""
    from src.core.ssh_manager import SSHResult
    return SSHResult(
        success=True,
        output='command output',
        error='',
        exit_code=0
    )


@pytest.fixture
def mock_ssh_result_failure():
    """Mock failed SSH result."""
    from src.core.ssh_manager import SSHResult
    return SSHResult(
        success=False,
        output='',
        error='connection failed',
        exit_code=1
    )


@pytest.fixture
def mock_host_info():
    """Mock host information."""
    from src.core.platform_detector import HostInfo
    info = HostInfo()
    info.os = 'Linux'
    info.glibc = '2.31'
    info.arch = 'x86_64'
    info.kernel = '5.4.0-150-generic'
    info.home = '/nfs/site/home/testuser'
    info.user = 'testuser'
    info.shell = '/bin/bash'
    info.home_disk = {
        'total': '500G',
        'used': '300G',
        'available': '200G',
        'use_percent': '60%'
    }
    info.installed_servers = ['abc123', 'def456']
    info.symlink_exists = False
    info.symlink_target = ''
    info.existing_dir = True
    return info


@pytest.fixture
def temp_ssh_config():
    """Create a temporary SSH config file."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.config') as f:
        f.write("""
Host testhost1
    HostName test1.example.com
    User testuser
    IdentityFile ~/.ssh/id_rsa

Host testhost2
    HostName test2.example.com
    User testuser2
    Port 2222

Host testhost3
    HostName test3.example.com
    User testuser
""")
        temp_path = f.name
    
    yield Path(temp_path)
    
    # Cleanup
    Path(temp_path).unlink()


@pytest.fixture
def temp_vscode_settings():
    """Create a temporary VSCode settings.json file."""
    settings = {
        "window.zoomLevel": 1,
        "editor.fontSize": 14,
        "remote.SSH.remotePlatform": {
            "oldhost": "linux"
        }
    }
    
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        json.dump(settings, f, indent=2)
        temp_path = f.name
    
    yield Path(temp_path)
    
    # Cleanup
    Path(temp_path).unlink()


@pytest.fixture
def mock_subprocess_success():
    """Mock successful subprocess.run()."""
    mock = MagicMock()
    mock.returncode = 0
    mock.stdout = b'PING_OK\n'
    mock.stderr = b''
    return mock


@pytest.fixture
def mock_subprocess_failure():
    """Mock failed subprocess.run()."""
    mock = MagicMock()
    mock.returncode = 1
    mock.stdout = b''
    mock.stderr = b'connection refused'
    return mock

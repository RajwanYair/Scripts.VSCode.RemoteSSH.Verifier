"""
Portable utilities for cross-platform compatibility.

Provides functions that work consistently across Windows, Linux, macOS, and WSL.
"""

import os
import platform
from pathlib import Path
from typing import Optional


def get_default_shell() -> str:
    """
    Get the default shell for the current platform.
    
    Returns:
        Default shell path
    """
    system = platform.system()
    
    if system == 'Windows':
        # Try PowerShell first, fallback to cmd
        pwsh = os.environ.get('SHELL', '')
        if 'pwsh' in pwsh.lower() or 'powershell' in pwsh.lower():
            return pwsh
        
        # Check for PowerShell Core
        pwsh_path = r'C:\Program Files\PowerShell\7\pwsh.exe'
        if os.path.exists(pwsh_path):
            return pwsh_path
        
        # Check for Windows PowerShell
        ps_path = r'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
        if os.path.exists(ps_path):
            return ps_path
        
        # Fallback to cmd
        return r'C:\Windows\System32\cmd.exe'
    
    else:  # Linux, macOS, WSL
        # Get from environment
        shell = os.environ.get('SHELL', '')
        if shell:
            return shell
        
        # Common defaults
        if os.path.exists('/bin/bash'):
            return '/bin/bash'
        elif os.path.exists('/bin/sh'):
            return '/bin/sh'
        elif os.path.exists('/bin/zsh'):
            return '/bin/zsh'
        
        return '/bin/sh'


def get_default_ssh_config_path() -> Path:
    """
    Get the default SSH config file path for the current platform.
    
    Returns:
        Path to SSH config file
    """
    home = Path.home()
    return home / '.ssh' / 'config'


def get_home_directory() -> Path:
    """
    Get the user's home directory.
    
    Returns:
        Path to home directory
    """
    return Path.home()


def get_ssh_directory() -> Path:
    """
    Get the user's SSH directory.
    
    Returns:
        Path to .ssh directory
    """
    return Path.home() / '.ssh'


def ensure_ssh_directory() -> Path:
    """
    Ensure the SSH directory exists with correct permissions.
    
    Returns:
        Path to .ssh directory
    """
    ssh_dir = get_ssh_directory()
    ssh_dir.mkdir(mode=0o700, exist_ok=True)
    return ssh_dir


def is_wsl() -> bool:
    """
    Check if running in Windows Subsystem for Linux.
    
    Returns:
        True if running in WSL, False otherwise
    """
    if platform.system() != 'Linux':
        return False
    
    # Check /proc/version for Microsoft/WSL
    try:
        with open('/proc/version', 'r') as f:
            version = f.read().lower()
            if 'microsoft' in version or 'wsl' in version:
                return True
    except:
        pass
    
    # Check /proc/sys/kernel/osrelease
    try:
        with open('/proc/sys/kernel/osrelease', 'r') as f:
            osrelease = f.read().lower()
            if 'microsoft' in osrelease or 'wsl' in osrelease:
                return True
    except:
        pass
    
    # Check for /mnt/c (typical WSL mount)
    return os.path.exists('/mnt/c')


def get_platform_name() -> str:
    """
    Get the platform name (Windows, Linux, Darwin, WSL).
    
    Returns:
        Platform name
    """
    system = platform.system()
    
    if system == 'Linux' and is_wsl():
        return 'WSL'
    
    return system


def normalize_path(path: str) -> str:
    """
    Normalize a path for the current platform.
    
    Args:
        path: Path to normalize
        
    Returns:
        Normalized path
    """
    return os.path.normpath(os.path.expanduser(path))


def is_absolute_path(path: str) -> bool:
    """
    Check if a path is absolute.
    
    Args:
        path: Path to check
        
    Returns:
        True if absolute, False otherwise
    """
    return os.path.isabs(path)

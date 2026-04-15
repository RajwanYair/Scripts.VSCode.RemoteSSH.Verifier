#!/usr/bin/env python3
"""
Platform Detector - Detect OS, platform, and GLIBC version on remote hosts

Determines appropriate VSCode server version based on platform capabilities.
"""

import re
from typing import Dict, Any, Optional
from src.utils.output import Console

from .ssh_manager import SSHManager, SSHResult

console = Console()


class HostInfo:
    """Remote host information"""
    
    def __init__(self):
        self.home: str = ""
        self.shell: str = ""
        self.user: str = ""
        self.glibc: str = ""
        self.os: str = ""
        self.arch: str = ""
        self.kernel: str = ""
        self.symlink_exists: bool = False
        self.symlink_target: str = ""
        self.existing_dir: bool = False
        self.home_disk: Dict[str, str] = {
            'total': '',
            'used': '',
            'available': '',
            'use_percent': ''
        }
        self.installed_servers: list = []
        
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return {
            'home': self.home,
            'shell': self.shell,
            'user': self.user,
            'glibc': self.glibc,
            'os': self.os,
            'arch': self.arch,
            'kernel': self.kernel,
            'symlink_exists': self.symlink_exists,
            'symlink_target': self.symlink_target,
            'existing_dir': self.existing_dir,
            'home_disk': self.home_disk,
            'installed_servers': self.installed_servers
        }


class PlatformDetector:
    """
    Detects platform information on remote hosts.
    
    Features:
    - OS and kernel detection
    - GLIBC version detection
    - Existing VSCode server detection
    - Disk space analysis
    - Symlink status checking
    """
    
    def __init__(self, ssh_manager: SSHManager, config: Optional[Dict[str, Any]] = None):
        """
        Initialize platform detector.
        
        Args:
            ssh_manager: SSH manager instance
            config: Optional configuration dictionary (for compatibility)
        """
        self.ssh = ssh_manager
        self.config = config or {}
    
    def detect_current_platform(self) -> str:
        """
        Detect the current platform (Windows, Linux, macOS, WSL).
        
        Returns:
            Platform name as string
        """
        import platform
        import os
        
        system = platform.system()
        
        # Check for WSL
        if system == 'Linux' and self.is_wsl():
            return 'WSL'
        
        return system  # Windows, Linux, Darwin (macOS), etc.
    
    def is_wsl(self) -> bool:
        """
        Check if running in Windows Subsystem for Linux.
        
        Returns:
            True if running in WSL, False otherwise
        """
        import platform
        import os
        
        if platform.system() != 'Linux':
            return False
        
        # Check /proc/version for Microsoft/WSL
        try:
            with open('/proc/version', 'r') as f:
                version = f.read().lower()
                return 'microsoft' in version or 'wsl' in version
        except:
            pass
        
        # Check /proc/sys/kernel/osrelease
        try:
            with open('/proc/sys/kernel/osrelease', 'r') as f:
                osrelease = f.read().lower()
                return 'microsoft' in osrelease or 'wsl' in osrelease
        except:
            pass
        
        # Check for /mnt/c (typical WSL mount)
        return os.path.exists('/mnt/c')
    
        
    def detect_host_info(self, hostname: str) -> Optional[HostInfo]:
        """
        Gather comprehensive information about remote host.
        
        Args:
            hostname: SSH hostname
            
        Returns:
            HostInfo object or None if detection fails
        """
        console.print(f"[cyan]Detecting platform information for {hostname}...[/cyan]")
        
        # Shell script to gather all information
        # Using sh-compatible syntax for maximum compatibility
        detection_script = '''
# Output format: KEY:VALUE
echo "HOME:$HOME"
echo "SHELL:$SHELL"
echo "USER:$USER"

# Detect GLIBC version
GLIBC_VER=`ldd --version 2>&1 | head -1 | sed -n 's/.*\\([0-9]\\+\\.[0-9]\\+\\).*/\\1/p' | head -1`
if [ -z "$GLIBC_VER" ]; then
    GLIBC_VER="unknown"
fi
echo "GLIBC:$GLIBC_VER"

# OS Information
if [ -f /etc/os-release ]; then
    OS_NAME=`grep -E '^PRETTY_NAME=' /etc/os-release | cut -d= -f2 | tr -d '"' | head -1`
    echo "OS:$OS_NAME"
else
    echo "OS:Unknown Linux"
fi

# Architecture
echo "ARCH:`uname -m`"

# Kernel
echo "KERNEL:`uname -r`"

# Check symlink status
if [ -L "$HOME/.vscode-server" ]; then
    echo "SYMLINK:YES"
    TARGET=`readlink -f "$HOME/.vscode-server" 2>/dev/null || readlink "$HOME/.vscode-server"`
    echo "SYMLINK_TARGET:$TARGET"
else
    echo "SYMLINK:NO"
    if [ -d "$HOME/.vscode-server" ]; then
        echo "EXISTING_DIR:YES"
    fi
fi

# Disk space for home directory
HOME_DISK=`df -h ~ 2>/dev/null | tail -1 | awk '{print $2"|"$3"|"$4"|"$5}'`
echo "HOME_DISK:$HOME_DISK"

# Check for existing VSCode servers
if [ -d "$HOME/.vscode-server/bin" ]; then
    INSTALLED_VERSIONS=`ls -1 "$HOME/.vscode-server/bin/" 2>/dev/null | grep -E '^[a-f0-9]{40}$' | head -5 | tr '\\n' ',' | sed 's/,$//'`
    if [ -n "$INSTALLED_VERSIONS" ]; then
        echo "INSTALLED_SERVERS:$INSTALLED_VERSIONS"
    fi
fi
'''
        
        result = self.ssh.execute_command(hostname, detection_script, timeout=20)
        
        if not result.success:
            console.print(f"[red]Failed to detect host info: {result.error}[/red]")
            return None
            
        # Parse output
        info = HostInfo()
        
        for line in result.output.split('\n'):
            if ':' not in line:
                continue
                
            key, _, value = line.partition(':')
            key = key.strip()
            value = value.strip()
            
            if key == 'HOME':
                info.home = value
            elif key == 'SHELL':
                info.shell = value
            elif key == 'USER':
                info.user = value
            elif key == 'GLIBC':
                info.glibc = value
            elif key == 'OS':
                info.os = value
            elif key == 'ARCH':
                info.arch = value
            elif key == 'KERNEL':
                info.kernel = value
            elif key == 'SYMLINK' and value == 'YES':
                info.symlink_exists = True
            elif key == 'SYMLINK_TARGET':
                info.symlink_target = value
            elif key == 'EXISTING_DIR' and value == 'YES':
                info.existing_dir = True
            elif key == 'HOME_DISK':
                parts = value.split('|')
                if len(parts) == 4:
                    info.home_disk = {
                        'total': parts[0],
                        'used': parts[1],
                        'available': parts[2],
                        'use_percent': parts[3]
                    }
            elif key == 'INSTALLED_SERVERS' and value:
                info.installed_servers = [s.strip() for s in value.split(',') if s.strip()]
        
        # Display detected info
        console.print(f"  OS: [green]{info.os}[/green]")
        console.print(f"  GLIBC: [green]{info.glibc}[/green]")
        console.print(f"  Architecture: [green]{info.arch}[/green]")
        console.print(f"  Home: [green]{info.home}[/green]")
        console.print(f"  Disk Available: [green]{info.home_disk['available']}[/green]")
        
        if info.installed_servers:
            console.print(f"  Installed Servers: [yellow]{len(info.installed_servers)}[/yellow]")
            
        return info
    
    def compare_glibc(self, glibc_version: str, min_version: str) -> bool:
        """
        Compare GLIBC versions.
        
        Args:
            glibc_version: Detected GLIBC version
            min_version: Minimum required version
            
        Returns:
            True if glibc_version >= min_version
        """
        if not glibc_version or glibc_version == 'unknown':
            return False
            
        try:
            # Parse version numbers
            current = [int(x) for x in glibc_version.split('.')]
            minimum = [int(x) for x in min_version.split('.')]
            
            # Pad to same length
            while len(current) < len(minimum):
                current.append(0)
            while len(minimum) < len(current):
                minimum.append(0)
                
            return current >= minimum
            
        except ValueError:
            return False

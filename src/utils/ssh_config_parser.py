#!/usr/bin/env python3
"""
SSH Config Parser - Parse SSH config file and extract host configurations
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Optional
from src.utils.output import Console

console = Console()


def get_default_ssh_config_path() -> Path:
    """
    Get the default SSH config file path.
    
    Returns:
        Path to SSH config file
    """
    return Path.home() / '.ssh' / 'config'


class SSHHost:
    """SSH host configuration"""
    
    def __init__(self, name: str, hostname: str = "", user: str = "", identity_file: str = "", port: int = 22):
        """
        Initialize SSH host configuration.
        
        Args:
            name: Host alias/name
            hostname: Actual hostname or IP
            user: SSH username
            identity_file: Path to SSH key
            port: SSH port (default: 22)
        """
        self.name = name
        self.hostname: str = hostname or ""
        self.user: str = user or os.getenv('USERNAME', os.getenv('USER', ''))
        self.identity_file: str = identity_file or ""
        self.port: int = port
        
    def __repr__(self):
        return f"SSHHost({self.name}, {self.user}@{self.hostname}:{self.port})"


class SSHConfigParser:
    """
    Parse SSH config file and extract host configurations.
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize SSH config parser.
        
        Args:
            config_path: Path to SSH config file (default: ~/.ssh/config)
        """
        if config_path is None:
            home = Path.home()
            config_path = home / '.ssh' / 'config'
        
        self.config_path = Path(config_path)
        
    def parse(self) -> List[SSHHost]:
        """
        Parse SSH config file.
        
        Returns:
            List of SSHHost objects
        """
        if not self.config_path.exists():
            console.print(f"[red]SSH config file not found: {self.config_path}[/red]")
            return []
        
        console.print(f"[cyan]Parsing SSH config: {self.config_path}[/cyan]")
        
        hosts: Dict[str, SSHHost] = {}
        current_host: Optional[SSHHost] = None
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    
                    # Skip empty lines and comments
                    if not line or line.startswith('#'):
                        continue
                    
                    # Check for Host directive
                    if line.lower().startswith('host '):
                        host_pattern = line.split(None, 1)[1] if len(line.split()) > 1 else ''
                        
                        # Skip wildcard hosts
                        if '*' in host_pattern or not host_pattern:
                            current_host = None
                            continue
                        
                        current_host = SSHHost(host_pattern)
                        hosts[host_pattern] = current_host
                        
                    elif current_host and ' ' in line:
                        # Parse host properties
                        key, _, value = line.partition(' ')
                        key = key.strip().lower()
                        value = value.strip()
                        
                        if key == 'hostname':
                            current_host.hostname = value
                        elif key == 'user':
                            current_host.user = value
                        elif key == 'identityfile':
                            current_host.identity_file = value
                        elif key == 'port':
                            try:
                                current_host.port = int(value)
                            except ValueError:
                                pass
        
        except Exception as e:
            console.print(f"[red]Error parsing SSH config: {e}[/red]")
            return []
        
        # Filter valid hosts (must have hostname)
        valid_hosts = [
            host for host in hosts.values()
            if host.hostname and host.hostname != host.name
        ]
        
        console.print(f"[green]Found {len(valid_hosts)} SSH hosts[/green]")
        
        return valid_hosts
    
    def get_hosts_by_filter(self, hosts: List[SSHHost], filter_list: Optional[List[str]] = None,
                           include_pattern: Optional[str] = None,
                           exclude_pattern: Optional[str] = None) -> List[SSHHost]:
        """
        Filter hosts based on criteria.
        
        Args:
            hosts: List of SSH hosts
            filter_list: Specific host names to include
            include_pattern: Regex pattern for inclusion
            exclude_pattern: Regex pattern for exclusion
            
        Returns:
            Filtered list of hosts
        """
        filtered = hosts
        
        # Filter by specific names
        if filter_list:
            filtered = [h for h in filtered if h.name in filter_list]
        
        # Filter by include pattern
        if include_pattern:
            pattern = re.compile(include_pattern, re.IGNORECASE)
            filtered = [h for h in filtered if pattern.search(h.name)]
        
        # Filter by exclude pattern
        if exclude_pattern:
            pattern = re.compile(exclude_pattern, re.IGNORECASE)
            filtered = [h for h in filtered if not pattern.search(h.name)]
        
        return filtered

#!/usr/bin/env python3
"""
Workspace Manager - Manage workspace directories and symlinks

Handles creation of workspace directories on NFS volumes and symlink management
to work around home directory quota limitations.
"""

import re
from typing import Dict, Any, Optional, List
from src.utils.output import Console

from .ssh_manager import SSHManager
from .platform_detector import HostInfo

console = Console()


class WorkspaceManager:
    """
    Manages workspace directories and symlinks on remote hosts.
    
    Features:
    - Auto-detection of existing workspace directories
    - Creation of workspace directories on NFS volumes
    - Symlink management with backup
    - Per-host workspace path configuration
    - Multiple workspace suffix support (_wa, _wa01, _wa02)
    """
    
    def __init__(self, ssh_manager: SSHManager, config: Dict[str, Any]):
        """
        Initialize workspace manager.
        
        Args:
            ssh_manager: SSH manager instance
            config: Configuration dictionary
        """
        self.ssh = ssh_manager
        self.config = config
        
        # Get workspace configuration
        ws_config = config.get('workspace', {})
        self.base_path = ws_config.get('default_base_path', '/nfs/site/disks')
        self.dir_pattern = ws_config.get('workspace_dir_pattern', '{user}_wa')
        self.host_overrides = ws_config.get('host_overrides', {}) or {}
        self.auto_detect = ws_config.get('auto_detect', True)
        self.auto_detect_suffixes = ws_config.get('auto_detect_suffixes', 
                                                    ['_wa', '_wa01', '_wa02', '_workspace', '_work'])
        self.subdirs = ws_config.get('subdirs', ['.vscode-server', 'workspace', 'projects', 'cache'])
        symlinks_config = ws_config.get('symlinks', {}) or {}
        self.symlink_mappings = symlinks_config.get('mappings', [])
        self.backup_existing = symlinks_config.get('backup_existing', True)
        
    def determine_workspace_path(self, hostname: str, host_info: HostInfo) -> str:
        """
        Determine appropriate workspace path for host.
        
        Checks in this order:
        1. Per-host override from config
        2. Auto-detect existing workspace directories
        3. Generate from pattern
        
        Args:
            hostname: SSH hostname
            host_info: Host information
            
        Returns:
            Full workspace path
        """
        user = host_info.user
        
        # Check for per-host override
        if hostname in self.host_overrides:
            path = self.host_overrides[hostname]
            console.print(f"  Using configured override: [yellow]{path}[/yellow]")
            return path
        
        # Auto-detect existing workspace
        if self.auto_detect:
            detected_path = self._auto_detect_workspace(hostname, user)
            if detected_path:
                console.print(f"  Auto-detected workspace: [yellow]{detected_path}[/yellow]")
                return detected_path
        
        # Generate from pattern
        workspace_dir = self.dir_pattern.format(user=user)
        path = f"{self.base_path}/{workspace_dir}/.vscode-server"
        console.print(f"  Generated workspace: [yellow]{path}[/yellow]")
        return path
    
    def _auto_detect_workspace(self, hostname: str, user: str) -> Optional[str]:
        """
        Auto-detect existing workspace directory.
        
        Tries common suffixes like _wa, _wa01, _wa02, etc.
        
        Args:
            hostname: SSH hostname
            user: Username
            
        Returns:
            Detected workspace path or None
        """
        check_dirs = []
        for suffix in self.auto_detect_suffixes:
            workspace_dir = f"{user}{suffix}"
            check_dirs.append(f"{self.base_path}/{workspace_dir}")
        
        # Build check script
        check_script = "# Check for existing workspace directories\n"
        for dir_path in check_dirs:
            check_script += f'''
if [ -d "{dir_path}" ]; then
    echo "EXISTS:{dir_path}"
fi
'''
        
        result = self.ssh.execute_command(hostname, check_script, timeout=10)
        
        if result.success:
            for line in result.output.split('\n'):
                if line.startswith('EXISTS:'):
                    detected_dir = line.split(':', 1)[1]
                    # Return path with .vscode-server subdirectory
                    return f"{detected_dir}/.vscode-server"
        
        return None
    
    def create_workspace_directory(self, hostname: str, workspace_path: str) -> bool:
        """
        Create workspace directory structure on remote host.
        
        Args:
            hostname: SSH hostname
            workspace_path: Workspace directory path
            
        Returns:
            True if successful
        """
        console.print(f"[cyan]Creating workspace directory structure...[/cyan]")
        
        # Get parent directory (remove .vscode-server)
        workspace_base = workspace_path.rsplit('/', 1)[0]
        
        # Create all subdirectories
        create_script = f'''
set -e

# Create base workspace directory
mkdir -p '{workspace_base}' || exit 1
chmod 755 '{workspace_base}' 2>/dev/null || true

# Create subdirectories
'''
        
        # Add subdirectories
        for subdir in self.subdirs:
            create_script += f"mkdir -p '{workspace_base}/{subdir}' || true\n"
        
        create_script += '''
echo 'WORKSPACE_CREATED'
'''
        
        result = self.ssh.execute_command(hostname, create_script, timeout=20)
        
        if result.success and 'WORKSPACE_CREATED' in result.output:
            console.print(f"[green][OK] Workspace directory created: {workspace_base}[/green]")
            return True
        else:
            console.print(f"[red][FAIL] Failed to create workspace: {result.error}[/red]")
            return False
    
    def setup_symlink(self, hostname: str, source: str, target: str) -> bool:
        """
        Create or repair a symlink.
        
        Args:
            hostname: SSH hostname
            source: Source path (in home directory)
            target: Target path (workspace)
            
        Returns:
            True if successful
        """
        console.print(f"[cyan]Setting up symlink: {source} -> {target}[/cyan]")
        
        # Prepare script
        setup_script = f'''
set -e

# Ensure target directory exists
mkdir -p '{target}' || exit 1
chmod 755 '{target}' 2>/dev/null || true

# Check if source exists and is not a symlink
if [ -d '{source}' ] && [ ! -L '{source}' ]; then
    echo 'MIGRATING_EXISTING'
    
    # Copy contents to target if they don't exist there
    HAS_FILES=`ls -A '{source}' 2>/dev/null | wc -l`
    if [ -d '{source}' ] && [ "$HAS_FILES" -gt 0 ]; then
        cp -rn '{source}'/* '{target}/' 2>/dev/null || true
    fi
    
    # Backup and remove old directory
'''
        
        if self.backup_existing:
            setup_script += f'''
    BACKUP_NAME='{source}.backup_'`date +%Y%m%d_%H%M%S`
    mv '{source}' "$BACKUP_NAME" 2>/dev/null || rm -rf '{source}'
    echo "BACKED_UP:$BACKUP_NAME"
'''
        else:
            setup_script += f'''
    rm -rf '{source}'
'''
        
        setup_script += f'''
fi

# Remove broken symlink if exists
if [ -L '{source}' ]; then
    rm -f '{source}'
fi

# Create new symlink
ln -sf '{target}' '{source}' || exit 1

# Verify symlink
if [ -L '{source}' ]; then
    TARGET=`readlink -f '{source}' 2>/dev/null || readlink '{source}'`
    if [ "$TARGET" = '{target}' ]; then
        echo 'SYMLINK_OK'
        exit 0
    else
        echo "ERROR:Symlink points to wrong target: $TARGET"
        exit 1
    fi
else
    echo 'ERROR:Symlink creation failed'
    exit 1
fi
'''
        
        result = self.ssh.execute_command(hostname, setup_script, timeout=30)
        
        if result.success and 'SYMLINK_OK' in result.output:
            console.print(f"[green][OK] Symlink configured successfully[/green]")
            
            # Check for backup message
            for line in result.output.split('\n'):
                if line.startswith('BACKED_UP:'):
                    backup_path = line.split(':', 1)[1]
                    console.print(f"  [yellow]Existing directory backed up to: {backup_path}[/yellow]")
            
            return True
        else:
            console.print(f"[red][FAIL] Failed to setup symlink: {result.error}[/red]")
            return False
    
    def setup_all_symlinks(self, hostname: str, host_info: HostInfo, workspace_path: str) -> bool:
        """
        Setup all configured symlinks for a host.
        
        Args:
            hostname: SSH hostname
            host_info: Host information
            workspace_path: Workspace base path
            
        Returns:
            True if all symlinks successful
        """
        if not self.symlink_mappings:
            console.print("[yellow]No symlinks configured[/yellow]")
            return True
        
        # Get workspace base (remove .vscode-server if present)
        if workspace_path.endswith('/.vscode-server'):
            workspace_base = workspace_path.rsplit('/', 1)[0]
        else:
            workspace_base = workspace_path
        
        success = True
        
        for mapping in self.symlink_mappings:
            source_template = mapping.get('source', '')
            target_template = mapping.get('target', '')
            
            if not source_template or not target_template:
                continue
            
            # Substitute variables
            source = source_template.replace('{HOME}', host_info.home)
            target = target_template.replace('{WORKSPACE_PATH}', workspace_base)
            
            if not self.setup_symlink(hostname, source, target):
                success = False
        
        return success
    
    def check_symlink_status(self, hostname: str, host_info: HostInfo, workspace_path: str) -> Dict[str, Any]:
        """
        Check status of all symlinks.
        
        Args:
            hostname: SSH hostname
            host_info: Host information
            workspace_path: Workspace path
            
        Returns:
            Dictionary with symlink status
        """
        status = {
            'all_ok': True,
            'symlinks': []
        }
        
        # Check main .vscode-server symlink
        main_symlink = {
            'source': f"{host_info.home}/.vscode-server",
            'target': workspace_path,
            'exists': host_info.symlink_exists,
            'correct': host_info.symlink_target == workspace_path
        }
        
        status['symlinks'].append(main_symlink)
        
        if not main_symlink['correct']:
            status['all_ok'] = False
        
        return status

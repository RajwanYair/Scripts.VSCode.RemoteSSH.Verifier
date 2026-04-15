#!/usr/bin/env python3
"""
SSH Manager - Handle SSH connections and command execution

Provides robust SSH connectivity with timeout, retry logic, and error handling.
Optimized for VPN latency.
"""

import subprocess
import time
from typing import Optional, Dict, Any, List
from pathlib import Path
from src.utils.output import Console, SimpleProgress
from src.utils.ssh_config_parser import SSHConfigParser

console = Console()


class SSHResult:
    """Result of SSH command execution"""
    
    def __init__(self, success: bool, output: str = "", error: str = "", exit_code: int = 0):
        self.success = success
        self.output = output
        self.error = error
        self.exit_code = exit_code
        
    def __repr__(self):
        return f"SSHResult(success={self.success}, exit_code={self.exit_code})"


class SSHManager:
    """
    Manages SSH connections with robust error handling and retry logic.
    
    Features:
    - Timeout protection
    - Automatic retry with exponential backoff
    - VPN latency optimization
    - Shell-agnostic command execution
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize SSH manager.
        
        Args:
            config: Configuration dictionary with SSH settings
        """
        self.config = config
        self.timeout = config.get('ssh', {}).get('connection', {}).get('timeout', 30)
        self.connect_timeout = config.get('ssh', {}).get('connection', {}).get('connect_timeout', 10)
        self.retry_count = config.get('ssh', {}).get('connection', {}).get('retry_count', 3)
        self.retry_delay = config.get('ssh', {}).get('connection', {}).get('retry_delay', 5)
        
    def execute_command(
        self,
        hostname: str,
        command: str,
        timeout: Optional[int] = None,
        retry: bool = True
    ) -> SSHResult:
        """
        Execute command on remote host via SSH.
        
        Args:
            hostname: SSH hostname
            command: Command to execute
            timeout: Command timeout (default: from config)
            retry: Enable retry on failure
            
        Returns:
            SSHResult with command output and status
        """
        timeout = timeout or self.timeout
        attempts = self.retry_count if retry else 1
        
        for attempt in range(1, attempts + 1):
            try:
                # Wrap command in sh to ensure consistent POSIX shell behavior
                # Use sh (not bash) for maximum compatibility with tcsh/csh default shells
                # Pass script via stdin to avoid shell quoting issues
                # Ensure Unix line endings (LF only, not CRLF)
                unix_command = command.replace('\r\n', '\n').replace('\r', '\n')
                sh_command = '/bin/sh'
                
                # Build SSH command
                ssh_cmd = [
                    'ssh',
                    '-o', f'ConnectTimeout={self.connect_timeout}',
                    '-o', 'ServerAliveInterval=5',
                    '-o', 'BatchMode=yes',
                    '-o', 'StrictHostKeyChecking=accept-new',
                    hostname,
                    sh_command
                ]
                
                # Execute with timeout, passing script via stdin with binary encoding
                result = subprocess.run(
                    ssh_cmd,
                    input=unix_command.encode('utf-8'),
                    capture_output=True,
                    timeout=timeout
                )
                
                output = result.stdout.decode('utf-8', errors='replace').strip()
                error = result.stderr.decode('utf-8', errors='replace').strip()
                
                if result.returncode == 0:
                    return SSHResult(
                        success=True,
                        output=output,
                        error=error,
                        exit_code=result.returncode
                    )
                else:
                    # Command failed but SSH succeeded - don't retry
                    return SSHResult(
                        success=False,
                        output=output,
                        error=error or output,
                        exit_code=result.returncode
                    )
                    
            except subprocess.TimeoutExpired:
                error_msg = f"Command timeout after {timeout}s"
                if attempt < attempts:
                    console.print(f"[yellow]Attempt {attempt}/{attempts} failed: {error_msg}, retrying...[/yellow]")
                    time.sleep(self.retry_delay * attempt)  # Exponential backoff
                    continue
                return SSHResult(success=False, error=error_msg)
                
            except FileNotFoundError:
                return SSHResult(success=False, error="SSH client not found - is OpenSSH installed?")
                
            except Exception as e:
                error_msg = f"SSH error: {str(e)}"
                if attempt < attempts:
                    console.print(f"[yellow]Attempt {attempt}/{attempts} failed: {error_msg}, retrying...[/yellow]")
                    time.sleep(self.retry_delay * attempt)
                    continue
                return SSHResult(success=False, error=error_msg)
        
        return SSHResult(success=False, error=f"Failed after {attempts} attempts")
    
    def test_connectivity(self, hostname: str) -> bool:
        """
        Test basic SSH connectivity to host.
        
        Args:
            hostname: SSH hostname
            
        Returns:
            True if host is reachable and responsive
        """
        result = self.execute_command(hostname, "echo PING_OK", timeout=10)
        return result.success and "PING_OK" in result.output
    
    def test_connectivity_batch(self, hostnames: List[str]) -> Dict[str, bool]:
        """
        Test connectivity to multiple hosts.
        
        Args:
            hostnames: List of SSH hostnames
            
        Returns:
            Dictionary mapping hostname to connectivity status
        """
        results = {}
        
        progress = SimpleProgress(total=len(hostnames), description="Testing SSH connectivity: ")
        for hostname in hostnames:
            results[hostname] = self.test_connectivity(hostname)
            progress.update(1)
        progress.finish()
        return results
    
    def upload_file(self, hostname: str, local_path: Path, remote_path: str) -> bool:
        """
        Upload file to remote host via SCP.
        
        Args:
            hostname: SSH hostname
            local_path: Local file path
            remote_path: Remote destination path
            
        Returns:
            True if upload successful
        """
        try:
            scp_cmd = [
                'scp',
                '-o', f'ConnectTimeout={self.connect_timeout}',
                '-o', 'BatchMode=yes',
                str(local_path),
                f'{hostname}:{remote_path}'
            ]
            
            result = subprocess.run(
                scp_cmd,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )
            
            return result.returncode == 0
            
        except Exception as e:
            console.print(f"SCP error: {e}")
            return False
    
    def get_hosts(self) -> List[Dict[str, Any]]:
        """
        Get list of configured SSH hosts from SSH config.
        
        Returns:
            List of dictionaries containing host information
        """
        parser = SSHConfigParser()
        ssh_hosts = parser.parse()
        
        # Convert to dictionaries for compatibility
        return [
            {
                'name': host.name,
                'hostname': host.hostname,
                'user': host.user,
                'port': host.port,
                'identity_file': host.identity_file
            }
            for host in ssh_hosts
        ]
    
    def test_connection(self, hostname: str) -> Dict[str, Any]:
        """
        Test SSH connection to host.
        
        Args:
            hostname: SSH hostname
            
        Returns:
            Dictionary with success status and optional error message
        """
        result = self.execute_command(hostname, "echo 'Connection test successful'", timeout=10)
        return {
            'success': result.success,
            'error': result.error if not result.success else None,
            'output': result.output
        }

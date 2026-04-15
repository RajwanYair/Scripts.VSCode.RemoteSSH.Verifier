#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VSCode SSH Remote Verifier - Main Entry Point

Enterprise-grade VSCode Remote SSH management tool.
Automatically configures and verifies VSCode servers across multiple Unix hosts.

Version: 2.0.0
"""

import sys
import os
from pathlib import Path

# Fix Windows console encoding for Unicode support
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        # Python < 3.7
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    # Also set console code page to UTF-8
    os.system('chcp 65001 >nul 2>&1')

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn

from src.utils.config_manager import get_config
from src.core.signal_handler import get_shutdown_handler
from src.core.ssh_manager import SSHManager
from src.core.platform_detector import PlatformDetector
from src.core.vscode_manager import VSCodeServerManager
from src.core.workspace_manager import WorkspaceManager
from src.utils.ssh_config_parser import SSHConfigParser
from src.utils.settings_updater import VSCodeSettingsUpdater

console = Console()


class HostResult:
    """Result of processing a single host"""
    
    def __init__(self, hostname: str):
        self.hostname = hostname
        self.success = False
        self.info = None
        self.server_info = None
        self.server_ready = False
        self.workspace_path = ""
        self.issues = []
        self.fixes = []
        
    def to_dict(self):
        """Convert to dictionary for settings updater"""
        return {
            'success': self.success,
            'info': self.info.to_dict() if self.info else None,
            'server_info': {
                'commit_id': self.server_info.commit_id if self.server_info else None,
                'requires_legacy': self.server_info.requires_legacy if self.server_info else False,
                'reason': self.server_info.reason if self.server_info else ''
            } if self.server_info else None,
            'server_ready': self.server_ready,
            'workspace_path': self.workspace_path,
            'issues': self.issues,
            'fixes': self.fixes
        }


def process_host(hostname: str, ssh: SSHManager, detector: PlatformDetector,
                vscode_mgr: VSCodeServerManager, workspace_mgr: WorkspaceManager,
                config: dict) -> HostResult:
    """
    Process a single host - full verification and fix workflow.
    
    Args:
        hostname: SSH hostname
        ssh: SSH manager
        detector: Platform detector
        vscode_mgr: VSCode server manager
        workspace_mgr: Workspace manager
        config: Configuration dictionary
        
    Returns:
        HostResult object
    """
    result = HostResult(hostname)
    
    console.rule(f"[bold cyan]{hostname}[/bold cyan]")
    
    # Step 1: Test connectivity
    console.print(f"[cyan]Testing SSH connectivity...[/cyan]")
    if not ssh.test_connectivity(hostname):
        result.issues.append("SSH connectivity failed")
        console.print(f"[red]✗ Cannot connect to {hostname}[/red]")
        return result
    
    console.print(f"[green]✓ SSH connectivity OK[/green]")
    
    # Step 2: Detect platform
    result.info = detector.detect_host_info(hostname)
    if not result.info:
        result.issues.append("Platform detection failed")
        return result
    
    # Step 3: Determine required server version
    result.server_info = vscode_mgr.determine_server_version(result.info)
    console.print(f"[yellow]Server decision: {result.server_info.reason}[/yellow]")
    
    # Step 4: Determine workspace path
    result.workspace_path = workspace_mgr.determine_workspace_path(hostname, result.info)
    
    # Step 5: Create workspace directory
    if not workspace_mgr.create_workspace_directory(hostname, result.workspace_path):
        result.issues.append("Failed to create workspace directory")
        return result
    
    result.fixes.append("Workspace directory created/verified")
    
    # Step 6: Setup symlinks
    if not workspace_mgr.setup_all_symlinks(hostname, result.info, result.workspace_path):
        result.issues.append("Failed to setup symlinks")
        return result
    
    result.fixes.append("Symlinks configured")
    
    # Step 7: Clear locks (always do this before installation/testing)
    vscode_mgr.clear_locks(hostname)
    result.fixes.append("Cleared locks and hung processes")
    
    # Step 8: Check if server is installed
    if not vscode_mgr.is_server_installed(hostname, result.server_info.commit_id):
        console.print(f"[yellow]Server not installed, installing...[/yellow]")
        
        if not vscode_mgr.install_server(hostname, result.server_info.commit_id):
            result.issues.append("Server installation failed")
            return result
        
        result.fixes.append(f"Installed server {result.server_info.commit_id[:8]}")
    else:
        console.print(f"[green]✓ Server already installed[/green]")
    
    # Step 9: Test server functionality
    test_result = vscode_mgr.test_server_functionality(hostname, result.server_info.commit_id)
    
    if test_result['success']:
        console.print(f"[green]✓ Server is functional and ready[/green]")
        result.server_ready = True
        result.success = True
    else:
        result.issues.append(f"Server test failed: {test_result.get('error', 'Unknown error')}")
        console.print(f"[red]✗ Server test failed[/red]")
    
    return result


def main():
    """Main entry point"""
    
    # Initialize signal handler for graceful shutdown
    shutdown = get_shutdown_handler()
    
    # Load configuration
    config_mgr = get_config()
    config = config_mgr.config
    
    # Display banner
    console.print()
    console.print(Panel.fit(
        "[bold cyan]VSCode SSH Remote Verifier[/bold cyan]\n"
        "[yellow]Version 2.0.0 - Python Edition[/yellow]\n"
        "Enterprise-grade SSH Remote configuration tool",
        border_style="cyan"
    ))
    console.print()
    
    # Display configuration
    console.print("[bold]Configuration:[/bold]")
    console.print(f"  SSH Timeout: {config.get('ssh', {}).get('connection', {}).get('timeout', 30)}s")
    console.print(f"  Retry Count: {config.get('ssh', {}).get('connection', {}).get('retry_count', 3)}")
    console.print(f"  Workspace Base: {config.get('workspace', {}).get('default_base_path', '/nfs/site/disks')}")
    console.print()
    
    # Initialize components
    ssh_manager = SSHManager(config)
    detector = PlatformDetector(ssh_manager)
    vscode_manager = VSCodeServerManager(ssh_manager, detector, config)
    workspace_manager = WorkspaceManager(ssh_manager, config)
    settings_updater = VSCodeSettingsUpdater(config)
    
    # Register cleanup
    def cleanup():
        console.print("[yellow]Cleaning up...[/yellow]")
    
    shutdown.register_cleanup(cleanup)
    
    # Parse SSH config
    console.rule("[bold cyan]Step 1: Discovering SSH Hosts[/bold cyan]")
    console.print()
    
    ssh_config_path = Path(config.get('ssh', {}).get('config_path', Path.home() / '.ssh' / 'config'))
    parser = SSHConfigParser(ssh_config_path)
    
    all_hosts = parser.parse()
    
    if not all_hosts:
        console.print("[red]No SSH hosts found in config file[/red]")
        console.print(f"[yellow]Please configure hosts in: {ssh_config_path}[/yellow]")
        return 1
    
    # Apply filters from config
    filter_config = config.get('hosts', {})
    hosts = parser.get_hosts_by_filter(
        all_hosts,
        filter_list=filter_config.get('include', []) or None,
        include_pattern=filter_config.get('include_pattern', '') or None,
        exclude_pattern=filter_config.get('exclude_pattern', '') or None
    )
    
    if not hosts:
        console.print("[red]No hosts match the configured filters[/red]")
        return 1
    
    # Display discovered hosts
    table = Table(title="Discovered SSH Hosts")
    table.add_column("Host", style="cyan")
    table.add_column("Hostname", style="green")
    table.add_column("User", style="yellow")
    
    for host in hosts:
        table.add_row(host.name, host.hostname, host.user)
    
    console.print(table)
    console.print()
    
    # Process each host
    console.rule("[bold cyan]Step 2: Processing Hosts[/bold cyan]")
    console.print()
    
    all_results = {}
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=console
    ) as progress:
        task = progress.add_task("[cyan]Processing hosts...", total=len(hosts))
        
        for host in hosts:
            progress.update(task, description=f"Processing {host.name}...")
            
            result = process_host(
                host.name,
                ssh_manager,
                detector,
                vscode_manager,
                workspace_manager,
                config
            )
            
            all_results[host.name] = result
            progress.update(task, advance=1)
            console.print()
    
    # Update VSCode settings
    console.rule("[bold cyan]Step 3: Updating VSCode Settings[/bold cyan]")
    console.print()
    
    if not config.get('features', {}).get('update_vscode_settings', True):
        console.print("[yellow]VSCode settings update disabled in configuration[/yellow]")
    else:
        # Convert results for settings updater
        settings_data = {
            hostname: result.to_dict()
            for hostname, result in all_results.items()
        }
        
        settings_updater.update_host_settings(settings_data)
    
    console.print()
    
    # Generate summary
    console.rule("[bold cyan]FINAL SUMMARY[/bold cyan]")
    console.print()
    
    success_count = sum(1 for r in all_results.values() if r.success)
    failed_count = len(hosts) - success_count
    
    console.print(f"[bold]Total Hosts Processed:[/bold] {len(hosts)}")
    console.print(f"[bold green]Successful:[/bold green] {success_count}")
    console.print(f"[bold red]Failed:[/bold red] {failed_count}")
    console.print()
    
    # Detailed host summary
    for hostname in sorted(all_results.keys()):
        result = all_results[hostname]
        
        if result.success:
            console.print(f"[green]✓ {hostname}[/green]: READY FOR VSCODE")
            if result.info:
                console.print(f"    OS: {result.info.os} | GLIBC: {result.info.glibc}")
                console.print(f"    Server: {result.server_info.commit_id[:8]}... | Workspace: {result.workspace_path}")
        else:
            console.print(f"[red]✗ {hostname}[/red]: FAILED")
            for issue in result.issues:
                console.print(f"    [red]• {issue}[/red]")
        
        console.print()
    
    # Next steps guidance
    console.rule("[bold cyan]NEXT STEPS[/bold cyan]")
    console.print()
    
    if success_count == len(hosts):
        console.print("[bold green]SUCCESS![/bold green] All hosts are ready for VSCode Remote SSH!")
        console.print()
        console.print("[bold]To connect to a remote host:[/bold]")
        console.print("  1. Restart VSCode (if currently running)")
        console.print("  2. Press F1 or Ctrl+Shift+P")
        console.print("  3. Type: Remote-SSH: Connect to Host")
        console.print("  4. Select your host from the list")
        console.print()
        console.print("[bold]If connection fails:[/bold]")
        console.print("  1. Press F1 → Remote-SSH: Kill VS Code Server on Host")
        console.print("  2. Select the problematic host")
        console.print("  3. Try connecting again")
    else:
        console.print("[bold yellow]WARNING:[/bold yellow] Some hosts failed verification")
        console.print()
        console.print("[bold]Failed hosts:[/bold]")
        for hostname, result in all_results.items():
            if not result.success:
                console.print(f"  [red]• {hostname}:[/red] {', '.join(result.issues)}")
        console.print()
        console.print("[bold]Troubleshooting steps:[/bold]")
        console.print("  1. Verify SSH connectivity: ssh <hostname> 'echo OK'")
        console.print("  2. Check disk space: ssh <hostname> 'df -h ~'")
        console.print("  3. Review errors above")
        console.print("  4. Check network/firewall settings")
    
    console.print()
    
    return 0 if success_count == len(hosts) else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/yellow]")
        sys.exit(130)
    except Exception as e:
        console.print(f"\n[red]Unhandled exception: {e}[/red]")
        import traceback
        traceback.print_exc()
        sys.exit(1)

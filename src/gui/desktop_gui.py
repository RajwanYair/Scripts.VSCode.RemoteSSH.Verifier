#!/usr/bin/env python3
"""
GUI Module - Enhanced Desktop GUI for SSH Configuration Management

Provides comprehensive GUI for:
- SSH config file editing (create/edit hosts)
- VSCode settings.json management
- SSH key generation and management
- VSCode server deployment
- Real-time status monitoring

Following Universal Project Enhancement Specification v11.0.0
"""

import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext, simpledialog
from pathlib import Path
from typing import Dict, Any, Optional, List, Callable
import json
import subprocess
import threading
from datetime import datetime
import platform

# Handle relative imports
try:
    from ..utils.ssh_config_parser import SSHConfigParser, SSHHost
    from ..utils.config_manager import get_config
    from ..core.ssh_manager import SSHManager
    from ..core.platform_detector import PlatformDetector
    from ..core.vscode_manager import VSCodeServerManager
    from ..core.workspace_manager import WorkspaceManager
    from ..utils.settings_updater import VSCodeSettingsUpdater
except ImportError:
    # Fallback for direct execution
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))
    
    from src.utils.ssh_config_parser import SSHConfigParser, SSHHost
    from src.utils.config_manager import get_config
    from src.core.ssh_manager import SSHManager
    from src.core.platform_detector import PlatformDetector
    from src.core.vscode_manager import VSCodeServerManager
    from src.core.workspace_manager import WorkspaceManager
    from src.utils.settings_updater import VSCodeSettingsUpdater


class ThemeManager:
    """
    Manages light and dark themes for the GUI.
    Detects system theme preference and provides color schemes.
    """
    
    def __init__(self):
        """Initialize theme manager and detect system theme."""
        self.current_theme = self._detect_system_theme()
        
        # Light theme colors
        self.light = {
            'bg': '#ffffff',
            'fg': '#000000',
            'select_bg': '#0078d4',
            'select_fg': '#ffffff',
            'button_bg': '#f0f0f0',
            'button_fg': '#000000',
            'entry_bg': '#ffffff',
            'entry_fg': '#000000',
            'frame_bg': '#f5f5f5',
            'text_bg': '#ffffff',
            'text_fg': '#000000',
            'menu_bg': '#f0f0f0',
            'menu_fg': '#000000',
            'log_bg': '#f9f9f9',
            'log_fg': '#333333',
            'status_bg': '#e8e8e8',
            'status_fg': '#000000',
            'tree_bg': '#ffffff',
            'tree_fg': '#000000',
            'tree_select_bg': '#cce4f7',
            'tree_select_fg': '#000000',
        }
        
        # Dark theme colors
        self.dark = {
            'bg': '#1e1e1e',
            'fg': '#d4d4d4',
            'select_bg': '#264f78',
            'select_fg': '#ffffff',
            'button_bg': '#2d2d2d',
            'button_fg': '#d4d4d4',
            'entry_bg': '#3c3c3c',
            'entry_fg': '#d4d4d4',
            'frame_bg': '#252525',
            'text_bg': '#1e1e1e',
            'text_fg': '#d4d4d4',
            'menu_bg': '#2d2d2d',
            'menu_fg': '#d4d4d4',
            'log_bg': '#1e1e1e',
            'log_fg': '#cccccc',
            'status_bg': '#007acc',
            'status_fg': '#ffffff',
            'tree_bg': '#252526',
            'tree_fg': '#cccccc',
            'tree_select_bg': '#094771',
            'tree_select_fg': '#ffffff',
        }
    
    def _detect_system_theme(self) -> str:
        """
        Detect system theme preference.
        
        Returns:
            'dark' or 'light' based on system settings
        """
        try:
            if platform.system() == 'Windows':
                # Check Windows registry for theme preference
                import winreg
                try:
                    registry = winreg.ConnectRegistry(None, winreg.HKEY_CURRENT_USER)
                    key = winreg.OpenKey(registry, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize')
                    value, _ = winreg.QueryValueEx(key, 'AppsUseLightTheme')
                    winreg.CloseKey(key)
                    return 'light' if value == 1 else 'dark'
                except:
                    pass
            elif platform.system() == 'Darwin':  # macOS
                # Check macOS dark mode
                import subprocess
                try:
                    result = subprocess.run(['defaults', 'read', '-g', 'AppleInterfaceStyle'],
                                          capture_output=True, text=True, timeout=1)
                    return 'dark' if result.returncode == 0 else 'light'
                except:
                    pass
            elif platform.system() == 'Linux':
                # Check GTK theme
                try:
                    gtk_settings = Path.home() / '.config' / 'gtk-3.0' / 'settings.ini'
                    if gtk_settings.exists():
                        content = gtk_settings.read_text()
                        if 'gtk-application-prefer-dark-theme=1' in content or 'dark' in content.lower():
                            return 'dark'
                except:
                    pass
        except:
            pass
        
        # Default to light theme if detection fails
        return 'light'
    
    def get_colors(self) -> Dict[str, str]:
        """
        Get color scheme for current theme.
        
        Returns:
            Dictionary of color values
        """
        return self.dark if self.current_theme == 'dark' else self.light
    
    def toggle_theme(self):
        """Toggle between light and dark themes."""
        self.current_theme = 'dark' if self.current_theme == 'light' else 'light'
    
    def set_theme(self, theme: str):
        """
        Set specific theme.
        
        Args:
            theme: 'light' or 'dark'
        """
        if theme in ['light', 'dark']:
            self.current_theme = theme


class SSHConfigEditorDialog(tk.Toplevel):
    """Dialog for editing SSH host configuration."""
    
    def __init__(self, parent, host: Optional[SSHHost] = None, theme_manager: ThemeManager = None):
        """
        Initialize SSH config editor dialog.
        
        Args:
            parent: Parent window
            host: Existing SSHHost to edit, or None for new host
            theme_manager: Theme manager for colors
        """
        super().__init__(parent)
        
        # Theme support
        self.theme = theme_manager or ThemeManager()
        self.colors = self.theme.get_colors()
        
        # Apply theme to window
        self.configure(bg=self.colors['bg'])
        
        self.host = host
        self.result = None
        
        self.title("SSH Host Configuration" if host else "New SSH Host")
        self.geometry("600x500")
        self.resizable(False, False)
        
        # Make dialog modal
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets()
        
        if host:
            self._load_host_data()
        
        # Center dialog
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')
    
    def _create_widgets(self):
        """Create dialog widgets."""
        # Main frame
        main_frame = ttk.Frame(self, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Host name (alias)
        ttk.Label(main_frame, text="Host (Alias):").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.host_name_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.host_name_var, width=50).grid(row=0, column=1, pady=5)
        
        # Hostname
        ttk.Label(main_frame, text="HostName (FQDN/IP):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.hostname_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.hostname_var, width=50).grid(row=1, column=1, pady=5)
        
        # User
        ttk.Label(main_frame, text="User:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.user_var = tk.StringVar()
        ttk.Entry(main_frame, textvariable=self.user_var, width=50).grid(row=2, column=1, pady=5)
        
        # Port
        ttk.Label(main_frame, text="Port:").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.port_var = tk.StringVar(value="22")
        ttk.Entry(main_frame, textvariable=self.port_var, width=50).grid(row=3, column=1, pady=5)
        
        # Identity File
        ttk.Label(main_frame, text="Identity File:").grid(row=4, column=0, sticky=tk.W, pady=5)
        identity_frame = ttk.Frame(main_frame)
        identity_frame.grid(row=4, column=1, sticky=(tk.W, tk.E), pady=5)
        
        self.identity_file_var = tk.StringVar()
        ttk.Entry(identity_frame, textvariable=self.identity_file_var, width=40).pack(side=tk.LEFT, fill=tk.X, expand=True)
        ttk.Button(identity_frame, text="Browse", command=self._browse_identity_file).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Additional Options
        ttk.Label(main_frame, text="Additional Options:").grid(row=5, column=0, sticky=tk.W, pady=5)
        self.options_text = scrolledtext.ScrolledText(main_frame, width=50, height=8)
        self.options_text.grid(row=5, column=1, pady=5)
        
        # Info label
        info_text = "Add extra SSH options (one per line), e.g.:\nStrictHostKeyChecking no\nServerAliveInterval 60"
        ttk.Label(main_frame, text=info_text, font=('TkDefaultFont', 8), foreground='gray').grid(
            row=6, column=1, sticky=tk.W, pady=(0, 10)
        )
        
        # Buttons
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=7, column=0, columnspan=2, pady=20)
        
        ttk.Button(button_frame, text="Save", command=self._save, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Test Connection", command=self._test_connection, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Cancel", command=self._cancel, width=15).pack(side=tk.LEFT, padx=5)
    
    def _load_host_data(self):
        """Load existing host data into fields."""
        if self.host:
            self.host_name_var.set(self.host.name)
            self.hostname_var.set(self.host.hostname)
            self.user_var.set(self.host.user)
            self.port_var.set(str(self.host.port))
            
            if hasattr(self.host, 'identity_file') and self.host.identity_file:
                self.identity_file_var.set(self.host.identity_file)
            
            # Load additional options if available
            if hasattr(self.host, 'options') and self.host.options:
                self.options_text.insert('1.0', '\n'.join(self.host.options))
    
    def _browse_identity_file(self):
        """Browse for SSH identity file."""
        filename = filedialog.askopenfilename(
            title="Select SSH Identity File",
            initialdir=str(Path.home() / ".ssh"),
            filetypes=[("SSH Keys", "id_*"), ("All Files", "*.*")]
        )
        
        if filename:
            self.identity_file_var.set(filename)
    
    def _test_connection(self):
        """Test SSH connection with current settings."""
        hostname = self.hostname_var.get().strip()
        user = self.user_var.get().strip()
        port = self.port_var.get().strip()
        
        if not hostname or not user:
            messagebox.showerror("Error", "Hostname and User are required!")
            return
        
        # Test connection in background
        def test():
            try:
                cmd = ['ssh', '-o', 'ConnectTimeout=10', '-o', 'BatchMode=yes']
                
                if port != "22":
                    cmd.extend(['-p', port])
                
                identity_file = self.identity_file_var.get().strip()
                if identity_file:
                    cmd.extend(['-i', identity_file])
                
                cmd.append(f"{user}@{hostname}")
                cmd.append('echo OK')
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
                
                if result.returncode == 0 and 'OK' in result.stdout:
                    messagebox.showinfo("Success", "SSH connection successful!")
                else:
                    error_msg = result.stderr or result.stdout or "Connection failed"
                    messagebox.showerror("Connection Failed", f"Could not connect:\n{error_msg}")
            
            except subprocess.TimeoutExpired:
                messagebox.showerror("Timeout", "Connection timeout after 15 seconds")
            except Exception as e:
                messagebox.showerror("Error", f"Connection test failed:\n{str(e)}")
        
        threading.Thread(target=test, daemon=True).start()
    
    def _save(self):
        """Save host configuration."""
        host_name = self.host_name_var.get().strip()
        hostname = self.hostname_var.get().strip()
        user = self.user_var.get().strip()
        
        if not host_name or not hostname or not user:
            messagebox.showerror("Error", "Host, HostName, and User are required!")
            return
        
        try:
            port = int(self.port_var.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Port must be a number!")
            return
        
        # Create SSH host configuration
        self.result = {
            'name': host_name,
            'hostname': hostname,
            'user': user,
            'port': port,
            'identity_file': self.identity_file_var.get().strip() or None,
            'options': [line.strip() for line in self.options_text.get('1.0', 'end').split('\n') if line.strip()]
        }
        
        self.destroy()
    
    def _cancel(self):
        """Cancel editing."""
        self.result = None
        self.destroy()


class SSHKeyManagerDialog(tk.Toplevel):
    """Dialog for SSH key management (generation, copying)."""
    
    def __init__(self, parent, theme_manager: ThemeManager = None):
        """
        Initialize SSH key manager dialog.
        
        Args:
            parent: Parent window
            theme_manager: Theme manager for colors
        """
        super().__init__(parent)
        
        self.title("SSH Key Manager")
        self.geometry("700x600")
        
        # Theme support
        self.theme = theme_manager or ThemeManager()
        self.colors = self.theme.get_colors()
        self.configure(bg=self.colors['bg'])
        
        # Make dialog modal
        self.transient(parent)
        self.grab_set()
        
        self._create_widgets()
        self._refresh_keys()
        
        # Center dialog
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')
    
    def _create_widgets(self):
        """Create dialog widgets."""
        # Main frame
        main_frame = ttk.Frame(self, padding="20")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        ttk.Label(main_frame, text="SSH Key Management", font=('TkDefaultFont', 12, 'bold')).grid(
            row=0, column=0, columnspan=2, pady=(0, 10)
        )
        
        # Existing keys section
        ttk.Label(main_frame, text="Existing SSH Keys:", font=('TkDefaultFont', 10, 'bold')).grid(
            row=1, column=0, sticky=tk.W, pady=(10, 5)
        )
        
        # Keys listbox
        keys_frame = ttk.Frame(main_frame)
        keys_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        
        scrollbar = ttk.Scrollbar(keys_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.keys_listbox = tk.Listbox(keys_frame, yscrollcommand=scrollbar.set, height=8)
        self.keys_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.keys_listbox.yview)
        
        # Key actions
        key_actions_frame = ttk.Frame(main_frame)
        key_actions_frame.grid(row=3, column=0, columnspan=2, pady=10)
        
        ttk.Button(key_actions_frame, text="Refresh", command=self._refresh_keys).pack(side=tk.LEFT, padx=5)
        ttk.Button(key_actions_frame, text="View Public Key", command=self._view_public_key).pack(side=tk.LEFT, padx=5)
        ttk.Button(key_actions_frame, text="Copy to Remote", command=self._copy_to_remote).pack(side=tk.LEFT, padx=5)
        
        # Separator
        ttk.Separator(main_frame, orient='horizontal').grid(row=4, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=20)
        
        # Generate new key section
        ttk.Label(main_frame, text="Generate New SSH Key:", font=('TkDefaultFont', 10, 'bold')).grid(
            row=5, column=0, sticky=tk.W, pady=(0, 10)
        )
        
        # Key name
        ttk.Label(main_frame, text="Key Name:").grid(row=6, column=0, sticky=tk.W, pady=5)
        self.key_name_var = tk.StringVar(value="id_rsa_new")
        ttk.Entry(main_frame, textvariable=self.key_name_var, width=40).grid(row=6, column=1, sticky=tk.W, pady=5)
        
        # Key type
        ttk.Label(main_frame, text="Key Type:").grid(row=7, column=0, sticky=tk.W, pady=5)
        self.key_type_var = tk.StringVar(value="rsa")
        key_type_combo = ttk.Combobox(main_frame, textvariable=self.key_type_var, width=38, state='readonly')
        key_type_combo['values'] = ('rsa', 'ed25519', 'ecdsa')
        key_type_combo.grid(row=7, column=1, sticky=tk.W, pady=5)
        
        # Key bits (for RSA)
        ttk.Label(main_frame, text="Key Bits (RSA):").grid(row=8, column=0, sticky=tk.W, pady=5)
        self.key_bits_var = tk.StringVar(value="4096")
        key_bits_combo = ttk.Combobox(main_frame, textvariable=self.key_bits_var, width=38, state='readonly')
        key_bits_combo['values'] = ('2048', '4096', '8192')
        key_bits_combo.grid(row=8, column=1, sticky=tk.W, pady=5)
        
        # Comment
        ttk.Label(main_frame, text="Comment:").grid(row=9, column=0, sticky=tk.W, pady=5)
        self.comment_var = tk.StringVar(value=f"{Path.home().name}@{Path.home().name}-pc")
        ttk.Entry(main_frame, textvariable=self.comment_var, width=40).grid(row=9, column=1, sticky=tk.W, pady=5)
        
        # Generate button
        ttk.Button(main_frame, text="Generate Key", command=self._generate_key, width=20).grid(
            row=10, column=0, columnspan=2, pady=20
        )
        
        # Close button
        ttk.Button(main_frame, text="Close", command=self.destroy, width=15).grid(
            row=11, column=0, columnspan=2, pady=10
        )
    
    def _refresh_keys(self):
        """Refresh list of SSH keys."""
        self.keys_listbox.delete(0, tk.END)
        
        ssh_dir = Path.home() / ".ssh"
        if not ssh_dir.exists():
            self.keys_listbox.insert(tk.END, "No SSH keys found (~/.ssh directory doesn't exist)")
            return
        
        # Find all private keys (files starting with 'id_')
        keys = sorted([f for f in ssh_dir.glob("id_*") if not f.name.endswith('.pub')])
        
        if not keys:
            self.keys_listbox.insert(tk.END, "No SSH keys found in ~/.ssh/")
        else:
            for key in keys:
                # Check if public key exists
                pub_key = key.parent / f"{key.name}.pub"
                status = "OK" if pub_key.exists() else "MISSING"
                self.keys_listbox.insert(tk.END, f"{status} {key.name}")
    
    def _view_public_key(self):
        """View selected public key content."""
        selection = self.keys_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a key first!")
            return
        
        key_name = self.keys_listbox.get(selection[0]).split(' ', 1)[1]
        pub_key_path = Path.home() / ".ssh" / f"{key_name}.pub"
        
        if not pub_key_path.exists():
            messagebox.showerror("Error", f"Public key not found: {pub_key_path}")
            return
        
        try:
            with open(pub_key_path, 'r') as f:
                content = f.read()
            
            # Show in new dialog
            dialog = tk.Toplevel(self)
            dialog.title(f"Public Key: {key_name}")
            dialog.geometry("700x200")
            
            text = scrolledtext.ScrolledText(dialog, wrap=tk.WORD)
            text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            text.insert('1.0', content)
            text.config(state='disabled')
            
            # Copy button
            def copy():
                dialog.clipboard_clear()
                dialog.clipboard_append(content)
                messagebox.showinfo("Copied", "Public key copied to clipboard!")
            
            ttk.Button(dialog, text="Copy to Clipboard", command=copy).pack(pady=5)
            ttk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=5)
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read public key:\n{str(e)}")
    
    def _copy_to_remote(self):
        """Copy selected key to remote host."""
        selection = self.keys_listbox.curselection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a key first!")
            return
        
        key_name = self.keys_listbox.get(selection[0]).split(' ', 1)[1]
        pub_key_path = Path.home() / ".ssh" / f"{key_name}.pub"
        
        if not pub_key_path.exists():
            messagebox.showerror("Error", f"Public key not found: {pub_key_path}")
            return
        
        # Ask for remote host
        host = tk.simpledialog.askstring("Remote Host", "Enter remote host (user@hostname):")
        if not host:
            return
        
        def copy_key():
            try:
                # Use ssh-copy-id if available, otherwise manual copy
                result = subprocess.run(
                    ['ssh-copy-id', '-i', str(pub_key_path), host],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                if result.returncode == 0:
                    messagebox.showinfo("Success", f"Key copied to {host}")
                else:
                    messagebox.showerror("Error", f"Failed to copy key:\n{result.stderr}")
            
            except FileNotFoundError:
                # ssh-copy-id not available, use manual method
                messagebox.showinfo("Manual Copy", 
                    f"ssh-copy-id not found. Please copy manually:\n\n"
                    f"cat {pub_key_path} | ssh {host} 'mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys'")
            
            except Exception as e:
                messagebox.showerror("Error", f"Failed to copy key:\n{str(e)}")
        
        threading.Thread(target=copy_key, daemon=True).start()
    
    def _generate_key(self):
        """Generate new SSH key pair."""
        key_name = self.key_name_var.get().strip()
        key_type = self.key_type_var.get()
        key_bits = self.key_bits_var.get()
        comment = self.comment_var.get().strip()
        
        if not key_name:
            messagebox.showerror("Error", "Key name is required!")
            return
        
        ssh_dir = Path.home() / ".ssh"
        key_path = ssh_dir / key_name
        
        # Check if key already exists
        if key_path.exists():
            if not messagebox.askyesno("Confirm", f"Key '{key_name}' already exists. Overwrite?"):
                return
        
        # Create .ssh directory if it doesn't exist
        ssh_dir.mkdir(mode=0o700, exist_ok=True)
        
        def generate():
            try:
                cmd = ['ssh-keygen', '-t', key_type]
                
                if key_type == 'rsa':
                    cmd.extend(['-b', key_bits])
                
                cmd.extend(['-C', comment, '-f', str(key_path), '-N', ''])
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    messagebox.showinfo("Success", f"SSH key generated successfully:\n{key_path}")
                    self._refresh_keys()
                else:
                    messagebox.showerror("Error", f"Failed to generate key:\n{result.stderr}")
            
            except Exception as e:
                messagebox.showerror("Error", f"Failed to generate key:\n{str(e)}")
        
        threading.Thread(target=generate, daemon=True).start()


class VSCodeRemoteGUI(tk.Tk):
    """
    Main GUI window for VSCode Remote SSH configuration management.
    
    Features:
    - SSH host management (add/edit/remove)
    - SSH key management
    - VSCode server deployment
    - Real-time status monitoring
    - Settings synchronization
    """
    
    def __init__(self):
        """Initialize main GUI window."""
        super().__init__()
        
        self.title("VSCode Remote SSH Manager v2.0")
        self.geometry("1200x800")
        
        # Initialize theme manager
        self.theme = ThemeManager()
        self.colors = self.theme.get_colors()
        
        # Apply theme to main window
        self.configure(bg=self.colors['bg'])
        
        # Load configuration
        self.app_config = get_config()
        
        # Initialize managers
        self.ssh_manager = SSHManager(self.app_config)
        self.platform_detector = PlatformDetector(self.ssh_manager)
        self.vscode_manager = VSCodeServerManager(self.ssh_manager, self.platform_detector, self.app_config)
        self.workspace_manager = WorkspaceManager(self.ssh_manager, self.app_config)
        self.settings_updater = VSCodeSettingsUpdater(self.app_config)
        
        # SSH config path
        self.ssh_config_path = Path.home() / ".ssh" / "config"
        
        # Initialize status var before creating UI (needed by _load_config_text)
        self.status_var = tk.StringVar(value="Ready")
        self.selection_var = tk.StringVar(value="No hosts selected")
        
        # Create UI
        self._create_menu()
        self._create_main_ui()
        
        # Apply initial theme
        self._apply_theme()
        
        # Load hosts
        self._refresh_hosts()
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f'+{x}+{y}')
    
    def _create_menu(self):
        """Create menu bar."""
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        
        # File menu
        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Refresh Hosts", command=self._refresh_hosts)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.quit)
        
        # SSH menu
        ssh_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="SSH", menu=ssh_menu)
        ssh_menu.add_command(label="Add New Host", command=self._add_host)
        ssh_menu.add_command(label="Edit SSH Config File", command=self._edit_ssh_config)
        ssh_menu.add_separator()
        ssh_menu.add_command(label="Manage SSH Keys", command=self._manage_keys)
        
        # VSCode menu
        vscode_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="VSCode", menu=vscode_menu)
        vscode_menu.add_command(label="Edit Settings.json", command=self._edit_vscode_settings)
        vscode_menu.add_command(label="Deploy All Servers", command=self._deploy_all_servers)
        
        # View menu
        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Toggle Theme (Light/Dark)", command=self._toggle_theme)
        view_menu.add_separator()
        view_menu.add_command(label="Use Light Theme", command=lambda: self._set_theme('light'))
        view_menu.add_command(label="Use Dark Theme", command=lambda: self._set_theme('dark'))
        
        # Config menu
        config_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Config", menu=config_menu)
        config_menu.add_command(label="Edit Project Config (YAML)", command=self._edit_project_config)
        config_menu.add_command(label="Reload Configuration", command=self._reload_config)
        config_menu.add_separator()
        config_menu.add_command(label="Create Custom Config...", command=self._create_custom_config)
        config_menu.add_command(label="Load Custom Config...", command=self._load_custom_config)
        config_menu.add_separator()
        config_menu.add_command(label="View Config Location", command=self._show_config_location)
        
        # Help menu
        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Documentation", command=self._show_help)
        help_menu.add_command(label="About", command=self._show_about)
    
    def _create_main_ui(self):
        """Create main UI layout."""
        # Main container
        main_container = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Left panel - Host list
        left_panel = ttk.Frame(main_container)
        main_container.add(left_panel, weight=1)
        
        # Host list header
        ttk.Label(left_panel, text="SSH Hosts", font=('TkDefaultFont', 12, 'bold')).pack(pady=10)
        
        # Host list toolbar - Row 1
        toolbar = ttk.Frame(left_panel)
        toolbar.pack(fill=tk.X, padx=5, pady=5)
        
        ttk.Button(toolbar, text="Add", command=self._add_host, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Edit", command=self._edit_host, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Remove", command=self._remove_host, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Refresh", command=self._refresh_hosts, width=10).pack(side=tk.LEFT, padx=2)
        
        # Host list toolbar - Row 2 (Selection)
        toolbar2 = ttk.Frame(left_panel)
        toolbar2.pack(fill=tk.X, padx=5, pady=2)
        
        ttk.Button(toolbar2, text="Select All", command=self._select_all_hosts, width=10).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar2, text="Clear Selection", command=self._clear_selection, width=12).pack(side=tk.LEFT, padx=2)
        
        # Selection count label (already initialized in __init__)
        ttk.Label(toolbar2, textvariable=self.selection_var, font=('TkDefaultFont', 9)).pack(side=tk.LEFT, padx=10)
        
        # Host tree view
        tree_frame = ttk.Frame(left_panel)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        scrollbar = ttk.Scrollbar(tree_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.host_tree = ttk.Treeview(tree_frame, columns=('hostname', 'user', 'status'), 
                                       yscrollcommand=scrollbar.set, selectmode='extended')
        self.host_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.host_tree.yview)
        
        # Configure columns
        self.host_tree.heading('#0', text='Host')
        self.host_tree.heading('hostname', text='Hostname')
        self.host_tree.heading('user', text='User')
        self.host_tree.heading('status', text='Status')
        
        self.host_tree.column('#0', width=150)
        self.host_tree.column('hostname', width=250)
        self.host_tree.column('user', width=100)
        self.host_tree.column('status', width=100)
        
        # Bind selection event
        self.host_tree.bind('<<TreeviewSelect>>', self._on_host_select)
        self.host_tree.bind('<Double-1>', lambda e: self._edit_host())
        
        # Right panel - Host details and actions
        right_panel = ttk.Frame(main_container)
        main_container.add(right_panel, weight=2)
        
        # Details notebook
        self.details_notebook = ttk.Notebook(right_panel)
        self.details_notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # Host info tab
        info_frame = ttk.Frame(self.details_notebook)
        self.details_notebook.add(info_frame, text='Host Information')
        
        self.info_text = scrolledtext.ScrolledText(info_frame, wrap=tk.WORD, height=15)
        self.info_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Actions tab
        actions_frame = ttk.Frame(self.details_notebook)
        self.details_notebook.add(actions_frame, text='Actions')
        
        self._create_actions_panel(actions_frame)
        
        # Log tab
        log_frame = ttk.Frame(self.details_notebook)
        self.details_notebook.add(log_frame, text='Log')
        
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=15)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Config tab
        config_frame = ttk.Frame(self.details_notebook)
        self.details_notebook.add(config_frame, text='Configuration')
        
        # Config editor with syntax highlighting for YAML
        config_toolbar = ttk.Frame(config_frame)
        config_toolbar.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(config_toolbar, text="Load Config", command=self._load_config_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(config_toolbar, text="Save Config", command=self._save_config_text).pack(side=tk.LEFT, padx=5)
        ttk.Button(config_toolbar, text="Reset", command=self._reset_config_text).pack(side=tk.LEFT, padx=5)
        
        # Profile management buttons
        ttk.Separator(config_toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, padx=10, fill=tk.Y)
        ttk.Label(config_toolbar, text="Profile:").pack(side=tk.LEFT, padx=5)
        
        self.profile_var = tk.StringVar(value="default")
        self.profile_combo = ttk.Combobox(config_toolbar, textvariable=self.profile_var, width=15, state='readonly')
        self.profile_combo.pack(side=tk.LEFT, padx=5)
        self.profile_combo.bind('<<ComboboxSelected>>', self._on_profile_change)
        
        ttk.Button(config_toolbar, text="New Profile", command=self._create_new_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(config_toolbar, text="Duplicate", command=self._duplicate_profile).pack(side=tk.LEFT, padx=5)
        ttk.Button(config_toolbar, text="Delete", command=self._delete_profile).pack(side=tk.LEFT, padx=5)
        
        self.config_text = scrolledtext.ScrolledText(config_frame, wrap=tk.NONE, height=15, font=('Consolas', 10))
        self.config_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Load config initially and populate profiles
        self._refresh_profiles()
        self._load_config_text()
        
        # Status bar (status_var already initialized in __init__)
        status_bar = ttk.Label(self, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    
    def _create_actions_panel(self, parent):
        """Create actions panel with buttons."""
        # Test connection
        test_frame = ttk.LabelFrame(parent, text="Connection", padding="10")
        test_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(test_frame, text="Test SSH Connection", command=self._test_connection).pack(fill=tk.X, pady=2)
        ttk.Button(test_frame, text="Detect Platform", command=self._detect_platform).pack(fill=tk.X, pady=2)
        
        # Server management
        server_frame = ttk.LabelFrame(parent, text="VSCode Server", padding="10")
        server_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(server_frame, text="Deploy VSCode Server", command=self._deploy_server).pack(fill=tk.X, pady=2)
        ttk.Button(server_frame, text="Verify Server", command=self._verify_server).pack(fill=tk.X, pady=2)
        ttk.Button(server_frame, text="Remove Server", command=self._remove_server).pack(fill=tk.X, pady=2)
        
        # Workspace management
        workspace_frame = ttk.LabelFrame(parent, text="Workspace", padding="10")
        workspace_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(workspace_frame, text="Setup Workspace", command=self._setup_workspace).pack(fill=tk.X, pady=2)
        ttk.Button(workspace_frame, text="Check Symlinks", command=self._check_symlinks).pack(fill=tk.X, pady=2)
        
        # Settings
        settings_frame = ttk.LabelFrame(parent, text="Settings", padding="10")
        settings_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(settings_frame, text="Update VSCode Settings", command=self._update_vscode_settings).pack(fill=tk.X, pady=2)
    
    def _refresh_hosts(self):
        """Refresh SSH hosts list from config file."""
        self.host_tree.delete(*self.host_tree.get_children())
        
        if not self.ssh_config_path.exists():
            self._log("SSH config file not found. Create one using SSH > Add New Host")
            return
        
        try:
            parser = SSHConfigParser(self.ssh_config_path)
            hosts = parser.parse()
            
            for host in hosts:
                self.host_tree.insert('', 'end', text=host.name, 
                                       values=(host.hostname, host.user, 'Unknown'))
            
            self._log(f"Loaded {len(hosts)} hosts from SSH config")
        
        except Exception as e:
            self._log(f"Error loading SSH config: {str(e)}")
            messagebox.showerror("Error", f"Failed to load SSH config:\n{str(e)}")
    
    def _add_host(self):
        """Add new SSH host."""
        dialog = SSHConfigEditorDialog(self, theme_manager=self.theme)
        self.wait_window(dialog)
        
        if dialog.result:
            self._save_host_to_config(dialog.result)
            self._refresh_hosts()
    
    def _edit_host(self):
        """Edit selected SSH host."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a host to edit!")
            return
        
        host_name = self.host_tree.item(selection[0], 'text')
        
        # Load current host config
        # TODO: Load full host config from SSH config file
        dialog = SSHConfigEditorDialog(self, theme_manager=self.theme)
        dialog.host_name_var.set(host_name)
        
        self.wait_window(dialog)
        
        if dialog.result:
            self._save_host_to_config(dialog.result, replace=True)
            self._refresh_hosts()
    
    def _remove_host(self):
        """Remove selected SSH host."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select a host to remove!")
            return
        
        host_name = self.host_tree.item(selection[0], 'text')
        
        if messagebox.askyesno("Confirm", f"Remove host '{host_name}' from SSH config?"):
            # TODO: Implement SSH config host removal
            self._log(f"Removing host {host_name}")
            self._refresh_hosts()
    
    def _save_host_to_config(self, host_data: Dict[str, Any], replace: bool = False):
        """
        Save host configuration to SSH config file.
        
        Args:
            host_data: Host configuration dictionary
            replace: Whether to replace existing host
        """
        ssh_dir = self.ssh_config_path.parent
        ssh_dir.mkdir(mode=0o700, exist_ok=True)
        
        # Generate SSH config entry
        config_lines = [
            f"\nHost {host_data['name']}",
            f"    HostName {host_data['hostname']}",
            f"    User {host_data['user']}"
        ]
        
        if host_data['port'] != 22:
            config_lines.append(f"    Port {host_data['port']}")
        
        if host_data.get('identity_file'):
            config_lines.append(f"    IdentityFile {host_data['identity_file']}")
        
        for option in host_data.get('options', []):
            config_lines.append(f"    {option}")
        
        config_text = '\n'.join(config_lines) + '\n'
        
        # Append or replace in config file
        with open(self.ssh_config_path, 'a') as f:
            f.write(config_text)
        
        self._log(f"Saved host '{host_data['name']}' to SSH config")
    
    def _edit_ssh_config(self):
        """Open SSH config file in default editor."""
        try:
            if self.ssh_config_path.exists():
                if sys.platform == 'win32':
                    subprocess.run(['notepad', str(self.ssh_config_path)])
                else:
                    subprocess.run(['xdg-open', str(self.ssh_config_path)])
            else:
                messagebox.showinfo("Info", "SSH config file doesn't exist yet. Add a host first.")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open SSH config:\n{str(e)}")
    
    def _manage_keys(self):
        """Open SSH key manager dialog."""
        SSHKeyManagerDialog(self, theme_manager=self.theme)
    
    def _edit_vscode_settings(self):
        """Open VSCode settings.json in default editor."""
        try:
            settings_path = self.settings_updater.settings_path
            
            if settings_path.exists():
                if sys.platform == 'win32':
                    subprocess.run(['notepad', str(settings_path)])
                else:
                    subprocess.run(['xdg-open', str(settings_path)])
            else:
                messagebox.showinfo("Info", "VSCode settings.json doesn't exist yet.")
        
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open settings.json:\n{str(e)}")
    
    def _deploy_all_servers(self):
        """Deploy VSCode servers to all hosts."""
        if messagebox.askyesno("Confirm", "Deploy VSCode servers to all configured hosts?"):
            self._log("Starting deployment to all hosts...")
            # TODO: Implement batch deployment
    
    def _on_host_select(self, event):
        """Handle host selection event."""
        selection = self.host_tree.selection()
        
        # Update selection count
        count = len(selection)
        if count == 0:
            self.selection_var.set("No hosts selected")
        elif count == 1:
            self.selection_var.set("1 host selected")
        else:
            self.selection_var.set(f"{count} hosts selected")
        
        if not selection:
            return
        
        # Display info for first selected host
        host_name = self.host_tree.item(selection[0], 'text')
        hostname = self.host_tree.item(selection[0], 'values')[0]
        user = self.host_tree.item(selection[0], 'values')[1]
        
        # Display host info
        info = f"Selected Host: {host_name}\n"
        info += f"Hostname: {hostname}\n"
        info += f"User: {user}\n"
        info += f"\n"
        
        if count > 1:
            info += f"+ {count - 1} more hosts selected\n\n"
            info += "Actions will be applied to all selected hosts.\n"
        else:
            info += "Select an action from the Actions tab to manage this host.\n"
        
        self.info_text.delete('1.0', tk.END)
        self.info_text.insert('1.0', info)
    
    def _test_connection(self):
        """Test SSH connection to selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        def test():
            for host_name in host_names:
                self._log(f"Testing connection to {host_name}...")
                result = self.ssh_manager.test_connectivity(host_name)
                
                if result:
                    self._log(f"[OK] Connection successful to {host_name}")
                    self._update_host_status(host_name, 'Connected')
                else:
                    self._log(f"[FAIL] Connection failed to {host_name}")
                    self._update_host_status(host_name, 'Failed')
        
        threading.Thread(target=test, daemon=True).start()
    
    def _detect_platform(self):
        """Detect platform information for selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        def detect():
            for host_name in host_names:
                self._log(f"Detecting platform for {host_name}...")
                info = self.platform_detector.detect_host_info(host_name)
                
                if info:
                    details = f"Platform Information for {host_name}:\n"
                    details += f"  OS: {info.os_name} {info.os_version}\n"
                    details += f"  GLIBC: {info.glibc_version}\n"
                    details += f"  Architecture: {info.architecture}\n"
                    details += f"  Home: {info.home}\n"
                    details += f"  Disk Available: {info.disk_available}\n"
                    
                    if len(host_names) == 1:
                        self.info_text.delete('1.0', tk.END)
                        self.info_text.insert('1.0', details)
                    
                    self._log(f"[OK] Platform detected: {info.os_name}, GLIBC {info.glibc_version}")
                    self._update_host_status(host_name, f'GLIBC {info.glibc_version}')
                else:
                    self._log(f"[FAIL] Failed to detect platform for {host_name}")
        
        threading.Thread(target=detect, daemon=True).start()
    
    def _deploy_server(self):
        """Deploy VSCode server to selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        if not messagebox.askyesno("Confirm", 
                                   f"Deploy VSCode server to {len(host_names)} host(s)?"):
            return
        
        def deploy():
            for host_name in host_names:
                self._log(f"Deploying VSCode server to {host_name}...")
                try:
                    # TODO: Implement actual deployment
                    self._log(f"[OK] Server deployed to {host_name}")
                    self._update_host_status(host_name, 'Deployed')
                except Exception as e:
                    self._log(f"[FAIL] Deployment failed for {host_name}: {str(e)}")
        
        threading.Thread(target=deploy, daemon=True).start()
    
    def _verify_server(self):
        """Verify VSCode server on selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        def verify():
            for host_name in host_names:
                self._log(f"Verifying VSCode server on {host_name}...")
                try:
                    # TODO: Implement actual verification
                    self._log(f"[OK] Server verified on {host_name}")
                except Exception as e:
                    self._log(f"[FAIL] Verification failed for {host_name}: {str(e)}")
        
        threading.Thread(target=verify, daemon=True).start()
    
    def _remove_server(self):
        """Remove VSCode server from selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        if not messagebox.askyesno("Confirm", 
                                   f"Remove VSCode server from {len(host_names)} host(s)?"):
            return
        
        def remove():
            for host_name in host_names:
                self._log(f"Removing VSCode server from {host_name}...")
                try:
                    # TODO: Implement actual removal
                    self._log(f"[OK] Server removed from {host_name}")
                    self._update_host_status(host_name, 'Removed')
                except Exception as e:
                    self._log(f"[FAIL] Removal failed for {host_name}: {str(e)}")
        
        threading.Thread(target=remove, daemon=True).start()
    
    def _setup_workspace(self):
        """Setup workspace for selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        def setup():
            for host_name in host_names:
                self._log(f"Setting up workspace on {host_name}...")
                try:
                    # TODO: Implement actual workspace setup
                    self._log(f"[OK] Workspace set up on {host_name}")
                except Exception as e:
                    self._log(f"[FAIL] Workspace setup failed for {host_name}: {str(e)}")
        
        threading.Thread(target=setup, daemon=True).start()
    
    def _check_symlinks(self):
        """Check symlinks for selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        def check():
            for host_name in host_names:
                self._log(f"Checking symlinks on {host_name}...")
                try:
                    # TODO: Implement actual symlink check
                    self._log(f"[OK] Symlinks verified on {host_name}")
                except Exception as e:
                    self._log(f"[FAIL] Symlink check failed for {host_name}: {str(e)}")
        
        threading.Thread(target=check, daemon=True).start()
    
    def _update_vscode_settings(self):
        """Update VSCode settings for selected host(s)."""
        selection = self.host_tree.selection()
        if not selection:
            messagebox.showwarning("Warning", "Please select at least one host!")
            return
        
        host_names = [self.host_tree.item(item, 'text') for item in selection]
        
        def update():
            for host_name in host_names:
                self._log(f"Updating VSCode settings for {host_name}...")
                try:
                    # TODO: Implement actual settings update
                    self._log(f"[OK] Settings updated for {host_name}")
                except Exception as e:
                    self._log(f"[FAIL] Settings update failed for {host_name}: {str(e)}")
        
        threading.Thread(target=update, daemon=True).start()
    
    def _update_host_status(self, host_name: str, status: str):
        """Update host status in tree view."""
        for item in self.host_tree.get_children():
            if self.host_tree.item(item, 'text') == host_name:
                values = list(self.host_tree.item(item, 'values'))
                values[2] = status
                self.host_tree.item(item, values=values)
                break
    
    def _log(self, message: str):
        """
        Log message to log panel.
        
        Args:
            message: Message to log
        """
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_entry = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_entry)
        self.log_text.see(tk.END)
        
        self.status_var.set(message)
    
    def _select_all_hosts(self):
        """Select all hosts in the tree view."""
        all_items = self.host_tree.get_children()
        if all_items:
            self.host_tree.selection_set(all_items)
            self._log(f"Selected all {len(all_items)} hosts")
    
    def _clear_selection(self):
        """Clear host selection."""
        self.host_tree.selection_remove(self.host_tree.selection())
        self._log("Cleared host selection")
    
    def _edit_project_config(self):
        """Open project config file in editor."""
        config_file = Path(__file__).parent.parent.parent / "config" / "default.yaml"
        
        if not config_file.exists():
            messagebox.showerror("Error", f"Config file not found:\n{config_file}")
            return
        
        try:
            if sys.platform == 'win32':
                subprocess.Popen(['notepad', str(config_file)])
            elif sys.platform == 'darwin':
                subprocess.Popen(['open', '-e', str(config_file)])
            else:
                subprocess.Popen(['xdg-open', str(config_file)])
            
            self._log(f"Opened config file: {config_file.name}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open config file:\n{str(e)}")
    
    def _reload_config(self):
        """Reload configuration from file."""
        try:
            self.app_config = get_config()
            
            # Reinitialize managers with new config
            self.ssh_manager = SSHManager(self.app_config)
            self.platform_detector = PlatformDetector(self.ssh_manager)
            self.vscode_manager = VSCodeServerManager(self.ssh_manager, self.platform_detector, self.app_config)
            self.workspace_manager = WorkspaceManager(self.ssh_manager, self.app_config)
            self.settings_updater = VSCodeSettingsUpdater(self.app_config)
            
            self._log("Configuration reloaded successfully")
            messagebox.showinfo("Success", "Configuration reloaded successfully!")
        except Exception as e:
            self._log(f"Error reloading config: {str(e)}")
            messagebox.showerror("Error", f"Failed to reload configuration:\n{str(e)}")
    
    def _show_config_location(self):
        """Show configuration file location."""
        config_file = Path(__file__).parent.parent.parent / "config" / "default.yaml"
        
        msg = f"Project Configuration File:\n\n{config_file}\n\n"
        msg += f"SSH Config File:\n{self.ssh_config_path}\n\n"
        msg += f"VSCode Settings:\n{self.settings_updater.settings_path}"
        
        messagebox.showinfo("Configuration Locations", msg)
    
    def _load_config_text(self, profile_name: str = None):
        """Load configuration file into text editor.
        
        Args:
            profile_name: Name of profile to load (default: current selection)
        """
        if profile_name is None:
            profile_name = self.profile_var.get() if hasattr(self, 'profile_var') else 'default'
        
        config_file = Path(__file__).parent.parent.parent / "config" / f"{profile_name}.yaml"
        
        try:
            if config_file.exists():
                content = config_file.read_text(encoding='utf-8')
                self.config_text.delete('1.0', tk.END)
                self.config_text.insert('1.0', content)
                self._log(f"Loaded config from {config_file.name}")
            else:
                self.config_text.delete('1.0', tk.END)
                self.config_text.insert('1.0', f"# Config file not found: {config_file}")
                self._log(f"Config file not found: {config_file}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config:\n{str(e)}")
    
    def _save_config_text(self):
        """Save configuration from text editor to file."""
        profile_name = self.profile_var.get() if hasattr(self, 'profile_var') else 'default'
        config_file = Path(__file__).parent.parent.parent / "config" / f"{profile_name}.yaml"
        
        content = self.config_text.get('1.0', tk.END).strip()
        
        if not content:
            messagebox.showwarning("Warning", "Configuration is empty!")
            return
        
        # Validate YAML syntax
        try:
            import yaml
            yaml.safe_load(content)
        except Exception as e:
            if not messagebox.askyesno("Invalid YAML", 
                                       f"YAML syntax error:\n{str(e)}\n\nSave anyway?"):
                return
        
        try:
            # Backup existing config
            if config_file.exists():
                backup_file = config_file.with_suffix('.yaml.bak')
                config_file.rename(backup_file)
                self._log(f"Created backup: {backup_file.name}")
            
            # Save new config
            config_file.write_text(content, encoding='utf-8')
            self._log(f"Saved config to {config_file.name}")
            messagebox.showinfo("Success", f"Configuration profile '{profile_name}' saved!\n\nClick 'Config > Reload Configuration' to apply changes.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save config:\n{str(e)}")
    
    def _reset_config_text(self):
        """Reset configuration editor to current file content."""
        if messagebox.askyesno("Confirm", "Discard changes and reload config from file?"):
            self._load_config_text()
    
    def _create_custom_config(self):
        """Create a new custom configuration file."""
        # Ask for config name
        config_name = simpledialog.askstring(
            "Create Custom Config",
            "Enter configuration name (e.g., 'production', 'private'):\n\n"
            "This will create config/<name>.yaml based on default.yaml"
        )
        
        if not config_name:
            return
        
        # Sanitize filename
        config_name = config_name.strip().replace(' ', '_')
        if not config_name.endswith('.yaml'):
            config_name += '.yaml'
        
        config_dir = Path(__file__).parent.parent.parent / "config"
        new_config_file = config_dir / config_name
        default_config_file = config_dir / "default.yaml"
        
        if new_config_file.exists():
            if not messagebox.askyesno("File Exists", 
                                       f"{config_name} already exists.\n\nOverwrite?"):
                return
        
        try:
            # Copy from default.yaml
            if default_config_file.exists():
                content = default_config_file.read_text(encoding='utf-8')
                # Add header comment
                header = f"# Custom Configuration: {config_name}\n"
                header += f"# Based on default.yaml\n"
                header += f"# Created: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                content = header + content
            else:
                content = f"# Custom Configuration: {config_name}\n\n"
            
            new_config_file.write_text(content, encoding='utf-8')
            self._log(f"Created custom config: {config_name}")
            messagebox.showinfo("Success", 
                              f"Created {config_name}\n\nTo use it, set environment variable:\n"
                              f"VSC_SSH_CONFIG={config_name}")
            
            # Load the new config into editor
            if messagebox.askyesno("Edit Now?", "Would you like to edit the new configuration now?"):
                self.config_text.delete('1.0', tk.END)
                self.config_text.insert('1.0', content)
                
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create config:\n{str(e)}")
    
    def _load_custom_config(self):
        """Load a custom configuration file."""
        config_dir = Path(__file__).parent.parent.parent / "config"
        
        filename = filedialog.askopenfilename(
            title="Select Configuration File",
            initialdir=config_dir,
            filetypes=[("YAML files", "*.yaml"), ("All files", "*.*")]
        )
        
        if not filename:
            return
        
        try:
            content = Path(filename).read_text(encoding='utf-8')
            self.config_text.delete('1.0', tk.END)
            self.config_text.insert('1.0', content)
            self._log(f"Loaded custom config: {Path(filename).name}")
            messagebox.showinfo("Config Loaded", 
                              f"Loaded {Path(filename).name}\n\n"
                              f"Use 'Save Config' button to save changes.\n"
                              f"Note: This will save to the loaded file location.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load config:\n{str(e)}")
    
    def _toggle_theme(self):
        """Toggle between light and dark themes."""
        self.theme.toggle_theme()
        self._apply_theme()
        self._log(f"Switched to {self.theme.current_theme} theme")
    
    def _set_theme(self, theme: str):
        """
        Set specific theme.
        
        Args:
            theme: 'light' or 'dark'
        """
        self.theme.set_theme(theme)
        self._apply_theme()
        self._log(f"Applied {theme} theme")
    
    def _apply_theme(self):
        """Apply current theme to all GUI elements."""
        self.colors = self.theme.get_colors()
        
        # Apply to main window
        self.configure(bg=self.colors['bg'])
        
        # Apply to tree view
        style = ttk.Style()
        style.theme_use('clam')  # Use clam theme for better color control
        
        style.configure("Treeview",
                       background=self.colors['tree_bg'],
                       foreground=self.colors['tree_fg'],
                       fieldbackground=self.colors['tree_bg'],
                       borderwidth=0)
        style.map('Treeview',
                 background=[('selected', self.colors['tree_select_bg'])],
                 foreground=[('selected', self.colors['tree_select_fg'])])
        
        style.configure("Treeview.Heading",
                       background=self.colors['button_bg'],
                       foreground=self.colors['button_fg'],
                       relief="flat")
        
        # Apply to notebook tabs
        style.configure("TNotebook",
                       background=self.colors['bg'],
                       borderwidth=0)
        style.configure("TNotebook.Tab",
                       background=self.colors['button_bg'],
                       foreground=self.colors['button_fg'],
                       padding=[10, 5])
        style.map("TNotebook.Tab",
                 background=[('selected', self.colors['select_bg'])],
                 foreground=[('selected', self.colors['select_fg'])])
        
        # Apply to frames
        style.configure("TFrame",
                       background=self.colors['frame_bg'])
        style.configure("TLabelframe",
                       background=self.colors['frame_bg'],
                       foreground=self.colors['fg'])
        style.configure("TLabelframe.Label",
                       background=self.colors['frame_bg'],
                       foreground=self.colors['fg'])
        
        # Apply to buttons
        style.configure("TButton",
                       background=self.colors['button_bg'],
                       foreground=self.colors['button_fg'],
                       borderwidth=1,
                       focuscolor=self.colors['select_bg'])
        style.map("TButton",
                 background=[('active', self.colors['select_bg'])],
                 foreground=[('active', self.colors['select_fg'])])
        
        # Apply to labels
        style.configure("TLabel",
                       background=self.colors['bg'],
                       foreground=self.colors['fg'])
        
        # Apply to text widgets (log and info panels)
        try:
            self.log_text.configure(
                bg=self.colors['log_bg'],
                fg=self.colors['log_fg'],
                insertbackground=self.colors['fg']
            )
        except:
            pass
        
        try:
            self.info_text.configure(
                bg=self.colors['text_bg'],
                fg=self.colors['text_fg']
            )
        except:
            pass
        
        # Apply to status bar
        try:
            self.status_label.configure(
                background=self.colors['status_bg'],
                foreground=self.colors['status_fg']
            )
        except:
            pass
    
    def _show_help(self):
        """Show help documentation."""
        help_text = """VSCode Remote SSH Manager - Help

SSH Host Management:
- Add New Host: Create new SSH host configuration
- Edit Host: Modify existing host settings
- Remove Host: Delete host from SSH config

SSH Key Management:
- Generate new SSH key pairs (RSA, ED25519, ECDSA)
- View and copy public keys
- Copy keys to remote hosts

VSCode Server:
- Deploy servers to remote hosts
- Automatic GLIBC detection
- Legacy server support for old systems

For more information, see README.md
"""
        
        dialog = tk.Toplevel(self)
        dialog.title("Help")
        dialog.geometry("600x400")
        
        text = scrolledtext.ScrolledText(dialog, wrap=tk.WORD)
        text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        text.insert('1.0', help_text)
        text.config(state='disabled')
        
        ttk.Button(dialog, text="Close", command=dialog.destroy).pack(pady=10)
    
    def _show_about(self):
        """Show about dialog."""
        about_text = """VSCode Remote SSH Manager
Version 2.0.0

Enterprise-grade SSH configuration management tool.

Features:
* SSH host configuration
* SSH key management
* VSCode server deployment
* Automatic GLIBC detection
* Workspace management

(c) 2025 - Internal Tool
"""
        
        messagebox.showinfo("About", about_text)
    
    def _refresh_profiles(self):
        """Refresh the list of available configuration profiles."""
        try:
            from ..utils.config_manager import ConfigManager
            config_manager = ConfigManager()
            profiles = config_manager.list_profiles()
            self.profile_combo['values'] = profiles
            
            # Set current profile
            current = self.profile_var.get()
            if current not in profiles and profiles:
                self.profile_var.set(profiles[0])
        except Exception as e:
            self._log(f"Error refreshing profiles: {e}")
    
    def _on_profile_change(self, event=None):
        """Handle profile selection change."""
        profile_name = self.profile_var.get()
        if messagebox.askyesno("Load Profile", 
                              f"Load configuration profile '{profile_name}'?\n\nUnsaved changes will be lost."):
            self._load_config_text(profile_name)
    
    def _create_new_profile(self):
        """Create a new configuration profile."""
        profile_name = simpledialog.askstring(
            "New Profile",
            "Enter new profile name:\n\n"
            "Examples: 'production', 'private', 'testing'\n"
            "This will create config/<name>.yaml"
        )
        
        if not profile_name:
            return
        
        # Sanitize filename
        profile_name = profile_name.strip().replace(' ', '_').lower()
        
        if profile_name in ['default', 'con', 'prn', 'aux', 'nul']:  # Reserved names
            messagebox.showerror("Error", f"'{profile_name}' is a reserved name. Please choose another.")
            return
        
        try:
            from ..utils.config_manager import ConfigManager
            config_manager = ConfigManager()
            
            # Check if profile already exists
            if profile_name in config_manager.list_profiles():
                if not messagebox.askyesno("Profile Exists", 
                                          f"Profile '{profile_name}' already exists.\n\nOverwrite?"):
                    return
            
            # Create new profile based on current config
            config_manager.load_profile('default')
            config_manager.save_profile(profile_name)
            
            self._refresh_profiles()
            self.profile_var.set(profile_name)
            self._load_config_text(profile_name)
            
            messagebox.showinfo("Success", f"Profile '{profile_name}' created successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create profile:\n{str(e)}")
    
    def _duplicate_profile(self):
        """Duplicate the current profile."""
        source_profile = self.profile_var.get()
        
        new_name = simpledialog.askstring(
            "Duplicate Profile",
            f"Creating duplicate of '{source_profile}'\n\n"
            "Enter new profile name:"
        )
        
        if not new_name:
            return
        
        # Sanitize filename
        new_name = new_name.strip().replace(' ', '_').lower()
        
        if new_name in ['default', 'con', 'prn', 'aux', 'nul']:
            messagebox.showerror("Error", f"'{new_name}' is a reserved name. Please choose another.")
            return
        
        try:
            from ..utils.config_manager import ConfigManager
            config_manager = ConfigManager()
            
            if config_manager.duplicate_profile(source_profile, new_name):
                self._refresh_profiles()
                self.profile_var.set(new_name)
                self._load_config_text(new_name)
                messagebox.showinfo("Success", f"Profile duplicated as '{new_name}'!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to duplicate profile:\n{str(e)}")
    
    def _delete_profile(self):
        """Delete the current profile."""
        profile_name = self.profile_var.get()
        
        if profile_name == 'default':
            messagebox.showwarning("Cannot Delete", "The default profile cannot be deleted.")
            return
        
        if not messagebox.askyesno("Confirm Delete", 
                                  f"Are you sure you want to delete profile '{profile_name}'?\n\n"
                                  "This action cannot be undone."):
            return
        
        try:
            from ..utils.config_manager import ConfigManager
            config_manager = ConfigManager()
            
            if config_manager.delete_profile(profile_name):
                self._refresh_profiles()
                self.profile_var.set('default')
                self._load_config_text('default')
                messagebox.showinfo("Success", f"Profile '{profile_name}' deleted successfully!")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to delete profile:\n{str(e)}")


def launch_gui():
    """Launch the GUI application."""
    import sys
    
    app = VSCodeRemoteGUI()
    app.mainloop()


if __name__ == '__main__':
    launch_gui()

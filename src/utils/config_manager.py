#!/usr/bin/env python3
"""
Configuration Manager

YAML-based configuration with environment variable substitution.
Implements hierarchical configuration merging.

Following Universal Project Enhancement Specification.
"""

import os
import yaml
import re
from pathlib import Path
from typing import Any, Dict, Optional, List
from src.utils.output import Console

console = Console()


class ConfigManager:
    """
    Manages YAML-based configuration with environment variable substitution.
    
    Features:
    - Hierarchical configuration (default -> environment-specific -> user)
    - Environment variable substitution (${VAR:default})
    - Platform-specific path handling
    - Configuration validation
    """
    
    def __init__(self, config_dir: Optional[Path] = None):
        """
        Initialize configuration manager.
        
        Args:
            config_dir: Directory containing config files (default: ./config)
        """
        if config_dir is None:
            # Find config directory relative to this file
            current_file = Path(__file__).resolve()
            project_root = current_file.parent.parent.parent
            config_dir = project_root / "config"
            
        self.config_dir = Path(config_dir)
        self.config: Dict[str, Any] = {}
        
    def load(self, config_file: str = "default.yaml") -> Dict[str, Any]:
        """
        Load configuration from YAML file with environment variable substitution.
        
        Args:
            config_file: Config file name (default: default.yaml)
            
        Returns:
            Loaded configuration dictionary
        """
        config_path = self.config_dir / config_file
        
        if not config_path.exists():
            console.print(f"[yellow]Warning: Config file not found: {config_path}[/yellow]")
            return {}
            
        try:
            with open(config_path, 'r') as f:
                raw_config = yaml.safe_load(f)
                
            # Substitute environment variables
            self.config = self._substitute_env_vars(raw_config)
            
            # Platform-specific path adjustments
            self._adjust_paths()
            
            return self.config
            
        except Exception as e:
            console.print(f"[red]Error loading config: {e}[/red]")
            return {}
            
    def _substitute_env_vars(self, obj: Any) -> Any:
        """
        Recursively substitute environment variables in configuration.
        
        Supports ${VAR} and ${VAR:default} syntax.
        """
        if isinstance(obj, dict):
            return {k: self._substitute_env_vars(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._substitute_env_vars(item) for item in obj]
        elif isinstance(obj, str):
            return self._substitute_string(obj)
        else:
            return obj
            
    def _substitute_string(self, value: str) -> str:
        """Substitute environment variables in a string"""
        # Pattern: ${VAR} or ${VAR:default}
        pattern = r'\$\{([^}:]+)(?::([^}]*))?\}'
        
        def replacer(match):
            var_name = match.group(1)
            default_value = match.group(2) if match.group(2) is not None else ''
            
            # Check environment variable
            env_value = os.environ.get(var_name)
            if env_value is not None:
                return env_value
                
            # Handle special variables
            if var_name == 'HOME':
                return str(Path.home())
            elif var_name == 'USERPROFILE':
                return os.environ.get('USERPROFILE', str(Path.home()))
            elif var_name == 'APPDATA':
                if os.name == 'nt':
                    return os.environ.get('APPDATA', '')
                else:
                    return str(Path.home() / '.config')
                    
            return default_value
            
        return re.sub(pattern, replacer, value)
        
    def _adjust_paths(self):
        """Adjust paths for current platform"""
        if os.name == 'nt':  # Windows
            # Adjust SSH config path
            if 'ssh' in self.config and 'config_path' in self.config['ssh']:
                ssh_config = self.config['ssh']['config_path']
                if '~' in ssh_config:
                    ssh_config = ssh_config.replace('~', str(Path.home()))
                if '/' in ssh_config and ':' not in ssh_config:  # Unix path
                    ssh_config = ssh_config.replace('/', '\\')
                self.config['ssh']['config_path'] = ssh_config
                
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value using dot-notation path.
        
        Args:
            key_path: Dot-separated path (e.g., 'ssh.connection.timeout')
            default: Default value if key not found
            
        Returns:
            Configuration value or default
        """
        keys = key_path.split('.')
        value = self.config
        
        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default
                
        return value
        
    def set(self, key_path: str, value: Any):
        """
        Set configuration value using dot-notation path.
        
        Args:
            key_path: Dot-separated path (e.g., 'ssh.connection.timeout')
            value: Value to set
        """
        keys = key_path.split('.')
        config = self.config
        
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
            
        config[keys[-1]] = value
        
    def save(self, config_file: str = "user.yaml", config_data: Optional[Dict[str, Any]] = None):
        """
        Save configuration to YAML file.
        
        Args:
            config_file: Config file name to save to
            config_data: Configuration data to save (uses current config if None)
        """
        config_path = self.config_dir / config_file
        config_to_save = config_data if config_data is not None else self.config
        
        try:
            with open(config_path, 'w') as f:
                yaml.safe_dump(config_to_save, f, default_flow_style=False, sort_keys=False)
            console.print(f"[green]Configuration saved to {config_path}[/green]")
        except Exception as e:
            console.print(f"[red]Error saving config: {e}[/red]")
            
    def load_profile(self, profile_name: str = "default") -> Dict[str, Any]:
        """
        Load configuration profile by name.
        
        Args:
            profile_name: Name of the profile to load (default: "default")
            
        Returns:
            Loaded configuration dictionary
        """
        config_file = f"{profile_name}.yaml"
        return self.load(config_file)
        
    def save_profile(self, profile_name: str, config_data: Optional[Dict[str, Any]] = None):
        """
        Save configuration as a named profile.
        
        Args:
            profile_name: Name of the profile to save
            config_data: Configuration data to save (uses current config if None)
        """
        config_file = f"{profile_name}.yaml"
        config_to_save = config_data if config_data is not None else self.config
        self.save(config_file, config_to_save)
        
    def list_profiles(self) -> List[str]:
        """
        List all available configuration profiles.
        
        Returns:
            List of profile names
        """
        yaml_files = list(self.config_dir.glob("*.yaml"))
        return [f.stem for f in yaml_files]
        
    def duplicate_profile(self, source_profile: str, target_profile: str) -> bool:
        """
        Duplicate an existing profile with a new name.
        
        Args:
            source_profile: Name of the source profile to copy
            target_profile: Name of the new profile
            
        Returns:
            True if successful, False otherwise
        """
        try:
            source_config = self.load_profile(source_profile)
            if source_config:
                self.save_profile(target_profile, source_config)
                console.print(f"[green]Profile '{source_profile}' duplicated as '{target_profile}'[/green]")
                return True
            else:
                console.print(f"[red]Source profile '{source_profile}' not found[/red]")
                return False
        except Exception as e:
            console.print(f"[red]Error duplicating profile: {e}[/red]")
            return False
            
    def delete_profile(self, profile_name: str) -> bool:
        """
        Delete a configuration profile.
        
        Args:
            profile_name: Name of the profile to delete
            
        Returns:
            True if successful, False otherwise
        """
        if profile_name == "default":
            console.print("[red]Cannot delete default profile[/red]")
            return False
            
        try:
            config_file = self.config_dir / f"{profile_name}.yaml"
            if config_file.exists():
                config_file.unlink()
                console.print(f"[green]Profile '{profile_name}' deleted[/green]")
                return True
            else:
                console.print(f"[yellow]Profile '{profile_name}' not found[/yellow]")
                return False
        except Exception as e:
            console.print(f"[red]Error deleting profile: {e}[/red]")
            return False
            
    def merge(self, other_config: Dict[str, Any]):
        """
        Merge another configuration dictionary into this one.
        
        Args:
            other_config: Configuration dictionary to merge
        """
        self.config = self._deep_merge(self.config, other_config)
        
    def _deep_merge(self, base: Dict, update: Dict) -> Dict:
        """Deep merge two dictionaries"""
        result = base.copy()
        
        for key, value in update.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
                
        return result


# Global config manager instance
_config_manager: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """Get or create global configuration manager"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
        _config_manager.load()
    return _config_manager

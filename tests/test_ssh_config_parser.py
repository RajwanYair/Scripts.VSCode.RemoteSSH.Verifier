"""
Unit tests for SSH Config Parser module.

Tests parsing of SSH configuration files.
"""

import pytest
from pathlib import Path

from src.utils.ssh_config_parser import SSHConfigParser, SSHHost


class TestSSHConfigParser:
    """Test suite for SSHConfigParser class."""
    
    def test_parse_valid_config(self, temp_ssh_config):
        """Test parsing a valid SSH config file."""
        parser = SSHConfigParser(temp_ssh_config)
        hosts = parser.parse()
        
        assert len(hosts) == 3
        assert all(isinstance(host, SSHHost) for host in hosts)
    
    def test_parse_host_details(self, temp_ssh_config):
        """Test that host details are correctly parsed."""
        parser = SSHConfigParser(temp_ssh_config)
        hosts = parser.parse()
        
        # Find testhost1
        host1 = next((h for h in hosts if h.name == 'testhost1'), None)
        
        assert host1 is not None
        assert host1.hostname == 'test1.example.com'
        assert host1.user == 'testuser'
    
    def test_parse_host_with_custom_port(self, temp_ssh_config):
        """Test parsing host with custom port."""
        parser = SSHConfigParser(temp_ssh_config)
        hosts = parser.parse()
        
        host2 = next((h for h in hosts if h.name == 'testhost2'), None)
        
        assert host2 is not None
        assert host2.port == 2222
    
    def test_parse_host_default_user(self, temp_ssh_config):
        """Test that default user is used when not specified."""
        parser = SSHConfigParser(temp_ssh_config)
        hosts = parser.parse()
        
        # testhost3 doesn't specify user, should use default
        host3 = next((h for h in hosts if h.name == 'testhost3'), None)
        
        assert host3 is not None
        assert host3.user is not None
    
    def test_parse_nonexistent_file(self):
        """Test handling of nonexistent SSH config file."""
        fake_path = Path('/nonexistent/config')
        parser = SSHConfigParser(fake_path)
        hosts = parser.parse()
        
        assert hosts == []
    
    def test_ssh_host_repr(self):
        """Test SSHHost string representation."""
        host = SSHHost(
            name='testhost',
            hostname='test.example.com',
            user='testuser',
            port=22
        )
        
        repr_str = repr(host)
        
        assert 'testhost' in repr_str
        assert 'test.example.com' in repr_str
        assert 'testuser' in repr_str

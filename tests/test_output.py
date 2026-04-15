"""
Unit tests for plain ASCII output utilities.

Tests all output formatting functions for cross-platform compatibility.
"""

import pytest
import sys
from io import StringIO
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.utils.output import (
    Console, SimpleProgress, Table,
    print_status, print_success, print_error, print_warning, print_info,
    print_banner, print_box, print_list, print_numbered_list, print_key_value,
    format_duration, format_bytes, ProgressContext, show_progress
)


class TestConsole:
    """Test Console class."""
    
    def test_console_print(self, capsys):
        """Test basic console printing."""
        console = Console()
        console.print("Hello, World!")
        
        captured = capsys.readouterr()
        assert "Hello, World!" in captured.out
    
    def test_console_rule_no_title(self, capsys):
        """Test printing rule without title."""
        console = Console()
        console.rule()
        
        captured = capsys.readouterr()
        assert "=" * 70 in captured.out
    
    def test_console_rule_with_title(self, capsys):
        """Test printing rule with title."""
        console = Console()
        console.rule("Test Section")
        
        captured = capsys.readouterr()
        assert "Test Section" in captured.out
        assert "=" in captured.out
    
    def test_console_section(self, capsys):
        """Test printing section header."""
        console = Console()
        console.section("My Section")
        
        captured = capsys.readouterr()
        assert "My Section" in captured.out


class TestSimpleProgress:
    """Test SimpleProgress class."""
    
    def test_progress_creation(self, capsys):
        """Test creating progress indicator."""
        progress = SimpleProgress(100, "Processing")
        
        captured = capsys.readouterr()
        assert "Processing" in captured.out
    
    def test_progress_update(self, capsys):
        """Test updating progress."""
        progress = SimpleProgress(10, "Test")
        progress.update(5)
        
        captured = capsys.readouterr()
        # Should show some progress
        assert "." in captured.out or "%" in captured.out
    
    def test_progress_finish(self, capsys):
        """Test finishing progress."""
        progress = SimpleProgress(10, "Test")
        progress.update(10)
        progress.finish()
        
        captured = capsys.readouterr()
        assert "100%" in captured.out or "Done" in captured.out
    
    def test_progress_zero_total(self):
        """Test progress with zero total."""
        progress = SimpleProgress(0, "Empty")
        # Should not crash
        progress.update()
        progress.finish()


class TestTable:
    """Test Table class."""
    
    def test_table_creation(self):
        """Test creating empty table."""
        table = Table()
        assert table.columns == []
        assert table.rows == []
    
    def test_table_with_title(self):
        """Test table with title."""
        table = Table(title="My Table")
        assert table.title == "My Table"
    
    def test_add_column(self):
        """Test adding columns."""
        table = Table()
        table.add_column("Name")
        table.add_column("Age")
        
        assert len(table.columns) == 2
        assert table.columns[0]['header'] == "Name"
        assert table.columns[1]['header'] == "Age"
    
    def test_add_row(self):
        """Test adding rows."""
        table = Table()
        table.add_column("Name")
        table.add_column("Age")
        table.add_row("Alice", "30")
        table.add_row("Bob", "25")
        
        assert len(table.rows) == 2
        assert table.rows[0] == ["Alice", "30"]
    
    def test_render_table(self):
        """Test rendering table."""
        table = Table(title="Users")
        table.add_column("Name")
        table.add_column("Age")
        table.add_row("Alice", "30")
        table.add_row("Bob", "25")
        
        output = table.render()
        
        # Check for table elements
        assert "Users" in output
        assert "Name" in output
        assert "Age" in output
        assert "Alice" in output
        assert "Bob" in output
        assert "|" in output  # Column separator
        assert "-" in output  # Row separator
    
    def test_print_table(self, capsys):
        """Test printing table."""
        table = Table()
        table.add_column("Col1")
        table.add_row("Value1")
        table.print()
        
        captured = capsys.readouterr()
        assert "Col1" in captured.out
        assert "Value1" in captured.out


class TestStatusPrinting:
    """Test status printing functions."""
    
    def test_print_status_info(self, capsys):
        """Test printing info status."""
        print_status("Test message", "info")
        
        captured = capsys.readouterr()
        assert "Test message" in captured.out
        assert "[INFO]" in captured.out
    
    def test_print_success(self, capsys):
        """Test printing success message."""
        print_success("Operation successful")
        
        captured = capsys.readouterr()
        assert "Operation successful" in captured.out
        assert "[OK]" in captured.out
    
    def test_print_error(self, capsys):
        """Test printing error message."""
        print_error("Operation failed")
        
        captured = capsys.readouterr()
        assert "Operation failed" in captured.out
        assert "[ERROR]" in captured.out
    
    def test_print_warning(self, capsys):
        """Test printing warning message."""
        print_warning("Be careful")
        
        captured = capsys.readouterr()
        assert "Be careful" in captured.out
        assert "[WARN]" in captured.out
    
    def test_print_info(self, capsys):
        """Test printing info message."""
        print_info("Information")
        
        captured = capsys.readouterr()
        assert "Information" in captured.out
        assert "[INFO]" in captured.out


class TestFormatting:
    """Test formatting functions."""
    
    def test_print_banner(self, capsys):
        """Test printing banner."""
        print_banner("My App", "Version 1.0")
        
        captured = capsys.readouterr()
        assert "My App" in captured.out
        assert "Version 1.0" in captured.out
        assert "=" in captured.out
    
    def test_print_box(self, capsys):
        """Test printing box."""
        print_box("This is a message")
        
        captured = capsys.readouterr()
        assert "This is a message" in captured.out
        assert "+" in captured.out
        assert "-" in captured.out
    
    def test_print_list(self, capsys):
        """Test printing bulleted list."""
        items = ["Item 1", "Item 2", "Item 3"]
        print_list(items)
        
        captured = capsys.readouterr()
        for item in items:
            assert item in captured.out
        assert "-" in captured.out
    
    def test_print_numbered_list(self, capsys):
        """Test printing numbered list."""
        items = ["First", "Second", "Third"]
        print_numbered_list(items)
        
        captured = capsys.readouterr()
        assert "1." in captured.out
        assert "2." in captured.out
        assert "3." in captured.out
        assert "First" in captured.out
    
    def test_print_key_value(self, capsys):
        """Test printing key-value pair."""
        print_key_value("Name", "Alice")
        
        captured = capsys.readouterr()
        assert "Name" in captured.out
        assert "Alice" in captured.out
        assert ":" in captured.out


class TestFormatHelpers:
    """Test format helper functions."""
    
    def test_format_duration_seconds(self):
        """Test formatting duration in seconds."""
        result = format_duration(45.7)
        assert "45" in result or "46" in result
        assert "s" in result
    
    def test_format_duration_minutes(self):
        """Test formatting duration in minutes."""
        result = format_duration(125)  # 2m 5s
        assert "2m" in result
        assert "5s" in result
    
    def test_format_duration_hours(self):
        """Test formatting duration in hours."""
        result = format_duration(3665)  # 1h 1m
        assert "1h" in result
        assert "1m" in result
    
    def test_format_bytes_bytes(self):
        """Test formatting bytes."""
        result = format_bytes(500)
        assert "500" in result
        assert "B" in result
    
    def test_format_bytes_kilobytes(self):
        """Test formatting kilobytes."""
        result = format_bytes(1536)  # 1.5 KB
        assert "1.5" in result or "1.4" in result
        assert "KB" in result
    
    def test_format_bytes_megabytes(self):
        """Test formatting megabytes."""
        result = format_bytes(1048576)  # 1 MB
        assert "1" in result
        assert "MB" in result
    
    def test_format_bytes_gigabytes(self):
        """Test formatting gigabytes."""
        result = format_bytes(1073741824)  # 1 GB
        assert "1" in result
        assert "GB" in result


class TestProgressContext:
    """Test ProgressContext context manager."""
    
    def test_progress_context_success(self, capsys):
        """Test progress context manager with success."""
        with ProgressContext(10, "Testing") as progress:
            for i in range(10):
                progress.update()
        
        captured = capsys.readouterr()
        assert "Testing" in captured.out or "100%" in captured.out or "Done" in captured.out
    
    def test_progress_context_with_exception(self, capsys):
        """Test progress context manager with exception."""
        try:
            with ProgressContext(10, "Testing") as progress:
                progress.update(5)
                raise ValueError("Test error")
        except ValueError:
            pass
        
        captured = capsys.readouterr()
        # Should show failure
        assert "FAILED" in captured.out or "Testing" in captured.out


class TestShowProgress:
    """Test show_progress helper function."""
    
    def test_show_progress(self, capsys):
        """Test show_progress with iteration."""
        items = [1, 2, 3, 4, 5]
        results = []
        
        for item in show_progress(items, "Processing"):
            results.append(item * 2)
        
        assert results == [2, 4, 6, 8, 10]
        
        captured = capsys.readouterr()
        assert "Processing" in captured.out or "Done" in captured.out
    
    def test_show_progress_empty_list(self, capsys):
        """Test show_progress with empty list."""
        items = []
        results = list(show_progress(items, "Empty"))
        
        assert results == []


class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_empty_string(self, capsys):
        """Test with empty string."""
        print_banner("")
        captured = capsys.readouterr()
        assert captured.out  # Should not crash
    
    def test_very_long_text(self, capsys):
        """Test with very long text."""
        long_text = "A" * 200
        print_box(long_text)
        captured = capsys.readouterr()
        assert captured.out  # Should wrap without crashing
    
    def test_unicode_characters(self, capsys):
        """Test with ASCII only."""
        print_status("Test ASCII only", "info")
        captured = capsys.readouterr()
        # Should handle ASCII gracefully
        assert captured.out
    
    def test_multiline_box(self, capsys):
        """Test box with multiple lines."""
        text = "Line 1\nLine 2\nLine 3"
        print_box(text)
        
        captured = capsys.readouterr()
        assert "Line 1" in captured.out
        assert "Line 2" in captured.out
        assert "Line 3" in captured.out


class TestCrossPlatformCompatibility:
    """Test cross-platform compatibility."""
    
    def test_no_ansi_codes(self, capsys):
        """Test that output contains no ANSI escape codes."""
        print_success("Success")
        print_error("Error")
        print_warning("Warning")
        
        captured = capsys.readouterr()
        
        # Check for common ANSI escape sequences
        assert "\033[" not in captured.out  # No ANSI codes
        assert "\x1b[" not in captured.out  # No ANSI codes (alt format)
    
    def test_plain_ascii_only(self, capsys):
        """Test that output uses only plain ASCII characters."""
        console = Console()
        console.rule("Test")
        console.section("Section")
        
        table = Table(title="Test")
        table.add_column("Col")
        table.add_row("Val")
        table.print()
        
        captured = capsys.readouterr()
        
        # All characters should be printable ASCII
        for char in captured.out:
            if char not in ['\n', '\r', '\t']:
                assert 32 <= ord(char) <= 126 or ord(char) in [10, 13, 9], \
                    f"Non-ASCII character found: {repr(char)}"


if __name__ == '__main__':
    # Run tests with pytest
    pytest.main([__file__, '-v', '--cov=src.utils.output', '--cov-report=term-missing'])

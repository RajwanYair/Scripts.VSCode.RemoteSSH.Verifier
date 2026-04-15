"""
Cross-platform plain ASCII output utilities.

Provides simple, plain text output functions that work across all platforms
without requiring fancy terminal features or ANSI escape codes.

Following Universal Project Enhancement Specification v11.0.0:
- Plain ASCII output (no ANSI escape codes)
- Cross-platform compatibility
- Simple progress indicators using dots and percentages
- Clean, readable formatting
"""

import sys
import time
from typing import Optional, List, Dict, Any


class Console:
    """Simple console output that works everywhere."""
    
    def __init__(self, file=None):
        """
        Initialize console output.
        
        Args:
            file: Output stream (default: sys.stdout)
        """
        self.file = file or sys.stdout
    
    def print(self, *args, **kwargs):
        """Print text to console."""
        print(*args, **kwargs, file=self.file)
    
    def rule(self, title: str = "", char: str = "="):
        """Print a horizontal rule with optional title."""
        width = 70
        if title:
            # Center title in rule
            title_with_spaces = f" {title} "
            left_padding = (width - len(title_with_spaces)) // 2
            right_padding = width - len(title_with_spaces) - left_padding
            line = char * left_padding + title_with_spaces + char * right_padding
        else:
            line = char * width
        
        self.print(line)
    
    def section(self, title: str):
        """Print a section header."""
        self.print()
        self.rule(title)
        self.print()


class SimpleProgress:
    """Simple progress indicator using dots and percentages."""
    
    def __init__(self, total: int, description: str = "", width: int = 50):
        """
        Initialize progress indicator.
        
        Args:
            total: Total number of items
            description: Description text
            width: Width of progress bar in characters
        """
        self.total = total
        self.current = 0
        self.description = description
        self.width = width
        self.start_time = time.time()
        
        # Print initial state
        if self.description:
            print(f"{self.description}", end='', flush=True)
    
    def update(self, advance: int = 1):
        """
        Update progress by specified amount.
        
        Args:
            advance: Number of items completed
        """
        self.current += advance
        self.display()
    
    def display(self):
        """Display current progress."""
        if self.total > 0:
            percent = int((self.current / self.total) * 100)
            # Show dot for each 5% progress
            dots_to_show = percent // 5
            print(".", end='', flush=True)
            
            # Show percentage every 25%
            if percent % 25 == 0 and self.current > 0:
                print(f" {percent}% ", end='', flush=True)
    
    def finish(self):
        """Complete the progress indicator."""
        print(" 100% Done!")
        elapsed = time.time() - self.start_time
        print(f"  Completed in {elapsed:.1f} seconds")


class Table:
    """Simple ASCII table formatter."""
    
    def __init__(self, title: Optional[str] = None):
        """
        Initialize table.
        
        Args:
            title: Optional table title
        """
        self.title = title
        self.columns: List[Dict[str, Any]] = []
        self.rows: List[List[str]] = []
    
    def add_column(self, header: str, width: Optional[int] = None):
        """
        Add a column to the table.
        
        Args:
            header: Column header text
            width: Optional column width
        """
        self.columns.append({
            'header': header,
            'width': width or len(header)
        })
    
    def add_row(self, *values):
        """Add a row to the table."""
        row = [str(v) for v in values]
        self.rows.append(row)
        
        # Update column widths based on content
        for i, value in enumerate(row):
            if i < len(self.columns):
                self.columns[i]['width'] = max(
                    self.columns[i]['width'],
                    len(value)
                )
    
    def render(self) -> str:
        """
        Render the table as a string.
        
        Returns:
            Formatted table string
        """
        lines = []
        
        # Title
        if self.title:
            total_width = sum(col['width'] for col in self.columns) + (len(self.columns) - 1) * 3
            lines.append("=" * total_width)
            lines.append(self.title.center(total_width))
            lines.append("=" * total_width)
        
        # Header
        header_parts = []
        for col in self.columns:
            header_parts.append(col['header'].ljust(col['width']))
        lines.append(" | ".join(header_parts))
        
        # Separator
        separator_parts = []
        for col in self.columns:
            separator_parts.append("-" * col['width'])
        lines.append("-+-".join(separator_parts))
        
        # Rows
        for row in self.rows:
            row_parts = []
            for i, value in enumerate(row):
                if i < len(self.columns):
                    row_parts.append(value.ljust(self.columns[i]['width']))
            lines.append(" | ".join(row_parts))
        
        return "\n".join(lines)
    
    def print(self):
        """Print the table to console."""
        print(self.render())


def print_status(message: str, status: str = "info"):
    """
    Print a status message with indicator.
    
    Args:
        message: Message to print
        status: Status type (success, error, warning, info)
    """
    indicators = {
        'success': '[OK]',
        'error': '[ERROR]',
        'warning': '[WARN]',
        'info': '[INFO]'
    }
    
    indicator = indicators.get(status, '[INFO]')
    print(f"{indicator} {message}")


def print_success(message: str):
    """Print a success message."""
    print_status(message, 'success')


def print_error(message: str):
    """Print an error message."""
    print_status(message, 'error')


def print_warning(message: str):
    """Print a warning message."""
    print_status(message, 'warning')


def print_info(message: str):
    """Print an info message."""
    print_status(message, 'info')


def print_banner(title: str, subtitle: str = ""):
    """
    Print application banner.
    
    Args:
        title: Main title
        subtitle: Optional subtitle
    """
    width = 70
    print()
    print("=" * width)
    print(title.center(width))
    if subtitle:
        print(subtitle.center(width))
    print("=" * width)
    print()


def print_box(text: str, width: int = 70):
    """
    Print text in a box.
    
    Args:
        text: Text to display
        width: Box width
    """
    print("+" + "-" * (width - 2) + "+")
    
    # Split text into lines if needed
    lines = text.split('\n')
    for line in lines:
        # Wrap long lines
        while len(line) > width - 4:
            print("| " + line[:width-4] + " |")
            line = line[width-4:]
        print("| " + line.ljust(width - 4) + " |")
    
    print("+" + "-" * (width - 2) + "+")


def print_list(items: List[str], bullet: str = "-"):
    """
    Print a bulleted list.
    
    Args:
        items: List items
        bullet: Bullet character
    """
    for item in items:
        print(f"  {bullet} {item}")


def print_numbered_list(items: List[str]):
    """
    Print a numbered list.
    
    Args:
        items: List items
    """
    for i, item in enumerate(items, 1):
        print(f"  {i}. {item}")


def print_key_value(key: str, value: str, width: int = 30):
    """
    Print key-value pair.
    
    Args:
        key: Key name
        value: Value
        width: Width for key column
    """
    print(f"  {key.ljust(width)}: {value}")


def format_duration(seconds: float) -> str:
    """
    Format duration in human-readable form.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted string (e.g., "2m 30s")
    """
    if seconds < 60:
        return f"{seconds:.1f}s"
    
    minutes = int(seconds // 60)
    remaining_seconds = int(seconds % 60)
    
    if minutes < 60:
        return f"{minutes}m {remaining_seconds}s"
    
    hours = minutes // 60
    remaining_minutes = minutes % 60
    return f"{hours}h {remaining_minutes}m"


def format_bytes(bytes_value: int) -> str:
    """
    Format bytes in human-readable form.
    
    Args:
        bytes_value: Number of bytes
        
    Returns:
        Formatted string (e.g., "1.5 GB")
    """
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    unit_index = 0
    value = float(bytes_value)
    
    while value >= 1024 and unit_index < len(units) - 1:
        value /= 1024
        unit_index += 1
    
    return f"{value:.1f} {units[unit_index]}"


class ProgressContext:
    """Context manager for progress indication."""
    
    def __init__(self, total: int, description: str = ""):
        """
        Initialize progress context.
        
        Args:
            total: Total number of items
            description: Description text
        """
        self.progress = SimpleProgress(total, description)
    
    def __enter__(self):
        """Enter context."""
        return self.progress
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context."""
        if exc_type is None:
            self.progress.finish()
        else:
            print(" [FAILED]")
        return False


# Convenience function for quick progress
def show_progress(items, description: str = "Processing"):
    """
    Show progress while iterating over items.
    
    Args:
        items: Iterable items
        description: Description text
        
    Yields:
        Items from the iterable
        
    Example:
        for item in show_progress(items, "Processing hosts"):
            process(item)
    """
    progress = SimpleProgress(len(items), description)
    for item in items:
        yield item
        progress.update()
    progress.finish()

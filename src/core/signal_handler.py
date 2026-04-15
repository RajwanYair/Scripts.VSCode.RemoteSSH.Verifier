#!/usr/bin/env python3
"""
Signal Handler for Graceful Shutdown

Implements comprehensive signal handling for SIGTERM and SIGINT
with proper cleanup of resources.

Part of the Universal Project Enhancement Specification compliance.
"""

import signal
import sys
import atexit
from typing import List, Callable
from src.utils.output import Console

console = Console()


class GracefulShutdown:
    """
    Manages graceful shutdown with cleanup handlers.
    
    Usage:
        shutdown = GracefulShutdown()
        shutdown.register_cleanup(cleanup_function)
        # Your code here
        # On SIGTERM/SIGINT, cleanup will be called automatically
    """
    
    def __init__(self):
        self.is_shutting_down = False
        self.cleanup_handlers: List[Callable] = []
        
        # Register signal handlers
        signal.signal(signal.SIGTERM, self.handle_shutdown)
        signal.signal(signal.SIGINT, self.handle_shutdown)
        
        # Register atexit cleanup
        atexit.register(self.cleanup)
        
    def handle_shutdown(self, signum, frame):
        """Handle shutdown signals"""
        if self.is_shutting_down:
            console.print("\n[red]Force exit![/red]")
            sys.exit(1)
            
        self.is_shutting_down = True
        signal_name = signal.Signals(signum).name
        console.print(f"\n[yellow]Received {signal_name}, shutting down gracefully...[/yellow]")
        
        self.cleanup()
        sys.exit(0)
        
    def register_cleanup(self, handler: Callable):
        """
        Register a cleanup function to be called on shutdown.
        
        Args:
            handler: Callable that performs cleanup (should not raise exceptions)
        """
        self.cleanup_handlers.append(handler)
        
    def cleanup(self):
        """Execute all registered cleanup handlers"""
        if not self.cleanup_handlers:
            return
            
        console.print("[yellow]Running cleanup handlers...[/yellow]")
        
        for handler in self.cleanup_handlers:
            try:
                handler()
            except Exception as e:
                console.print(f"[red]Cleanup error: {e}[/red]")
                
        console.print("[green]Cleanup completed[/green]")


# Global shutdown handler instance
_global_shutdown_handler = None


def get_shutdown_handler() -> GracefulShutdown:
    """Get or create the global shutdown handler"""
    global _global_shutdown_handler
    if _global_shutdown_handler is None:
        _global_shutdown_handler = GracefulShutdown()
    return _global_shutdown_handler

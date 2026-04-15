"""
GUI Package - Desktop and Web GUI for VSCode Remote SSH Management

Provides graphical user interfaces for:
- SSH configuration management
- SSH key generation and deployment
- VSCode server management
- Real-time status monitoring
"""

from .desktop_gui import VSCodeRemoteGUI, launch_gui


def launch_web_gui(host: str = "127.0.0.1", port: int = 8000, debug: bool = False):
    """
    Launch web GUI.
    
    Args:
        host: Host to bind to
        port: Port to bind to
        debug: Enable debug mode
    """
    from .web_gui import launch_web_gui as _launch
    _launch(host, port, debug)


__all__ = ['VSCodeRemoteGUI', 'launch_gui', 'launch_web_gui']

#!/usr/bin/env python3
"""
VSCode SSH Web GUI Launcher

Launch web-based interface for VSCode Remote SSH configuration management.
Access via browser at http://localhost:8000

Features:
- Browser-based GUI (no installation needed)
- Light/Dark theme support
- SSH configuration management
- VSCode settings management
- SSH key generation and management
- Real-time operation logs

Usage:
    python vscode-ssh-web.py [--port PORT] [--host HOST]

Examples:
    python vscode-ssh-web.py
    python vscode-ssh-web.py --port 8080
    python vscode-ssh-web.py --host 0.0.0.0 --port 8000

Following Universal Project Enhancement Specification v11.0.0
"""

import sys
import os
from pathlib import Path

# Ensure UTF-8 encoding on Windows
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'

def main():
    """Launch web GUI."""
    try:
        import argparse
        from src.gui.web_gui import launch_web_gui
        
        parser = argparse.ArgumentParser(
            description='VSCode Remote SSH Manager - Web Interface'
        )
        parser.add_argument('--host', default='127.0.0.1',
                          help='Host to bind to (default: 127.0.0.1)')
        parser.add_argument('--port', type=int, default=8000,
                          help='Port to bind to (default: 8000)')
        parser.add_argument('--debug', action='store_true',
                          help='Enable debug mode')
        
        args = parser.parse_args()
        
        print(f"Starting VSCode SSH Web Manager on http://{args.host}:{args.port}")
        print("Press Ctrl+C to stop the server")
        
        launch_web_gui(host=args.host, port=args.port, debug=args.debug)
        
    except KeyboardInterrupt:
        print("\nShutting down web server...")
        sys.exit(0)
    except Exception as e:
        print(f"Error starting web GUI: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

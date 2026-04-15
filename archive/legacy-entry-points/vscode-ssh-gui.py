#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VSCode Remote SSH Manager - GUI Launcher

Launch the graphical user interface for SSH configuration management.

Usage:
    python vscode-ssh-gui.py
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
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    os.system('chcp 65001 >nul 2>&1')

# Add src directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from src.gui import launch_gui


if __name__ == '__main__':
    try:
        launch_gui()
    except KeyboardInterrupt:
        print("\n\nGUI closed by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nError launching GUI: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

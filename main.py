#!/usr/bin/env python3
"""Ghidorah-CLI entry point."""
from __future__ import annotations
import sys
from pathlib import Path

# Ensure project root is in sys.path when running directly
sys.path.insert(0, str(Path(__file__).parent))

from agentcli.cli import app

if __name__ == "__main__":
    app()

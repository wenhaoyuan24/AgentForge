#!/usr/bin/env python3
"""
Claude Agent Web Server Launcher

Usage:
    python webserver.py                 # Start on default port 8000
    python webserver.py --port 9000     # Start on custom port
    python webserver.py --host 127.0.0.1 --port 8000  # Custom host and port
"""

import sys
import argparse
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

import uvicorn
from claudeagent.ui.web import create_app
from claudeagent.core.config import Config


def main():
    parser = argparse.ArgumentParser(description="Claude Agent Web Server")
    parser.add_argument("--host", default="0.0.0.0", help="Server host (default: 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8000, help="Server port (default: 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable auto-reload on file changes")

    args = parser.parse_args()

    # Create FastAPI app
    config = Config()
    app = create_app(config)

    # Print startup info
    print(f"\n{'='*60}")
    print("🤖 Claude Agent Web Server")
    print(f"{'='*60}")
    print(f"Starting server on http://{args.host}:{args.port}")
    print(f"Model: {config.model}")
    print(f"Allowed tools: {', '.join(config.allowed_tools)}")
    print(f"Database: {config.database_path}")
    print(f"{'='*60}\n")

    # Run server
    uvicorn.run(
        app,
        host=args.host,
        port=args.port,
        reload=args.reload
    )


if __name__ == "__main__":
    main()

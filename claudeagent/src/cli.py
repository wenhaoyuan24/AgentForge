#!/usr/bin/env python3
"""Command-line interface for Claude Agent SDK."""

import argparse
import asyncio
import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent))

from claudeagent.core import ClaudeAgent
from claudeagent.ui.console import console


async def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="Claude Agent SDK - Customizable AI Agent"
    )
    parser.add_argument(
        '-p', '--prompt',
        type=str,
        required=True,
        help='User prompt to process'
    )
    parser.add_argument(
        '-c', '--config',
        type=str,
        default=None,
        help='Path to config.yaml file (optional)'
    )

    args = parser.parse_args()

    try:
        # Create and run agent
        agent = ClaudeAgent()
        await agent.run(prompt=args.prompt)
        agent.close()

    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user[/]")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]Error: {e}[/]")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

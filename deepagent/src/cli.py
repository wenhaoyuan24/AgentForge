"""Command-line interface for deepagent."""

import argparse
import asyncio
import sys
from pathlib import Path

# Add src to path to allow imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from deepagent import DeepAgent, Config


async def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="DeepAgent - An intelligent automation agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py -p "帮我查看当前目录结构"
  python cli.py --prompt "创建一个新的workflow文件"
  python cli.py --config /path/to/config.yaml -p "任务描述"
        """
    )
    parser.add_argument(
        '-p', '--prompt',
        type=str,
        required=True,
        help='User prompt for the agent'
    )
    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='Path to config.yaml (default: config/config.yaml)'
    )

    args = parser.parse_args()

    # Initialize config and agent
    try:
        config = Config(config_path=args.config)
        agent = DeepAgent(config=config)

        # Run agent
        await agent.run(prompt=args.prompt)

    except FileNotFoundError as e:
        print(f"Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())

"""
Command Line Interface for Snipper Bot.

This module provides the console script entry point.
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from snipper_bot import FastTradingBot, OptimizedConfig, setup_logger
from snipper_bot.utils.helpers import validate_api_keys


async def main():
    """Main CLI entry point"""
    try:
        # Import the main function from the main module
        from main import parse_arguments, create_config_from_args, validate_config
        
        # Parse arguments
        args = parse_arguments()
        
        # Create config
        config = create_config_from_args(args)
        
        # Validate configuration
        if not validate_config(config):
            return
        
        # Set up logging
        setup_logger(config.MINIMAL_LOGGING, config.LOG_LEVEL)
        
        # Create and run bot
        bot = FastTradingBot(config)
        await bot.run()
        
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main()) 
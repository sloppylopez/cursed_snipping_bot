#!/usr/bin/env python3
"""
Snipper Bot - Ultra-Fast Binance New Listing Sniper Bot

Main entry point for the bot with command line interface.
"""

import asyncio
import argparse
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from snipper_bot import FastTradingBot, OptimizedConfig, setup_logger
from snipper_bot.utils.helpers import validate_api_keys


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Ultra-Fast Binance New Listing Sniper Bot',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic usage with testnet
  python main.py --testnet --api-key YOUR_KEY --secret-key YOUR_SECRET

  # With consent mechanism enabled
  python main.py --testnet --require-buy-consent --require-sell-consent --consent-timeout 30

  # Test consent mechanism with simulated listings
  python main.py --testnet --simulate-new-listings --simulation-interval 10 --require-buy-consent

  # Production mode with minimal logging
  python main.py --minimal-logging --position-size 50

  # Web dashboard
  python main.py --web --port 8000

  # Custom configuration
  python main.py --testnet --position-size 25 --profit-target 20 --stop-loss 10
"""
    )
    
    # Mode selection
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument('--testnet', action='store_true', help='Run in testnet mode (safe testing)')
    mode_group.add_argument('--live', action='store_true', help='Run in live mode (real money)')
    
    # API configuration
    parser.add_argument('--api-key', help='Binance API key')
    parser.add_argument('--secret-key', help='Binance secret key')
    
    # Speed optimization
    parser.add_argument('--scan-interval', type=int, default=3, 
                       help='Scan interval in seconds (default: 3)')
    parser.add_argument('--websocket', action='store_true', default=True, 
                       help='Enable WebSocket (default: true)')
    parser.add_argument('--minimal-logging', action='store_true', 
                       help='Minimal logging for speed (default: verbose for testnet)')
    parser.add_argument('--verbose', action='store_true', 
                       help='Verbose logging (overrides minimal-logging)')
    
    # Trading parameters
    parser.add_argument('--allocation', type=float, default=10, 
                       help='USDC allocation percentage (default: 10)')
    parser.add_argument('--max-trades', type=int, default=10, 
                       help='Maximum trades per day (default: 10)')
    parser.add_argument('--profit-take', type=float, default=50, 
                       help='Take profit percentage (default: 50)')
    parser.add_argument('--stop-loss', type=float, default=15, 
                       help='Stop loss percentage (default: 15)')
    parser.add_argument('--trailing-stop', type=float, default=20, 
                       help='Trailing stop percentage (default: 20)')
    parser.add_argument('--partial-take', action='store_true', default=True, 
                       help='Enable partial profit taking (default: true)')
    
    # Database
    parser.add_argument('--db-file', default='trades.db', 
                       help='Database file path (default: trades.db)')
    parser.add_argument('--clean-database', action='store_true', 
                       help='Clean database before starting bot (removes all data)')
    
    # Notifications
    parser.add_argument('--notifications', action='store_true', 
                       help='Enable Telegram notifications (default: auto-detect)')
    parser.add_argument('--no-notifications', action='store_true', 
                       help='Disable Telegram notifications')
    
    # Consent configuration
    parser.add_argument('--require-buy-consent', action='store_true', 
                       help='Require user consent before executing buy trades')
    parser.add_argument('--require-sell-consent', action='store_true', 
                       help='Require user consent before executing sell trades')
    parser.add_argument('--consent-timeout', type=int, default=60, 
                       help='Consent request timeout in seconds (default: 60)')
    
    # Simulation arguments for testing
    parser.add_argument("--simulate-new-listings", action="store_true",
                       help="Simulate new listings for testing (testnet only)")
    parser.add_argument("--simulation-interval", type=int, default=10,
                       help="Interval in seconds between simulated listings (default: 10)")
    parser.add_argument("--simulation-symbols", type=str, 
                       default="TESTUSDC,FAKEUSDC,DEMOUSDC,BTCUSDC,ETHUSDC,ADAUSDC,DOTUSDC,LINKUSDC,UNIUSDC,MATICUSDC,AVAXUSDC,SOLUSDC,ATOMUSDC,NEARUSDC,ALGOUSDC,BNBUSDC,DOGEUSDC,XRPUSDC,LTCUSDC,BCHUSDC,ETCUSDC,XLMUSDC,TRXUSDC,VETUSDC,ICPUSDC,FILUSDC,THETAUSDC,HBARUSDC,MANAUSDC,SANDUSDC,AXSUSDC,CHZUSDC,ENJUSDC,GRTUSDC,AAVEUSDC,SNXUSDC,COMPUSDC,MKRUSDC,CRVUSDC,1INCHUSDC,ALPHAUSDC,ZENUSDC,STORJUSDC,ANKRUSDC,OCEANUSDC,RSRUSDC,CTSIUSDC,ALICEUSDC,BAKEUSDC,CAKEUSDC,EGLDUSDC,FTMUSDC,ONEUSDC,HOTUSDC,CHRUSDC,ROSEUSDC,SKLUSDC,ANKRUSDC,OCEANUSDC",
                       help="Comma-separated list of symbols to simulate")
    
    # Web interface
    parser.add_argument('--web', action='store_true', 
                       help='Start web dashboard instead of CLI bot')
    parser.add_argument('--web-host', default='127.0.0.1', 
                       help='Web server host (default: 127.0.0.1)')
    parser.add_argument('--web-port', type=int, default=8000, 
                       help='Web server port (default: 8000)')
    
    return parser.parse_args()


def create_config_from_args(args):
    """Create config from command line arguments"""
    config = OptimizedConfig()
    
    # Override with command line arguments
    if args.testnet:
        config.BINANCE_TESTNET = True
    elif args.live:
        config.BINANCE_TESTNET = False
    
    if args.api_key:
        config.BINANCE_API_KEY = args.api_key
    if args.secret_key:
        config.BINANCE_SECRET_KEY = args.secret_key
    
    # Speed settings
    config.SCAN_INTERVAL_SECONDS = args.scan_interval
    config.WEBSOCKET_ENABLED = args.websocket
    
    # Logging settings - verbose by default for testnet
    if args.verbose:
        config.MINIMAL_LOGGING = False
    elif args.minimal_logging:
        config.MINIMAL_LOGGING = True
    else:
        # Default: verbose for testnet, minimal for live
        config.MINIMAL_LOGGING = not config.BINANCE_TESTNET
    
    # Trading settings
    config.ALLOCATION_PERCENTAGE = args.allocation
    config.MAX_TRADES_PER_DAY = args.max_trades
    config.PROFIT_TAKE_PERCENTAGE = args.profit_take
    config.STOP_LOSS_PERCENTAGE = args.stop_loss
    config.TRAILING_STOP_PERCENTAGE = args.trailing_stop
    config.PARTIAL_TAKE_PROFIT = args.partial_take
    
    # Database
    config.DATABASE_FILE = args.db_file
    
    # Notifications
    if args.notifications:
        config.ENABLE_NOTIFICATIONS = True
    elif args.no_notifications:
        config.ENABLE_NOTIFICATIONS = False
    
    # Simulation settings
    config.SIMULATE_NEW_LISTINGS = args.simulate_new_listings
    config.SIMULATION_INTERVAL_SECONDS = args.simulation_interval
    config.SIMULATION_SYMBOLS = args.simulation_symbols.split(',')
    config.SIMULATION_ENABLED = config.SIMULATE_NEW_LISTINGS and config.BINANCE_TESTNET
    
    # Consent configuration
    if args.require_buy_consent:
        config.REQUIRE_BUY_CONSENT = True
    if args.require_sell_consent:
        config.REQUIRE_SELL_CONSENT = True
    
    # Auto-enable consent when simulation is enabled (for testing)
    if config.SIMULATION_ENABLED:
        config.REQUIRE_BUY_CONSENT = True
        config.REQUIRE_SELL_CONSENT = True
    
    config.CONSENT_TIMEOUT_SECONDS = args.consent_timeout
    config.CONSENT_ENABLED = config.REQUIRE_BUY_CONSENT or config.REQUIRE_SELL_CONSENT
    
    return config


def validate_config(config):
    """Validate configuration before starting bot"""
    if not validate_api_keys(config.BINANCE_API_KEY, config.BINANCE_SECRET_KEY):
        print("❌ ERROR: Invalid or missing API keys!")
        print("   Please set your Binance API keys in the .env file or use --api-key and --secret-key")
        return False
    
    if config.BINANCE_TESTNET:
        print("✅ Running in TESTNET mode (safe testing)")
    else:
        print("⚠️  Running in LIVE mode (real money)")
        response = input("   Are you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            print("❌ Bot startup cancelled")
            return False
    
    return True


async def main():
    """Main entry point"""
    import signal
    import asyncio
    
    # Global shutdown flag
    shutdown_event = asyncio.Event()
    
    def signal_handler(signum, frame):
        print(f"\n🛑 Received signal {signum}, shutting down...")
        shutdown_event.set()
    
    # Set up signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Check if web dashboard is requested
        if args.web:
            await start_web_dashboard(args)
            return
        
        # Create config
        config = create_config_from_args(args)
        
        # Validate configuration
        if not validate_config(config):
            return
        
        # Set up logging
        setup_logger(config.MINIMAL_LOGGING, config.LOG_LEVEL)
        
        # Clean database if requested
        if args.clean_database:
            print("🧹 Cleaning database before bot start...")
            try:
                from snipper_bot.core.database import TradeDatabase
                db = TradeDatabase(config.DATABASE_FILE)
                result = db.clean_database()
                print(f"✅ Database cleaned: {result['listings']} listings, {result['trades']} trades, {result['daily_trades']} daily records removed")
            except Exception as e:
                print(f"❌ Error cleaning database: {e}")
                print("Continuing with bot start...")
        
        # Create and run bot
        bot = FastTradingBot(config)
        
        # Run bot with shutdown monitoring
        bot_task = asyncio.create_task(bot.run())
        shutdown_task = asyncio.create_task(shutdown_event.wait())
        
        # Wait for either bot completion or shutdown signal
        done, pending = await asyncio.wait([bot_task, shutdown_task], return_when=asyncio.FIRST_COMPLETED)
        
        # If shutdown was triggered, stop the bot
        if shutdown_task in done:
            print("🛑 Shutdown signal received, stopping bot...")
            bot.running = False
            
            # Cancel bot task if still running
            if not bot_task.done():
                bot_task.cancel()
                try:
                    await bot_task
                except asyncio.CancelledError:
                    pass
        
        # Cancel any remaining tasks
        for task in pending:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
    except KeyboardInterrupt:
        print("\n🛑 Bot stopped by user")
    except Exception as e:
        print(f"❌ Fatal error: {e}")
        sys.exit(1)


async def start_web_dashboard(args):
    """Start the web dashboard"""
    try:
        from snipper_bot.web.api import run_web_server
        
        # Create config
        config = create_config_from_args(args)
        
        print("🌐 Starting Snipper Bot Web Dashboard")
        print("=" * 50)
        print(f"📊 Server: http://{args.web_host}:{args.web_port}")
        print(f"🤖 Mode: {'TESTNET' if config.BINANCE_TESTNET else 'LIVE'}")
        print(f"🔑 API Keys: {'✅ Configured' if config.BINANCE_API_KEY else '❌ Missing'}")
        print(f"💬 Telegram: {'✅ Configured' if config.TELEGRAM_BOT_TOKEN else '❌ Missing'}")
        print()
        print("Dashboard Features:")
        print("  • Real-time bot monitoring and control")
        print("  • Active positions with live P&L")
        print("  • Trade history and analytics")
        print("  • Configuration management")
        print("  • WebSocket real-time updates")
        print()
        
        if not config.BINANCE_TESTNET:
            print("🚨 WARNING: LIVE mode selected - Real money trading!")
            response = input("Are you sure you want to continue? (yes/no): ")
            if response.lower() != 'yes':
                print("❌ Web dashboard startup cancelled")
                return
        
        print(f"🚀 Starting web server...")
        print("🔗 Open your browser and navigate to the URL above")
        print("🛑 Press Ctrl+C to stop the server")
        print()
        
        # Run the web server (this blocks)
        try:
            await run_web_server(config, host=args.web_host, port=args.web_port)
        except KeyboardInterrupt:
            print("\n🛑 Web dashboard stopped by user")
        except Exception as e:
            print(f"❌ Web dashboard error: {e}")
            raise
        
    except Exception as e:
        print(f"❌ Error starting web dashboard: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main()) 
#!/usr/bin/env python3
"""
Snipper Bot Web Server Launcher
Run this to start the web dashboard for your trading bot
"""

import sys
import argparse
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.web.api import run_web_server


def parse_arguments():
    """Parse command line arguments for web server"""
    parser = argparse.ArgumentParser(
        description='Snipper Bot Web Dashboard',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python web_server.py                          # Run on localhost:8000
  python web_server.py --host 0.0.0.0 --port 8080  # Run on all interfaces
  python web_server.py --testnet                # Use testnet configuration
  python web_server.py --testnet --notifications  # With Telegram notifications
  python web_server.py --testnet --simulate-new-listings  # With simulation and consent
  python web_server.py --testnet --simulate-new-listings --from-scratch  # Clean start with simulation
        """
    )
    
    # Mode selection
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument('--testnet', action='store_true', help='Use testnet configuration')
    mode_group.add_argument('--live', action='store_true', help='Use live configuration')
    
    # Server configuration
    parser.add_argument('--host', default='127.0.0.1', 
                       help='Host to bind the web server (default: 127.0.0.1)')
    parser.add_argument('--port', type=int, default=8000, 
                       help='Port to bind the web server (default: 8000)')
    
    # API keys (optional, will use .env if not provided)
    parser.add_argument('--api-key', help='Binance API key')
    parser.add_argument('--secret-key', help='Binance secret key')
    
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
                         help="Simulation interval in seconds (default: 10)")
    parser.add_argument("--simulation-symbols", default="TESTUSDC,FAKEUSDC,DEMOUSDC,BTCUSDC,ETHUSDC,ADAUSDC,DOTUSDC,LINKUSDC,UNIUSDC,MATICUSDC,AVAXUSDC,SOLUSDC,ATOMUSDC,NEARUSDC,ALGOUSDC,BNBUSDC,DOGEUSDC,XRPUSDC,LTCUSDC,BCHUSDC,ETCUSDC,XLMUSDC,TRXUSDC,VETUSDC,ICPUSDC,FILUSDC,THETAUSDC,HBARUSDC,MANAUSDC,SANDUSDC,AXSUSDC,CHZUSDC,ENJUSDC,GRTUSDC,AAVEUSDC,SNXUSDC,COMPUSDC,MKRUSDC,CRVUSDC,1INCHUSDC,ALPHAUSDC,ZENUSDC,STORJUSDC,ANKRUSDC,OCEANUSDC,RSRUSDC,CTSIUSDC,ALICEUSDC,BAKEUSDC,CAKEUSDC,EGLDUSDC,FTMUSDC,ONEUSDC,HOTUSDC,CHRUSDC,ROSEUSDC,SKLUSDC,ANKRUSDC,OCEANUSDC",
                       help="Comma-separated list of symbols to simulate")
    
    # Database management
    parser.add_argument("--from-scratch", action="store_true",
                       help="Clean database before starting (removes all existing data)")
    
    return parser.parse_args()


def create_config_from_args(args):
    """Create config from command line arguments"""
    config = OptimizedConfig()
    
    # Override mode if specified
    if args.testnet:
        config.BINANCE_TESTNET = True
    elif args.live:
        config.BINANCE_TESTNET = False
    
    # Override API keys if provided
    if args.api_key:
        config.BINANCE_API_KEY = args.api_key
    if args.secret_key:
        config.BINANCE_SECRET_KEY = args.secret_key
    
    # Override notification settings
    if args.notifications:
        config.ENABLE_NOTIFICATIONS = True
    elif args.no_notifications:
        config.ENABLE_NOTIFICATIONS = False
    
    # Simulation settings
    config.SIMULATE_NEW_LISTINGS = args.simulate_new_listings
    config.SIMULATION_INTERVAL_SECONDS = args.simulation_interval
    config.SIMULATION_SYMBOLS = args.simulation_symbols.split(',')
    config.SIMULATION_ENABLED = config.SIMULATE_NEW_LISTINGS and config.BINANCE_TESTNET
    
    # Set environment variables for dashboard to pick up
    if config.SIMULATE_NEW_LISTINGS:
        import os
        os.environ['SIMULATE_NEW_LISTINGS'] = 'true'
        os.environ['SIMULATION_INTERVAL_SECONDS'] = str(args.simulation_interval)
        os.environ['REQUIRE_BUY_CONSENT'] = 'true'
        os.environ['REQUIRE_SELL_CONSENT'] = 'true'
        os.environ['CONSENT_TIMEOUT_SECONDS'] = str(args.consent_timeout)
    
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


def main():
    """Main entry point for web server"""
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Handle --from-scratch option
        if args.from_scratch:
            print("🧹 FROM-SCRATCH MODE: Cleaning database before starting...")
            try:
                # Import and run the clean database script
                import subprocess
                import sys
                
                # Run the clean database script with verbose output and auto-confirm
                result = subprocess.run([
                    sys.executable, "scripts/clean_database.py", "-v", "--auto-confirm"
                ], capture_output=True, text=True, cwd=".")
                
                if result.returncode == 0:
                    print("✅ Database cleaned successfully!")
                    print(result.stdout)
                else:
                    print("❌ Failed to clean database:")
                    print(result.stderr)
                    return
                    
            except Exception as e:
                print(f"❌ Error cleaning database: {e}")
                return
        
        # Create configuration
        config = create_config_from_args(args)
        
        # Print startup information
        print("🤖 Snipper Bot Web Dashboard")
        print("=" * 50)
        print(f"🌐 Server: http://{args.host}:{args.port}")
        print(f"📊 Mode: {'TESTNET' if config.BINANCE_TESTNET else 'LIVE'}")
        print(f"🔑 API Keys: {'✅ Configured' if config.BINANCE_API_KEY else '❌ Missing'}")
        print(f"💬 Telegram: {'✅ Configured' if config.TELEGRAM_BOT_TOKEN else '❌ Missing'}")
        print(f"🔔 Notifications: {'✅ Enabled' if config.ENABLE_NOTIFICATIONS else '❌ Disabled'}")
        print()
        print("Dashboard Features:")
        print("  • Real-time bot monitoring")
        print("  • Active positions tracking")
        print("  • Trade history and analytics")
        print("  • Bot configuration controls")
        print("  • Start/stop bot functionality")
        print("  • WebSocket real-time updates")
        print()
        
        if config.BINANCE_TESTNET:
            print("⚠️  Running in TESTNET mode - Safe for testing")
        else:
            print("🚨 WARNING: LIVE mode - Real money trading!")
            response = input("Are you sure you want to continue? (yes/no): ")
            if response.lower() != 'yes':
                print("❌ Web server startup cancelled")
                return
        
        print(f"🚀 Starting web server on {args.host}:{args.port}...")
        print("🔗 Open your browser and navigate to the URL above")
        print("🛑 Press Ctrl+C to stop the server")
        print()
        
        # Start the web server
        import asyncio
        asyncio.run(run_web_server(config, host=args.host, port=args.port))
        
    except KeyboardInterrupt:
        print("\n🛑 Web server stopped by user")
    except Exception as e:
        print(f"❌ Error starting web server: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
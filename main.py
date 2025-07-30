#!/usr/bin/env python3
"""
Binance New Listing Trading Bot
Automatically detects and trades new coin listings on Binance
"""

import asyncio
import signal
import sys
import time
import argparse
from typing import Dict, List
from loguru import logger
import schedule

from config import Config
from database import TradeDatabase
from binance_client import BinanceClient
from trading_strategy import TradingStrategy

class TradingBot:
    def __init__(self, config: Config):
        self.config = config
        self.running = False
        
        # Setup logging
        logger.remove()
        logger.add(
            sys.stdout,
            level=self.config.LOG_LEVEL,
            format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
        )
        logger.add(
            self.config.LOG_FILE,
            level=self.config.LOG_LEVEL,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
            rotation="1 day",
            retention="7 days"
        )
        
        # Initialize components
        self.db = TradeDatabase(self.config.DATABASE_FILE)
        self.client = BinanceClient(
            api_key=self.config.BINANCE_API_KEY,
            secret_key=self.config.BINANCE_SECRET_KEY,
            testnet=self.config.BINANCE_TESTNET
        )
        self.strategy = TradingStrategy(self.client, self.db)
        
        # Setup signal handlers
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Log run mode
        mode = "TESTNET (Safe Mode)" if self.config.BINANCE_TESTNET else "LIVE (Real Money)"
        logger.info(f"Trading bot initialized in {mode}")
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down...")
        self.running = False
    
    async def initialize(self):
        """Initialize the bot and load existing data"""
        try:
            logger.info("Initializing trading bot...")
            
            # Test API connection
            account_info = await self.client.get_account_info()
            if not account_info:
                logger.error("Failed to connect to Binance API")
                return False
            
            mode = "testnet" if self.config.BINANCE_TESTNET else "live"
            logger.info(f"Successfully connected to Binance {mode} API")
            
            # Get initial symbol list
            exchange_info = await self.client.get_exchange_info()
            for symbol_info in exchange_info.get('symbols', []):
                if symbol_info['symbol'].endswith('USDC'):
                    self.client.known_symbols.add(symbol_info['symbol'])
            
            logger.info(f"Loaded {len(self.client.known_symbols)} existing USDC symbols")
            
            # Setup new listing callback
            self.client.add_new_listing_callback(self.strategy.handle_new_listing)
            
            # Load existing positions from database
            open_trades = self.db.get_open_trades()
            for trade in open_trades:
                symbol = trade['symbol']
                self.strategy.active_positions[symbol] = {
                    'trade_id': trade['id'],
                    'quantity': trade['quantity'],
                    'entry_price': trade['price'],
                    'entry_time': time.time(),
                    'order_id': None
                }
            
            logger.info(f"Loaded {len(self.strategy.active_positions)} existing positions")
            
            return True
            
        except Exception as e:
            logger.error(f"Error during initialization: {e}")
            return False
    
    async def scan_for_new_listings(self):
        """Periodically scan for new listings"""
        try:
            logger.info(f"🔍 SCANNING FOR NEW LISTINGS...")
            logger.info(f"   📊 Exchange: Binance")
            logger.info(f"   💰 Target Pairs: USDC pairs only")
            logger.info(f"   🕐 Scan Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            new_listings = await self.client.scan_for_new_listings()
            
            if new_listings:
                logger.info(f"   🎯 FOUND {len(new_listings)} NEW LISTING(S)!")
                for listing in new_listings:
                    symbol = listing['symbol']
                    logger.info(f"   📈 New Listing: {symbol}")
                    
                    # Handle the new listing
                    await self.strategy.handle_new_listing(symbol, listing)
            else:
                logger.info(f"   ⏳ No new listings found - continuing to monitor...")
                
        except Exception as e:
            logger.error(f"❌ ERROR: Error scanning for new listings: {e}")
    
    async def monitor_positions(self):
        """Monitor active positions for profit taking/stop loss"""
        try:
            if self.strategy.active_positions:
                logger.info(f"Monitoring {len(self.strategy.active_positions)} active positions")
                await self.strategy.monitor_all_positions()
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    async def print_status(self):
        """Print current bot status"""
        try:
            # Get account balance
            usdc_balance = await self.client.get_balance(self.config.TRADING_PAIR)
            
            # Get daily trade count
            daily_trades = self.db.get_daily_trade_count()
            
            # Get active positions
            active_positions = self.strategy.get_active_positions()
            
            mode = "TESTNET" if self.config.BINANCE_TESTNET else "LIVE"
            logger.info(f"🤖 === BOT STATUS ({mode}) ===")
            logger.info(f"   💰 USDC Balance: ${usdc_balance:.2f}")
            logger.info(f"   📊 Daily Trades: {daily_trades}/{self.config.MAX_TRADES_PER_DAY}")
            logger.info(f"   📈 Active Positions: {len(active_positions)}")
            logger.info(f"   🎯 Take Profit Target: {self.config.PROFIT_TAKE_PERCENTAGE}%")
            logger.info(f"   🛑 Stop Loss Level: {self.config.STOP_LOSS_PERCENTAGE}%")
            logger.info(f"   💸 Position Size: {self.config.ALLOCATION_PERCENTAGE}% of balance")
            
            if active_positions:
                logger.info(f"   📋 ACTIVE POSITIONS:")
                total_pnl = 0
                for symbol, position in active_positions.items():
                    current_price = await self.client.get_symbol_price(symbol)
                    if current_price:
                        pnl_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100
                        pnl_usdc = (current_price - position['entry_price']) * position['quantity']
                        total_pnl += pnl_usdc
                        
                        status_emoji = "🟢" if pnl_pct > 0 else "🔴"
                        logger.info(f"      {status_emoji} {symbol}: {pnl_pct:+.2f}% (${pnl_usdc:+.2f})")
                        logger.info(f"         Entry: ${position['entry_price']:.6f} | Current: ${current_price:.6f}")
                
                logger.info(f"   📊 TOTAL P&L: ${total_pnl:+.2f}")
            else:
                logger.info(f"   ⏳ No active positions - waiting for new listings...")
            
            logger.info(f"   🔍 Scanning every {self.config.SCAN_INTERVAL_SECONDS} seconds")
            logger.info(f"   📈 Monitoring positions every 30 seconds")
            
        except Exception as e:
            logger.error(f"❌ ERROR: Error printing status: {e}")
    
    async def run(self):
        """Main bot loop"""
        try:
            # Initialize
            if not await self.initialize():
                logger.error("Failed to initialize bot")
                return
            
            self.running = True
            logger.info("Starting trading bot...")
            
            # Schedule periodic tasks
            schedule.every(self.config.SCAN_INTERVAL_SECONDS).seconds.do(
                lambda: asyncio.create_task(self.scan_for_new_listings())
            )
            schedule.every(30).seconds.do(
                lambda: asyncio.create_task(self.monitor_positions())
            )
            schedule.every(5).minutes.do(
                lambda: asyncio.create_task(self.print_status())
            )
            
            # Main loop
            while self.running:
                schedule.run_pending()
                await asyncio.sleep(1)
                
        except Exception as e:
            logger.error(f"Error in main loop: {e}")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """Shutdown the bot gracefully"""
        try:
            logger.info("Shutting down trading bot...")
            
            # Close all positions if configured
            if self.strategy.active_positions:
                logger.info("Closing all active positions...")
                await self.strategy.close_all_positions()
            
            # Close WebSocket connections
            self.client.close()
            
            logger.info("Trading bot shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Binance New Listing Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run in testnet mode (safe testing)
  python main.py --testnet

  # Run in live mode (real money)
  python main.py --live

  # Run with custom parameters
  python main.py --testnet --allocation 5 --max-trades 3 --profit-take 15

  # Run with custom API keys
  python main.py --live --api-key YOUR_KEY --secret-key YOUR_SECRET

  # Run with custom scan interval
  python main.py --testnet --scan-interval 60
        """
    )
    
    # Run mode
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument(
        '--testnet', 
        action='store_true',
        help='Run in testnet mode (safe testing with fake money)'
    )
    mode_group.add_argument(
        '--live', 
        action='store_true',
        help='Run in live mode (real money trading)'
    )
    
    # API Configuration
    parser.add_argument(
        '--api-key',
        help='Binance API key (overrides .env file)'
    )
    parser.add_argument(
        '--secret-key',
        help='Binance secret key (overrides .env file)'
    )
    
    # Trading Parameters
    parser.add_argument(
        '--allocation',
        type=float,
        help='Percentage of USDC to use per trade (default: 10)'
    )
    parser.add_argument(
        '--max-trades',
        type=int,
        help='Maximum trades per day (default: 5)'
    )
    parser.add_argument(
        '--profit-take',
        type=float,
        help='Take profit percentage (default: 20)'
    )
    parser.add_argument(
        '--stop-loss',
        type=float,
        help='Stop loss percentage (default: 10)'
    )
    
    # Position Sizing
    parser.add_argument(
        '--max-position',
        type=float,
        help='Maximum position size in USDC (default: 100)'
    )
    parser.add_argument(
        '--min-position',
        type=float,
        help='Minimum position size in USDC (default: 10)'
    )
    
    # Detection Parameters
    parser.add_argument(
        '--scan-interval',
        type=int,
        help='Scan interval in seconds (default: 30)'
    )
    parser.add_argument(
        '--min-volume',
        type=float,
        help='Minimum 24h volume requirement (default: 100000)'
    )
    parser.add_argument(
        '--min-market-cap',
        type=float,
        help='Minimum market cap requirement (default: 1000000)'
    )
    
    # Logging
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Log level (default: INFO)'
    )
    parser.add_argument(
        '--log-file',
        help='Log file path (default: trading_bot.log)'
    )
    
    # Database
    parser.add_argument(
        '--db-file',
        help='Database file path (default: trades.db)'
    )
    
    return parser.parse_args()

def create_config_from_args(args):
    """Create configuration from command line arguments"""
    config = Config()
    
    # Override testnet setting
    config.BINANCE_TESTNET = args.testnet
    
    # Override API keys if provided
    if args.api_key:
        config.BINANCE_API_KEY = args.api_key
    if args.secret_key:
        config.BINANCE_SECRET_KEY = args.secret_key
    
    # Override trading parameters
    if args.allocation is not None:
        config.ALLOCATION_PERCENTAGE = args.allocation
    if args.max_trades is not None:
        config.MAX_TRADES_PER_DAY = args.max_trades
    if args.profit_take is not None:
        config.PROFIT_TAKE_PERCENTAGE = args.profit_take
    if args.stop_loss is not None:
        config.STOP_LOSS_PERCENTAGE = args.stop_loss
    
    # Override position sizing
    if args.max_position is not None:
        config.MAX_POSITION_SIZE_USDC = args.max_position
    if args.min_position is not None:
        config.MIN_POSITION_SIZE_USDC = args.min_position
    
    # Override detection parameters
    if args.scan_interval is not None:
        config.SCAN_INTERVAL_SECONDS = args.scan_interval
    if args.min_volume is not None:
        config.MIN_VOLUME_24H = args.min_volume
    if args.min_market_cap is not None:
        config.MIN_MARKET_CAP = args.min_market_cap
    
    # Override logging
    if args.log_level:
        config.LOG_LEVEL = args.log_level
    if args.log_file:
        config.LOG_FILE = args.log_file
    
    # Override database
    if args.db_file:
        config.DATABASE_FILE = args.db_file
    
    return config

async def main():
    """Main entry point"""
    try:
        # Parse command line arguments
        args = parse_arguments()
        
        # Create configuration from arguments
        config = create_config_from_args(args)
        
        # Validate API keys
        if not config.BINANCE_API_KEY or not config.BINANCE_SECRET_KEY:
            logger.error("API key and secret key are required. Set them in .env file or use --api-key and --secret-key arguments.")
            sys.exit(1)
        
        # Create and run bot
        bot = TradingBot(config)
        await bot.run()
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main()) 
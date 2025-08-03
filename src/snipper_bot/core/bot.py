#!/usr/bin/env python3
"""
Ultra-Fast Binance New Listing Sniper Bot
Optimized for maximum speed while respecting API limits
"""

import asyncio
import signal
import time
import schedule
from loguru import logger
from ..configs.optimized_config import OptimizedConfig
from ..clients.fast_binance_client import FastBinanceClient
from ..strategies.fast_strategy import FastTradingStrategy
from .database import TradeDatabase
from ..utils.telegram import TelegramNotifier, ConsentManager

class FastTradingBot:
    def __init__(self, config: OptimizedConfig):
        self.config = config
        self.db = TradeDatabase(config.DATABASE_FILE)
        self.client = FastBinanceClient(config.BINANCE_API_KEY, config.BINANCE_SECRET_KEY, config, self.db)
        self.strategy = FastTradingStrategy(self.client, self.db, config, self)
        self.running = False
        
        # Initialize Telegram notifier and consent manager
        self.telegram = TelegramNotifier(config.TELEGRAM_BOT_TOKEN, config.TELEGRAM_CHAT_ID)
        self.consent_manager = ConsentManager(self.telegram)
        
        # Set up the consent manager reference in telegram notifier
        self.telegram.set_consent_manager(self.consent_manager)
        
        # Set up signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
    
    def signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        if not self.running:
            # Already shutting down, exit gracefully
            logger.warning("Multiple shutdown signals received, exiting gracefully...")
            import sys
            sys.exit(1)
        
        logger.info("Shutdown signal received. Closing bot gracefully...")
        self.running = False
    
    async def initialize(self):
        """Initialize the bot"""
        try:
            # Start the client
            await self.client.start()
            
            # Test Telegram connection
            if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
                telegram_connected = await self.telegram.test_connection()
                if telegram_connected:
                    await self.telegram.send_notification("Bot Started", "🚀 Snipper Bot is now running and monitoring for new listings!", "🤖")
                else:
                    logger.warning("📱 Telegram connection failed - notifications disabled")
            
            # Set up new listing callback
            self.client.add_new_listing_callback(self.strategy.handle_new_listing)
            
            # Load existing positions from database (respecting consent settings)
            open_trades = self.db.get_open_trades()
            loaded_count = 0
            skipped_count = 0
            
            for trade in open_trades:
                symbol = trade['symbol']
                entry_price = trade['price']
                
                # Check if consent is required and if this position should be loaded
                should_load = True
                if self.config.REQUIRE_BUY_CONSENT:
                    # For positions loaded from database, we can't verify if consent was given
                    # So we skip loading them to be safe
                    should_load = False
                    logger.warning(f"   ⚠️ Skipping position {symbol} - consent required but can't verify approval")
                
                if should_load:
                    self.strategy.active_positions[symbol] = {
                        'entry_price': entry_price,
                        'quantity': trade['quantity'],
                        'order_id': trade.get('id'),
                        'entry_time': time.time()
                    }
                    
                    # Initialize position peak tracking for loaded positions
                    self.strategy.position_peaks[symbol] = entry_price
                    logger.info(f"   🔧 Loaded position {symbol} with peak tracking initialized at ${entry_price:.6f}")
                    loaded_count += 1
                else:
                    skipped_count += 1
            
            if loaded_count > 0:
                logger.info(f"Loaded {loaded_count} existing positions")
            if skipped_count > 0:
                logger.warning(f"Skipped {skipped_count} positions due to consent requirements")
            
            # Load persisted stop losses for active positions
            await self.strategy.load_persisted_stop_losses()
            
            logger.warning("Consider cleaning the database if you want to remove old unapproved positions")
            
            return True
            
        except Exception as e:
            logger.error(f"Error during initialization: {e}")
            await self.notify_error(f"Initialization failed: {e}", "Bot startup")
            return False
    
    async def scan_for_new_listings(self):
        """Fast scan for new listings"""
        try:
            if not self.config.MINIMAL_LOGGING:
                logger.info(f"🔍 SCANNING FOR NEW LISTINGS...")
                logger.info(f"   📊 Exchange: Binance")
                logger.info(f"   💰 Target Pairs: USDC pairs only")
                logger.info(f"   🕐 Scan Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            new_listings = await self.client.scan_for_new_listings()
            
            if new_listings:
                if not self.config.MINIMAL_LOGGING:
                    logger.info(f"   🎯 FOUND {len(new_listings)} NEW LISTING(S)!")
                    for listing in new_listings:
                        symbol = listing['symbol']
                        logger.info(f"   📈 New Listing: {symbol}")
                
                # Process listings in parallel for speed
                tasks = []
                for listing in new_listings:
                    symbol = listing['symbol']
                    task = self.strategy.handle_new_listing(symbol, listing)
                    tasks.append(task)
                
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
            else:
                if not self.config.MINIMAL_LOGGING:
                    logger.info(f"   ⏳ No new listings found - continuing to monitor...")
            
        except Exception as e:
            logger.error(f"❌ ERROR: Error scanning for new listings: {e}")
    
    async def monitor_positions(self):
        """Monitor active positions"""
        try:
            if self.strategy.active_positions:
                await self.strategy.monitor_all_positions()
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    async def send_telegram_notification(self, message: str):
        """Send a Telegram notification"""
        if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
            await self.telegram.send_message(message)
    
    async def notify_new_listing(self, symbol: str, price: float, volume_24h: float = None):
        """Send new listing notification"""
        if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
            await self.telegram.send_new_listing_notification(symbol, price, volume_24h)
    
    async def notify_trade(self, symbol: str, action: str, price: float, quantity: float, reason: str = ""):
        """Send trade notification"""
        if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
            await self.telegram.send_trade_notification(symbol, action, price, quantity, reason)
    
    async def notify_profit(self, symbol: str, profit_pct: float, profit_usdc: float, reason: str = ""):
        """Send profit notification"""
        if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
            await self.telegram.send_profit_notification(symbol, profit_pct, profit_usdc, reason)
    
    async def notify_loss(self, symbol: str, loss_pct: float, loss_usdc: float, reason: str = ""):
        """Send loss notification"""
        if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
            await self.telegram.send_loss_notification(symbol, loss_pct, loss_usdc, reason)
    
    async def notify_error(self, error: str, context: str = ""):
        """Send error notification"""
        if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
            await self.telegram.send_error_notification(error, context)
    
    async def check_telegram_updates(self):
        """Check for incoming Telegram updates (consent responses)"""
        try:
            if not self.config.ENABLE_NOTIFICATIONS or not self.telegram.enabled:
                return
            
            # Get updates with a short timeout
            updates = await self.telegram.get_updates(timeout=1)
            
            for update in updates:
                # Handle the update
                await self.telegram.handle_incoming_message(update)
                
        except Exception as e:
            # Don't log every error to avoid spam, only log occasionally
            if hasattr(self, '_last_telegram_error_time'):
                if time.time() - self._last_telegram_error_time > 60:  # Log once per minute
                    logger.error(f"Error checking Telegram updates: {e}")
                    self._last_telegram_error_time = time.time()
            else:
                self._last_telegram_error_time = time.time()
    
    async def print_status(self):
        """Print current bot status"""
        try:
            if self.config.MINIMAL_LOGGING:
                return
            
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
            logger.info(f"   📉 Trailing Stop: {self.config.TRAILING_STOP_PERCENTAGE}% from peak")
            logger.info(f"   🎯 Partial Profits: {', '.join(map(str, self.config.PARTIAL_TAKE_PERCENTAGES))}%")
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
        """Main bot loop optimized for speed"""
        try:
            # Initialize
            if not await self.initialize():
                logger.error("Failed to initialize bot")
                return
            
            self.running = True
            logger.info("🚀 Starting FAST trading bot...")
            logger.info(f"📊 Mode: {'TESTNET (Safe Testing)' if self.config.BINANCE_TESTNET else 'LIVE (Real Money)'}")
            logger.info(f"⚡ Scan Interval: {self.config.SCAN_INTERVAL_SECONDS} seconds")
            logger.info(f"🔍 Logging: {'Minimal' if self.config.MINIMAL_LOGGING else 'Verbose'}")
            logger.info("--------------------------------------------------")
            
            # Main loop with minimal overhead
            while self.running:
                try:
                    # Check if we should still be running
                    if not self.running:
                        break
                    
                    # Scan for new listings
                    await self.scan_for_new_listings()
                    
                    # Check again after potentially long operation
                    if not self.running:
                        break
                    
                    # Monitor positions
                    await self.monitor_positions()
                    
                    # Check again after potentially long operation
                    if not self.running:
                        break
                    
                    # Check for Telegram updates (consent responses)
                    if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
                        await self.check_telegram_updates()
                    
                    # Check again after potentially long operation
                    if not self.running:
                        break
                    
                    # Print status (only if not minimal logging)
                    if not self.config.MINIMAL_LOGGING:
                        await self.print_status()
                    
                    # Wait for next scan (with frequent checks for shutdown)
                    for _ in range(self.config.SCAN_INTERVAL_SECONDS):
                        if not self.running:
                            break
                        await asyncio.sleep(1)
                    
                except KeyboardInterrupt:
                    logger.info("KeyboardInterrupt received in main loop")
                    self.running = False
                    break
                except Exception as e:
                    logger.error(f"Error in main loop: {e}")
                    if not self.running:
                        break
                    await asyncio.sleep(1)
            
        except Exception as e:
            logger.error(f"Fatal error in bot: {e}")
        finally:
            await self.shutdown()
    
    async def shutdown(self):
        """Graceful shutdown"""
        try:
            logger.info("Shutting down bot...")
            
            # Send shutdown notification
            if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
                await self.telegram.send_notification("Bot Shutdown", "🛑 Snipper Bot is shutting down...", "🔴")
            
            # Check if we should force close positions on shutdown
            if self.config.FORCE_CLOSE_ON_SHUTDOWN:
                logger.warning("⚠️ FORCE_CLOSE_ON_SHUTDOWN enabled - closing all positions")
                results = await self.strategy.close_all_positions()
                
                successful_count = len(results['successful'])
                failed_count = len(results['failed'])
                total_positions = results['total_positions']
                
                if successful_count > 0:
                    logger.info(f"✅ Shutdown: {successful_count} positions closed successfully")
                
                if failed_count > 0:
                    logger.error(f"❌ Shutdown: {failed_count} positions failed to close")
                    for failure in results['failed']:
                        logger.error(f"   • {failure['symbol']}: {failure['error']}")
                    
                    # Send notification about failed positions
                    if self.config.ENABLE_NOTIFICATIONS and self.telegram.enabled:
                        notification_text = f"Shutdown position closure results:\n"
                        notification_text += f"✅ Successful: {successful_count}\n"
                        notification_text += f"❌ Failed: {failed_count}\n"
                        notification_text += f"📊 Total: {total_positions}"
                        
                        if failed_count > 0:
                            notification_text += f"\n\nFailed positions:\n"
                            for failure in results['failed']:
                                notification_text += f"• {failure['symbol']}: {failure['error']}\n"
                        
                        await self.telegram.send_notification(
                            "🛑 SHUTDOWN POSITION CLOSURE",
                            notification_text,
                            "⚠️" if failed_count > 0 else "🔴"
                        )
            else:
                logger.info("✅ Keeping positions open on shutdown (FORCE_CLOSE_ON_SHUTDOWN=false)")
                # Just log current positions without closing them
                active_positions = self.strategy.get_active_positions()
                if active_positions:
                    logger.info(f"📋 Active positions remaining: {list(active_positions.keys())}")
                    logger.info("💡 Use --force-close-on-shutdown to close positions on shutdown")
            
            # Stop client
            await self.client.stop()
            
            logger.info("Bot shutdown complete")
            
        except Exception as e:
            logger.error(f"Error during shutdown: {e}")
            await self.notify_error(f"Shutdown error: {e}", "Bot shutdown")

def parse_arguments():
    """Parse command line arguments"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Ultra-Fast Binance New Listing Sniper Bot')
    
    # Mode selection
    parser.add_argument('--testnet', action='store_true', help='Run in testnet mode (safe testing)')
    parser.add_argument('--live', action='store_true', help='Run in live mode (real money)')
    
    # API configuration
    parser.add_argument('--api-key', help='Binance API key')
    parser.add_argument('--secret-key', help='Binance secret key')
    
    # Speed optimization
    parser.add_argument('--scan-interval', type=int, default=3, help='Scan interval in seconds (default: 3)')
    parser.add_argument('--websocket', action='store_true', default=True, help='Enable WebSocket (default: true)')
    parser.add_argument('--minimal-logging', action='store_true', help='Minimal logging for speed (default: verbose for testnet)')
    parser.add_argument('--verbose', action='store_true', help='Verbose logging (overrides minimal-logging)')
    
    # Trading parameters
    parser.add_argument('--allocation', type=float, default=10, help='USDC allocation percentage (default: 10)')
    parser.add_argument('--max-trades', type=int, default=10, help='Maximum trades per day (default: 10)')
    parser.add_argument('--profit-take', type=float, default=50, help='Take profit percentage (default: 50)')
    parser.add_argument('--stop-loss', type=float, default=15, help='Stop loss percentage (default: 15)')
    parser.add_argument('--trailing-stop', type=float, default=20, help='Trailing stop percentage (default: 20)')
    parser.add_argument('--partial-take', action='store_true', default=True, help='Enable partial profit taking (default: true)')
    
    # Database
    parser.add_argument('--db-file', default='trades.db', help='Database file path (default: trades.db)')
    
    # Shutdown behavior
    parser.add_argument('--force-close-on-shutdown', action='store_true', help='Force close all positions when shutting down (default: false)')
    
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
    
    # Shutdown behavior
    config.FORCE_CLOSE_ON_SHUTDOWN = args.force_close_on_shutdown
    
    return config

async def main():
    """Main entry point"""
    try:
        # Parse arguments
        args = parse_arguments()
        
        # Create config
        config = create_config_from_args(args)
        
        # Set up logging
        logger.remove()
        if config.MINIMAL_LOGGING:
            logger.add(lambda msg: print(msg, end=""), level="ERROR")  # Only errors
        else:
            logger.add(lambda msg: print(msg, end=""), level="INFO")
        
        # Create and run bot
        bot = FastTradingBot(config)
        await bot.run()
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Fatal error: {e}")

if __name__ == "__main__":
    asyncio.run(main()) 
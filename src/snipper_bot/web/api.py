#!/usr/bin/env python3
"""
FastAPI Web Interface for Snipper Bot
Provides real-time dashboard, API endpoints, and bot controls
"""

import asyncio
import json
import math
import os
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import uvicorn
from loguru import logger

from ..core.bot import FastTradingBot
from ..configs.optimized_config import OptimizedConfig
from ..core.database import TradeDatabase


class BotConfig(BaseModel):
    """Bot configuration model for API"""
    allocation_percentage: float
    max_trades_per_day: int
    profit_take_percentage: float
    stop_loss_percentage: float
    trailing_stop_percentage: float
    scan_interval_seconds: int
    minimal_logging: bool
    binance_testnet: bool

class BotStartConfig(BaseModel):
    """Complete bot configuration for dashboard startup"""
    # Mode
    testnet: bool = True
    
    # Database Settings
    clean_database: bool = False
    
    # Consent Settings
    require_buy_consent: bool = False
    require_sell_consent: bool = False
    consent_timeout_seconds: int = 60
    
    # Simulation Settings5trh
    simulate_new_listings: bool = False
    simulation_interval_seconds: int = 60
    
    # Trading Settings
    allocation_percentage: float = 10.0
    max_trades_per_day: int = 10
    profit_take_percentage: float = 50.0
    stop_loss_percentage: float = 15.0
    trailing_stop_percentage: float = 20.0
    scan_interval_seconds: int = 3
    
    # Notifications
    enable_notifications: bool = True
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    
    # Logging
    verbose: bool = False
    minimal_logging: bool = False


class BotStartResponse(BaseModel):
    """Response model for bot start endpoint"""
    message: str
    config: Dict[str, Any]


class BotStatus(BaseModel):
    """Bot status model for API"""
    running: bool
    mode: str  # "TESTNET" or "LIVE"
    usdc_balance: float
    daily_trades: int
    max_daily_trades: int
    active_positions: int
    total_pnl: float
    scan_interval: int
    uptime_seconds: int


class TradeInfo(BaseModel):
    """Trade information model"""
    id: int
    symbol: str
    side: str
    quantity: float
    price: float
    total_cost: float
    timestamp: str
    status: str
    profit_loss: Optional[float] = None
    close_price: Optional[float] = None
    close_time: Optional[str] = None
    environment: str = "testnet"


class PositionInfo(BaseModel):
    """Active position information"""
    symbol: str
    entry_price: float
    current_price: float
    quantity: float
    pnl_percentage: float
    pnl_usdc: float
    entry_time: str
    is_simulated: bool = False

class StopLossRequest(BaseModel):
    """Stop loss request model"""
    stop_loss_percentage: float
    use_default: bool = False


class WebSocketManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
    
    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")
    
    async def broadcast(self, message: dict):
        """Broadcast message to all connected clients"""
        if not self.active_connections:
            return
            
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception as e:
                logger.error(f"Error sending WebSocket message: {e}")
                disconnected.append(connection)
        
        # Remove disconnected clients
        for connection in disconnected:
            self.disconnect(connection)


class SnipperBotAPI:
    """Main API class for the Snipper Bot web interface"""

    def __init__(self):
        self.app = FastAPI(title="Snipper Bot API", version="1.0.0")
        self.bot: Optional[FastTradingBot] = None
        self.bot_task: Optional[asyncio.Task] = None
        self.config: Optional[OptimizedConfig] = None
        self.db: Optional[TradeDatabase] = None
        self.websocket_manager = WebSocketManager()
        self.config_persistence = ConfigPersistence()
        self.start_time = time.time()
        
        self._setup_static_files()
        self._setup_routes()
    
    def _setup_static_files(self):
        """Setup static file serving"""
        static_path = Path(__file__).parent / "static"
        static_path.mkdir(exist_ok=True)
        self.app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    
    def _setup_routes(self):
        """Setup all API routes"""
        
        # Global exception handler for unhandled errors
        @self.app.exception_handler(Exception)
        async def global_exception_handler(request: Request, exc: Exception):
            logger.error(f"Unhandled exception in {request.url}: {exc}")
            logger.error(f"Exception type: {type(exc)}")
            import traceback
            logger.error(f"Traceback: {traceback.format_exc()}")
            return {"error": "Internal server error", "detail": str(exc)}
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard(request: Request):
            """Main dashboard page"""
            template_path = Path(__file__).parent / "templates" / "dashboard.html"
            with open(template_path, 'r', encoding='utf-8') as f:
                html_content = f.read()
            return HTMLResponse(content=html_content)
        

        

        

        
        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket endpoint for real-time updates"""
            await self.websocket_manager.connect(websocket)
            try:
                while True:
                    # Send periodic updates
                    try:
                        if self.bot and self.config and self.db:
                            status = await self._get_bot_status()
                            positions = await self._get_active_positions()
                            
                            await websocket.send_text(json.dumps({
                                "type": "status_update",
                                "data": {
                                    "status": status.dict(),
                                    "positions": [p.dict() for p in positions]
                                }
                            }))
                        else:
                            # Send basic status even if bot isn't running
                            await websocket.send_text(json.dumps({
                                "type": "status_update",
                                "data": {
                                    "status": {
                                        "running": False,
                                        "mode": "UNKNOWN",
                                        "usdc_balance": 0.0,
                                        "daily_trades": 0,
                                        "max_daily_trades": 10,
                                        "active_positions": 0,
                                        "total_pnl": 0.0,
                                        "scan_interval": 3,
                                        "uptime_seconds": 0
                                    },
                                    "positions": []
                                }
                            }))
                    except Exception as update_error:
                        if await self._handle_websocket_error(websocket, update_error):
                            break
                    
                    await asyncio.sleep(5)  # Update every 5 seconds
                    
            except WebSocketDisconnect:
                self.websocket_manager.disconnect(websocket)
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                self.websocket_manager.disconnect(websocket)
        
        @self.app.get("/api/status")
        async def get_status() -> BotStatus:
            """Get current bot status"""
            if not self.bot or not self.config or not self.db:
                raise HTTPException(status_code=503, detail="Bot not initialized")
            
            return await self._get_bot_status()
        
        @self.app.get("/api/config")
        async def get_config() -> BotConfig:
            """Get current bot configuration"""
            if not self.config:
                raise HTTPException(status_code=503, detail="Config not loaded")
            
            return BotConfig(
                allocation_percentage=self.config.ALLOCATION_PERCENTAGE,
                max_trades_per_day=self.config.MAX_TRADES_PER_DAY,
                profit_take_percentage=self.config.PROFIT_TAKE_PERCENTAGE,
                stop_loss_percentage=self.config.STOP_LOSS_PERCENTAGE,
                trailing_stop_percentage=self.config.TRAILING_STOP_PERCENTAGE,
                scan_interval_seconds=self.config.SCAN_INTERVAL_SECONDS,
                minimal_logging=self.config.MINIMAL_LOGGING,
                binance_testnet=self.config.BINANCE_TESTNET
            )
        
        @self.app.get("/api/bot/config")
        async def get_bot_start_config() -> BotStartConfig:
            """Get current bot startup configuration"""
            # Try to load saved configuration first
            saved_config = self.config_persistence.load_config()
            if saved_config:
                return saved_config
            
            # If no saved config, return current bot config or defaults
            if self.config:
                return BotStartConfig(
                    testnet=self.config.BINANCE_TESTNET,
                    require_buy_consent=self.config.REQUIRE_BUY_CONSENT,
                    require_sell_consent=self.config.REQUIRE_SELL_CONSENT,
                    consent_timeout_seconds=self.config.CONSENT_TIMEOUT_SECONDS,
                    simulate_new_listings=self.config.SIMULATE_NEW_LISTINGS,
                    simulation_interval_seconds=self.config.SIMULATION_INTERVAL_SECONDS,
                    allocation_percentage=self.config.ALLOCATION_PERCENTAGE,
                    max_trades_per_day=self.config.MAX_TRADES_PER_DAY,
                    profit_take_percentage=self.config.PROFIT_TAKE_PERCENTAGE,
                    stop_loss_percentage=self.config.STOP_LOSS_PERCENTAGE,
                    trailing_stop_percentage=self.config.TRAILING_STOP_PERCENTAGE,
                    scan_interval_seconds=self.config.SCAN_INTERVAL_SECONDS,
                    enable_notifications=self.config.ENABLE_NOTIFICATIONS,
                    telegram_bot_token=self.config.TELEGRAM_BOT_TOKEN,
                    telegram_chat_id=self.config.TELEGRAM_CHAT_ID,
                    verbose=self.config.LOG_LEVEL == "DEBUG",
                    minimal_logging=self.config.MINIMAL_LOGGING
                )
            
            # Return default configuration
            return self.config_persistence.get_default_config()
        
        @self.app.post("/api/config")
        async def update_config(new_config: BotConfig) -> Dict[str, str]:
            """Update bot configuration"""
            if not self.config:
                raise HTTPException(status_code=503, detail="Config not loaded")
            
            try:
                # Update the configuration
                self.config.ALLOCATION_PERCENTAGE = new_config.allocation_percentage
                self.config.MAX_TRADES_PER_DAY = new_config.max_trades_per_day
                self.config.PROFIT_TAKE_PERCENTAGE = new_config.profit_take_percentage
                self.config.STOP_LOSS_PERCENTAGE = new_config.stop_loss_percentage
                self.config.TRAILING_STOP_PERCENTAGE = new_config.trailing_stop_percentage
                self.config.SCAN_INTERVAL_SECONDS = new_config.scan_interval_seconds
                self.config.MINIMAL_LOGGING = new_config.minimal_logging
                self.config.BINANCE_TESTNET = new_config.binance_testnet
                
                await self.websocket_manager.broadcast({
                    "type": "config_updated",
                    "data": {"message": "Configuration updated"}
                })
                
                return {"message": "Configuration updated successfully"}
            except Exception as e:
                logger.error(f"Error updating config: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to update configuration: {str(e)}")
        
        @self.app.post("/api/bot/config/save")
        async def save_bot_config(save_config: BotStartConfig) -> Dict[str, str]:
            """Save bot configuration to file without starting the bot"""
            try:
                if self.config_persistence.save_config(save_config):
                    return {"message": "Configuration saved successfully"}
                else:
                    raise HTTPException(status_code=500, detail="Failed to save configuration")
            except Exception as e:
                logger.error(f"Error saving bot config: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to save configuration: {str(e)}")
        
        @self.app.get("/api/positions")
        async def get_positions() -> List[PositionInfo]:
            """Get current active positions"""
            if not self.bot:
                raise HTTPException(status_code=503, detail="Bot not initialized")
            
            return await self._get_active_positions()
        
        @self.app.get("/api/trades")
        async def get_trades(limit: int = 50, environment: str = "testnet") -> List[TradeInfo]:
            """Get recent trades"""
            if not self.db:
                raise HTTPException(status_code=503, detail="Database not initialized")
            
            trades = self._get_recent_trades(limit, environment)
            return trades
        
        @self.app.get("/api/trades/daily")
        async def get_daily_trades(environment: str = None) -> Dict[str, Any]:
            """Get daily trade statistics, optionally filtered by environment"""
            if not self.db:
                raise HTTPException(status_code=503, detail="Database not initialized")
            
            return self._get_daily_trade_stats(environment)
        
        @self.app.get("/api/trades/environment-stats")
        async def get_environment_stats() -> Dict[str, Any]:
            """Get trade statistics by environment"""
            if not self.db:
                raise HTTPException(status_code=503, detail="Database not initialized")
            
            stats = self.db.get_trade_environment_stats()
            return {
                "environment_stats": stats,
                "total_trades": sum(stats.values()),
                "environments": list(stats.keys())
            }
        
        @self.app.post("/api/bot/start")
        async def start_bot(start_config: BotStartConfig) -> BotStartResponse:
            """Start the trading bot with full configuration"""
            if self.bot and self.bot.running:
                raise HTTPException(status_code=400, detail="Bot is already running")
            
            try:
                # Clean database if requested
                if start_config.clean_database:
                    logger.info("🧹 Cleaning database before bot start...")
                    try:
                        import sqlite3
                        import os
                        
                        db_file = config.DATABASE_FILE
                        if os.path.exists(db_file):
                            with sqlite3.connect(db_file) as conn:
                                cursor = conn.cursor()
                                
                                # Get count of existing records
                                cursor.execute("SELECT COUNT(*) FROM new_listings")
                                listings_count = cursor.fetchone()[0]
                                
                                cursor.execute("SELECT COUNT(*) FROM trades")
                                trades_count = cursor.fetchone()[0]
                                
                                logger.info(f"📊 Found {listings_count} listings and {trades_count} trades to clean")
                                
                                if listings_count > 0 or trades_count > 0:
                                    # Delete all data
                                    cursor.execute("DELETE FROM trades")
                                    cursor.execute("DELETE FROM new_listings") 
                                    cursor.execute("DELETE FROM daily_trades")
                                    
                                    # Reset auto-increment counters
                                    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('trades', 'new_listings', 'daily_trades')")
                                    
                                    conn.commit()
                                    logger.info("✅ Database cleaned successfully!")
                                else:
                                    logger.info("✅ Database is already clean")
                        else:
                            logger.info("ℹ️ Database file doesn't exist - nothing to clean")
                    except Exception as e:
                        logger.error(f"❌ Error cleaning database: {e}")
                        # Continue with bot start even if cleaning fails
                
                # Save configuration to file for persistence
                if not self.config_persistence.save_config(start_config):
                    logger.warning("Failed to save configuration to file, but continuing with bot start")
                
                # Create a new configuration with the provided settings
                config = OptimizedConfig()
                
                # Apply the start configuration
                config.BINANCE_TESTNET = start_config.testnet
                config.REQUIRE_BUY_CONSENT = start_config.require_buy_consent
                config.REQUIRE_SELL_CONSENT = start_config.require_sell_consent
                config.CONSENT_TIMEOUT_SECONDS = start_config.consent_timeout_seconds
                config.SIMULATE_NEW_LISTINGS = start_config.simulate_new_listings
                config.SIMULATION_INTERVAL_SECONDS = start_config.simulation_interval_seconds
                config.ALLOCATION_PERCENTAGE = start_config.allocation_percentage
                config.MAX_TRADES_PER_DAY = start_config.max_trades_per_day
                config.PROFIT_TAKE_PERCENTAGE = start_config.profit_take_percentage
                config.STOP_LOSS_PERCENTAGE = start_config.stop_loss_percentage
                config.TRAILING_STOP_PERCENTAGE = start_config.trailing_stop_percentage
                config.SCAN_INTERVAL_SECONDS = start_config.scan_interval_seconds
                config.ENABLE_NOTIFICATIONS = start_config.enable_notifications
                config.MINIMAL_LOGGING = start_config.minimal_logging
                config.LOG_LEVEL = "DEBUG" if start_config.verbose else "INFO"
                
                # Set simulation and consent flags
                config.SIMULATION_ENABLED = config.SIMULATE_NEW_LISTINGS and config.BINANCE_TESTNET
                config.CONSENT_ENABLED = config.REQUIRE_BUY_CONSENT or config.REQUIRE_SELL_CONSENT
                
                # Set Telegram credentials if provided
                if start_config.telegram_bot_token:
                    config.TELEGRAM_BOT_TOKEN = start_config.telegram_bot_token
                if start_config.telegram_chat_id:
                    config.TELEGRAM_CHAT_ID = start_config.telegram_chat_id
                
                # Update the API's config reference
                self.config = config
                
                # Create and start the bot
                self.bot = FastTradingBot(config)
                
                # Set up WebSocket callback for real-time notifications
                async def websocket_notification_callback(message_type: str, data: dict):
                    await self.websocket_manager.broadcast({
                        "type": message_type,
                        "data": data
                    })
                
                self.bot.strategy.set_websocket_callback(websocket_notification_callback)
                self.bot_task = asyncio.create_task(self.bot.run())
                
                # Log the configuration
                logger.info(f"Bot started with configuration:")
                logger.info(f"  Testnet: {config.BINANCE_TESTNET}")
                logger.info(f"  Buy Consent: {config.REQUIRE_BUY_CONSENT}")
                logger.info(f"  Sell Consent: {config.REQUIRE_SELL_CONSENT}")
                logger.info(f"  Simulation: {config.SIMULATION_ENABLED}")
                logger.info(f"  Simulate New Listings: {config.SIMULATE_NEW_LISTINGS}")
                logger.info(f"  Simulation Interval: {config.SIMULATION_INTERVAL_SECONDS}s")
                logger.info(f"  Notifications: {config.ENABLE_NOTIFICATIONS}")
                logger.info(f"  Verbose: {start_config.verbose}")
                
                await self.websocket_manager.broadcast({
                    "type": "bot_started",
                    "data": {
                        "message": "Bot started successfully",
                        "config": {
                            "testnet": config.BINANCE_TESTNET,
                            "consent_enabled": config.CONSENT_ENABLED,
                            "simulation_enabled": config.SIMULATION_ENABLED,
                            "notifications_enabled": config.ENABLE_NOTIFICATIONS
                        }
                    }
                })
                
                return BotStartResponse(
                    message="Bot started successfully",
                    config={
                        "testnet": config.BINANCE_TESTNET,
                        "consent_enabled": config.CONSENT_ENABLED,
                        "simulation_enabled": config.SIMULATION_ENABLED,
                        "notifications_enabled": config.ENABLE_NOTIFICATIONS
                    }
                )
            except Exception as e:
                logger.error(f"Error starting bot: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to start bot: {str(e)}")
        
        @self.app.post("/api/bot/stop")
        async def stop_bot() -> Dict[str, str]:
            """Stop the trading bot"""
            if not self.bot or not self.bot.running:
                raise HTTPException(status_code=400, detail="Bot is not running")
            
            try:
                self.bot.running = False
                if self.bot_task:
                    self.bot_task.cancel()
                    try:
                        await self.bot_task
                    except asyncio.CancelledError:
                        pass
                
                await self.websocket_manager.broadcast({
                    "type": "bot_stopped",
                    "data": {"message": "Bot stopped successfully"}
                })
                
                return {"message": "Bot stopped successfully"}
            except Exception as e:
                logger.error(f"Error stopping bot: {e}")
                raise HTTPException(status_code=500, detail=f"Failed to stop bot: {str(e)}")
        
        @self.app.post("/api/bot/clean-database")
        async def clean_database() -> Dict[str, str]:
            """Clean all data from the database"""
            try:
                import sqlite3
                import os
                
                db_file = self.config.DATABASE_FILE if self.config else "trades.db"
                
                if not os.path.exists(db_file):
                    return {"message": "Database file doesn't exist - nothing to clean"}
                
                with sqlite3.connect(db_file) as conn:
                    cursor = conn.cursor()
                    
                    # Get count of existing records
                    cursor.execute("SELECT COUNT(*) FROM new_listings")
                    listings_count = cursor.fetchone()[0]
                    
                    cursor.execute("SELECT COUNT(*) FROM trades")
                    trades_count = cursor.fetchone()[0]
                    
                    if listings_count == 0 and trades_count == 0:
                        return {"message": "Database is already clean"}
                    
                    # Delete all data
                    cursor.execute("DELETE FROM trades")
                    cursor.execute("DELETE FROM new_listings") 
                    cursor.execute("DELETE FROM daily_trades")
                    
                    # Reset auto-increment counters
                    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('trades', 'new_listings', 'daily_trades')")
                    
                    conn.commit()
                    
                    logger.info(f"🧹 Database cleaned: {listings_count} listings and {trades_count} trades removed")
                    
                    # Broadcast the database clean event
                    await self.websocket_manager.broadcast({
                        "type": "database_cleaned",
                        "data": {
                            "message": f"Database cleaned: {listings_count} listings and {trades_count} trades removed",
                            "listings_removed": listings_count,
                            "trades_removed": trades_count
                        }
                    })
                    
                    return {
                        "message": f"Database cleaned successfully: {listings_count} listings and {trades_count} trades removed",
                        "listings_removed": listings_count,
                        "trades_removed": trades_count
                    }
                    
            except Exception as e:
                error_msg = f"Error cleaning database: {str(e)}"
                logger.error(error_msg)
                raise HTTPException(status_code=500, detail=error_msg)
        
        @self.app.post("/api/bot/panic-sell")
        async def panic_sell() -> Dict[str, str]:
            """Emergency sell all active positions immediately"""
            try:
                if self.bot and self.bot.strategy:
                    # Get count of positions before closing
                    active_positions = self.bot.strategy.get_active_positions()
                    positions_count = len(active_positions)
                    
                    if positions_count > 0:
                        logger.warning(f"🚨 PANIC SELL INITIATED - Closing {positions_count} positions")
                        
                        # Close all positions immediately and get results
                        results = await self.bot.strategy.close_all_positions()
                        
                        successful_count = len(results['successful'])
                        failed_count = len(results['failed'])
                        total_positions = results['total_positions']
                        
                        # Build detailed message
                        if successful_count > 0 and failed_count == 0:
                            message = f"🚨 PANIC SELL COMPLETED: {successful_count} positions sold successfully"
                        elif successful_count > 0 and failed_count > 0:
                            message = f"🚨 PANIC SELL PARTIAL: {successful_count} sold, {failed_count} failed"
                        elif successful_count == 0 and failed_count > 0:
                            message = f"💀 PANIC SELL FAILED: {failed_count} positions failed to close"
                        else:
                            message = "No active positions to sell"
                        
                        # Send detailed emergency notification to Telegram
                        if self.bot.telegram:
                            notification_text = f"Emergency sell results:\n"
                            notification_text += f"✅ Successful: {successful_count}\n"
                            notification_text += f"❌ Failed: {failed_count}\n"
                            notification_text += f"📊 Total: {total_positions}"
                            
                            if failed_count > 0:
                                notification_text += f"\n\nFailed positions:\n"
                                for failure in results['failed']:
                                    notification_text += f"• {failure['symbol']}: {failure['error']}\n"
                            
                            await self.bot.telegram.send_notification(
                                "🚨 PANIC SELL RESULTS",
                                notification_text,
                                "🔴" if failed_count == 0 else "💀"
                            )
                        
                        # Broadcast the panic sell event with detailed results
                        await self.websocket_manager.broadcast({
                            "type": "panic_sell",
                            "data": {
                                "message": message,
                                "positions_closed": str(successful_count),
                                "positions_failed": str(failed_count),
                                "total_positions": str(total_positions),
                                "failed_details": results['failed']
                            }
                        })
                        
                        return {
                            "message": message, 
                            "positions_closed": str(successful_count),
                            "positions_failed": str(failed_count),
                            "total_positions": str(total_positions)
                        }
                    else:
                        message = "No active positions to sell"
                        logger.info("Panic sell requested but no active positions found")
                        
                        # Broadcast the panic sell event
                        await self.websocket_manager.broadcast({
                            "type": "panic_sell",
                            "data": {
                                "message": message,
                                "positions_closed": "0",
                                "positions_failed": "0",
                                "total_positions": "0"
                            }
                        })
                        
                        return {"message": message, "positions_closed": "0", "positions_failed": "0", "total_positions": "0"}
                
                else:
                    message = "Bot not running - no positions to close"
                    logger.warning("Panic sell requested but bot is not running")
                    
                    # Broadcast the panic sell event
                    await self.websocket_manager.broadcast({
                        "type": "panic_sell",
                        "data": {
                            "message": message,
                            "positions_closed": "0",
                            "positions_failed": "0",
                            "total_positions": "0"
                        }
                    })
                    
                    return {"message": message, "positions_closed": "0", "positions_failed": "0", "total_positions": "0"}
                
            except Exception as e:
                error_msg = f"Error executing panic sell: {str(e)}"
                logger.error(error_msg)
                
                # Try to send error notification
                try:
                    if self.bot and self.bot.telegram:
                        await self.bot.telegram.send_notification(
                            "🚨 PANIC SELL ERROR",
                            f"Failed to execute emergency sell: {str(e)}",
                            "❌"
                        )
                except:
                    pass  # Don't let notification errors prevent the response
                
                raise HTTPException(status_code=500, detail=error_msg)

        @self.app.post("/api/position/close/{symbol}")
        async def close_position(symbol: str) -> Dict[str, str]:
            """Close a specific position"""
            try:
                if not self.bot or not self.bot.strategy:
                    raise HTTPException(status_code=400, detail="Bot not running")
                
                active_positions = self.bot.strategy.get_active_positions()
                if symbol not in active_positions:
                    raise HTTPException(status_code=404, detail=f"Position {symbol} not found")
                
                position = active_positions[symbol]
                
                # Check if this is a simulated position
                is_simulated = position.get('simulated', False)
                
                if is_simulated:
                    logger.info(f"🎭 Closing simulated position: {symbol}")
                    # For simulated positions, just remove from active positions and update database
                    # without trying to place a real order
                    
                    # Calculate P&L for simulated position
                    current_price = position.get('entry_price', 0)  # Use entry price for simulated
                    entry_price = position['entry_price']
                    quantity = position['quantity']
                    profit_loss = (current_price - entry_price) * quantity
                    profit_loss_pct = ((current_price - entry_price) / entry_price) * 100
                    
                    # Get the listing_id from the original BUY trade
                    listing_id = None
                    try:
                        with sqlite3.connect(self.bot.strategy.db.db_file) as conn:
                            cursor = conn.cursor()
                            cursor.execute("SELECT listing_id FROM trades WHERE symbol = ? AND side = 'BUY' AND status = 'open' ORDER BY timestamp DESC LIMIT 1", (symbol,))
                            result = cursor.fetchone()
                            if result:
                                listing_id = result[0]
                                logger.info(f"Found listing_id {listing_id} for original BUY trade of {symbol}")
                    except Exception as e:
                        logger.error(f"Error getting listing_id for SELL trade {symbol}: {e}")
                    
                    # Record the SELL trade as a separate entry
                    total_sell_value = quantity * current_price
                    sell_listing_data = {
                        'simulated': True,
                        'base_asset': symbol.replace('USDC', ''),
                        'quote_asset': 'USDC'
                    }
                    
                    # Record SELL trade with P&L and listing_id from original BUY trade
                    if self.bot.config.ASYNC_DATABASE:
                        asyncio.create_task(self.bot.strategy.record_sell_trade_async(symbol, quantity, current_price, total_sell_value, profit_loss, sell_listing_data, listing_id))
                    else:
                        self.bot.strategy.record_sell_trade_sync(symbol, quantity, current_price, total_sell_value, profit_loss, sell_listing_data, listing_id)
                    
                    # Update the original BUY trade status to 'closed' and add P&L
                    if self.bot.config.ASYNC_DATABASE:
                        asyncio.create_task(self.bot.strategy.update_trade_status_async(symbol, 'closed', current_price, profit_loss))
                    else:
                        self.bot.strategy.update_trade_status_sync(symbol, 'closed', current_price, profit_loss)
                    
                    # Send Telegram notification for simulated close
                    if self.bot:
                        if profit_loss >= 0:
                            await self.bot.notify_profit(symbol, profit_loss_pct, profit_loss, 'MANUAL_CLOSE (SIMULATED)')
                        else:
                            await self.bot.notify_loss(symbol, profit_loss_pct, abs(profit_loss), 'MANUAL_CLOSE (SIMULATED)')
                    
                    # Remove from active positions
                    del self.bot.strategy.active_positions[symbol]
                    
                    # Deactivate any persisted stop loss for this position
                    if self.bot.strategy.db:
                        self.bot.strategy.db.deactivate_position_stop_loss(symbol)
                    
                    logger.info(f"🎭 Simulated position {symbol} closed manually")
                    
                    # Broadcast the position close event
                    await self.websocket_manager.broadcast({
                        "type": "position_closed",
                        "data": {
                            "symbol": symbol,
                            "message": f"Simulated position {symbol} closed manually"
                        }
                    })
                    
                    return {"message": f"Simulated position {symbol} closed successfully"}
                
                # For real positions, get current price from active positions and execute sell order
                current_price = await self.bot.client.get_symbol_price(symbol)
                if not current_price:
                    raise HTTPException(status_code=400, detail=f"Could not get current price for {symbol}")
                
                logger.info(f"📊 API: Retrieved current price for {symbol}: ${current_price:.6f}")
                await self.bot.strategy.execute_sell_order(symbol, 'MANUAL_CLOSE', current_price)
                
                # Broadcast the position close event
                await self.websocket_manager.broadcast({
                    "type": "position_closed",
                    "data": {
                        "symbol": symbol,
                        "message": f"Position {symbol} closed manually"
                    }
                })
                
                return {"message": f"Position {symbol} closed successfully"}
                
            except HTTPException:
                raise
            except Exception as e:
                error_msg = f"Error closing position {symbol}: {str(e)}"
                logger.error(error_msg)
                
                # Provide more specific error messages for common issues
                if "insufficient balance" in str(e).lower() or "insufficient quantity" in str(e).lower():
                    error_msg = f"Cannot close position {symbol}: Insufficient balance. This might be a simulated position or the token is not available on testnet."
                elif "symbol" in str(e).lower() and "not found" in str(e).lower():
                    error_msg = f"Cannot close position {symbol}: Symbol not found on exchange. This might be a simulated position."
                elif "testnet" in str(e).lower():
                    error_msg = f"Cannot close position {symbol}: Testnet API error. The position might be simulated or the token is not available."
                
                raise HTTPException(status_code=500, detail=error_msg)

        @self.app.post("/api/position/stop-loss/{symbol}")
        async def set_stop_loss(symbol: str, request: StopLossRequest) -> Dict[str, Any]:
            """Set a stop loss for a specific position"""
            logger.info(f"🛑 Setting stop loss for {symbol}: {request}")
            try:
                # Check if bot is running
                logger.info(f"Checking bot status: bot={self.bot is not None}, strategy={self.bot.strategy is not None if self.bot else None}")
                if not self.bot:
                    raise HTTPException(status_code=400, detail="Bot not initialized")
                
                if not self.bot.strategy:
                    raise HTTPException(status_code=400, detail="Bot strategy not initialized")
                
                # Get active positions
                try:
                    logger.info(f"Getting active positions from strategy...")
                    active_positions = self.bot.strategy.get_active_positions()
                    logger.info(f"Active positions: {list(active_positions.keys()) if active_positions else 'None'}")
                except Exception as e:
                    logger.error(f"Error getting active positions: {e}")
                    raise HTTPException(status_code=500, detail=f"Error accessing bot strategy: {str(e)}")
                
                if symbol not in active_positions:
                    logger.warning(f"Position {symbol} not found in active positions: {list(active_positions.keys())}")
                    raise HTTPException(status_code=404, detail=f"Position {symbol} not found")
                
                position = active_positions[symbol]
                logger.info(f"Found position: {position}")
                entry_price = position['entry_price']
                logger.info(f"Entry price: {entry_price}")
                
                # If using default, get the global config value
                if request.use_default:
                    if not hasattr(self.bot, 'config') or not self.bot.config:
                        raise HTTPException(status_code=500, detail="Bot configuration not available")
                    stop_loss_percentage = self.bot.config.STOP_LOSS_PERCENTAGE
                    logger.info(f"Using default stop loss for {symbol}: {stop_loss_percentage}%")
                else:
                    # Validate custom stop loss percentage
                    if request.stop_loss_percentage <= 0 or request.stop_loss_percentage > 100:
                        raise HTTPException(status_code=400, detail="Stop loss percentage must be between 0 and 100")
                    stop_loss_percentage = request.stop_loss_percentage
                
                # Calculate stop loss price (entry price - stop loss percentage)
                stop_loss_price = entry_price * (1 - stop_loss_percentage / 100)
                logger.info(f"Calculated stop loss price: {stop_loss_price} (entry: {entry_price}, percentage: {stop_loss_percentage})")
                
                # Store the stop loss in the position data
                try:
                    self.bot.strategy.active_positions[symbol]['stop_loss_price'] = stop_loss_price
                    self.bot.strategy.active_positions[symbol]['stop_loss_percentage'] = stop_loss_percentage
                    logger.info(f"Stored stop loss in position data")
                except Exception as e:
                    logger.error(f"Error storing stop loss in position data: {e}")
                    raise HTTPException(status_code=500, detail=f"Error updating position data: {str(e)}")
                
                # Save to database for persistence (only if not using default)
                if not request.use_default:
                    if hasattr(self.bot, 'database') and self.bot.database:
                        try:
                            success = self.bot.database.save_position_stop_loss(
                                symbol, stop_loss_percentage, stop_loss_price, entry_price
                            )
                            if not success:
                                logger.warning(f"Failed to save stop loss to database for {symbol}")
                        except Exception as e:
                            logger.error(f"Database error saving stop loss for {symbol}: {e}")
                            # Don't fail the request, just log the error
                else:
                    # If using default, remove any custom stop loss from database
                    if hasattr(self.bot, 'database') and self.bot.database:
                        try:
                            self.bot.database.deactivate_position_stop_loss(symbol)
                        except Exception as e:
                            logger.error(f"Database error deactivating stop loss for {symbol}: {e}")
                            # Don't fail the request, just log the error
                
                # Determine message based on whether using default or custom
                if request.use_default:
                    message = f"Using default stop loss for {symbol} ({stop_loss_percentage}%)"
                    logger.info(f"🛑 Default stop loss applied for {symbol}: {stop_loss_percentage}% (${stop_loss_price:.6f})")
                else:
                    message = f"Custom stop loss set for {symbol} at {stop_loss_percentage}%"
                    logger.info(f"🛑 Custom stop loss set for {symbol}: {stop_loss_percentage}% (${stop_loss_price:.6f})")
                
                # Send notification
                if self.bot.telegram:
                    try:
                        await self.bot.telegram.send_notification(
                            "🛡️ STOP LOSS PROTECTION SET",
                            f"Position: {symbol}\nStop Loss: {stop_loss_percentage}%\nPrice: ${stop_loss_price:.6f}\nType: {'Default' if request.use_default else 'Custom'}",
                            "✅"
                        )
                    except Exception as e:
                        logger.error(f"Failed to send Telegram notification: {e}")
                        # Don't fail the request, just log the error
                
                # Broadcast the stop loss event
                try:
                    await self.websocket_manager.broadcast({
                        "type": "stop_loss_set",
                        "data": {
                            "symbol": symbol,
                            "stop_loss_percentage": stop_loss_percentage,
                            "stop_loss_price": stop_loss_price,
                            "use_default": request.use_default,
                            "message": message
                        }
                    })
                    logger.info("WebSocket broadcast sent successfully")
                except Exception as e:
                    logger.error(f"Failed to broadcast WebSocket message: {e}")
                    # Don't fail the request, just log the error
                
                # Ensure all values are JSON serializable
                logger.info(f"Preparing response: message='{message}', stop_loss_price={stop_loss_price}, stop_loss_percentage={stop_loss_percentage}, use_default={request.use_default}")
                try:
                    # Test with a simple response first
                    test_response = {"message": "Test response"}
                    logger.info(f"Testing simple response: {test_response}")
                    
                    response_data = {
                        "message": str(message),
                        "stop_loss_price": float(stop_loss_price) if not (math.isnan(stop_loss_price) or math.isinf(stop_loss_price)) else 0.0,
                        "stop_loss_percentage": float(stop_loss_percentage) if not (math.isnan(stop_loss_percentage) or math.isinf(stop_loss_percentage)) else 0.0,
                        "use_default": bool(request.use_default)
                    }
                    logger.info(f"Response data prepared: {response_data}")
                    
                    # Test JSON serialization
                    import json
                    json_str = json.dumps(response_data)
                    logger.info(f"JSON serialization test successful: {json_str}")
                    
                    return response_data
                except (ValueError, TypeError, OverflowError) as e:
                    logger.error(f"JSON serialization error: {e}")
                    raise HTTPException(status_code=500, detail=f"Error serializing response: {str(e)}")
                except Exception as e:
                    logger.error(f"Unexpected error in response preparation: {e}")
                    import traceback
                    logger.error(f"Traceback: {traceback.format_exc()}")
                    raise HTTPException(status_code=500, detail=f"Error preparing response: {str(e)}")
                
            except HTTPException:
                raise
            except Exception as e:
                error_msg = f"Error setting stop loss for {symbol}: {str(e)}"
                logger.error(error_msg)
                import traceback
                logger.error(f"Full traceback: {traceback.format_exc()}")
                raise HTTPException(status_code=500, detail=error_msg)
        
        @self.app.get("/api/price/{symbol}")
        async def get_symbol_price(symbol: str) -> Dict[str, Any]:
            """Get current market price for a symbol"""
            try:
                if not self.bot or not self.bot.client:
                    raise HTTPException(status_code=503, detail="Bot not initialized")
                
                price = await self.bot.client.get_symbol_price(symbol)
                return {
                    "price": price,
                    "symbol": symbol,
                    "timestamp": datetime.now().isoformat()
                }
            except Exception as e:
                logger.error(f"Error getting price for {symbol}: {e}")
                raise HTTPException(status_code=500, detail=str(e))

        @self.app.get("/api/listings")
        async def get_recent_listings(hours: int = 168) -> List[Dict]:
            """Get recent new listings (default: 7 days)"""
            if not self.db:
                raise HTTPException(status_code=503, detail="Database not initialized")
            
            listings = self.db.get_recent_listings(hours)
            return listings
    
    async def _get_bot_status(self) -> BotStatus:
        """Get current bot status"""
        usdc_balance = 0.0
        active_positions_count = 0
        total_pnl = 0.0
        
        if self.bot and self.bot.client:
            try:
                usdc_balance = await self.bot.client.get_balance(self.config.TRADING_PAIR)
                active_positions = self.bot.strategy.get_active_positions()
                active_positions_count = len(active_positions)
                
                # Calculate total P&L
                for symbol, position in active_positions.items():
                    current_price = await self.bot.client.get_symbol_price(symbol)
                    if current_price:
                        pnl_usdc = (current_price - position['entry_price']) * position['quantity']
                        total_pnl += pnl_usdc
            except Exception as e:
                logger.error(f"Error getting bot status: {e}")
        
        # Get daily trades for current environment
        current_environment = "testnet" if self.config.BINANCE_TESTNET else "live"
        daily_trades = self.db.get_daily_trade_count(environment=current_environment) if self.db else 0
        
        return BotStatus(
            running=self.bot.running if self.bot else False,
            mode="TESTNET" if self.config.BINANCE_TESTNET else "LIVE",
            usdc_balance=usdc_balance,
            daily_trades=daily_trades,
            max_daily_trades=self.config.MAX_TRADES_PER_DAY,
            active_positions=active_positions_count,
            total_pnl=total_pnl,
            scan_interval=self.config.SCAN_INTERVAL_SECONDS,
            uptime_seconds=int(time.time() - self.start_time)
        )
    
    async def _get_active_positions(self) -> List[PositionInfo]:
        """Get active positions with current P&L"""
        positions = []
        
        if not self.bot or not self.bot.strategy:
            return positions
        
        try:
            active_positions = self.bot.strategy.get_active_positions()
            
            for symbol, position in active_positions.items():
                try:
                    current_price = await self.bot.client.get_symbol_price(symbol)
                    if current_price:
                        pnl_pct = ((current_price - position['entry_price']) / position['entry_price']) * 100
                        pnl_usdc = (current_price - position['entry_price']) * position['quantity']
                        
                        positions.append(PositionInfo(
                            symbol=symbol,
                            entry_price=position['entry_price'],
                            current_price=current_price,
                            quantity=position['quantity'],
                            pnl_percentage=pnl_pct,
                            pnl_usdc=pnl_usdc,
                            entry_time=datetime.fromtimestamp(position.get('entry_time', time.time())).isoformat(),
                            is_simulated=position.get('simulated', False)
                        ))
                    else:
                        # If we can't get current price, still show the position with entry price
                        logger.warning(f"Could not get current price for {symbol}, using entry price")
                        positions.append(PositionInfo(
                            symbol=symbol,
                            entry_price=position['entry_price'],
                            current_price=position['entry_price'],  # Use entry price as fallback
                            quantity=position['quantity'],
                            pnl_percentage=0.0,  # No P&L if we can't get current price
                            pnl_usdc=0.0,
                            entry_time=datetime.fromtimestamp(position.get('entry_time', time.time())).isoformat(),
                            is_simulated=position.get('simulated', False)
                        ))
                except Exception as symbol_error:
                    logger.warning(f"Error getting price for {symbol}: {symbol_error}")
                    # Skip this position if we can't process it
                    continue
                    
        except Exception as e:
            logger.error(f"Error getting active positions: {e}")
        
        return positions
    
    def _get_recent_trades(self, limit: int = 50, environment: str = "testnet") -> List[TradeInfo]:
        """Get recent trades from database for specific environment"""
        trades = []
        
        if not self.db:
            return trades
        
        try:
            # Use the new environment-aware method
            trade_data = self.db.get_trades_by_environment(environment, limit)
            
            for trade in trade_data:
                trades.append(TradeInfo(
                    id=trade['id'],
                    symbol=trade['symbol'],
                    side=trade['side'],
                    quantity=trade['quantity'],
                    price=trade['price'],
                    total_cost=trade['total_cost'],
                    timestamp=trade['timestamp'],
                    status=trade['status'],
                    profit_loss=trade['profit_loss'],
                    close_price=trade['close_price'],
                    close_time=trade['close_time'],
                    environment=trade['environment']
                ))
        except Exception as e:
            logger.error(f"Error getting recent trades for environment {environment}: {e}")
        
        return trades
    
    def _get_daily_trade_stats(self, environment: Optional[str] = None) -> Dict[str, Any]:
        """Get daily trade statistics, optionally filtered by environment"""
        if not self.db:
            return {}
        
        try:
            with sqlite3.connect(self.db.db_file) as conn:
                cursor = conn.cursor()
                
                # Get last 30 days of trading data
                query = '''
                    SELECT DATE(timestamp) as trade_date,
                           COUNT(*) as trade_count,
                           SUM(CASE WHEN profit_loss > 0 THEN profit_loss ELSE 0 END) as total_profit,
                           SUM(CASE WHEN profit_loss < 0 THEN profit_loss ELSE 0 END) as total_loss,
                           SUM(profit_loss) as net_pnl
                    FROM trades 
                    WHERE timestamp >= date('now', '-30 days')
                    AND status = 'closed'
                '''
                if environment:
                    query += f" AND environment = '{environment}'"
                query += " GROUP BY DATE(timestamp) ORDER BY trade_date DESC"
                
                daily_stats = []
                for row in cursor.fetchall():
                    daily_stats.append({
                        'date': row[0],
                        'trade_count': row[1],
                        'total_profit': row[2] or 0,
                        'total_loss': row[3] or 0,
                        'net_pnl': row[4] or 0
                    })
                
                return {
                    'daily_stats': daily_stats,
                    'total_days': len(daily_stats)
                }
        except Exception as e:
            logger.error(f"Error getting daily trade stats: {e}")
            return {}
    
    def load_config(self, config: OptimizedConfig):
        """Load bot configuration"""
        self.config = config
        self.db = TradeDatabase(config.DATABASE_FILE)
        logger.info("Configuration and database loaded for web interface")
    
    async def _handle_websocket_error(self, websocket: WebSocket, error: Exception) -> bool:
        """
        Handle WebSocket errors and determine if the connection should be closed.
        
        Args:
            websocket: The WebSocket connection
            error: The exception that occurred
            
        Returns:
            bool: True if the connection should be closed, False otherwise
        """
        logger.error(f"Error sending WebSocket update: {error}")
        
        # Check if it's a connection error that indicates the connection is closed
        if "close message has been sent" in str(error) or "Connection closed" in str(error):
            logger.info("WebSocket connection closed, stopping updates")
            return True
        
        # Try to send error status if connection seems alive
        try:
            await websocket.send_text(json.dumps({
                "type": "error",
                "message": "Error updating dashboard data"
            }))
            return False  # Connection is still alive, continue updates
        except Exception:
            # If we can't send error message, connection is dead
            logger.info("WebSocket connection dead, stopping updates")
            return True


class ConfigPersistence:
    """Handles saving and loading bot configuration to/from file"""
    
    def __init__(self, config_file: str = "bot_config.json"):
        self.config_file = config_file
    
    def save_config(self, config: BotStartConfig) -> bool:
        """Save configuration to JSON file"""
        try:
            config_dict = config.dict()
            with open(self.config_file, 'w') as f:
                json.dump(config_dict, f, indent=2)
            logger.info(f"Configuration saved to {self.config_file}")
            return True
        except Exception as e:
            logger.error(f"Error saving configuration: {e}")
            return False
    
    def load_config(self) -> Optional[BotStartConfig]:
        """Load configuration from JSON file"""
        try:
            if not os.path.exists(self.config_file):
                logger.info(f"Configuration file {self.config_file} not found, using defaults")
                return None
            
            with open(self.config_file, 'r') as f:
                config_dict = json.load(f)
            
            # Create config object with loaded data
            config = BotStartConfig(**config_dict)
            logger.info(f"Configuration loaded from {self.config_file}")
            return config
        except Exception as e:
            logger.error(f"Error loading configuration: {e}")
            return None
    
    def get_default_config(self) -> BotStartConfig:
        """Get default configuration"""
        # Check if simulation is enabled via environment or command line
        import os
        simulate_new_listings = os.getenv('SIMULATE_NEW_LISTINGS', 'false').lower() == 'true'
        
        # Also check if the web server was started with simulation enabled
        # by checking if the API instance has a config with simulation enabled
        if hasattr(api, 'config') and api.config and api.config.SIMULATION_ENABLED:
            simulate_new_listings = True
        
        return BotStartConfig(
            simulate_new_listings=simulate_new_listings,
            simulation_interval_seconds=10,  # Use the updated default
            testnet=True,  # Default to testnet for safety
            enable_notifications=True  # Default to enabled
        )


# Global API instance
api = SnipperBotAPI()
app = api.app


async def run_web_server(config: OptimizedConfig, host: str = "127.0.0.1", port: int = 8000):
    """Run the FastAPI web server"""
    api.load_config(config)
    
    logger.info(f"🌐 Starting Snipper Bot web interface at http://{host}:{port}")
    logger.info("📊 Dashboard features:")
    logger.info("   • Real-time bot status and P&L")
    logger.info("   • Active positions monitoring")
    logger.info("   • Trade history and analytics")
    logger.info("   • Bot configuration controls")
    logger.info("   • Start/stop bot functionality")
    
    try:
        # Import uvicorn configuration
        import uvicorn.config
        import uvicorn.server
        
        # Create server configuration
        config_obj = uvicorn.Config(
            "snipper_bot.web.api:app",
            host=host,
            port=port,
            reload=False,
            log_level="info",
            access_log=False
        )
        
        # Create server instance
        server = uvicorn.Server(config_obj)
        
        # Handle signals properly
        import signal
        import asyncio
        
        def signal_handler(signum, frame):
            logger.info("🛑 Web server shutdown signal received...")
            server.should_exit = True
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Run server
        await server.serve()
        
    except KeyboardInterrupt:
        logger.info("🛑 Web server stopped gracefully")
    except Exception as e:
        logger.error(f"❌ Web server error: {e}")
        raise


if __name__ == "__main__":
    # For development
    config = OptimizedConfig()
    run_web_server(config)
#!/usr/bin/env python3
"""
FastAPI Web Interface for Snipper Bot
Provides real-time dashboard, API endpoints, and bot controls
"""

import asyncio
import json
import sqlite3
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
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


class PositionInfo(BaseModel):
    """Active position information"""
    symbol: str
    entry_price: float
    current_price: float
    quantity: float
    pnl_percentage: float
    pnl_usdc: float
    entry_time: str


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
    """Main FastAPI application for Snipper Bot web interface"""
    
    def __init__(self):
        self.app = FastAPI(
            title="Snipper Bot Dashboard",
            description="Ultra-Fast Binance New Listing Sniper Bot Web Interface",
            version="1.0.0"
        )
        
        self.bot: Optional[FastTradingBot] = None
        self.config: Optional[OptimizedConfig] = None
        self.db: Optional[TradeDatabase] = None
        self.websocket_manager = WebSocketManager()
        self.start_time = time.time()
        self.bot_task: Optional[asyncio.Task] = None
        
        # Setup templates and static files
        self.templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
        
        self._setup_routes()
        self._setup_static_files()
    
    def _setup_static_files(self):
        """Setup static file serving"""
        static_path = Path(__file__).parent / "static"
        static_path.mkdir(exist_ok=True)
        self.app.mount("/static", StaticFiles(directory=str(static_path)), name="static")
    
    def _setup_routes(self):
        """Setup all API routes"""
        
        @self.app.get("/", response_class=HTMLResponse)
        async def dashboard(request: Request):
            """Main dashboard page"""
            return self.templates.TemplateResponse("dashboard.html", {"request": request})
        
        @self.app.get("/test-counter", response_class=HTMLResponse)
        async def test_counter():
            """Test counter page - pure static HTML"""
            static_path = Path(__file__).parent / "static"
            test_file = static_path / "test_counter.html"
            with open(test_file, 'r', encoding='utf-8') as f:
                return HTMLResponse(content=f.read())
        
        @self.app.get("/debug-timer", response_class=HTMLResponse)
        async def debug_timer():
            """Debug timer page - test all timer methods"""
            static_path = Path(__file__).parent / "static"
            debug_file = static_path / "debug_timer.html"
            with open(debug_file, 'r', encoding='utf-8') as f:
                return HTMLResponse(content=f.read())
        
        @self.app.get("/standalone", response_class=HTMLResponse)
        async def standalone_dashboard():
            """Standalone dashboard - pure HTML like your working counter"""
            static_path = Path(__file__).parent / "static"
            standalone_file = static_path / "standalone_dashboard.html"
            with open(standalone_file, 'r', encoding='utf-8') as f:
                return HTMLResponse(content=f.read())
        

        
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
                        logger.error(f"Error sending WebSocket update: {update_error}")
                        # If it's a connection error, break the loop instead of trying to send more
                        if "close message has been sent" in str(update_error) or "Connection closed" in str(update_error):
                            logger.info("WebSocket connection closed, stopping updates")
                            break
                        # Only try to send error status if connection seems alive
                        try:
                            await websocket.send_text(json.dumps({
                                "type": "error",
                                "message": "Error updating dashboard data"
                            }))
                        except:
                            # If we can't send error message, connection is dead
                            logger.info("WebSocket connection dead, stopping updates")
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
        
        @self.app.post("/api/config")
        async def update_config(new_config: BotConfig) -> Dict[str, str]:
            """Update bot configuration"""
            if not self.config:
                raise HTTPException(status_code=503, detail="Config not loaded")
            
            # Update configuration
            self.config.ALLOCATION_PERCENTAGE = new_config.allocation_percentage
            self.config.MAX_TRADES_PER_DAY = new_config.max_trades_per_day
            self.config.PROFIT_TAKE_PERCENTAGE = new_config.profit_take_percentage
            self.config.STOP_LOSS_PERCENTAGE = new_config.stop_loss_percentage
            self.config.TRAILING_STOP_PERCENTAGE = new_config.trailing_stop_percentage
            self.config.SCAN_INTERVAL_SECONDS = new_config.scan_interval_seconds
            self.config.MINIMAL_LOGGING = new_config.minimal_logging
            
            # Broadcast update to WebSocket clients
            await self.websocket_manager.broadcast({
                "type": "config_updated",
                "data": new_config.dict()
            })
            
            return {"message": "Configuration updated successfully"}
        
        @self.app.get("/api/positions")
        async def get_positions() -> List[PositionInfo]:
            """Get current active positions"""
            if not self.bot:
                raise HTTPException(status_code=503, detail="Bot not initialized")
            
            return await self._get_active_positions()
        
        @self.app.get("/api/trades")
        async def get_trades(limit: int = 50) -> List[TradeInfo]:
            """Get recent trades"""
            if not self.db:
                raise HTTPException(status_code=503, detail="Database not initialized")
            
            trades = self._get_recent_trades(limit)
            return trades
        
        @self.app.get("/api/trades/daily")
        async def get_daily_trades() -> Dict[str, Any]:
            """Get daily trade statistics"""
            if not self.db:
                raise HTTPException(status_code=503, detail="Database not initialized")
            
            return self._get_daily_trade_stats()
        
        @self.app.post("/api/bot/start")
        async def start_bot() -> Dict[str, str]:
            """Start the trading bot"""
            if self.bot and self.bot.running:
                raise HTTPException(status_code=400, detail="Bot is already running")
            
            if not self.config:
                raise HTTPException(status_code=503, detail="Configuration not loaded")
            
            try:
                self.bot = FastTradingBot(self.config)
                self.bot_task = asyncio.create_task(self.bot.run())
                
                await self.websocket_manager.broadcast({
                    "type": "bot_started",
                    "data": {"message": "Bot started successfully"}
                })
                
                return {"message": "Bot started successfully"}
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
        
        @self.app.post("/api/bot/panic-sell")
        async def panic_sell() -> Dict[str, str]:
            """Emergency sell all active positions immediately"""
            try:
                positions_closed = 0
                
                if self.bot and self.bot.strategy:
                    # Get count of positions before closing
                    active_positions = self.bot.strategy.get_active_positions()
                    positions_count = len(active_positions)
                    
                    if positions_count > 0:
                        logger.warning(f"🚨 PANIC SELL INITIATED - Closing {positions_count} positions")
                        
                        # Close all positions immediately
                        await self.bot.strategy.close_all_positions()
                        positions_closed = positions_count
                        
                        # Send emergency notification
                        if self.bot.telegram:
                            await self.bot.telegram.send_notification(
                                "🚨 PANIC SELL EXECUTED",
                                f"Emergency sell of {positions_closed} positions completed",
                                "🔴"
                            )
                        
                        message = f"🚨 PANIC SELL COMPLETED: {positions_closed} positions sold"
                    else:
                        message = "No active positions to sell"
                        logger.info("Panic sell requested but no active positions found")
                
                else:
                    message = "Bot not running - no positions to close"
                    logger.warning("Panic sell requested but bot is not running")
                
                # Broadcast the panic sell event
                await self.websocket_manager.broadcast({
                    "type": "panic_sell",
                    "data": {
                        "message": message,
                        "positions_closed": str(positions_closed)
                    }
                })
                
                return {"message": message, "positions_closed": str(positions_closed)}
                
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
        
        @self.app.get("/api/listings")
        async def get_recent_listings(hours: int = 24) -> List[Dict]:
            """Get recent new listings"""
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
        
        daily_trades = self.db.get_daily_trade_count() if self.db else 0
        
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
                            entry_time=datetime.fromtimestamp(position.get('entry_time', time.time())).isoformat()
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
                            entry_time=datetime.fromtimestamp(position.get('entry_time', time.time())).isoformat()
                        ))
                except Exception as symbol_error:
                    logger.warning(f"Error getting price for {symbol}: {symbol_error}")
                    # Skip this position if we can't process it
                    continue
                    
        except Exception as e:
            logger.error(f"Error getting active positions: {e}")
        
        return positions
    
    def _get_recent_trades(self, limit: int = 50) -> List[TradeInfo]:
        """Get recent trades from database"""
        trades = []
        
        if not self.db:
            return trades
        
        try:
            with sqlite3.connect(self.db.db_file) as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT id, symbol, side, quantity, price, total_cost, timestamp, 
                           status, profit_loss, close_price, close_time
                    FROM trades 
                    ORDER BY timestamp DESC 
                    LIMIT ?
                ''', (limit,))
                
                for row in cursor.fetchall():
                    trades.append(TradeInfo(
                        id=row[0],
                        symbol=row[1],
                        side=row[2],
                        quantity=row[3],
                        price=row[4],
                        total_cost=row[5],
                        timestamp=row[6],
                        status=row[7],
                        profit_loss=row[8],
                        close_price=row[9],
                        close_time=row[10]
                    ))
        except Exception as e:
            logger.error(f"Error getting recent trades: {e}")
        
        return trades
    
    def _get_daily_trade_stats(self) -> Dict[str, Any]:
        """Get daily trade statistics"""
        if not self.db:
            return {}
        
        try:
            with sqlite3.connect(self.db.db_file) as conn:
                cursor = conn.cursor()
                
                # Get last 30 days of trading data
                cursor.execute('''
                    SELECT DATE(timestamp) as trade_date,
                           COUNT(*) as trade_count,
                           SUM(CASE WHEN profit_loss > 0 THEN profit_loss ELSE 0 END) as total_profit,
                           SUM(CASE WHEN profit_loss < 0 THEN profit_loss ELSE 0 END) as total_loss,
                           SUM(profit_loss) as net_pnl
                    FROM trades 
                    WHERE timestamp >= date('now', '-30 days')
                    AND status = 'closed'
                    GROUP BY DATE(timestamp)
                    ORDER BY trade_date DESC
                ''')
                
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
import asyncio
import time
from typing import Dict, List, Optional
from loguru import logger
from database import TradeDatabase
from config_optimized import OptimizedConfig

class FastTradingStrategy:
    def __init__(self, binance_client, database: TradeDatabase, config: OptimizedConfig):
        self.client = binance_client
        self.db = database
        self.config = config
        self.active_positions = {}
        
    async def evaluate_new_listing(self, symbol: str, listing_data: Dict) -> bool:
        """Fast evaluation of new listing with minimal checks"""
        try:
            # Skip if we've already traded this symbol today
            if self.db.is_symbol_traded(symbol):
                return False
            
            # Check daily trade limit
            daily_trades = self.db.get_daily_trade_count()
            if daily_trades >= self.config.MAX_TRADES_PER_DAY:
                if not self.config.MINIMAL_LOGGING:
                    logger.warning(f"Daily trade limit reached ({daily_trades}/{self.config.MAX_TRADES_PER_DAY})")
                return False
            
            # Check USDC balance
            usdc_balance = await self.client.get_balance(self.config.TRADING_PAIR)
            if usdc_balance < self.config.MIN_POSITION_SIZE_USDC:
                if not self.config.MINIMAL_LOGGING:
                    logger.warning(f"Insufficient USDC balance: ${usdc_balance:.2f}")
                return False
            
            # Fast volume check (skip if minimal logging)
            if not self.config.MINIMAL_LOGGING:
                volume_24h = listing_data.get('volume_24h', 0)
                if volume_24h < self.config.MIN_VOLUME_24H:
                    logger.info(f"Volume too low: ${volume_24h:.0f} < ${self.config.MIN_VOLUME_24H}")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error evaluating new listing: {e}")
            return False
    
    async def calculate_position_size(self, symbol: str, current_price: float) -> float:
        """Calculate position size with minimal overhead"""
        try:
            usdc_balance = await self.client.get_balance(self.config.TRADING_PAIR)
            
            # Calculate allocation amount
            allocation_amount = usdc_balance * (self.config.ALLOCATION_PERCENTAGE / 100)
            
            # Apply position size limits
            position_size = min(allocation_amount, self.config.MAX_POSITION_SIZE_USDC)
            position_size = max(position_size, self.config.MIN_POSITION_SIZE_USDC)
            
            # Calculate quantity
            quantity = position_size / current_price
            
            return quantity
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return 0.0
    
    async def execute_buy_order(self, symbol: str, listing_data: Dict) -> Optional[Dict]:
        """Execute buy order with minimal logging for speed"""
        try:
            current_price = listing_data.get('initial_price')
            if not current_price:
                current_price = await self.client.get_symbol_price(symbol)
                if not current_price:
                    logger.error(f"Could not get price for {symbol}")
                    return None
            
            # Calculate position size
            quantity = await self.calculate_position_size(symbol, current_price)
            if quantity <= 0:
                logger.error(f"Invalid quantity for {symbol}: {quantity}")
                return None
            
            # Execute market buy order
            order = await self.client.place_market_order(symbol, 'BUY', quantity)
            if not order:
                logger.error(f"Failed to place buy order for {symbol}")
                return None
            
            # Record trade in database (async if enabled)
            if self.config.ASYNC_DATABASE:
                asyncio.create_task(self.record_trade_async(symbol, 'BUY', quantity, current_price, listing_data))
            else:
                self.record_trade_sync(symbol, 'BUY', quantity, current_price, listing_data)
            
            # Add to active positions
            self.active_positions[symbol] = {
                'entry_price': current_price,
                'quantity': quantity,
                'order_id': order['orderId'],
                'entry_time': time.time()
            }
            
            # Increment daily trade count
            self.db.increment_daily_trade_count()
            
            logger.info(f"   ✅ BUY ORDER EXECUTED: {symbol}")
            logger.info(f"      💰 Quantity: {quantity:.6f}")
            logger.info(f"      💵 Price: ${current_price:.6f}")
            logger.info(f"      💸 Total: ${quantity * current_price:.2f} USDC")
            
            return order
            
        except Exception as e:
            logger.error(f"Error executing buy order: {e}")
            return None
    
    def record_trade_sync(self, symbol: str, side: str, quantity: float, price: float, listing_data: Dict):
        """Record trade synchronously"""
        try:
            total_cost = quantity * price
            listing_id = self.db.add_new_listing(
                symbol=symbol,
                base_asset=listing_data.get('base_asset', ''),
                quote_asset=listing_data.get('quote_asset', ''),
                initial_price=price
            )
            self.db.record_trade(symbol, side, quantity, price, total_cost, listing_id)
        except Exception as e:
            logger.error(f"Error recording trade: {e}")
    
    async def record_trade_async(self, symbol: str, side: str, quantity: float, price: float, listing_data: Dict):
        """Record trade asynchronously"""
        try:
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.record_trade_sync, symbol, side, quantity, price, listing_data)
        except Exception as e:
            logger.error(f"Error recording trade async: {e}")
    
    async def monitor_position(self, symbol: str):
        """Monitor position with minimal overhead"""
        try:
            if symbol not in self.active_positions:
                return
            
            position = self.active_positions[symbol]
            current_price = await self.client.get_symbol_price(symbol)
            if not current_price:
                return
            
            entry_price = position['entry_price']
            quantity = position['quantity']
            
            # Calculate P&L
            price_change_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Check take profit
            if price_change_pct >= self.config.PROFIT_TAKE_PERCENTAGE:
                await self.execute_sell_order(symbol, 'TAKE_PROFIT', current_price)
                return
            
            # Check stop loss
            if price_change_pct <= -self.config.STOP_LOSS_PERCENTAGE:
                await self.execute_sell_order(symbol, 'STOP_LOSS', current_price)
                return
            
        except Exception as e:
            logger.error(f"Error monitoring position {symbol}: {e}")
    
    async def execute_sell_order(self, symbol: str, reason: str, current_price: float):
        """Execute sell order with minimal logging"""
        try:
            if symbol not in self.active_positions:
                return
            
            position = self.active_positions[symbol]
            quantity = position['quantity']
            
            # Execute market sell order
            order = await self.client.place_market_order(symbol, 'SELL', quantity)
            if not order:
                logger.error(f"Failed to place sell order for {symbol}")
                return
            
            # Calculate P&L
            entry_price = position['entry_price']
            profit_loss = (current_price - entry_price) * quantity
            profit_loss_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Update trade status in database
            if self.config.ASYNC_DATABASE:
                asyncio.create_task(self.update_trade_status_async(symbol, 'closed', current_price, profit_loss))
            else:
                self.update_trade_status_sync(symbol, 'closed', current_price, profit_loss)
            
            # Remove from active positions
            del self.active_positions[symbol]
            
            if not self.config.MINIMAL_LOGGING:
                if reason == 'TAKE_PROFIT':
                    logger.info(f"🎉 PROFIT TAKEN: {symbol} +{profit_loss_pct:.2f}% (${profit_loss:.2f})")
                elif reason == 'STOP_LOSS':
                    logger.info(f"🛑 STOP LOSS: {symbol} {profit_loss_pct:.2f}% (${profit_loss:.2f})")
            
        except Exception as e:
            logger.error(f"Error executing sell order: {e}")
    
    def update_trade_status_sync(self, symbol: str, status: str, close_price: float, profit_loss: float):
        """Update trade status synchronously"""
        try:
            # This would need to be implemented based on your database structure
            pass
        except Exception as e:
            logger.error(f"Error updating trade status: {e}")
    
    async def update_trade_status_async(self, symbol: str, status: str, close_price: float, profit_loss: float):
        """Update trade status asynchronously"""
        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(None, self.update_trade_status_sync, symbol, status, close_price, profit_loss)
        except Exception as e:
            logger.error(f"Error updating trade status async: {e}")
    
    async def monitor_all_positions(self):
        """Monitor all active positions with minimal overhead"""
        try:
            if not self.active_positions:
                return
            
            # Monitor positions in parallel for speed
            tasks = []
            for symbol in self.active_positions.keys():
                task = self.monitor_position(symbol)
                tasks.append(task)
            
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)
                
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    async def handle_new_listing(self, symbol: str, listing_data: Dict):
        """Handle new listing with detailed logging"""
        try:
            logger.info(f"🎯 NEW LISTING DETECTED: {symbol}")
            logger.info(f"   📊 Exchange: Binance")
            logger.info(f"   💰 Trading Pair: {symbol}")
            logger.info(f"   🕐 Detection Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Evaluate the listing
            if not await self.evaluate_new_listing(symbol, listing_data):
                logger.info(f"   ❌ TRADE REJECTED: {symbol} did not meet criteria")
                return
            
            # Add to database
            listing_id = self.db.add_new_listing(
                symbol=symbol,
                base_asset=listing_data.get('base_asset', ''),
                quote_asset=listing_data.get('quote_asset', ''),
                initial_price=listing_data.get('initial_price')
            )
            
            logger.info(f"   📝 Added to database with ID: {listing_id}")
            
            # Execute buy order
            logger.info(f"   🚀 PROCEEDING WITH TRADE EXECUTION...")
            order = await self.execute_buy_order(symbol, listing_data)
            if order:
                logger.info(f"   ✅ TRADE SUCCESSFUL: {symbol} position opened")
                logger.info(f"   🎯 Strategy: Pump & Dump - New listing momentum")
                logger.info(f"   📈 Expected: 15-30% price increase within hours")
                logger.info(f"   🕐 Monitoring: Position will be tracked for profit/loss targets")
            else:
                logger.error(f"   ❌ TRADE FAILED: {symbol} - Could not execute buy order")
                
        except Exception as e:
            logger.error(f"   ❌ ERROR: Error handling new listing {symbol}: {e}")
    
    def get_active_positions(self) -> Dict:
        """Get all active positions"""
        return self.active_positions.copy()
    
    async def close_all_positions(self):
        """Close all active positions"""
        try:
            symbols = list(self.active_positions.keys())
            for symbol in symbols:
                current_price = await self.client.get_symbol_price(symbol)
                if current_price:
                    await self.execute_sell_order(symbol, 'MANUAL_CLOSE', current_price)
        except Exception as e:
            logger.error(f"Error closing all positions: {e}") 
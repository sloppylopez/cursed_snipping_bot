import asyncio
import time
from typing import Dict, List, Optional, Tuple
from loguru import logger
from config import Config
from database import TradeDatabase

class TradingStrategy:
    def __init__(self, binance_client, database: TradeDatabase):
        self.client = binance_client
        self.db = database
        self.config = Config()
        self.active_positions = {}  # symbol -> position_info
        
    async def evaluate_new_listing(self, symbol: str, listing_data: Dict) -> bool:
        """Evaluate if a new listing is worth trading"""
        try:
            logger.info(f"🔍 ANALYZING NEW LISTING: {symbol}")
            logger.info(f"   📊 Exchange: Binance")
            logger.info(f"   💰 Trading Pair: {symbol}")
            
            # Check if we've already traded this symbol today
            if self.db.is_symbol_traded(symbol):
                logger.info(f"   ❌ REJECTED: Already traded {symbol} today - skipping duplicate")
                return False
            
            # Check daily trade limit
            daily_trades = self.db.get_daily_trade_count()
            if daily_trades >= self.config.MAX_TRADES_PER_DAY:
                logger.warning(f"   ❌ REJECTED: Daily trade limit reached ({daily_trades}/{self.config.MAX_TRADES_PER_DAY})")
                return False
            
            # Get symbol information
            symbol_info = await self.client.get_symbol_info(symbol)
            if not symbol_info:
                logger.error(f"   ❌ REJECTED: Could not get symbol info for {symbol}")
                return False
            
            # Check if trading is enabled
            if symbol_info.get('status') != 'TRADING':
                logger.info(f"   ⏳ WAITING: Symbol {symbol} not ready for trading yet")
                return False
            
            # Get current price
            current_price = await self.client.get_symbol_price(symbol)
            if not current_price:
                logger.error(f"   ❌ REJECTED: Could not get price for {symbol}")
                return False
            
            logger.info(f"   💵 Current Price: ${current_price:.6f}")
            
            # Get 24h volume
            tickers = await self.client.get_all_tickers()
            volume_24h = 0
            for ticker in tickers:
                if ticker['symbol'] == symbol:
                    volume_24h = float(ticker['volume']) * current_price
                    break
            
            logger.info(f"   📈 24h Volume: ${volume_24h:,.2f}")
            
            # Check minimum volume requirement
            if volume_24h < self.config.MIN_VOLUME_24H:
                logger.info(f"   ❌ REJECTED: Volume too low - ${volume_24h:,.2f} < ${self.config.MIN_VOLUME_24H:,.2f} minimum")
                return False
            
            # Check if we have enough USDC balance
            usdc_balance = await self.client.get_balance(self.config.TRADING_PAIR)
            if usdc_balance < self.config.MIN_POSITION_SIZE_USDC:
                logger.warning(f"   ❌ REJECTED: Insufficient USDC balance - ${usdc_balance:.2f} < ${self.config.MIN_POSITION_SIZE_USDC} minimum")
                return False
            
            logger.info(f"   ✅ APPROVED: {symbol} passed all evaluation criteria!")
            logger.info(f"   🎯 TRADE OPPORTUNITY: New listing detected on Binance")
            logger.info(f"   📊 Expected Strategy: Pump & Dump pattern typical for new listings")
            logger.info(f"   🚀 Expected Movement: 20-50% price increase within first few hours")
            return True
            
        except Exception as e:
            logger.error(f"   ❌ ERROR: Error evaluating new listing {symbol}: {e}")
            return False
    
    async def calculate_position_size(self, symbol: str, current_price: float) -> float:
        """Calculate the position size for a trade"""
        try:
            # Get USDC balance
            usdc_balance = await self.client.get_balance(self.config.TRADING_PAIR)
            
            # Calculate allocation amount
            allocation_amount = usdc_balance * (self.config.ALLOCATION_PERCENTAGE / 100)
            
            # Apply position size limits
            position_size = min(allocation_amount, self.config.MAX_POSITION_SIZE_USDC)
            position_size = max(position_size, self.config.MIN_POSITION_SIZE_USDC)
            
            # Calculate quantity based on current price
            quantity = position_size / current_price
            
            # Round quantity to appropriate precision (this would need symbol info)
            # For now, we'll use a simple rounding
            quantity = round(quantity, 6)
            
            logger.info(f"Calculated position size for {symbol}: {quantity} @ {current_price} = {position_size} USDC")
            return quantity
            
        except Exception as e:
            logger.error(f"Error calculating position size for {symbol}: {e}")
            return 0
    
    async def execute_buy_order(self, symbol: str, listing_data: Dict) -> Optional[Dict]:
        """Execute a buy order for a new listing"""
        try:
            logger.info(f"🚀 EXECUTING BUY ORDER: {symbol}")
            
            # Get current price
            current_price = await self.client.get_symbol_price(symbol)
            if not current_price:
                logger.error(f"   ❌ ERROR: Could not get price for {symbol}")
                return None
            
            # Calculate position size
            quantity = await self.calculate_position_size(symbol, current_price)
            if quantity <= 0:
                logger.error(f"   ❌ ERROR: Invalid quantity calculated for {symbol}")
                return None
            
            # Calculate total cost
            total_cost = quantity * current_price
            
            logger.info(f"   💰 Position Size: {quantity:.6f} {symbol}")
            logger.info(f"   💵 Entry Price: ${current_price:.6f}")
            logger.info(f"   💸 Total Cost: ${total_cost:.2f} USDC")
            logger.info(f"   🎯 Take Profit Target: {self.config.PROFIT_TAKE_PERCENTAGE}%")
            logger.info(f"   🛑 Stop Loss Level: {self.config.STOP_LOSS_PERCENTAGE}%")
            
            # Place market buy order
            logger.info(f"   📈 Placing market BUY order...")
            order = await self.client.place_market_order(symbol, 'BUY', quantity)
            if not order:
                logger.error(f"   ❌ ERROR: Failed to place buy order for {symbol}")
                return None
            
            # Record the trade in database
            actual_cost = float(order.get('cummulativeQuoteQty', total_cost))
            trade_id = self.db.record_trade(
                symbol=symbol,
                side='BUY',
                quantity=quantity,
                price=current_price,
                total_cost=actual_cost
            )
            
            # Increment daily trade count
            self.db.increment_daily_trade_count()
            
            # Store position information
            self.active_positions[symbol] = {
                'trade_id': trade_id,
                'quantity': quantity,
                'entry_price': current_price,
                'entry_time': time.time(),
                'order_id': order['orderId']
            }
            
            logger.info(f"   ✅ SUCCESS: BUY ORDER EXECUTED!")
            logger.info(f"   📊 Order ID: {order['orderId']}")
            logger.info(f"   💰 Quantity: {quantity:.6f} {symbol}")
            logger.info(f"   💵 Price: ${current_price:.6f}")
            logger.info(f"   💸 Total Cost: ${actual_cost:.2f} USDC")
            logger.info(f"   🎯 Target Profit: ${actual_cost * (self.config.PROFIT_TAKE_PERCENTAGE / 100):.2f}")
            logger.info(f"   🛑 Stop Loss: ${actual_cost * (self.config.STOP_LOSS_PERCENTAGE / 100):.2f}")
            logger.info(f"   📈 Position opened and being monitored...")
            
            return order
            
        except Exception as e:
            logger.error(f"   ❌ ERROR: Error executing buy order for {symbol}: {e}")
            return None
    
    async def monitor_position(self, symbol: str):
        """Monitor an active position for profit taking or stop loss"""
        try:
            if symbol not in self.active_positions:
                return
            
            position = self.active_positions[symbol]
            current_price = await self.client.get_symbol_price(symbol)
            
            if not current_price:
                return
            
            entry_price = position['entry_price']
            quantity = position['quantity']
            
            # Calculate profit/loss percentage
            profit_loss_pct = ((current_price - entry_price) / entry_price) * 100
            profit_loss_usdc = (current_price - entry_price) * quantity
            
            # Check for take profit
            if profit_loss_pct >= self.config.PROFIT_TAKE_PERCENTAGE:
                logger.info(f"🎯 TAKE PROFIT TRIGGERED: {symbol}")
                logger.info(f"   📈 Current P&L: {profit_loss_pct:.2f}% (${profit_loss_usdc:.2f})")
                logger.info(f"   🎯 Target Achieved: {self.config.PROFIT_TAKE_PERCENTAGE}%")
                logger.info(f"   💰 Executing SELL order for profit...")
                await self.execute_sell_order(symbol, 'TAKE_PROFIT', current_price)
                return
            
            # Check for stop loss
            if profit_loss_pct <= -self.config.STOP_LOSS_PERCENTAGE:
                logger.info(f"🛑 STOP LOSS TRIGGERED: {symbol}")
                logger.info(f"   📉 Current P&L: {profit_loss_pct:.2f}% (${profit_loss_usdc:.2f})")
                logger.info(f"   🛑 Stop Loss Hit: {self.config.STOP_LOSS_PERCENTAGE}%")
                logger.info(f"   💰 Executing SELL order to limit losses...")
                await self.execute_sell_order(symbol, 'STOP_LOSS', current_price)
                return
            
            # Log current status (only every 5 minutes to avoid spam)
            current_time = time.time()
            if symbol not in getattr(self, '_last_status_log', {}):
                self._last_status_log = {}
            
            if current_time - self._last_status_log.get(symbol, 0) > 300:  # 5 minutes
                logger.info(f"📊 POSITION UPDATE: {symbol}")
                logger.info(f"   💵 Entry Price: ${entry_price:.6f}")
                logger.info(f"   📈 Current Price: ${current_price:.6f}")
                logger.info(f"   📊 P&L: {profit_loss_pct:.2f}% (${profit_loss_usdc:.2f})")
                logger.info(f"   🎯 Target: {self.config.PROFIT_TAKE_PERCENTAGE}% | 🛑 Stop: {self.config.STOP_LOSS_PERCENTAGE}%")
                self._last_status_log[symbol] = current_time
            
        except Exception as e:
            logger.error(f"❌ ERROR: Error monitoring position {symbol}: {e}")
    
    async def execute_sell_order(self, symbol: str, reason: str, current_price: float):
        """Execute a sell order to close a position"""
        try:
            if symbol not in self.active_positions:
                logger.warning(f"⚠️ WARNING: No active position found for {symbol}")
                return
            
            position = self.active_positions[symbol]
            quantity = position['quantity']
            entry_price = position['entry_price']
            
            logger.info(f"💰 EXECUTING SELL ORDER: {symbol}")
            logger.info(f"   📊 Reason: {reason}")
            logger.info(f"   💰 Quantity: {quantity:.6f} {symbol}")
            logger.info(f"   💵 Entry Price: ${entry_price:.6f}")
            logger.info(f"   📈 Current Price: ${current_price:.6f}")
            
            # Place market sell order
            logger.info(f"   📉 Placing market SELL order...")
            order = await self.client.place_market_order(symbol, 'SELL', quantity)
            if not order:
                logger.error(f"   ❌ ERROR: Failed to place sell order for {symbol}")
                return
            
            # Calculate profit/loss
            total_received = float(order.get('cummulativeQuoteQty', quantity * current_price))
            profit_loss = total_received - (quantity * entry_price)
            profit_loss_pct = ((current_price - entry_price) / entry_price) * 100
            
            # Update trade status in database
            self.db.update_trade_status(
                trade_id=position['trade_id'],
                status='closed',
                close_price=current_price,
                profit_loss=profit_loss
            )
            
            # Remove from active positions
            del self.active_positions[symbol]
            
            # Detailed sell report
            if reason == 'TAKE_PROFIT':
                logger.info(f"   🎉 PROFIT TAKEN: {symbol}")
                logger.info(f"   📊 Order ID: {order['orderId']}")
                logger.info(f"   💰 Quantity Sold: {quantity:.6f} {symbol}")
                logger.info(f"   💵 Sell Price: ${current_price:.6f}")
                logger.info(f"   💸 Total Received: ${total_received:.2f} USDC")
                logger.info(f"   📈 Profit: ${profit_loss:.2f} USDC ({profit_loss_pct:.2f}%)")
                logger.info(f"   🎯 Target Achievement: {profit_loss_pct/self.config.PROFIT_TAKE_PERCENTAGE*100:.1f}% of target")
                logger.info(f"   🚀 SUCCESS: Pump & Dump strategy executed successfully!")
                
            elif reason == 'STOP_LOSS':
                logger.info(f"   🛑 STOP LOSS EXECUTED: {symbol}")
                logger.info(f"   📊 Order ID: {order['orderId']}")
                logger.info(f"   💰 Quantity Sold: {quantity:.6f} {symbol}")
                logger.info(f"   💵 Sell Price: ${current_price:.6f}")
                logger.info(f"   💸 Total Received: ${total_received:.2f} USDC")
                logger.info(f"   📉 Loss: ${profit_loss:.2f} USDC ({profit_loss_pct:.2f}%)")
                logger.info(f"   🛡️ Risk Management: Losses limited as planned")
                
            else:
                logger.info(f"   📊 POSITION CLOSED: {symbol}")
                logger.info(f"   📊 Order ID: {order['orderId']}")
                logger.info(f"   💰 Quantity Sold: {quantity:.6f} {symbol}")
                logger.info(f"   💵 Sell Price: ${current_price:.6f}")
                logger.info(f"   💸 Total Received: ${total_received:.2f} USDC")
                logger.info(f"   📊 P&L: ${profit_loss:.2f} USDC ({profit_loss_pct:.2f}%)")
            
        except Exception as e:
            logger.error(f"   ❌ ERROR: Error executing sell order for {symbol}: {e}")
    
    async def monitor_all_positions(self):
        """Monitor all active positions"""
        try:
            symbols = list(self.active_positions.keys())
            for symbol in symbols:
                await self.monitor_position(symbol)
                await asyncio.sleep(1)  # Small delay between checks
        except Exception as e:
            logger.error(f"Error monitoring positions: {e}")
    
    async def handle_new_listing(self, symbol: str, listing_data: Dict):
        """Handle a new listing detection"""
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
                logger.info(f"   📈 Expected: 20-50% price increase within hours")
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
import asyncio
import time
import functools
import sqlite3
from typing import Dict, List, Optional
from loguru import logger
from ..core.database import TradeDatabase
from ..configs.optimized_config import OptimizedConfig

class FastTradingStrategy:
    def __init__(self, binance_client, database: TradeDatabase, config: OptimizedConfig, bot=None):
        self.client = binance_client
        self.db = database
        self.config = config
        self.bot = bot  # Reference to main bot for notifications
        self.active_positions = {}
        
        # Smart profit taking tracking
        self.position_peaks = {}  # Track highest price for each position
        self.partial_sales = {}   # Track partial sales for each position
        
        # WebSocket callback for real-time updates
        self.websocket_callback = None
    
    def set_websocket_callback(self, callback):
        """Set callback for WebSocket notifications"""
        self.websocket_callback = callback
    
    async def _notify_websocket(self, message_type: str, data: dict):
        """Notify WebSocket clients of events"""
        if self.websocket_callback:
            try:
                await self.websocket_callback(message_type, data)
            except Exception as e:
                logger.warning(f"Failed to send WebSocket notification: {e}")
    
    def _handle_trade_error(self, operation: str, symbol: str = "", error: Exception = None):
        """Global error handler for all trade operations"""
        error_msg = f"Error during {operation}"
        if symbol:
            error_msg += f" for {symbol}"
        if error:
            error_msg += f": {str(error)}"
        
        logger.error(f"❌ {error_msg}")
        
        # Send Telegram notification for any trade error
        if self.bot:
            try:
                asyncio.create_task(self.bot.notify_error(error_msg, f"Trade operation failed - {operation}"))
            except Exception as notify_error:
                logger.error(f"Failed to send error notification: {notify_error}")
    
    def _async_error_handler(self, operation: str, symbol: str = ""):
        """Decorator to handle errors in async methods"""
        def decorator(func):
            @functools.wraps(func)
            async def wrapper(*args, **kwargs):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    self._handle_trade_error(operation, symbol, e)
                    return None
            return wrapper
        return decorator
    
    def _passes_volume_check(self, symbol: str, listing_data: Dict) -> bool:
        """
        Check if the listing passes volume requirements.
        
        Args:
            symbol: The trading symbol
            listing_data: Dictionary containing listing information
            
        Returns:
            bool: True if volume check passes, False otherwise
        """
        volume_24h = listing_data.get('volume_24h', 0)
        is_simulated = listing_data.get('simulated', False)
        
        # Skip volume check for simulated listings (they have 0 volume by design)
        if is_simulated:
            logger.info(f"🎭 Skipping volume check for simulated listing: {symbol}")
            return True
        
        # Check volume threshold for real listings
        if not self.config.MINIMAL_LOGGING and volume_24h < self.config.MIN_VOLUME_24H:
            logger.info(f"Volume too low: ${volume_24h:.0f} < ${self.config.MIN_VOLUME_24H}")
            return False
        
        return True
        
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
            if usdc_balance is None or usdc_balance < 0:
                self._handle_trade_error("balance retrieval", symbol, Exception("Could not get USDC balance"))
                return False
            elif usdc_balance < self.config.MIN_POSITION_SIZE_USDC:
                if not self.config.MINIMAL_LOGGING:
                    logger.warning(f"Insufficient USDC balance: ${usdc_balance:.2f}")
                return False
            
            # Volume check (including skip for simulated listings)
            if not self._passes_volume_check(symbol, listing_data):
                return False
            
            return True
            
        except Exception as e:
            self._handle_trade_error("evaluating new listing", symbol, e)
            return False
    
    async def calculate_position_size(self, symbol: str, current_price: float) -> float:
        """Calculate position size with minimal overhead"""
        try:
            usdc_balance = await self.client.get_balance(self.config.TRADING_PAIR)
            
            if usdc_balance is None or usdc_balance < 0:
                self._handle_trade_error("balance retrieval for position size", symbol, Exception("Could not get USDC balance"))
                return 0.0
            
            # Calculate allocation amount
            allocation_amount = usdc_balance * (self.config.ALLOCATION_PERCENTAGE / 100)
            
            # Apply position size limits
            position_size = min(allocation_amount, self.config.MAX_POSITION_SIZE_USDC)
            position_size = max(position_size, self.config.MIN_POSITION_SIZE_USDC)
            
            # Calculate quantity
            quantity = position_size / current_price
            
            # Fetch step size and round quantity to proper precision
            step_size = await self.client.get_symbol_step_size(symbol)
            if step_size > 0:
                quantity = (quantity // step_size) * step_size
            
            return quantity
            
        except Exception as e:
            self._handle_trade_error("calculating position size", symbol, e)
            return 0.0
    
    async def execute_buy_order(self, symbol: str, listing_data: Dict) -> Optional[Dict]:
        """Execute buy order with consent check"""
        try:
            # Check if this is a simulated listing
            is_simulated = listing_data.get('simulated', False)
            
            # Get current price
            current_price = listing_data.get('initial_price', 0)
            logger.debug(f"🔍 Getting price for {symbol}: initial_price={current_price}")
            
            if not current_price:
                logger.debug(f"🔍 No initial price, trying to get from Binance for {symbol}")
                current_price = await self.client.get_symbol_price(symbol)
                logger.debug(f"🔍 Binance price result for {symbol}: {current_price}")
            
            if not current_price:
                self._handle_trade_error("price retrieval", symbol, Exception("Could not get price - symbol may not exist on exchange"))
                # Update database with error status
                self.db.update_listing_error_status(symbol, "PRICE_RETRIEVAL_FAILED", "Could not get price - symbol may not exist on exchange")
                return None
            
            # Calculate quantity based on position size
            quantity = await self.calculate_position_size(symbol, current_price)
            if quantity <= 0:
                self._handle_trade_error("position size calculation", symbol, Exception("Invalid position size - insufficient balance or invalid price"))
                # Update database with error status
                self.db.update_listing_error_status(symbol, "INSUFFICIENT_BALANCE", "Invalid position size - insufficient balance or invalid price")
                return None
            
            # Check for consent if required
            logger.info(f"🔍 Consent check for BUY {symbol}:")
            logger.info(f"   - REQUIRE_BUY_CONSENT: {self.config.REQUIRE_BUY_CONSENT}")
            logger.info(f"   - bot exists: {self.bot is not None}")
            logger.info(f"   - consent_manager exists: {self.bot.consent_manager is not None if self.bot else False}")
            
            if self.config.REQUIRE_BUY_CONSENT and self.bot and self.bot.consent_manager:
                logger.info(f"🔄 Requesting consent for BUY {symbol}")
                approved = await self.bot.consent_manager.request_consent(
                    action="BUY",
                    symbol=symbol,
                    price=current_price,
                    quantity=quantity,
                    reason="New Listing" + (" (SIMULATION)" if is_simulated else ""),
                    timeout_seconds=self.config.CONSENT_TIMEOUT_SECONDS
                )
                
                if not approved:
                    logger.info(f"❌ Consent REJECTED for BUY {symbol} - skipping trade")
                    return None
                else:
                    logger.info(f"✅ Consent APPROVED for BUY {symbol}")
            else:
                logger.info(f"🔄 No consent required for BUY {symbol} - proceeding with trade")
            
            # For simulated listings, don't actually place orders
            if is_simulated:
                position_size_usdc = quantity * current_price
                logger.info(f"🎭 SIMULATED ORDER: Would place BUY {quantity:.6f} {symbol} @ ${current_price:.4f}")
                logger.info(f"   💰 Total: ${position_size_usdc:.2f} USDC")
                logger.info(f"   ⚠️  This is a TEST - no actual order placed")
                
                # Create a simulated order response
                simulated_order = {
                    'symbol': symbol,
                    'orderId': f"SIM_{int(time.time())}",
                    'price': str(current_price),
                    'quantity': str(quantity),
                    'side': 'BUY',
                    'status': 'FILLED',
                    'simulated': True
                }
                
                # Send Telegram notification for simulated buy (when consent not required)
                if self.bot and not self.config.REQUIRE_BUY_CONSENT:
                    await self.bot.notify_trade(symbol, "BUY", current_price, quantity, "New Listing (SIMULATION)")
                
                # Record trade in database
                trade_id = await self.record_trade_async(symbol, "BUY", quantity, current_price, listing_data)
                
                # Add to active positions for monitoring
                self.active_positions[symbol] = {
                    'symbol': symbol,
                    'quantity': quantity,
                    'entry_price': current_price,
                    'entry_time': time.time(),
                    'order_id': simulated_order['orderId'],
                    'simulated': True,
                    'trade_id': trade_id
                }
                
                # Send WebSocket notification for successful trade execution
                asyncio.create_task(self._notify_websocket('trade_executed', {
                    'symbol': symbol,
                    'side': 'BUY',
                    'quantity': quantity,
                    'price': current_price,
                    'total_cost': quantity * current_price,
                    'trade_id': trade_id,
                    'simulated': True
                }))
                
                return simulated_order
            
            # Place actual order for real listings
            logger.info(f"🚀 Placing BUY order: {quantity:.6f} {symbol} @ ${current_price:.4f}")
            order = await self.client.place_market_order(symbol, 'BUY', quantity)
            
            if order:
                logger.info(f"✅ Order placed successfully: {order.get('orderId', 'N/A')}")
                
                # Record trade in database
                trade_id = await self.record_trade_async(symbol, "BUY", quantity, current_price, listing_data)
                
                # Send Telegram notification for successful buy (when consent not required)
                if self.bot and not self.config.REQUIRE_BUY_CONSENT:
                    await self.bot.notify_trade(symbol, "BUY", current_price, quantity, "New Listing")
                
                # Add to active positions
                self.active_positions[symbol] = {
                    'symbol': symbol,
                    'quantity': quantity,
                    'entry_price': current_price,
                    'entry_time': time.time(),
                    'order_id': order.get('orderId', 'N/A'),
                    'trade_id': trade_id
                }
                
                # Send WebSocket notification for successful trade execution
                asyncio.create_task(self._notify_websocket('trade_executed', {
                    'symbol': symbol,
                    'side': 'BUY',
                    'quantity': quantity,
                    'price': current_price,
                    'total_cost': quantity * current_price,
                    'trade_id': trade_id,
                    'simulated': False
                }))
                
                return order
            else:
                self._handle_trade_error("placing BUY order", symbol, Exception("Order placement failed - symbol may not exist or insufficient balance"))
                # Update database with error status
                self.db.update_listing_error_status(symbol, "ORDER_PLACEMENT_FAILED", "Order placement failed - symbol may not exist or insufficient balance")
                return None
                
        except Exception as e:
            self._handle_trade_error("executing BUY order", symbol, e)
            # Update database with error status
            self.db.update_listing_error_status(symbol, "TRADE_EXECUTION_ERROR", f"Error executing BUY order: {str(e)}")
            return None
    
    def record_trade_sync(self, symbol: str, side: str, quantity: float, price: float, listing_data: Dict) -> int:
        """Record trade synchronously"""
        try:
            total_cost = quantity * price
            is_simulated = listing_data.get('simulated', False)
            
            # For simulated trades, don't create listings in database
            if is_simulated:
                logger.info(f"🎭 Recording simulated trade for {symbol} (no listing entry)")
                # Record trade without listing_id for simulated trades
                environment = "testnet" if self.config.BINANCE_TESTNET else "live"
                trade_id = self.db.record_trade(symbol, side, quantity, price, total_cost, None, environment=environment)
                logger.info(f"📝 Recorded simulated trade {trade_id} for {symbol}")
                return trade_id
            
            # For real trades, get existing listing ID or create new one
            try:
                # Try to get existing listing first
                with sqlite3.connect(self.db.db_file) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT id FROM new_listings WHERE symbol = ?", (symbol,))
                    result = cursor.fetchone()
                    if result:
                        listing_id = result[0]
                        logger.debug(f"Using existing listing ID {listing_id} for {symbol}")
                    else:
                        # Create new listing if it doesn't exist
                        listing_id = self.db.add_new_listing(
                            symbol=symbol,
                            base_asset=listing_data.get('base_asset', ''),
                            quote_asset=listing_data.get('quote_asset', ''),
                            initial_price=price
                        )
                        logger.debug(f"Created new listing ID {listing_id} for {symbol}")
            except Exception as e:
                logger.error(f"Error getting/creating listing for {symbol}: {e}")
                # Fallback: create new listing
                listing_id = self.db.add_new_listing(
                    symbol=symbol,
                    base_asset=listing_data.get('base_asset', ''),
                    quote_asset=listing_data.get('quote_asset', ''),
                    initial_price=price
                )
            
            environment = "testnet" if self.config.BINANCE_TESTNET else "live"
            trade_id = self.db.record_trade(symbol, side, quantity, price, total_cost, listing_id, environment=environment)
            logger.info(f"📝 Recorded trade {trade_id} for {symbol} (listing_id: {listing_id})")
            
            # Notify WebSocket clients of new trade
            asyncio.create_task(self._notify_websocket('new_trade', {
                'symbol': symbol,
                'side': side,
                'quantity': quantity,
                'price': price,
                'total_cost': total_cost,
                'trade_id': trade_id
            }))
            
            return trade_id
        except Exception as e:
            logger.error(f"Error recording trade: {e}")
            return None
    
    async def record_trade_async(self, symbol: str, side: str, quantity: float, price: float, listing_data: Dict) -> int:
        """Record trade asynchronously"""
        try:
            # Run in thread pool to avoid blocking
            loop = asyncio.get_event_loop()
            trade_id = await loop.run_in_executor(None, self.record_trade_sync, symbol, side, quantity, price, listing_data)
            
            # Update active position with trade_id if it exists
            if trade_id and symbol in self.active_positions:
                self.active_positions[symbol]['trade_id'] = trade_id
            
            return trade_id
        except Exception as e:
            logger.error(f"Error recording trade async: {e}")
            return None
    
    def record_sell_trade_sync(self, symbol: str, quantity: float, price: float, total_cost: float, profit_loss: float, listing_data: Dict, listing_id: int = None) -> int:
        """Record SELL trade synchronously with P&L"""
        try:
            is_simulated = listing_data.get('simulated', False)
            
            # For simulated trades, don't create listings in database
            if is_simulated:
                logger.info(f"🎭 Recording simulated SELL trade for {symbol}")
                environment = "testnet" if self.config.BINANCE_TESTNET else "live"
                trade_id = self.db.record_trade(symbol, 'SELL', quantity, price, total_cost, None, profit_loss, environment=environment)
                logger.info(f"📝 Recorded simulated SELL trade {trade_id} for {symbol} with P&L: ${profit_loss:.2f}")
                return trade_id
            
            # For real trades, use provided listing_id or get existing one
            if listing_id is None:
                try:
                    with sqlite3.connect(self.db.db_file) as conn:
                        cursor = conn.cursor()
                        cursor.execute("SELECT id FROM new_listings WHERE symbol = ?", (symbol,))
                        result = cursor.fetchone()
                        if result:
                            listing_id = result[0]
                        else:
                            listing_id = self.db.add_new_listing(
                                symbol=symbol,
                                base_asset=listing_data.get('base_asset', ''),
                                quote_asset=listing_data.get('quote_asset', ''),
                                initial_price=price
                            )
                except Exception as e:
                    logger.error(f"Error getting/creating listing for SELL {symbol}: {e}")
                    listing_id = None
            
            environment = "testnet" if self.config.BINANCE_TESTNET else "live"
            trade_id = self.db.record_trade(symbol, 'SELL', quantity, price, total_cost, listing_id, profit_loss, environment=environment)
            logger.info(f"📝 Recorded SELL trade {trade_id} for {symbol} with P&L: ${profit_loss:.2f} (listing_id: {listing_id})")
            
            # Notify WebSocket clients of new SELL trade
            asyncio.create_task(self._notify_websocket('new_trade', {
                'symbol': symbol,
                'side': 'SELL',
                'quantity': quantity,
                'price': price,
                'total_cost': total_cost,
                'profit_loss': profit_loss,
                'trade_id': trade_id
            }))
            
            return trade_id
        except Exception as e:
            logger.error(f"Error recording SELL trade: {e}")
            return None
    
    async def record_sell_trade_async(self, symbol: str, quantity: float, price: float, total_cost: float, profit_loss: float, listing_data: Dict, listing_id: int = None) -> int:
        """Record SELL trade asynchronously"""
        try:
            loop = asyncio.get_event_loop()
            trade_id = await loop.run_in_executor(None, self.record_sell_trade_sync, symbol, quantity, price, total_cost, profit_loss, listing_data, listing_id)
            return trade_id
        except Exception as e:
            logger.error(f"Error recording SELL trade async: {e}")
            return None
    
    async def monitor_position(self, symbol: str):
        """Monitor position with smart profit taking"""
        try:
            if symbol not in self.active_positions:
                return
            
            position = self.active_positions[symbol]
            
            # Skip monitoring for simulated positions (they don't exist on exchange)
            if position.get('simulated', False):
                logger.debug(f"🎭 Skipping price monitoring for simulated position: {symbol}")
                return
            
            current_price = await self.client.get_symbol_price(symbol)
            if not current_price:
                self._handle_trade_error("price monitoring", symbol, Exception("Could not get price during monitoring - position may need manual attention"))
                # Update database with error status for the listing
                self.db.update_listing_error_status(symbol, "MONITORING_ERROR", "Could not get price during monitoring - position may need manual attention")
                return
            
            entry_price = position['entry_price']
            quantity = position['quantity']
            
            # Initialize position peak if not exists (for positions loaded from database)
            if symbol not in self.position_peaks:
                self.position_peaks[symbol] = max(current_price, entry_price)
                logger.info(f"   🔧 Initialized peak tracking for {symbol} at ${self.position_peaks[symbol]:.6f}")
            
            # Update peak price tracking
            if current_price > self.position_peaks[symbol]:
                self.position_peaks[symbol] = current_price
                logger.info(f"   📈 NEW PEAK: {symbol} at ${current_price:.6f}")
            
            # Calculate P&L
            price_change_pct = ((current_price - entry_price) / entry_price) * 100
            peak_change_pct = ((self.position_peaks[symbol] - entry_price) / entry_price) * 100
            
            # Smart Profit Taking Strategy
            await self.execute_smart_profit_taking(symbol, current_price, price_change_pct, peak_change_pct)
            
            # Check custom stop loss (set via API)
            if 'stop_loss_price' in position and current_price <= position['stop_loss_price']:
                await self.execute_sell_order(symbol, 'CUSTOM_STOP_LOSS', current_price)
                return
            
            # Check default stop loss (only if not using trailing stop and no custom stop loss)
            if not self.config.TRAILING_STOP_ENABLED and 'stop_loss_price' not in position and price_change_pct <= -self.config.STOP_LOSS_PERCENTAGE:
                await self.execute_sell_order(symbol, 'STOP_LOSS', current_price)
                return
            
            # Check trailing stop loss
            if self.config.TRAILING_STOP_ENABLED:
                trailing_stop_price = self.position_peaks[symbol] * (1 - self.config.TRAILING_STOP_PERCENTAGE / 100)
                if current_price <= trailing_stop_price:
                    await self.execute_sell_order(symbol, 'TRAILING_STOP', current_price)
                    return
            
        except Exception as e:
            logger.error(f"Error monitoring position {symbol}: {str(e)}")
            logger.error(f"  Position data: {self.active_positions.get(symbol, 'Not found')}")
            logger.error(f"  Peak data: {self.position_peaks.get(symbol, 'Not found')}")
            logger.error(f"  Current price: {current_price if 'current_price' in locals() else 'Not available'}")
            
            self._handle_trade_error("monitoring position", symbol, e)
            # Update database with error status for the listing
            self.db.update_listing_error_status(symbol, "MONITORING_ERROR", f"Error monitoring position: {str(e)}")
    
    async def execute_smart_profit_taking(self, symbol: str, current_price: float, price_change_pct: float, peak_change_pct: float):
        """Execute smart profit taking strategy"""
        try:
            position = self.active_positions[symbol]
            entry_price = position['entry_price']
            remaining_quantity = position['quantity']
            
            # Partial profit taking at predefined levels
            if self.config.PARTIAL_TAKE_PROFIT:
                for i, target_pct in enumerate(self.config.PARTIAL_TAKE_PERCENTAGES):
                    if price_change_pct >= target_pct:
                        # Check if we already took profit at this level
                        if target_pct not in [sale['percentage'] for sale in self.partial_sales.get(symbol, [])]:
                            # Calculate partial sale quantity
                            sale_quantity = remaining_quantity * self.config.PARTIAL_TAKE_SIZES[i]
                            
                            if sale_quantity > 0:
                                # Execute partial sale
                                order = await self.client.place_market_order(symbol, 'SELL', sale_quantity)
                                if order:
                                    # Update position
                                    position['quantity'] -= sale_quantity
                                    remaining_quantity = position['quantity']
                                    
                                    # Record partial sale
                                    if symbol not in self.partial_sales:
                                        self.partial_sales[symbol] = []
                                    self.partial_sales[symbol].append({
                                        'percentage': target_pct,
                                        'quantity': sale_quantity,
                                        'price': current_price,
                                        'time': time.time()
                                    })
                                    
                                    # Calculate profit from this sale
                                    profit = (current_price - entry_price) * sale_quantity
                                    logger.info(f"   🎯 PARTIAL PROFIT: {symbol} +{target_pct}% (${profit:.2f})")
                                    
                                    # Send Telegram notification for partial profit
                                    if self.bot:
                                        await self.bot.notify_profit(symbol, target_pct, profit, f"Partial Sale ({target_pct}%)")
                                    
                                    # If we sold everything, close position
                                    if remaining_quantity <= 0:
                                        del self.active_positions[symbol]
                                        del self.position_peaks[symbol]
                                        if symbol in self.partial_sales:
                                            del self.partial_sales[symbol]
                                        logger.info(f"   ✅ POSITION CLOSED: {symbol} - All partial sales completed")
                                        return
            
            # Full position take profit (if not using partial taking)
            if not self.config.PARTIAL_TAKE_PROFIT and price_change_pct >= self.config.PROFIT_TAKE_PERCENTAGE:
                await self.execute_sell_order(symbol, 'TAKE_PROFIT', current_price)
                return
                
        except Exception as e:
            logger.error(f"Error in smart profit taking for {symbol}: {str(e)}")
            logger.error(f"  Position data: {self.active_positions.get(symbol, 'Not found')}")
            logger.error(f"  Current price: {current_price}")
            logger.error(f"  Price change: {price_change_pct:.2f}%")
            logger.error(f"  Peak change: {peak_change_pct:.2f}%")
    
    async def execute_sell_order(self, symbol: str, reason: str, current_price: float = None, skip_consent: bool = False):
        """Execute sell order with minimal logging"""
        try:
            if symbol not in self.active_positions:
                return
            
            position = self.active_positions[symbol]
            quantity = position['quantity']
            
            # Get current price if not provided (for manual close from dashboard)
            if current_price is None:
                current_price = await self.client.get_symbol_price(symbol)
                if not current_price:
                    self._handle_trade_error("price retrieval for sell order", symbol, Exception("Could not get current price for sell order"))
                    return
                logger.info(f"📊 Retrieved current price for {symbol}: ${current_price:.6f}")
            
            # Debug: Log entry price vs current price
            entry_price = position['entry_price']
            logger.info(f"🔍 Price comparison for {symbol}:")
            logger.info(f"   Entry price: ${entry_price:.6f}")
            logger.info(f"   Current price: ${current_price:.6f}")
            logger.info(f"   Price difference: ${current_price - entry_price:.6f} ({((current_price - entry_price) / entry_price) * 100:.2f}%)")
            
            # Check for consent if required (skip for shutdown or manual close)
            logger.info(f"🔍 Consent check for SELL {symbol}:")
            logger.info(f"   - reason: {reason}")
            logger.info(f"   - skip_consent: {skip_consent}")
            logger.info(f"   - REQUIRE_SELL_CONSENT: {self.config.REQUIRE_SELL_CONSENT}")
            logger.info(f"   - bot exists: {self.bot is not None}")
            logger.info(f"   - consent_manager exists: {self.bot.consent_manager is not None if self.bot else False}")
            
            # Skip consent for MANUAL_CLOSE or if explicitly skipped
            should_skip_consent = skip_consent or reason == 'MANUAL_CLOSE'
            
            if not should_skip_consent and self.config.REQUIRE_SELL_CONSENT and self.bot and self.bot.consent_manager:
                logger.info(f"🔄 Requesting consent for SELL {symbol}")
                approved = await self.bot.consent_manager.request_consent(
                    action="SELL",
                    symbol=symbol,
                    price=current_price,
                    quantity=quantity,
                    reason=reason,
                    timeout_seconds=self.config.CONSENT_TIMEOUT_SECONDS
                )
                
                if not approved:
                    logger.info(f"❌ Consent REJECTED for SELL {symbol} - skipping trade")
                    return
                else:
                    logger.info(f"✅ Consent APPROVED for SELL {symbol}")
            elif should_skip_consent:
                if reason == 'MANUAL_CLOSE':
                    logger.info(f"🔄 Skipping consent for SELL {symbol} (manual close from dashboard)")
                else:
                    logger.info(f"🔄 Skipping consent for SELL {symbol} (shutdown mode)")
            else:
                logger.info(f"🔄 No consent required for SELL {symbol} - proceeding with trade")
            
            # Execute market sell order
            order = await self.client.place_market_order(symbol, 'SELL', quantity)
            if not order:
                self._handle_trade_error("placing SELL order", symbol, Exception("Sell order placement failed - insufficient quantity or symbol not found"))
                return
            
            # Debug: Log the order response to see what fields are available
            logger.info(f"🔍 Order response for {symbol}: {order}")
            
            # Get the actual execution price from the order response
            # For market orders, we need to calculate the average price from fills
            actual_price = current_price  # fallback to provided price
            
            # Try to get fills from the order response
            if order and 'fills' in order and order['fills']:
                total_quantity = 0
                total_value = 0
                for fill in order['fills']:
                    fill_qty = float(fill['qty'])
                    fill_price = float(fill['price'])
                    total_quantity += fill_qty
                    total_value += fill_qty * fill_price
                
                if total_quantity > 0:
                    actual_price = total_value / total_quantity
                    logger.info(f"📊 Market order executed at average price: ${actual_price:.6f} for {symbol}")
            else:
                # If no fills in immediate response, try to get order status
                if order and 'orderId' in order:
                    logger.info(f"🔄 No fills in immediate response, trying to get order status for {symbol}")
                    try:
                        # Wait a moment for the order to be processed
                        await asyncio.sleep(0.5)
                        
                        # Get order status from Binance
                        order_status = self.client.get_order(symbol=symbol, orderId=order['orderId'])
                        logger.info(f"🔍 Order status for {symbol}: {order_status}")
                        
                        if order_status and 'fills' in order_status and order_status['fills']:
                            total_quantity = 0
                            total_value = 0
                            for fill in order_status['fills']:
                                fill_qty = float(fill['qty'])
                                fill_price = float(fill['price'])
                                total_quantity += fill_qty
                                total_value += fill_qty * fill_price
                            
                            if total_quantity > 0:
                                actual_price = total_value / total_quantity
                                logger.info(f"📊 Market order executed at average price (from status): ${actual_price:.6f} for {symbol}")
                        else:
                            logger.warning(f"⚠️ No fills found in order status for {symbol}, using current_price: ${current_price:.6f}")
                    except Exception as e:
                        logger.error(f"Error getting order status for {symbol}: {e}")
                        logger.warning(f"⚠️ Using current_price as fallback: ${current_price:.6f}")
                else:
                    logger.warning(f"⚠️ No order ID found in response for {symbol}, using current_price: ${current_price:.6f}")
                    logger.warning(f"   Order keys: {list(order.keys()) if order else 'None'}")
                    if order and 'fills' in order:
                        logger.warning(f"   Fills: {order['fills']}")
            
            # Calculate P&L using actual execution price
            entry_price = position['entry_price']
            profit_loss = (actual_price - entry_price) * quantity
            profit_loss_pct = ((actual_price - entry_price) / entry_price) * 100
            
            # Get the listing_id from the original BUY trade
            listing_id = None
            try:
                with sqlite3.connect(self.db.db_file) as conn:
                    cursor = conn.cursor()
                    cursor.execute("SELECT listing_id FROM trades WHERE symbol = ? AND side = 'BUY' AND status = 'open' ORDER BY timestamp DESC LIMIT 1", (symbol,))
                    result = cursor.fetchone()
                    if result:
                        listing_id = result[0]
                        logger.info(f"Found listing_id {listing_id} for original BUY trade of {symbol}")
            except Exception as e:
                logger.error(f"Error getting listing_id for SELL trade {symbol}: {e}")
            
            # Record the SELL trade as a separate entry
            total_sell_value = quantity * actual_price
            sell_listing_data = {
                'simulated': position.get('simulated', False),
                'base_asset': symbol.replace('USDC', ''),
                'quote_asset': 'USDC'
            }
            
            # Record SELL trade with P&L and listing_id from original BUY trade
            if self.config.ASYNC_DATABASE:
                asyncio.create_task(self.record_sell_trade_async(symbol, quantity, actual_price, total_sell_value, profit_loss, sell_listing_data, listing_id))
            else:
                self.record_sell_trade_sync(symbol, quantity, actual_price, total_sell_value, profit_loss, sell_listing_data, listing_id)
            
            # Update the original BUY trade status to 'closed' and add P&L
            if self.config.ASYNC_DATABASE:
                asyncio.create_task(self.update_trade_status_async(symbol, 'closed', actual_price, profit_loss))
            else:
                self.update_trade_status_sync(symbol, 'closed', actual_price, profit_loss)
            
            # Send Telegram notification
            if self.bot:
                if profit_loss >= 0:
                    await self.bot.notify_profit(symbol, profit_loss_pct, profit_loss, reason)
                else:
                    await self.bot.notify_loss(symbol, profit_loss_pct, abs(profit_loss), reason)
            
            # Remove from active positions
            del self.active_positions[symbol]
            
            # Deactivate any persisted stop loss for this position
            if self.db:
                self.db.deactivate_position_stop_loss(symbol)
            
            if not self.config.MINIMAL_LOGGING:
                if reason == 'TAKE_PROFIT':
                    logger.info(f"🎉 PROFIT TAKEN: {symbol} +{profit_loss_pct:.2f}% (${profit_loss:.2f})")
                elif reason == 'STOP_LOSS':
                    logger.info(f"🛑 STOP LOSS: {symbol} {profit_loss_pct:.2f}% (${profit_loss:.2f})")
                elif reason == 'CUSTOM_STOP_LOSS':
                    logger.info(f"🛑 CUSTOM STOP LOSS: {symbol} {profit_loss_pct:.2f}% (${profit_loss:.2f})")
                elif reason == 'TRAILING_STOP':
                    logger.info(f"📉 TRAILING STOP: {symbol} +{profit_loss_pct:.2f}% (${profit_loss:.2f})")
                elif reason == 'MANUAL_CLOSE':
                    logger.info(f"🔧 MANUAL CLOSE: {symbol} {profit_loss_pct:.2f}% (${profit_loss:.2f})")
            
        except Exception as e:
            self._handle_trade_error("executing SELL order", symbol, e)
    
    def update_trade_status_sync(self, symbol: str, status: str, close_price: float, profit_loss: float):
        """Update trade status synchronously"""
        try:
            # Get trade_id from active position
            if symbol in self.active_positions and 'trade_id' in self.active_positions[symbol]:
                trade_id = self.active_positions[symbol]['trade_id']
                if trade_id:
                    self.db.update_trade_status(trade_id, status, close_price, profit_loss)
                    return
            
            # Fallback: find the most recent open trade for this symbol
            open_trades = self.db.get_open_trades()
            for trade in open_trades:
                if trade['symbol'] == symbol:
                    self.db.update_trade_status(trade['id'], status, close_price, profit_loss)
                    break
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
            # Check if this is a simulated listing
            is_simulated = listing_data.get('simulated', False)
            
            if is_simulated:
                logger.info(f"🎭 SIMULATED NEW LISTING DETECTED: {symbol}")
                logger.info(f"   📊 Exchange: Binance Testnet (SIMULATION)")
                logger.info(f"   💰 Trading Pair: {symbol}")
                logger.info(f"   🕐 Detection Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
                logger.info(f"   ⚠️  This is a TEST listing for consent mechanism testing")
            else:
                logger.info(f"🎯 NEW LISTING DETECTED: {symbol}")
                logger.info(f"   📊 Exchange: Binance")
                logger.info(f"   💰 Trading Pair: {symbol}")
                logger.info(f"   🕐 Detection Time: {time.strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Evaluate the listing
            if not await self.evaluate_new_listing(symbol, listing_data):
                logger.info(f"   ❌ TRADE REJECTED: {symbol} did not meet criteria")
                return
            
            # Add ALL listings to database first (both real and simulated)
            listing_id = None
            if not is_simulated:
                listing_id = self.db.add_new_listing(
                    symbol=symbol,
                    base_asset=listing_data.get('base_asset', ''),
                    quote_asset=listing_data.get('quote_asset', ''),
                    initial_price=listing_data.get('initial_price')
                )
                logger.info(f"   📝 Added to database with ID: {listing_id}")
            else:
                # Add simulated listings to database so they appear in dashboard
                listing_id = self.db.add_new_listing(
                    symbol=symbol,
                    base_asset=listing_data.get('base_asset', ''),
                    quote_asset=listing_data.get('quote_asset', ''),
                    initial_price=listing_data.get('initial_price')
                )
                logger.info(f"   🎭 Added simulated listing to database with ID: {listing_id}")
            
            # For simulated listings, validate price before proceeding with trade
            price_validation_passed = True
            if is_simulated:
                # For TESTUSDC and FAKEUSDC, we know they can't get prices from Binance
                if symbol in ['TESTUSDC', 'FAKEUSDC']:
                    logger.warning(f"   ❌ {symbol} cannot get price from Binance - skipping trade and Telegram notification")
                    price_validation_passed = False
                    # Update database with error status
                    self.db.update_listing_error_status(symbol, "PRICE_UNAVAILABLE", f"Symbol {symbol} not available on Binance")
                else:
                    # Try to get real price from Binance for real testnet tokens
                    real_price = await self.client.get_symbol_price(symbol)
                    if not real_price:
                        logger.warning(f"   ❌ Cannot get price for {symbol} from Binance - skipping trade and Telegram notification")
                        price_validation_passed = False
                        # Update database with error status
                        self.db.update_listing_error_status(symbol, "PRICE_RETRIEVAL_FAILED", f"Failed to get price for {symbol} from Binance API")
                    else:
                        logger.info(f"   ✅ Validated {symbol} price from Binance: ${real_price:.4f}")
                        # Update the listing data with real price
                        listing_data['initial_price'] = real_price
                        # Clear any previous error status since price is now available
                        self.db.clear_listing_error_status(symbol)
            
            # For real listings, also validate price availability
            if not is_simulated:
                try:
                    # Try to get current price from Binance to validate the listing is tradeable
                    current_price = await self.client.get_symbol_price(symbol)
                    if not current_price:
                        logger.warning(f"   ❌ Cannot get price for {symbol} from Binance - listing may not be tradeable")
                        # Update database with error status
                        self.db.update_listing_error_status(symbol, "PRICE_RETRIEVAL_FAILED", f"Failed to get price for {symbol} from Binance API")
                        price_validation_passed = False
                    else:
                        logger.info(f"   ✅ Validated {symbol} price from Binance: ${current_price:.4f}")
                        # Clear any previous error status since price is now available
                        self.db.clear_listing_error_status(symbol)
                except Exception as e:
                    logger.warning(f"   ❌ Error validating price for {symbol}: {e}")
                    # Update database with error status
                    self.db.update_listing_error_status(symbol, "API_ERROR", f"Error validating price: {str(e)}")
                    price_validation_passed = False
            
            # Send Telegram notification for new listing (only if price validation passed)
            if self.bot and price_validation_passed:
                price = listing_data.get('initial_price', 0)
                volume_24h = listing_data.get('volume_24h', 0)
                await self.bot.notify_new_listing(symbol, price, volume_24h)
            elif not price_validation_passed:
                logger.info(f"   📱 Skipping Telegram notification for {symbol} - price validation failed")
                return
            
            # Send WebSocket notification for new listing (after it's added to database)
            asyncio.create_task(self._notify_websocket('new_listing', {
                'symbol': symbol,
                'base_asset': listing_data.get('base_asset', ''),
                'quote_asset': listing_data.get('quote_asset', ''),
                'initial_price': listing_data.get('initial_price'),
                'listing_id': listing_id,
                'simulated': is_simulated
            }))
            
            # Execute buy order
            logger.info(f"   🚀 PROCEEDING WITH TRADE EXECUTION...")
            order = await self.execute_buy_order(symbol, listing_data)
            if order:
                if is_simulated:
                    logger.info(f"   ✅ SIMULATED TRADE SUCCESSFUL: {symbol} position opened")
                    logger.info(f"   🎯 Strategy: Pump & Dump - New listing momentum (SIMULATION)")
                    logger.info(f"   📈 Expected: 15-30% price increase within hours (SIMULATION)")
                    logger.info(f"   🕐 Monitoring: Position will be tracked for profit/loss targets (SIMULATION)")
                else:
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
        return self.active_positions
    
    async def load_persisted_stop_losses(self):
        """Load persisted stop losses from database and apply to active positions"""
        try:
            if not self.db:
                logger.warning("Database not available for loading persisted stop losses")
                return
            
            # Get all active stop losses from database
            persisted_stop_losses = self.db.get_all_active_stop_losses()
            
            if not persisted_stop_losses:
                logger.info("No persisted stop losses found")
                return
            
            logger.info(f"Loading {len(persisted_stop_losses)} persisted stop losses...")
            
            for stop_loss in persisted_stop_losses:
                symbol = stop_loss['symbol']
                
                # Check if this position is currently active
                if symbol in self.active_positions:
                    # Apply the persisted stop loss to the active position
                    self.active_positions[symbol]['stop_loss_price'] = stop_loss['stop_loss_price']
                    self.active_positions[symbol]['stop_loss_percentage'] = stop_loss['stop_loss_percentage']
                    
                    logger.info(f"🔄 Applied persisted stop loss for {symbol}: {stop_loss['stop_loss_percentage']}% at ${stop_loss['stop_loss_price']:.6f}")
                else:
                    # Position is no longer active, deactivate the stop loss
                    logger.info(f"Position {symbol} no longer active, deactivating persisted stop loss")
                    self.db.deactivate_position_stop_loss(symbol)
            
            logger.info("✅ Persisted stop losses loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading persisted stop losses: {e}")
    
    async def close_all_positions(self):
        """Close all active positions and return results"""
        results = {
            'successful': [],
            'failed': [],
            'total_positions': 0
        }
        
        try:
            symbols = list(self.active_positions.keys())
            results['total_positions'] = len(symbols)
            
            if not symbols:
                return results
            
            logger.warning(f"🚨 Closing {len(symbols)} positions: {', '.join(symbols)}")
            
            for symbol in symbols:
                try:
                    current_price = await self.client.get_symbol_price(symbol)
                    if current_price:
                        # Skip consent for shutdown - force close positions
                        await self.execute_sell_order(symbol, 'SHUTDOWN_CLOSE', current_price, skip_consent=True)
                        results['successful'].append(symbol)
                        logger.info(f"✅ Successfully closed position: {symbol}")
                    else:
                        error_msg = f"Could not get current price for {symbol}"
                        logger.error(f"❌ Failed to close {symbol}: {error_msg}")
                        results['failed'].append({'symbol': symbol, 'error': error_msg})
                        
                        # Send individual error notification to Telegram
                        if self.bot and self.bot.telegram:
                            try:
                                await self.bot.telegram.send_notification(
                                    "❌ PANIC SELL FAILED",
                                    f"Failed to close position {symbol}: {error_msg}",
                                    "❌"
                                )
                            except Exception as notify_error:
                                logger.error(f"Failed to send Telegram notification for {symbol}: {notify_error}")
                        
                except Exception as e:
                    error_msg = f"Error closing position {symbol}: {str(e)}"
                    logger.error(f"❌ Failed to close {symbol}: {error_msg}")
                    results['failed'].append({'symbol': symbol, 'error': str(e)})
                    
                    # Send individual error notification to Telegram
                    if self.bot and self.bot.telegram:
                        try:
                            await self.bot.telegram.send_notification(
                                "❌ PANIC SELL FAILED",
                                f"Failed to close position {symbol}: {str(e)}",
                                "❌"
                            )
                        except Exception as notify_error:
                            logger.error(f"Failed to send Telegram notification for {symbol}: {notify_error}")
                            
        except Exception as e:
            error_msg = f"Error in close_all_positions: {str(e)}"
            logger.error(error_msg)
            results['failed'].append({'symbol': 'UNKNOWN', 'error': error_msg})
        
        # Log summary
        successful_count = len(results['successful'])
        failed_count = len(results['failed'])
        logger.warning(f"🚨 PANIC SELL SUMMARY: {successful_count} successful, {failed_count} failed")
        
        return results 
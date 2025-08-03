import asyncio
import json
import time
import aiohttp
import websockets
from typing import Dict, List, Optional, Callable
from binance.client import Client
from binance.exceptions import BinanceAPIException, BinanceOrderException
from loguru import logger
from ..configs.optimized_config import OptimizedConfig

class FastBinanceClient:
    def __init__(self, api_key: str, secret_key: str, config: OptimizedConfig, database=None):
        self.api_key = api_key
        self.secret_key = secret_key
        self.config = config
        self.testnet = config.BINANCE_TESTNET
        self.db = database  # Add database reference for duplicate checking
        
        # Initialize Binance client
        if self.testnet:
            self.client = Client(api_key, secret_key, testnet=True)
            self.base_url = "https://testnet.binance.vision"
            self.ws_url = "wss://testnet.binance.vision/ws"
        else:
            self.client = Client(api_key, secret_key)
            self.base_url = "https://api.binance.com"
            self.ws_url = "wss://stream.binance.com:9443/ws"
        
        self.known_symbols = set()
        self.new_listing_callbacks = []
        self.websocket = None
        self.session = None
        self.running = False
        
        # Rate limiting
        self.last_api_call = 0
        self.api_calls_this_minute = 0
        self.minute_start = time.time()
        
    async def start(self):
        """Start the client with WebSocket connection"""
        self.session = aiohttp.ClientSession()
        self.running = True
        
        # Synchronize time with Binance server
        await self.sync_time()
        
        if self.config.WEBSOCKET_ENABLED:
            await self.start_websocket()
        
        # Initialize known symbols
        await self.initialize_symbols()
    
    async def stop(self):
        """Stop the client"""
        self.running = False
        if self.websocket:
            await self.websocket.close()
        if self.session:
            await self.session.close()
    
    async def initialize_symbols(self):
        """Initialize known symbols list"""
        try:
            exchange_info = await self.get_exchange_info()
            for symbol_info in exchange_info.get('symbols', []):
                symbol = symbol_info['symbol']
                if symbol.endswith('USDC'):
                    self.known_symbols.add(symbol)
            
            if not self.config.MINIMAL_LOGGING:
                logger.info(f"Initialized {len(self.known_symbols)} known USDC symbols")
        except Exception as e:
            logger.error(f"Error initializing symbols: {e}")
    
    async def start_websocket(self):
        """Start WebSocket connection for real-time updates"""
        try:
            # Subscribe to all USDC symbol ticker streams
            streams = [f"{symbol.lower()}@ticker" for symbol in self.known_symbols]
            if streams:
                # Binance WebSocket has a limit of 200 streams per connection
                # We'll use multiple connections if needed
                chunk_size = 200
                for i in range(0, len(streams), chunk_size):
                    chunk = streams[i:i + chunk_size]
                    await self.connect_websocket_chunk(chunk)
        except Exception as e:
            logger.error(f"Error starting WebSocket: {e}")
    
    async def connect_websocket_chunk(self, streams: List[str]):
        """Connect to a chunk of WebSocket streams"""
        try:
            stream_param = "/".join(streams)
            uri = f"{self.ws_url}/{stream_param}"
            
            self.websocket = await websockets.connect(uri)
            asyncio.create_task(self.handle_websocket_messages())
            
            if not self.config.MINIMAL_LOGGING:
                logger.info(f"WebSocket connected to {len(streams)} streams")
        except Exception as e:
            logger.error(f"Error connecting WebSocket: {e}")
    
    async def handle_websocket_messages(self):
        """Handle incoming WebSocket messages"""
        try:
            async for message in self.websocket:
                if not self.running:
                    break
                
                data = json.loads(message)
                await self.process_ticker_update(data)
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            if self.running:
                await asyncio.sleep(self.config.RECONNECT_DELAY)
                await self.start_websocket()
    
    async def process_ticker_update(self, data: Dict):
        """Process ticker update from WebSocket"""
        try:
            symbol = data.get('s', '')
            if symbol.endswith('USDC') and symbol not in self.known_symbols:
                # New listing detected!
                self.known_symbols.add(symbol)
                
                new_listing = {
                    'symbol': symbol,
                    'base_asset': symbol.replace('USDC', ''),
                    'quote_asset': 'USDC',
                    'initial_price': float(data.get('c', 0)),  # Current price
                    'volume_24h': float(data.get('v', 0)),
                    'status': 'active'
                }
                
                # Notify callbacks immediately
                for callback in self.new_listing_callbacks:
                    try:
                        await callback(symbol, new_listing)
                    except Exception as e:
                        logger.error(f"Error in new listing callback: {e}")
        except Exception as e:
            logger.error(f"Error processing ticker update: {e}")
    
    async def rate_limit_check(self):
        """Check and enforce rate limits"""
        current_time = time.time()
        
        # Reset counter every minute
        if current_time - self.minute_start >= self.config.BINANCE_API_RATE_LIMIT_WINDOW:
            self.api_calls_this_minute = 0
            self.minute_start = current_time
        
        # Check if we're approaching limits
        if self.api_calls_this_minute >= self.config.BINANCE_API_RATE_LIMIT_WARNING:
            sleep_time = self.config.BINANCE_API_RATE_LIMIT_WINDOW - (current_time - self.minute_start)
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
                self.api_calls_this_minute = 0
                self.minute_start = time.time()
        
        # Small delay between calls
        if current_time - self.last_api_call < self.config.API_RATE_LIMIT_DELAY:
            await asyncio.sleep(self.config.API_RATE_LIMIT_DELAY - (current_time - self.last_api_call))
        
        self.last_api_call = time.time()
        self.api_calls_this_minute += 1
    
    async def sync_time(self):
        """Synchronize local time with Binance server time"""
        try:
            # Get server time from Binance
            server_time = self.client.get_server_time()
            server_timestamp = server_time['serverTime'] / 1000.0  # Convert to seconds
            
            # Get local time
            local_timestamp = time.time()
            
            # Calculate time difference
            time_diff = local_timestamp - server_timestamp
            
            # Log the time difference
            if abs(time_diff) > 1.0:  # If difference is more than 1 second
                logger.warning(f"⚠️  Time difference with Binance server: {time_diff:.2f} seconds")
                logger.warning(f"   Local time: {local_timestamp}")
                logger.warning(f"   Server time: {server_timestamp}")
                logger.warning(f"   Consider syncing your system clock")
            else:
                logger.info(f"✅ Time synchronized with Binance server (diff: {time_diff:.2f}s)")
                
        except Exception as e:
            logger.error(f"Failed to sync time with Binance server: {e}")
            logger.warning("⚠️  Timestamp errors may occur - check your system clock")
    
    async def get_exchange_info(self) -> Dict:
        """Get current exchange information with rate limiting"""
        await self.rate_limit_check()
        try:
            info = self.client.get_exchange_info()
            return info
        except BinanceAPIException as e:
            logger.error(f"Error getting exchange info: {e}")
            return {}
    
    async def get_symbol_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol with rate limiting"""
        await self.rate_limit_check()
        try:
            price = self.client.get_symbol_ticker(symbol=symbol)
            return float(price['price'])
        except BinanceAPIException as e:
            logger.error(f"Error getting price for {symbol}: {e}")
            return None
    
    async def get_balance(self, asset: str) -> Optional[float]:
        """Get balance for a specific asset"""
        await self.rate_limit_check()
        try:
            account = self.client.get_account()
            for balance in account.get('balances', []):
                if balance['asset'] == asset:
                    return float(balance['free'])
            return 0.0
        except BinanceAPIException as e:
            logger.error(f"API error getting balance for {asset}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error getting balance for {asset}: {e}")
            return None
    
    async def get_symbol_step_size(self, symbol: str) -> float:
        """Get the step size (minimum quantity increment) for a symbol"""
        await self.rate_limit_check()
        try:
            exchange_info = self.client.get_exchange_info()
            for symbol_info in exchange_info.get('symbols', []):
                if symbol_info['symbol'] == symbol:
                    # Find the LOT_SIZE filter which contains step size
                    for filter_info in symbol_info.get('filters', []):
                        if filter_info['filterType'] == 'LOT_SIZE':
                            return float(filter_info['stepSize'])
                    break
            return 0.0  # Default if not found
        except BinanceAPIException as e:
            logger.error(f"Error getting step size for {symbol}: {e}")
            return 0.0
        except Exception as e:
            logger.error(f"Error getting step size for {symbol}: {e}")
            return 0.0
    
    async def place_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        """Place a market order with minimal logging for speed"""
        await self.rate_limit_check()
        try:
            order = self.client.order_market(
                symbol=symbol,
                side=side,
                quantity=quantity
            )
            if not self.config.MINIMAL_LOGGING:
                logger.info(f"Market order placed: {symbol} {side} {quantity}")
            return order
        except BinanceOrderException as e:
            logger.error(f"Order error: {e}")
            return None
        except BinanceAPIException as e:
            logger.error(f"API error: {e}")
            return None
    
    async def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        """Place a limit order with minimal logging for speed"""
        await self.rate_limit_check()
        try:
            order = self.client.order_limit(
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=price
            )
            if not self.config.MINIMAL_LOGGING:
                logger.info(f"Limit order placed: {symbol} {side} {quantity} @ {price}")
            return order
        except BinanceOrderException as e:
            logger.error(f"Order error: {e}")
            return None
        except BinanceAPIException as e:
            logger.error(f"API error: {e}")
            return None
    
    async def scan_for_new_listings(self) -> List[Dict]:
        """Fast scan for new listings with parallel processing"""
        try:
            # Check if simulation mode is enabled
            if self.config.SIMULATION_ENABLED:
                logger.info(f"🎭 SIMULATION MODE ENABLED - calling simulate_new_listings()")
                return await self.simulate_new_listings()
            else:
                logger.debug(f"🔍 Simulation mode disabled - scanning real listings")
            
            # Get current exchange info
            exchange_info = await self.get_exchange_info()
            current_symbols = set()
            new_listings = []
            
            # Process symbols in parallel
            tasks = []
            for symbol_info in exchange_info.get('symbols', []):
                symbol = symbol_info['symbol']
                if symbol.endswith('USDC'):
                    current_symbols.add(symbol)
                    if symbol not in self.known_symbols:
                        # Create task to get price data
                        task = self.get_symbol_price(symbol)
                        tasks.append((symbol, symbol_info, task))
            
            # Execute all price requests in parallel
            if tasks:
                results = await asyncio.gather(*[task for _, _, task in tasks], return_exceptions=True)
                
                for i, (symbol, symbol_info, _) in enumerate(tasks):
                    if isinstance(results[i], Exception):
                        continue
                    
                    price = results[i]
                    if price:
                        new_listing = {
                            'symbol': symbol,
                            'base_asset': symbol_info['baseAsset'],
                            'quote_asset': symbol_info['quoteAsset'],
                            'initial_price': price,
                            'status': 'active'
                        }
                        new_listings.append(new_listing)
                        self.known_symbols.add(symbol)
            
            return new_listings
        except Exception as e:
            logger.error(f"Error scanning for new listings: {e}")
            return []
    
    async def simulate_new_listings(self) -> List[Dict]:
        """Simulate new listings for testing consent mechanism"""
        import random
        import time
        
        # Check if it's time to simulate a new listing
        current_time = time.time()
        if not hasattr(self, '_last_simulation_time'):
            self._last_simulation_time = 0
        
        time_since_last = current_time - self._last_simulation_time
        logger.debug(f"🎭 Simulation timing check: {time_since_last:.1f}s since last, need {self.config.SIMULATION_INTERVAL_SECONDS}s")
        
        if time_since_last < self.config.SIMULATION_INTERVAL_SECONDS:
            logger.debug(f"🎭 Simulation skipped - too soon (waiting {self.config.SIMULATION_INTERVAL_SECONDS - time_since_last:.1f}s more)")
            return []
        
        # Reset simulation time
        self._last_simulation_time = current_time
        
        # Get recent listings from database to avoid duplicates
        recent_listings = []
        try:
            if hasattr(self, 'db') and self.db:
                recent_listings = self.db.get_recent_listings(168)  # Last 7 days
                recent_symbols = {listing['symbol'] for listing in recent_listings}
                logger.debug(f"🎭 Found {len(recent_symbols)} recent symbols in database: {list(recent_symbols)[:5]}...")
            else:
                recent_symbols = set()
                logger.debug(f"🎭 No database available, proceeding without duplicate check")
        except Exception as e:
            logger.warning(f"🎭 Error checking recent listings: {e}")
            recent_symbols = set()
        
        # Filter out symbols that are already in recent listings
        available_symbols = [s for s in self.config.SIMULATION_SYMBOLS if s not in recent_symbols]
        
        if not available_symbols:
            logger.warning(f"🎭 All simulation symbols are already in recent listings - skipping simulation")
            return []
        
        # Generate a random symbol from the available list
        symbol = random.choice(available_symbols)
        logger.info(f"🎭 Selected symbol {symbol} (not in recent listings)")
        
        # Generate realistic price data
        base_price = random.uniform(0.1, 10.0)
        volume = random.uniform(10000, 1000000)
        
        # Create simulated listing
        # Only TESTUSDC is fake - all others are real testnet tokens
        # Only TESTUSDC can fail (for testing error notifications)
        simulate_failure = random.choice([True, False, False, False]) if symbol == 'TESTUSDC' else False  # 25% chance of failure for fake token
        
        simulated_listing = {
            'symbol': symbol,
            'base_asset': symbol.replace('USDC', ''),
            'quote_asset': 'USDC',
            'initial_price': base_price if not simulate_failure else 0,  # 0 price to trigger price lookup
            'volume': volume,
            'status': 'active',
            'simulated': True,  # Flag to indicate this is simulated
            'simulate_failure': simulate_failure  # Flag to simulate trade failure
        }
        
        if simulate_failure:
            logger.info(f"🎭 SIMULATED FAILED LISTING: {symbol} (no price - will trigger error)")
            logger.info(f"   📊 This is a TEST to simulate trade failure and error notifications")
        else:
            logger.info(f"🎭 SIMULATED NEW LISTING: {symbol} at ${base_price:.4f}")
            logger.info(f"   📊 This is a TEST listing for consent mechanism testing")
        logger.info(f"   ⏰ Next simulation in {self.config.SIMULATION_INTERVAL_SECONDS} seconds")
        logger.info(f"   📤 Returning simulated listing: {symbol}")
        
        return [simulated_listing]
    
    def add_new_listing_callback(self, callback: Callable):
        """Add a callback function to be called when new listings are detected"""
        self.new_listing_callbacks.append(callback)
    
    async def close(self):
        """Close connections"""
        await self.stop() 
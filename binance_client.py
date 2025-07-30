import asyncio
import json
import time
from typing import Dict, List, Optional, Callable
from binance.client import Client
from binance.websockets import BinanceSocketManager
from binance.exceptions import BinanceAPIException, BinanceOrderException
from loguru import logger
from config import Config

class BinanceClient:
    def __init__(self, api_key: str, secret_key: str, testnet: bool = False):
        self.api_key = api_key
        self.secret_key = secret_key
        self.testnet = testnet
        
        # Initialize Binance client
        if testnet:
            self.client = Client(api_key, secret_key, testnet=True)
            self.base_url = "https://testnet.binance.vision"
        else:
            self.client = Client(api_key, secret_key)
            self.base_url = "https://api.binance.com"
        
        self.bm = BinanceSocketManager(self.client)
        self.known_symbols = set()
        self.new_listing_callbacks = []
        
    def add_new_listing_callback(self, callback: Callable):
        """Add a callback function to be called when new listings are detected"""
        self.new_listing_callbacks.append(callback)
    
    async def get_exchange_info(self) -> Dict:
        """Get current exchange information"""
        try:
            info = self.client.get_exchange_info()
            return info
        except BinanceAPIException as e:
            logger.error(f"Error getting exchange info: {e}")
            return {}
    
    async def get_all_tickers(self) -> List[Dict]:
        """Get 24hr ticker price change statistics"""
        try:
            tickers = self.client.get_ticker()
            return tickers
        except BinanceAPIException as e:
            logger.error(f"Error getting tickers: {e}")
            return []
    
    async def get_symbol_price(self, symbol: str) -> Optional[float]:
        """Get current price for a symbol"""
        try:
            price = self.client.get_symbol_ticker(symbol=symbol)
            return float(price['price'])
        except BinanceAPIException as e:
            logger.error(f"Error getting price for {symbol}: {e}")
            return None
    
    async def get_account_info(self) -> Dict:
        """Get account information"""
        try:
            account = self.client.get_account()
            return account
        except BinanceAPIException as e:
            logger.error(f"Error getting account info: {e}")
            return {}
    
    async def get_balance(self, asset: str) -> float:
        """Get balance for a specific asset"""
        try:
            account = await self.get_account_info()
            for balance in account.get('balances', []):
                if balance['asset'] == asset:
                    return float(balance['free'])
            return 0.0
        except Exception as e:
            logger.error(f"Error getting balance for {asset}: {e}")
            return 0.0
    
    async def place_market_order(self, symbol: str, side: str, quantity: float) -> Optional[Dict]:
        """Place a market order"""
        try:
            order = self.client.order_market(
                symbol=symbol,
                side=side,
                quantity=quantity
            )
            logger.info(f"Market order placed: {symbol} {side} {quantity}")
            return order
        except BinanceOrderException as e:
            logger.error(f"Order error: {e}")
            return None
        except BinanceAPIException as e:
            logger.error(f"API error: {e}")
            return None
    
    async def place_limit_order(self, symbol: str, side: str, quantity: float, price: float) -> Optional[Dict]:
        """Place a limit order"""
        try:
            order = self.client.order_limit(
                symbol=symbol,
                side=side,
                quantity=quantity,
                price=str(price)
            )
            logger.info(f"Limit order placed: {symbol} {side} {quantity} @ {price}")
            return order
        except BinanceOrderException as e:
            logger.error(f"Order error: {e}")
            return None
        except BinanceAPIException as e:
            logger.error(f"API error: {e}")
            return None
    
    async def cancel_order(self, symbol: str, order_id: int) -> bool:
        """Cancel an order"""
        try:
            result = self.client.cancel_order(symbol=symbol, orderId=order_id)
            logger.info(f"Order cancelled: {symbol} {order_id}")
            return True
        except BinanceAPIException as e:
            logger.error(f"Error cancelling order: {e}")
            return False
    
    async def get_order_status(self, symbol: str, order_id: int) -> Optional[Dict]:
        """Get order status"""
        try:
            order = self.client.get_order(symbol=symbol, orderId=order_id)
            return order
        except BinanceAPIException as e:
            logger.error(f"Error getting order status: {e}")
            return None
    
    async def get_open_orders(self, symbol: str = None) -> List[Dict]:
        """Get open orders"""
        try:
            if symbol:
                orders = self.client.get_open_orders(symbol=symbol)
            else:
                orders = self.client.get_open_orders()
            return orders
        except BinanceAPIException as e:
            logger.error(f"Error getting open orders: {e}")
            return []
    
    def start_symbol_ticker_socket(self, symbols: List[str]):
        """Start WebSocket for symbol ticker updates"""
        try:
            conn_key = self.bm.start_multiplex_socket(
                [f"{symbol.lower()}@ticker" for symbol in symbols],
                self._handle_ticker_message
            )
            self.bm.start()
            logger.info(f"Started ticker WebSocket for {len(symbols)} symbols")
            return conn_key
        except Exception as e:
            logger.error(f"Error starting ticker WebSocket: {e}")
            return None
    
    def _handle_ticker_message(self, msg):
        """Handle incoming ticker messages"""
        try:
            if msg.get('stream'):
                data = msg['data']
                symbol = data['s']
                
                # Check if this is a new symbol we haven't seen before
                if symbol not in self.known_symbols:
                    self.known_symbols.add(symbol)
                    logger.info(f"New symbol detected: {symbol}")
                    
                    # Notify callbacks about new listing
                    for callback in self.new_listing_callbacks:
                        try:
                            callback(symbol, data)
                        except Exception as e:
                            logger.error(f"Error in new listing callback: {e}")
        except Exception as e:
            logger.error(f"Error handling ticker message: {e}")
    
    async def scan_for_new_listings(self) -> List[Dict]:
        """Scan for new listings by comparing current symbols with known ones"""
        try:
            # Get current exchange info
            exchange_info = await self.get_exchange_info()
            current_symbols = set()
            new_listings = []
            
            for symbol_info in exchange_info.get('symbols', []):
                symbol = symbol_info['symbol']
                current_symbols.add(symbol)
                
                # Check if this is a new symbol
                if symbol not in self.known_symbols:
                    # Only consider USDC pairs for new listings
                    if symbol.endswith('USDC'):
                        base_asset = symbol_info['baseAsset']
                        quote_asset = symbol_info['quoteAsset']
                        
                        # Get initial price and volume data
                        ticker_data = await self.get_symbol_price(symbol)
                        
                        new_listing = {
                            'symbol': symbol,
                            'base_asset': base_asset,
                            'quote_asset': quote_asset,
                            'initial_price': ticker_data,
                            'status': 'active'
                        }
                        
                        new_listings.append(new_listing)
                        self.known_symbols.add(symbol)
                        
                        logger.info(f"New listing detected: {symbol}")
            
            return new_listings
        except Exception as e:
            logger.error(f"Error scanning for new listings: {e}")
            return []
    
    async def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """Get detailed information about a symbol"""
        try:
            exchange_info = await self.get_exchange_info()
            for symbol_info in exchange_info.get('symbols', []):
                if symbol_info['symbol'] == symbol:
                    return symbol_info
            return None
        except Exception as e:
            logger.error(f"Error getting symbol info for {symbol}: {e}")
            return None
    
    def close(self):
        """Close WebSocket connections"""
        try:
            self.bm.close()
            logger.info("WebSocket connections closed")
        except Exception as e:
            logger.error(f"Error closing WebSocket: {e}") 
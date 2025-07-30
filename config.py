import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Binance API Configuration
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
    BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY')
    BINANCE_TESTNET = os.getenv('BINANCE_TESTNET', 'false').lower() == 'true'
    
    # Trading Configuration
    TRADING_PAIR = 'USDC'  # Base currency for trading
    ALLOCATION_PERCENTAGE = float(os.getenv('ALLOCATION_PERCENTAGE', '10'))  # Percentage of USDC to use per trade
    MAX_TRADES_PER_DAY = int(os.getenv('MAX_TRADES_PER_DAY', '5'))
    PROFIT_TAKE_PERCENTAGE = float(os.getenv('PROFIT_TAKE_PERCENTAGE', '20'))  # Take profit at 20%
    STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', '10'))  # Stop loss at 10%
    
    # New Listing Detection
    SCAN_INTERVAL_SECONDS = int(os.getenv('SCAN_INTERVAL_SECONDS', '30'))
    MIN_VOLUME_24H = float(os.getenv('MIN_VOLUME_24H', '100000'))  # Minimum 24h volume in USDC
    MIN_MARKET_CAP = float(os.getenv('MIN_MARKET_CAP', '1000000'))  # Minimum market cap in USDC
    
    # Risk Management
    MAX_POSITION_SIZE_USDC = float(os.getenv('MAX_POSITION_SIZE_USDC', '100'))  # Maximum position size in USDC
    MIN_POSITION_SIZE_USDC = float(os.getenv('MIN_POSITION_SIZE_USDC', '10'))   # Minimum position size in USDC
    
    # WebSocket Configuration
    WEBSOCKET_TIMEOUT = int(os.getenv('WEBSOCKET_TIMEOUT', '30'))
    RECONNECT_DELAY = int(os.getenv('RECONNECT_DELAY', '5'))
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'trading_bot.log')
    
    # Database (for tracking trades)
    DATABASE_FILE = os.getenv('DATABASE_FILE', 'trades.db')
    
    # Notification
    ENABLE_NOTIFICATIONS = os.getenv('ENABLE_NOTIFICATIONS', 'false').lower() == 'true'
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID') 
import os
from dotenv import load_dotenv

load_dotenv()

def expand_env_vars(value):
    """Expand environment variable references in a string"""
    if not value:
        return value
    
    # Handle ${VARIABLE_NAME} syntax
    if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
        var_name = value[2:-1]  # Remove ${ and }
        expanded = os.getenv(var_name)
        if expanded is None:
            print(f"⚠️  WARNING: Environment variable '{var_name}' not found in system environment.")
            print(f"   This is expected if you're using a .env file with direct values.")
            print(f"   The bot will use the value from your .env file instead.")
            # Return the original value (from .env file) instead of None
            return value
        return expanded
    
    return value

class Config:
    def __init__(self):
        # Binance API Configuration
        self.BINANCE_TESTNET = os.getenv('BINANCE_TESTNET', 'false').lower() == 'true'
        
        # Select API keys based on mode
        if self.BINANCE_TESTNET:
            api_key = os.getenv('BINANCE_TESTNET_API_KEY')
            secret_key = os.getenv('BINANCE_TESTNET_SECRET_KEY')
            
            # If the values contain ${VARIABLE_NAME} syntax, try to expand them
            if api_key and api_key.startswith('${') and api_key.endswith('}'):
                self.BINANCE_API_KEY = expand_env_vars(api_key)
            else:
                self.BINANCE_API_KEY = api_key
                
            if secret_key and secret_key.startswith('${') and secret_key.endswith('}'):
                self.BINANCE_SECRET_KEY = expand_env_vars(secret_key)
            else:
                self.BINANCE_SECRET_KEY = secret_key
        else:
            api_key = os.getenv('BINANCE_LIVE_API_KEY')
            secret_key = os.getenv('BINANCE_LIVE_SECRET_KEY')
            
            # If the values contain ${VARIABLE_NAME} syntax, try to expand them
            if api_key and api_key.startswith('${') and api_key.endswith('}'):
                self.BINANCE_API_KEY = expand_env_vars(api_key)
            else:
                self.BINANCE_API_KEY = api_key
                
            if secret_key and secret_key.startswith('${') and secret_key.endswith('}'):
                self.BINANCE_SECRET_KEY = expand_env_vars(secret_key)
            else:
                self.BINANCE_SECRET_KEY = secret_key
    
        # Trading Configuration
        self.TRADING_PAIR = 'USDC'  # Base currency for trading
        self.ALLOCATION_PERCENTAGE = float(os.getenv('ALLOCATION_PERCENTAGE', '10'))  # Percentage of USDC to use per trade
        self.MAX_TRADES_PER_DAY = int(os.getenv('MAX_TRADES_PER_DAY', '5'))
        self.PROFIT_TAKE_PERCENTAGE = float(os.getenv('PROFIT_TAKE_PERCENTAGE', '20'))  # Take profit at 20%
        self.STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', '10'))  # Stop loss at 10%
        
        # New Listing Detection
        self.SCAN_INTERVAL_SECONDS = int(os.getenv('SCAN_INTERVAL_SECONDS', '30'))
        self.MIN_VOLUME_24H = float(os.getenv('MIN_VOLUME_24H', '100000'))  # Minimum 24h volume in USDC
        self.MIN_MARKET_CAP = float(os.getenv('MIN_MARKET_CAP', '1000000'))  # Minimum market cap in USDC
        
        # Risk Management
        self.MAX_POSITION_SIZE_USDC = float(os.getenv('MAX_POSITION_SIZE_USDC', '100'))  # Maximum position size in USDC
        self.MIN_POSITION_SIZE_USDC = float(os.getenv('MIN_POSITION_SIZE_USDC', '10'))   # Minimum position size in USDC
        
        # WebSocket Configuration
        self.WEBSOCKET_TIMEOUT = int(os.getenv('WEBSOCKET_TIMEOUT', '30'))
        self.RECONNECT_DELAY = int(os.getenv('RECONNECT_DELAY', '5'))
        
        # Logging
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
        self.LOG_FILE = os.getenv('LOG_FILE', 'trading_bot.log')
        
        # Database (for tracking trades)
        self.DATABASE_FILE = os.getenv('DATABASE_FILE', 'trades.db')
        
        # Notification
        self.ENABLE_NOTIFICATIONS = os.getenv('ENABLE_NOTIFICATIONS', 'false').lower() == 'true'
        
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if telegram_token and telegram_token.startswith('${') and telegram_token.endswith('}'):
            self.TELEGRAM_BOT_TOKEN = expand_env_vars(telegram_token)
        else:
            self.TELEGRAM_BOT_TOKEN = telegram_token
            
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        if telegram_chat_id and telegram_chat_id.startswith('${') and telegram_chat_id.endswith('}'):
            self.TELEGRAM_CHAT_ID = expand_env_vars(telegram_chat_id)
        else:
            self.TELEGRAM_CHAT_ID = telegram_chat_id 
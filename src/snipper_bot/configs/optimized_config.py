import os
from dotenv import load_dotenv

load_dotenv()

class OptimizedConfig:
    def __init__(self):
        # Binance API Configuration
        self.BINANCE_TESTNET = os.getenv('BINANCE_TESTNET', 'false').lower() == 'true'
        
        # Select API keys based on mode
        if self.BINANCE_TESTNET:
            api_key = os.getenv('BINANCE_TESTNET_API_KEY')
            secret_key = os.getenv('BINANCE_TESTNET_SECRET_KEY')
            
            # If the values contain ${VARIABLE_NAME} syntax, try to expand them
            if api_key and api_key.startswith('${') and api_key.endswith('}'):
                self.BINANCE_API_KEY = self.expand_env_vars(api_key)
            else:
                self.BINANCE_API_KEY = api_key
                
            if secret_key and secret_key.startswith('${') and secret_key.endswith('}'):
                self.BINANCE_SECRET_KEY = self.expand_env_vars(secret_key)
            else:
                self.BINANCE_SECRET_KEY = secret_key
        else:
            api_key = os.getenv('BINANCE_LIVE_API_KEY')
            secret_key = os.getenv('BINANCE_LIVE_SECRET_KEY')
            
            # If the values contain ${VARIABLE_NAME} syntax, try to expand them
            if api_key and api_key.startswith('${') and api_key.endswith('}'):
                self.BINANCE_API_KEY = self.expand_env_vars(api_key)
            else:
                self.BINANCE_API_KEY = api_key
                
            if secret_key and secret_key.startswith('${') and secret_key.endswith('}'):
                self.BINANCE_SECRET_KEY = self.expand_env_vars(secret_key)
            else:
                self.BINANCE_SECRET_KEY = secret_key
    
        # 🚀 SPEED OPTIMIZED SETTINGS
        # Ultra-fast scanning (respecting API limits)
        self.SCAN_INTERVAL_SECONDS = int(os.getenv('SCAN_INTERVAL_SECONDS', '3'))  # 3 seconds instead of 30
        self.WEBSOCKET_ENABLED = os.getenv('WEBSOCKET_ENABLED', 'true').lower() == 'true'
        self.PARALLEL_API_CALLS = int(os.getenv('PARALLEL_API_CALLS', '5'))  # Parallel API calls
        self.API_RATE_LIMIT_DELAY = float(os.getenv('API_RATE_LIMIT_DELAY', '0.1'))  # 100ms between calls
        
        # Rate Limiting Configuration
        self.BINANCE_API_RATE_LIMIT = int(os.getenv('BINANCE_API_RATE_LIMIT', '1200'))  # Binance limit per minute
        self.BINANCE_API_RATE_LIMIT_WARNING = int(os.getenv('BINANCE_API_RATE_LIMIT_WARNING', '1000'))  # Warning threshold
        self.BINANCE_API_RATE_LIMIT_WINDOW = int(os.getenv('BINANCE_API_RATE_LIMIT_WINDOW', '60'))  # 60 seconds window
        
        # Trading Configuration (Optimized for Speed)
        self.TRADING_PAIR = 'USDC'
        self.ALLOCATION_PERCENTAGE = float(os.getenv('ALLOCATION_PERCENTAGE', '10'))
        self.MAX_TRADES_PER_DAY = int(os.getenv('MAX_TRADES_PER_DAY', '10'))  # Increased for more opportunities
        
        # Smart Profit Taking (Sniper Optimized)
        self.PROFIT_TAKE_PERCENTAGE = float(os.getenv('PROFIT_TAKE_PERCENTAGE', '50'))  # Higher for sniper gains
        self.STOP_LOSS_PERCENTAGE = float(os.getenv('STOP_LOSS_PERCENTAGE', '15'))  # Wider stop loss for volatility
        
        # Advanced Profit Taking Strategy
        self.TRAILING_STOP_ENABLED = os.getenv('TRAILING_STOP_ENABLED', 'true').lower() == 'true'
        self.TRAILING_STOP_PERCENTAGE = float(os.getenv('TRAILING_STOP_PERCENTAGE', '20'))  # Trail 20% from peak
        self.PARTIAL_TAKE_PROFIT = os.getenv('PARTIAL_TAKE_PROFIT', 'true').lower() == 'true'
        self.PARTIAL_TAKE_PERCENTAGES = [25, 50, 100, 200, 500]  # Take partial profits at these levels
        self.PARTIAL_TAKE_SIZES = [0.2, 0.2, 0.2, 0.2, 0.2]  # Sell 20% at each level
        
        # New Listing Detection (Speed Optimized)
        self.MIN_VOLUME_24H = float(os.getenv('MIN_VOLUME_24H', '50000'))  # Lower threshold for faster detection
        self.MIN_MARKET_CAP = float(os.getenv('MIN_MARKET_CAP', '500000'))  # Lower threshold
        
        # Risk Management (Speed Optimized)
        self.MAX_POSITION_SIZE_USDC = float(os.getenv('MAX_POSITION_SIZE_USDC', '50'))  # Smaller positions for speed
        self.MIN_POSITION_SIZE_USDC = float(os.getenv('MIN_POSITION_SIZE_USDC', '5'))
        
        # WebSocket Configuration (Speed Optimized)
        self.WEBSOCKET_TIMEOUT = int(os.getenv('WEBSOCKET_TIMEOUT', '10'))  # Faster timeout
        self.RECONNECT_DELAY = int(os.getenv('RECONNECT_DELAY', '1'))  # Faster reconnection
        
        # Logging (Verbose by default for testnet, minimal for live)
        self.LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')  # Verbose logging for testnet
        self.LOG_FILE = os.getenv('LOG_FILE', 'trading_bot.log')
        # Default to verbose for testnet, minimal for live
        default_minimal = 'false' if self.BINANCE_TESTNET else 'true'
        self.MINIMAL_LOGGING = os.getenv('MINIMAL_LOGGING', default_minimal).lower() == 'true'
        
        # Database (Optimized for Speed)
        self.DATABASE_FILE = os.getenv('DATABASE_FILE', 'trades.db')
        self.ASYNC_DATABASE = os.getenv('ASYNC_DATABASE', 'true').lower() == 'true'  # Async database writes
        
        # Telegram Configuration
        telegram_token = os.getenv('TELEGRAM_BOT_TOKEN')
        if telegram_token and telegram_token.startswith('${') and telegram_token.endswith('}'):
            self.TELEGRAM_BOT_TOKEN = self.expand_env_vars(telegram_token)
        else:
            self.TELEGRAM_BOT_TOKEN = telegram_token
            
        telegram_chat_id = os.getenv('TELEGRAM_CHAT_ID')
        if telegram_chat_id and telegram_chat_id.startswith('${') and telegram_chat_id.endswith('}'):
            self.TELEGRAM_CHAT_ID = self.expand_env_vars(telegram_chat_id)
        else:
            self.TELEGRAM_CHAT_ID = telegram_chat_id
        
        # Enable notifications if Telegram credentials are provided
        has_telegram = bool(self.TELEGRAM_BOT_TOKEN and self.TELEGRAM_CHAT_ID)
        self.ENABLE_NOTIFICATIONS = os.getenv('ENABLE_NOTIFICATIONS', str(has_telegram)).lower() == 'true'
        
        # Consent Configuration
        self.REQUIRE_BUY_CONSENT = os.getenv('REQUIRE_BUY_CONSENT', 'false').lower() == 'true'
        self.REQUIRE_SELL_CONSENT = os.getenv('REQUIRE_SELL_CONSENT', 'false').lower() == 'true'
        self.CONSENT_TIMEOUT_SECONDS = int(os.getenv('CONSENT_TIMEOUT_SECONDS', '60'))  # 60 seconds timeout
        self.CONSENT_ENABLED = self.REQUIRE_BUY_CONSENT or self.REQUIRE_SELL_CONSENT
        
        # Simulation Configuration (for testing consent mechanism)
        self.SIMULATE_NEW_LISTINGS = os.getenv('SIMULATE_NEW_LISTINGS', 'false').lower() == 'true'
        self.SIMULATION_INTERVAL_SECONDS = int(os.getenv('SIMULATION_INTERVAL_SECONDS', '10'))  # 10 seconds between simulations
        self.SIMULATION_SYMBOLS = os.getenv('SIMULATION_SYMBOLS', 'TESTUSDC,FAKEUSDC,DEMOUSDC,BTCUSDC,ETHUSDC,ADAUSDC,DOTUSDC,LINKUSDC,UNIUSDC,MATICUSDC,AVAXUSDC,SOLUSDC,ATOMUSDC,NEARUSDC,ALGOUSDC,BNBUSDC,DOGEUSDC,XRPUSDC,LTCUSDC,BCHUSDC,ETCUSDC,XLMUSDC,TRXUSDC,VETUSDC,ICPUSDC,FILUSDC,THETAUSDC,HBARUSDC,MANAUSDC,SANDUSDC,AXSUSDC,CHZUSDC,ENJUSDC,GRTUSDC,AAVEUSDC,SNXUSDC,COMPUSDC,MKRUSDC,CRVUSDC,1INCHUSDC,ALPHAUSDC,ZENUSDC,STORJUSDC,ANKRUSDC,OCEANUSDC,RSRUSDC,CTSIUSDC,ALICEUSDC,BAKEUSDC,CAKEUSDC,EGLDUSDC,FTMUSDC,ONEUSDC,HOTUSDC,CHRUSDC,ROSEUSDC,SKLUSDC,ANKRUSDC,OCEANUSDC').split(',')
        self.SIMULATION_ENABLED = self.SIMULATE_NEW_LISTINGS and self.BINANCE_TESTNET
        
        # Shutdown Configuration
        self.FORCE_CLOSE_ON_SHUTDOWN = os.getenv('FORCE_CLOSE_ON_SHUTDOWN', 'false').lower() == 'true'  # Default: don't force close
    
    def expand_env_vars(self, value):
        """Expand environment variable references in a string"""
        if not value:
            return value
        
        # Handle ${VARIABLE_NAME} syntax
        if isinstance(value, str) and value.startswith('${') and value.endswith('}'):
            var_name = value[2:-1]  # Remove ${ and }
            expanded = os.getenv(var_name)
            if expanded is None:
                return value
            return expanded
        
        return value 
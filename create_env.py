#!/usr/bin/env python3
"""
Script to create a .env file with your actual API keys
"""

import os

def create_env_file():
    print("🔧 Creating .env file for Binance Trading Bot")
    print("=" * 50)
    
    # Check if .env already exists
    if os.path.exists('.env'):
        print("⚠️  .env file already exists!")
        response = input("Do you want to overwrite it? (y/N): ").lower()
        if response != 'y':
            print("❌ Operation cancelled.")
            return
    
    print("\n📝 Please enter your Binance API credentials:")
    print("(You can get these from https://www.binance.com/en/my/settings/api-management)")
    
    # Get API keys
    testnet_api_key = input("\n🔑 Binance Testnet API Key: ").strip()
    testnet_secret_key = input("🔐 Binance Testnet Secret Key: ").strip()
    
    # Ask for live keys (optional)
    print("\n💡 Live API Keys (optional - for real trading):")
    live_api_key = input("🔑 Binance Live API Key (press Enter to skip): ").strip()
    live_secret_key = input("🔐 Binance Live Secret Key (press Enter to skip): ").strip()
    
    # Ask for Telegram configuration (optional)
    print("\n📱 Telegram Notifications (optional):")
    print("   Get your bot token from @BotFather")
    print("   Get your chat ID by messaging @userinfobot")
    telegram_token = input("🤖 Telegram Bot Token (press Enter to skip): ").strip()
    telegram_chat_id = input("💬 Telegram Chat ID (press Enter to skip): ").strip()
    
    # Create .env content
    env_content = f"""# Binance API Configuration
# Created by create_env.py

# TESTNET API Keys (for safe testing with fake money)
BINANCE_TESTNET_API_KEY={testnet_api_key}
BINANCE_TESTNET_SECRET_KEY={testnet_secret_key}

# LIVE API Keys (for real trading - BE CAREFUL!)
BINANCE_LIVE_API_KEY={live_api_key}
BINANCE_LIVE_SECRET_KEY={live_secret_key}

# Mode Selection (true = testnet, false = live trading)
BINANCE_TESTNET=true

# Trading Configuration
ALLOCATION_PERCENTAGE=10
MAX_TRADES_PER_DAY=5
PROFIT_TAKE_PERCENTAGE=50
STOP_LOSS_PERCENTAGE=15

# Smart Profit Taking (Sniper Optimized)
TRAILING_STOP_ENABLED=true
TRAILING_STOP_PERCENTAGE=20
PARTIAL_TAKE_PROFIT=true

# New Listing Detection
SCAN_INTERVAL_SECONDS=30
MIN_VOLUME_24H=100000
MIN_MARKET_CAP=1000000

# Risk Management
MAX_POSITION_SIZE_USDC=100
MIN_POSITION_SIZE_USDC=10

# WebSocket Configuration
WEBSOCKET_TIMEOUT=30
RECONNECT_DELAY=5

# Logging
LOG_LEVEL=INFO
LOG_FILE=trading_bot.log

# Database
DATABASE_FILE=trades.db

# Telegram Notifications (Optional)
ENABLE_NOTIFICATIONS=true
TELEGRAM_BOT_TOKEN={telegram_token}
TELEGRAM_CHAT_ID={telegram_chat_id}
"""
    
    # Write to .env file
    try:
        with open('.env', 'w') as f:
            f.write(env_content)
        
        print("\n✅ .env file created successfully!")
        print("📁 File location: .env")
        print("\n🔒 Security reminder:")
        print("   - Never commit .env file to git")
        print("   - Keep your API keys secure")
        print("   - The .env file is already in .gitignore")
        
        print("\n🚀 You can now run your bot:")
        print("   python run_bot.py testnet")
        
    except Exception as e:
        print(f"❌ Error creating .env file: {e}")

if __name__ == "__main__":
    create_env_file() 
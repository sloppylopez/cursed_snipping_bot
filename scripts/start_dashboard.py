#!/usr/bin/env python3
"""
Snipper Bot Dashboard Quick Start
One-click setup and launch for the web dashboard
"""

import sys
import os
import subprocess
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

def check_dependencies():
    """Check if all required dependencies are installed"""
    try:
        import fastapi
        import uvicorn
        import websockets
        import jinja2
        import aiofiles
        return True
    except ImportError as e:
        print(f"❌ Missing dependency: {e}")
        return False

def install_dependencies():
    """Install missing dependencies"""
    print("📦 Installing required dependencies...")
    try:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])
        print("✅ Dependencies installed successfully!")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False

def setup_demo_data():
    """Setup demo data for the dashboard"""
    print("🎭 Setting up demo data...")
    try:
        from snipper_bot.configs.optimized_config import OptimizedConfig
        from snipper_bot.core.database import TradeDatabase
        import sqlite3
        
        config = OptimizedConfig()
        db = TradeDatabase(config.DATABASE_FILE)
        
        # Check if data already exists
        with sqlite3.connect(config.DATABASE_FILE) as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM new_listings")
            existing_count = cursor.fetchone()[0]
            
            if existing_count > 0:
                print(f"  ℹ️  Found {existing_count} existing records")
                return True
        
        # Add ONLY real trading pairs for demo 
        real_pairs = [
            ("BTCUSDC", "BTC", "USDC", 45000.00, 1000000, 850000000),
            ("ETHUSDC", "ETH", "USDC", 2800.00, 500000, 340000000)
        ]
        
        # Validate pairs to ensure no fake pairs slip through
        valid_suffixes = ['USDC', 'USDT', 'BTC', 'ETH', 'BUSD']
        for symbol, _, _, _, _, _ in real_pairs:
            if not any(symbol.endswith(suffix) for suffix in valid_suffixes):
                raise ValueError(f"Invalid trading pair detected: {symbol}. Only real Binance pairs allowed!")
        
        listing_ids = []
        for symbol, base, quote, price, volume, market_cap in real_pairs:
            listing_id = db.add_new_listing(symbol, base, quote, price, volume, market_cap)
            listing_ids.append((listing_id, symbol, price))
        
        # Add some demo trades
        btc_listing_id, btc_symbol, btc_price = listing_ids[0]
        eth_listing_id, eth_symbol, eth_price = listing_ids[1]
        
        # BTC trades
        btc_quantity = 0.001
        btc_total = btc_quantity * btc_price
        db.record_trade(btc_symbol, "BUY", btc_quantity, btc_price, btc_total, btc_listing_id, environment="testnet")
        
        # ETH trades
        eth_quantity = 0.5
        eth_total = eth_quantity * eth_price
        db.record_trade(eth_symbol, "BUY", eth_quantity, eth_price, eth_total, eth_listing_id, environment="testnet")
        
        # Closed trade with profit
        btc_sell_price = btc_price * 1.05
        btc_sell_quantity = btc_quantity * 0.5
        btc_sell_total = btc_sell_quantity * btc_sell_price
        btc_profit = btc_sell_total - (btc_sell_quantity * btc_price)
        
        trade_id = db.record_trade(btc_symbol, "SELL", btc_sell_quantity, btc_sell_price, btc_sell_total, btc_listing_id, environment="testnet")
        db.update_trade_status(trade_id, "closed", btc_sell_price, btc_profit)
        
        print("  ✅ Demo data created successfully!")
        return True
        
    except Exception as e:
        print(f"  ⚠️  Could not setup demo data: {e}")
        return False

def start_web_server():
    """Start the web server"""
    print("🚀 Starting Snipper Bot Dashboard...")
    
    try:
        from snipper_bot.configs.optimized_config import OptimizedConfig
        from snipper_bot.web.api import run_web_server
        
        config = OptimizedConfig()
        
        print(f"📊 Dashboard URL: http://127.0.0.1:8000")
        print(f"🤖 Mode: {'TESTNET' if config.BINANCE_TESTNET else 'LIVE'}")
        print(f"🔑 API Keys: {'✅ Configured' if config.BINANCE_API_KEY else '❌ Missing (OK for demo)'}")
        print(f"💬 Telegram: {'✅ Configured' if config.TELEGRAM_BOT_TOKEN else '❌ Missing (notifications disabled)'}")
        print(f"🔔 Notifications: {'✅ Enabled' if config.ENABLE_NOTIFICATIONS else '❌ Disabled'}")
        print()
        print("🌟 Dashboard Features Available:")
        print("  • Real-time bot monitoring")
        print("  • Trading positions tracker")
        print("  • Trade history and analytics")
        print("  • Bot configuration controls")
        print("  • Start/stop bot functionality")
        print()
        print("💡 Open your browser to http://127.0.0.1:8000")
        print("🛑 Press Ctrl+C to stop the server")
        print("=" * 50)
        
        # Start the server
        import asyncio
        asyncio.run(run_web_server(config, host="127.0.0.1", port=8000))
        
    except KeyboardInterrupt:
        print("\n🛑 Dashboard stopped by user")
    except Exception as e:
        print(f"\n❌ Error starting dashboard: {e}")
        print("💡 Try: python web_server.py --testnet")

def main():
    """Main function"""
    print("🤖 Snipper Bot Dashboard - Quick Start")
    print("=" * 50)
    print()
    
    # Check and install dependencies
    if not check_dependencies():
        print("📦 Installing missing dependencies...")
        if not install_dependencies():
            print("❌ Could not install dependencies. Please run:")
            print("   pip install -r requirements.txt")
            sys.exit(1)
        print()
    
    # Setup demo data
    setup_demo_data()
    print()
    
    # Start web server
    start_web_server()

if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""
Snipper Bot Web Dashboard Demo
Quick demo script to showcase the web interface features
"""

import sys
import os
import time
import asyncio
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.core.database import TradeDatabase


def setup_demo_data():
    """Set up some demo data for the dashboard using real trading pairs"""
    print("🎭 Setting up demo data for the web dashboard...")
    
    config = OptimizedConfig()
    db = TradeDatabase(config.DATABASE_FILE)
    
    # Use ONLY real trading pairs that exist on Binance testnet/live
    # These are the most popular, stable pairs that should always be available
    # NOTE: NEVER use fake pairs like DEMOCOIN, TESTTOKEN, etc.
    real_pairs = [
        ("BTCUSDC", "BTC", "USDC", 45000.00, 1000000, 850000000),
        ("ETHUSDC", "ETH", "USDC", 2800.00, 500000, 340000000),
        ("ADAUSDC", "ADA", "USDC", 0.35, 200000, 12000000),
        ("DOTUSDC", "DOT", "USDC", 6.50, 150000, 8000000),
        ("LINKUSDC", "LINK", "USDC", 14.50, 300000, 7000000),
        ("MATICUSDC", "MATIC", "USDC", 0.75, 250000, 6800000)
    ]
    
    # Validate pairs (extra safety check)
    valid_suffixes = ['USDC', 'USDT', 'BTC', 'ETH', 'BUSD']
    validated_pairs = []
    for symbol, base, quote, price, volume, market_cap in real_pairs:
        if any(symbol.endswith(suffix) for suffix in valid_suffixes):
            validated_pairs.append((symbol, base, quote, price, volume, market_cap))
        else:
            print(f"  ⚠️  Skipping invalid pair: {symbol}")
    
    real_pairs = validated_pairs
    
    print("  📋 Adding demo listings with real trading pairs...")
    listing_ids = []
    
    for symbol, base, quote, price, volume, market_cap in real_pairs[:2]:  # Only use first 2 for demo
        listing_id = db.add_new_listing(symbol, base, quote, price, volume, market_cap)
        listing_ids.append((listing_id, symbol, price))
        print(f"    • Added {symbol} at ${price}")
    
    # Add some demo trades with realistic amounts
    print("  💼 Adding demo trades...")
    
    # BTC trade
    btc_listing_id, btc_symbol, btc_price = listing_ids[0]
    btc_quantity = 0.001  # Small BTC amount
    btc_total = btc_quantity * btc_price
    trade_id1 = db.record_trade(btc_symbol, "BUY", btc_quantity, btc_price, btc_total, btc_listing_id)
    print(f"    • BUY {btc_quantity} {btc_symbol} at ${btc_price}")
    
    # ETH trade
    eth_listing_id, eth_symbol, eth_price = listing_ids[1]
    eth_quantity = 0.5  # Half ETH
    eth_total = eth_quantity * eth_price
    trade_id2 = db.record_trade(eth_symbol, "BUY", eth_quantity, eth_price, eth_total, eth_listing_id)
    print(f"    • BUY {eth_quantity} {eth_symbol} at ${eth_price}")
    
    # Simulate some closed trades with realistic P&L
    print("  💰 Adding demo closed trades with P&L...")
    
    # Profitable BTC sell (5% gain)
    btc_sell_price = btc_price * 1.05
    btc_sell_quantity = btc_quantity * 0.5  # Sell half
    btc_sell_total = btc_sell_quantity * btc_sell_price
    btc_profit = btc_sell_total - (btc_sell_quantity * btc_price)
    trade_id3 = db.record_trade(btc_symbol, "SELL", btc_sell_quantity, btc_sell_price, btc_sell_total, btc_listing_id)
    db.update_trade_status(trade_id3, "closed", btc_sell_price, btc_profit)
    print(f"    • SELL {btc_sell_quantity} {btc_symbol} at ${btc_sell_price:.2f} (${btc_profit:.2f} profit)")
    
    # Small ETH loss (2% loss)
    eth_sell_price = eth_price * 0.98
    eth_sell_quantity = eth_quantity * 0.3  # Sell 30%
    eth_sell_total = eth_sell_quantity * eth_sell_price
    eth_loss = eth_sell_total - (eth_sell_quantity * eth_price)
    trade_id4 = db.record_trade(eth_symbol, "SELL", eth_sell_quantity, eth_sell_price, eth_sell_total, eth_listing_id)
    db.update_trade_status(trade_id4, "closed", eth_sell_price, eth_loss)
    print(f"    • SELL {eth_sell_quantity} {eth_symbol} at ${eth_sell_price:.2f} (${eth_loss:.2f} loss)")
    
    print("  ✅ Demo data setup complete with real trading pairs!")
    print(f"  💡 Note: Using real pairs {[pair[0] for pair in real_pairs[:2]]} to avoid API errors")
    print()


def print_usage_examples():
    """Print usage examples for the web dashboard"""
    print("🌐 Snipper Bot Web Dashboard")
    print("=" * 50)
    print()
    print("🚀 Quick Start Commands:")
    print()
    print("1️⃣  Web Dashboard Only (Recommended for first try):")
    print("    python web_server.py --testnet")
    print("    # Then open: http://localhost:8000")
    print()
    print("2️⃣  Integrated with Main Bot:")
    print("    python main.py --testnet --web")
    print("    # Bot + Web dashboard in one process")
    print()
    print("3️⃣  Custom Host/Port:")
    print("    python web_server.py --testnet --host 0.0.0.0 --port 8080")
    print("    # Access from any device on network: http://your-ip:8080")
    print()
    print("📊 Dashboard Features:")
    print("  • 🤖 Real-time bot status and control (start/stop)")
    print("  • 💰 Live USDC balance and P&L tracking")
    print("  • 📈 Active positions with current prices")
    print("  • 📋 Complete trade history with profit/loss")
    print("  • 🔍 Recent new listings detected")
    print("  • ⚙️  Configuration management (change settings)")
    print("  • 🔄 WebSocket real-time updates (every 5 seconds)")
    print("  • 📱 Mobile-friendly responsive design")
    print()
    print("🎯 What You Can Do:")
    print("  1. Monitor your bot's performance in real-time")
    print("  2. Start/stop the bot from the web interface")
    print("  3. Adjust trading parameters without restarting")
    print("  4. View detailed trade history and analytics")
    print("  5. Track active positions with live P&L")
    print("  6. See new cryptocurrency listings as they're detected")
    print()
    print("🔧 Configuration Options:")
    print("  • Allocation Percentage (% of balance per trade)")
    print("  • Max Trades Per Day (daily limit)")
    print("  • Profit Take Percentage (profit target)")
    print("  • Stop Loss Percentage (loss limit)")
    print("  • Trailing Stop Percentage (dynamic stop loss)")
    print("  • Scan Interval (how often to check for new listings)")
    print("  • Minimal Logging (for maximum speed)")
    print()
    print("⚠️  Safety Notes:")
    print("  • Always test in TESTNET mode first")
    print("  • Web server runs on localhost by default (secure)")
    print("  • Use VPN or SSH tunnel for remote access")
    print("  • LIVE mode requires explicit confirmation")
    print()


def main():
    """Main demo function"""
    print("🎯 Snipper Bot Web Dashboard Demo Setup")
    print("=" * 50)
    print()
    
    try:
        # Check if database already has data
        config = OptimizedConfig()
        if os.path.exists(config.DATABASE_FILE):
            import sqlite3
            with sqlite3.connect(config.DATABASE_FILE) as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM new_listings")
                existing_listings = cursor.fetchone()[0]
                
                if existing_listings > 0:
                    print(f"⚠️  Found {existing_listings} existing listings in database")
                    response = input("   Replace with demo data? (yes/no): ")
                    if response.lower() != 'yes':
                        print("❌ Demo setup cancelled")
                        return
                    
                    # Clean existing data first
                    cursor.execute("DELETE FROM trades")
                    cursor.execute("DELETE FROM new_listings")
                    cursor.execute("DELETE FROM daily_trades")
                    cursor.execute("DELETE FROM sqlite_sequence WHERE name IN ('trades', 'new_listings', 'daily_trades')")
                    conn.commit()
                    print("  🧹 Existing data cleaned")
        
        # Setup demo data
        setup_demo_data()
        
        # Print usage examples
        print_usage_examples()
        
        print("🎉 Demo setup complete!")
        print()
        print("🚀 Next steps:")
        print("1. Run: python web_server.py --testnet")
        print("2. Open: http://localhost:8000")
        print("3. Explore the dashboard features!")
        print()
        print("💡 Tips:")
        print("  • The demo data will make the dashboard look active")
        print("  • You can start/stop the bot from the web interface")
        print("  • Use 'python clean_demo_data.py' to remove demo data later")
        print()
        print("⚠️  Note: Demo uses real trading pair symbols (BTC/ETH) but with")
        print("   historical prices, so no API errors will occur.")
        
    except Exception as e:
        print(f"❌ Error setting up demo: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
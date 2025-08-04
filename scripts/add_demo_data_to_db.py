#!/usr/bin/env python3
"""
Add Demo Data to Database Script
Consolidated script to add demo data for testing the web dashboard
"""

import sys
import os
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from snipper_bot.configs.optimized_config import OptimizedConfig
from snipper_bot.core.database import TradeDatabase


def add_historical_demo_data(db: TradeDatabase):
    """Add historical demo data (older listings and trades)"""
    print("📋 Adding historical demo listings...")
    
    # Historical listings (older than 24 hours)
    historical_pairs = [
        ("BTCUSDC", "BTC", "USDC", 45000.00, 1000000, 850000000),
        ("ETHUSDC", "ETH", "USDC", 2800.00, 500000, 340000000),
    ]
    
    listing_ids = []
    for symbol, base, quote, price, volume, market_cap in historical_pairs:
        listing_id = db.add_new_listing(symbol, base, quote, price, volume, market_cap)
        listing_ids.append((listing_id, symbol, price))
        print(f"    • Added {symbol} at ${price} (historical)")
    
    # Add historical trades
    print("  💼 Adding historical demo trades...")
    
    # BTC trade
    btc_listing_id, btc_symbol, btc_price = listing_ids[0]
    btc_quantity = 0.001
    btc_total = btc_quantity * btc_price
    trade_id1 = db.record_trade(btc_symbol, "BUY", btc_quantity, btc_price, btc_total, btc_listing_id, environment="testnet")
    print(f"    • BUY {btc_quantity} {btc_symbol} at ${btc_price}")
    
    # ETH trade
    eth_listing_id, eth_symbol, eth_price = listing_ids[1]
    eth_quantity = 0.5
    eth_total = eth_quantity * eth_price
    trade_id2 = db.record_trade(eth_symbol, "BUY", eth_quantity, eth_price, eth_total, eth_listing_id, environment="testnet")
    print(f"    • BUY {eth_quantity} {eth_symbol} at ${eth_price}")
    
    # Closed trades with P&L
    print("  💰 Adding historical closed trades with P&L...")
    
    # Profitable BTC sell (5% gain)
    btc_sell_price = btc_price * 1.05
    btc_sell_quantity = btc_quantity * 0.5
    btc_sell_total = btc_sell_quantity * btc_sell_price
    btc_profit = btc_sell_total - (btc_sell_quantity * btc_price)
    trade_id3 = db.record_trade(btc_symbol, "SELL", btc_sell_quantity, btc_sell_price, btc_sell_total, btc_listing_id, environment="testnet")
    db.update_trade_status(trade_id3, "closed", btc_sell_price, btc_profit)
    print(f"    • SELL {btc_sell_quantity} {btc_symbol} at ${btc_sell_price:.2f} (${btc_profit:.2f} profit)")
    
    # Small ETH loss (2% loss)
    eth_sell_price = eth_price * 0.98
    eth_sell_quantity = eth_quantity * 0.3
    eth_sell_total = eth_sell_quantity * eth_sell_price
    eth_loss = eth_sell_total - (eth_sell_quantity * eth_price)
    trade_id4 = db.record_trade(eth_symbol, "SELL", eth_sell_quantity, eth_sell_price, eth_sell_total, eth_listing_id, environment="testnet")
    db.update_trade_status(trade_id4, "closed", eth_sell_price, eth_loss)
    print(f"    • SELL {eth_sell_quantity} {eth_symbol} at ${eth_sell_price:.2f} (${eth_loss:.2f} loss)")


def add_recent_demo_data(db: TradeDatabase):
    """Add recent demo data (within last 24 hours)"""
    print("🆕 Adding recent demo listings...")
    
    # Recent listings (within last 24 hours)
    recent_pairs = [
        ("SOLUSDC", "SOL", "USDC", 95.50, 800000, 45000000),
        ("AVAXUSDC", "AVAX", "USDC", 28.75, 400000, 12000000),
        ("ATOMUSDC", "ATOM", "USDC", 7.25, 200000, 3000000),
        ("NEARUSDC", "NEAR", "USDC", 4.80, 150000, 2000000)
    ]
    
    # Add listings with recent timestamps (within last 24 hours)
    for i, (symbol, base, quote, price, volume, market_cap) in enumerate(recent_pairs):
        # Create timestamp within last 24 hours, spaced out
        hours_ago = 23 - (i * 4)  # 23, 19, 15, 11 hours ago
        listing_time = datetime.now() - timedelta(hours=hours_ago)
        
        # Add to database with custom timestamp
        listing_id = db.add_new_listing_with_time(
            symbol=symbol,
            base_asset=base,
            quote_asset=quote,
            initial_price=price,
            volume_24h=volume,
            market_cap=market_cap,
            listing_time=listing_time
        )
        
        print(f"    • Added {symbol} at ${price} ({hours_ago}h ago)")


def add_demo_data_to_db():
    """Main function to add comprehensive demo data to database"""
    print("🎭 Adding Demo Data to Database")
    print("=" * 50)
    
    config = OptimizedConfig()
    db = TradeDatabase(config.DATABASE_FILE)
    
    # Check if database already has data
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
    
    print()
    print("📊 Adding comprehensive demo data...")
    print()
    
    # Add historical data (older than 24 hours)
    add_historical_demo_data(db)
    print()
    
    # Add recent data (within 24 hours)
    add_recent_demo_data(db)
    print()
    
    print("✅ Demo data setup complete!")
    print()
    print("📈 Demo data includes:")
    print("  • 2 historical listings (BTC, ETH) - older than 24h")
    print("  • 4 recent listings (SOL, AVAX, ATOM, NEAR) - within 24h")
    print("  • 4 demo trades (2 BUY, 2 SELL with P&L)")
    print()
    print("🚀 Next steps:")
    print("1. Run: python scripts/web_server.py --testnet")
    print("2. Open: http://localhost:8000")
    print("3. Check the 'Recent Listings' section")
    print()
    print("💡 The dashboard will now show:")
    print("  • Recent listings (7 days): 6 total listings")
    print("  • Recent listings (24h): 4 recent listings")
    print("  • Trade history with realistic P&L")


def main():
    """Main function"""
    try:
        add_demo_data_to_db()
    except Exception as e:
        print(f"❌ Error adding demo data: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main() 